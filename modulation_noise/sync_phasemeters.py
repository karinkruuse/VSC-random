"""Synchronize equal-rate phasemeter recordings using their shared optical tone."""
from pathlib import Path
import json
import numpy as np
from scipy.signal import correlate, correlation_lags
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize_scalar


def estimate_offset(x, y, max_lag, minimum_correlation=.8):
    """Return lag in samples: y[j] corresponds to x[j + lag]."""
    x = x - np.mean(x)
    y = y - np.mean(y)
    if min(np.std(x), np.std(y)) == 0:
        raise ValueError("Input B has no variation to determine synchronization")
    lags = correlation_lags(len(x), len(y))
    correlation = correlate(x, y, method="fft")
    valid = np.abs(lags) <= max_lag
    lag = int(lags[valid][np.argmax(correlation[valid])])
    if abs(lag) == max_lag:
        raise ValueError("Synchronization peak is at the search boundary")
    idx = np.arange(max(0, lag + 2), min(len(x), len(y) + lag - 2))
    spline = CubicSpline(np.arange(len(y)), y, extrapolate=False)

    def fit(indices):
        result = minimize_scalar(lambda shift: np.var(x[indices] - spline(indices - shift)),
                                 bounds=(lag - .5, lag + .5), method="bounded")
        return float(result.x)

    shift = fit(idx)
    aligned = spline(idx - shift)
    quality = float(np.corrcoef(x[idx], aligned)[0, 1])
    if quality < minimum_correlation:
        raise ValueError(f"Ambiguous input B alignment (correlation={quality:.3f})")
    return shift, quality, [fit(block) for block in np.array_split(idx, 3)]


def _best_shared_alignment(reference, moving, reference_channel,
                           moving_channel, dt, shared_role,
                           minimum_correlation=.8):
    """Find the fractional-sample shift between two copies of one tone."""
    max_lag = min(int(round(10 / dt)), min(len(reference), len(moving)) // 4)
    candidates = []
    for quantity in ('Frequency (Hz)', 'I (V)', 'Q (V)'):
        try:
            candidate = estimate_offset(
                reference[f'Input {reference_channel} {quantity}'],
                moving[f'Input {moving_channel} {quantity}'],
                max_lag,
                minimum_correlation=-1,
            )
            candidates.append((candidate[1], quantity, candidate))
        except (KeyError, ValueError, FloatingPointError):
            continue
    if not candidates:
        raise ValueError(f"No usable {shared_role} observable for synchronization")
    quality, sync_quantity, (shift, quality, block_shifts) = max(candidates)
    if quality < minimum_correlation:
        raise ValueError(
            f"Ambiguous {shared_role} alignment (best correlation={quality:.3f})"
        )
    return {
        'shift_samples': shift,
        'shift_seconds': shift * dt,
        'quality': quality,
        'quantity': sync_quantity,
        'thirds_shift_seconds': [value * dt for value in block_shifts],
    }


def synchronize_three(files, minimum_correlation=.8):
    """Synchronize a carrier/LSB, LSB/USB, carrier/USB phasemeter triangle."""
    from plot_two_pm_absolute_time import recording_role_pair

    files = [Path(path).resolve() for path in files]
    if len(files) != 3:
        raise ValueError("Three-phasemeter synchronization requires exactly three files")
    records = []
    for path in files:
        acquired, roles = recording_role_pair(path)
        records.append((path, acquired, roles, np.load(path, allow_pickle=False)))
    by_pair = {frozenset(roles): record for record in records
               for roles in [record[2]]}
    required = {
        frozenset(("carrier", "LSB")),
        frozenset(("LSB", "USB")),
        frozenset(("carrier", "USB")),
    }
    if set(by_pair) != required or len(by_pair) != 3:
        found = [f"{roles[0]},{roles[1]}" for _, _, roles, _ in records]
        raise ValueError(
            "Three-PM data must contain carrier/LSB, LSB/USB, and carrier/USB; "
            f"found {found}"
        )
    carrier_lsb = by_pair[frozenset(("carrier", "LSB"))]
    reference = by_pair[frozenset(("LSB", "USB"))]
    carrier_usb = by_pair[frozenset(("carrier", "USB"))]

    def channel(record, role):
        return "AB"[record[2].index(role)]

    dt = float(np.median(np.diff(reference[3]['Time (s)'])))
    for path, _, _, data in records:
        if not np.allclose(np.diff(data['Time (s)']), dt, rtol=1e-6, atol=1e-9):
            raise ValueError(f"Three-PM synchronization requires equal uniform rates: {path}")
    alignments = {
        'carrier_LSB': _best_shared_alignment(
            reference[3], carrier_lsb[3],
            channel(reference, "LSB"), channel(carrier_lsb, "LSB"), dt, "LSB",
            minimum_correlation),
        'carrier_USB': _best_shared_alignment(
            reference[3], carrier_usb[3],
            channel(reference, "USB"), channel(carrier_usb, "USB"), dt, "USB",
            minimum_correlation),
    }

    indices = np.arange(len(reference[3]))
    keep = np.ones(len(indices), dtype=bool)
    moving_records = {
        'carrier_LSB': carrier_lsb,
        'carrier_USB': carrier_usb,
    }
    for key, record in moving_records.items():
        mapped = indices - alignments[key]['shift_samples']
        keep &= (mapped >= 0) & (mapped <= len(record[3]) - 1)
    indices = indices[keep]
    mapped = {
        key: indices - alignments[key]['shift_samples']
        for key in moving_records
    }
    if len(indices) < 256:
        raise ValueError("Insufficient common overlap after three-PM synchronization")

    quantities = ['Frequency (Hz)', 'Phase (cyc)', 'Set Frequency (Hz)', 'I (V)', 'Q (V)']
    quantities = [
        quantity for quantity in quantities
        if all(f'Input {input_name} {quantity}' in data.dtype.names
               for _, _, _, data in records for input_name in ('A', 'B'))
    ]
    output_fields = ['Input 1', 'Input 2', 'Input 3',
                     'Aux Carrier', 'Aux LSB', 'Aux USB']
    dtype = [('Time (s)', 'f8')] + [
        (f'{field} {quantity}', 'f8')
        for field in output_fields for quantity in quantities
    ]
    merged = np.empty(len(indices), dtype=dtype)
    merged['Time (s)'] = (indices - indices[0]) * dt

    def selected(record, role, quantity, sample_positions=None):
        input_channel = channel(record, role)
        values = record[3][f'Input {input_channel} {quantity}']
        if not np.all(np.isfinite(values)):
            raise ValueError(f"Non-finite {role} {quantity} in {record[0].name}")
        if quantity == 'Phase (cyc)':
            from plot_two_pm_absolute_time import unwrap_phase_counter
            frequency_residual = (
                record[3][f'Input {input_channel} Frequency (Hz)']
                - record[3][f'Input {input_channel} Set Frequency (Hz)']
            )
            values = unwrap_phase_counter(
                np.asarray(values), frequency_residual,
                record[3]['Time (s)'])
        if sample_positions is None:
            return values[indices]
        offset = np.median(values)
        return (CubicSpline(np.arange(len(values)), values - offset)(sample_positions)
                + offset)

    for quantity in quantities:
        # Canonical channels retain the old analysis layout: carrier from the
        # carrier/USB PM, with LSB and USB from the LSB/USB reference PM.
        merged[f'Input 1 {quantity}'] = selected(
            carrier_usb, "carrier", quantity, mapped['carrier_USB'])
        merged[f'Input 2 {quantity}'] = selected(reference, "LSB", quantity)
        merged[f'Input 3 {quantity}'] = selected(reference, "USB", quantity)
        # The other copy of each tone enables instrument-disagreement and
        # triangle-closure diagnostics in proper_3signal.py.
        merged[f'Aux Carrier {quantity}'] = selected(
            carrier_lsb, "carrier", quantity, mapped['carrier_LSB'])
        merged[f'Aux LSB {quantity}'] = selected(
            carrier_lsb, "LSB", quantity, mapped['carrier_LSB'])
        merged[f'Aux USB {quantity}'] = selected(
            carrier_usb, "USB", quantity, mapped['carrier_USB'])

    role_mapping = {
        'Input 1': f'{carrier_usb[0].name} {channel(carrier_usb, "carrier")}: carrier',
        'Input 2': f'{reference[0].name} {channel(reference, "LSB")}: LSB',
        'Input 3': f'{reference[0].name} {channel(reference, "USB")}: USB',
        'Aux Carrier': f'{carrier_lsb[0].name} {channel(carrier_lsb, "carrier")}: carrier',
        'Aux LSB': f'{carrier_lsb[0].name} {channel(carrier_lsb, "LSB")}: LSB',
        'Aux USB': f'{carrier_usb[0].name} {channel(carrier_usb, "USB")}: USB',
    }
    report = {
        'method': ('LSB/USB file is the reference; carrier/LSB is aligned by LSB; '
                   'carrier/USB is aligned by USB; phase counters are unwrapped '
                   'and corrupt phase steps repaired before cubic interpolation; '
                   'no clock-drift correction'),
        'source_files': [str(record[0]) for record in records],
        'reference_file': str(reference[0]),
        'sample_rate_Hz': 1 / dt,
        'minimum_accepted_alignment_correlation': minimum_correlation,
        'overlap_samples': len(indices),
        'overlap_duration_seconds': float(merged['Time (s)'][-1]),
        'alignments': alignments,
        'channel_mapping': role_mapping,
    }
    output = carrier_lsb[0].with_name(carrier_lsb[0].stem + '_three_pm_synced.npy')
    np.save(output, merged)
    output.with_suffix('.txt').write_text(
        f"# Acquisition rate: {1/dt:.12g} Hz\n"
        "# Three-PM carrier/LSB/USB triangle; see synchronization JSON for provenance.\n",
        encoding='utf-8',
    )
    output.with_name(output.stem + '_synchronization.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    return output


def synchronize(first, second, minimum_correlation=.8):
    """Merge two PM files that share carrier, LSB, or USB into three signals."""
    from plot_two_pm_absolute_time import (
        order_two_pm_pair, recording_role_pair, shared_two_pm_role,
        unwrap_phase_counter,
    )

    records = []
    for path in (first, second):
        path = Path(path).resolve()
        acquired, roles = recording_role_pair(path)
        records.append((path, acquired, roles, np.load(path, allow_pickle=False)))
    reference, moving = order_two_pm_pair(*records)
    shared_role = shared_two_pm_role(reference[2], moving[2])
    if shared_role is None:
        found = [f"{record[2][0]},{record[2][1]}" for record in records]
        raise ValueError(
            "Two-PM data must jointly contain carrier, LSB, and USB with exactly "
            f"one repeated role; found {found}"
        )

    def channel(record, role):
        return "AB"[record[2].index(role)]

    dt = float(np.median(np.diff(reference[3]['Time (s)'])))
    for path, _, _, data in records:
        if not np.allclose(np.diff(data['Time (s)']), dt, rtol=1e-6, atol=1e-9):
            raise ValueError(f"Synchronization requires equal, uniform rates: {path}")
        for input_name in ('A', 'B'):
            field = f'Input {input_name} Frequency (Hz)'
            if not np.all(np.isfinite(data[field])):
                raise ValueError(f"Non-finite samples in {field}: {path}")

    alignment = _best_shared_alignment(
        reference[3], moving[3],
        channel(reference, shared_role), channel(moving, shared_role),
        dt, shared_role, minimum_correlation,
    )
    shift = alignment['shift_samples']
    indices = np.arange(len(reference[3]))
    keep = (indices - shift >= 0) & (indices - shift <= len(moving[3]) - 1)
    indices = indices[keep]
    if len(indices) < 256:
        raise ValueError("Insufficient overlap after synchronization")
    mapped = indices - shift

    quantities = ['Frequency (Hz)', 'Phase (cyc)', 'Set Frequency (Hz)', 'I (V)', 'Q (V)']
    quantities = [
        quantity for quantity in quantities
        if all(f'Input {input_name} {quantity}' in data.dtype.names
               for _, _, _, data in records for input_name in ('A', 'B'))
    ]
    dtype = [('Time (s)', 'f8')] + [
        (f'Input {input_number} {quantity}', 'f8')
        for input_number in (1, 2, 3) for quantity in quantities
    ]
    merged = np.empty(len(indices), dtype=dtype)
    merged['Time (s)'] = (indices - indices[0]) * dt

    def selected(record, role, quantity, sample_positions=None):
        input_channel = channel(record, role)
        values = record[3][f'Input {input_channel} {quantity}']
        if quantity == 'Phase (cyc)':
            frequency_residual = (
                record[3][f'Input {input_channel} Frequency (Hz)']
                - record[3][f'Input {input_channel} Set Frequency (Hz)']
            )
            values = unwrap_phase_counter(
                np.asarray(values), frequency_residual, record[3]['Time (s)'])
        if not np.all(np.isfinite(values)):
            raise ValueError(f"Non-finite {role} {quantity} in {record[0].name}")
        if sample_positions is None:
            return values[indices]
        offset = np.median(values)
        return (CubicSpline(np.arange(len(values)), values - offset)(sample_positions)
                + offset)

    target_roles = ((1, 'carrier'), (2, 'LSB'), (3, 'USB'))
    role_mapping = {}
    for input_number, role in target_roles:
        source = reference if role in reference[2] else moving
        sample_positions = None if source is reference else mapped
        for quantity in quantities:
            merged[f'Input {input_number} {quantity}'] = selected(
                source, role, quantity, sample_positions)
        role_mapping[str(input_number)] = (
            f'{source[0].name} input {channel(source, role)}: {role}'
        )

    sync_quantity = alignment['quantity']
    reference_shared = selected(reference, shared_role, sync_quantity)
    moving_shared = selected(moving, shared_role, sync_quantity, mapped)
    residual = ((reference_shared - np.median(reference_shared))
                - (moving_shared - np.median(moving_shared)))
    moving_unique_role = next(role for role in moving[2] if role != shared_role)
    report = {
        'reference_file': str(reference[0]),
        'shifted_file': str(moving[0]),
        'shared_role': shared_role,
        'offset_definition': (
            'shifted file sample j occurs at reference sample j + offset_samples'),
        'offset_samples': shift,
        'offset_seconds': alignment['shift_seconds'],
        'synchronization_quantity': sync_quantity,
        'thirds_offset_seconds': alignment['thirds_shift_seconds'],
        'aligned_shared_correlation': alignment['quality'],
        'aligned_shared_difference_std': float(np.std(residual)),
        'sample_rate_Hz': 1 / dt,
        'overlap_samples': len(indices),
        'overlap_duration_seconds': float(merged['Time (s)'][-1]),
        'channel_mapping': role_mapping,
        'method': (
            f'constant offset from shared {shared_role} correlation with cubic '
            'interpolation refinement; no clock-drift correction'),
        'interpolation': (
            f'{moving_unique_role} from the shifted file is interpolated; shared and '
            'reference-file signals remain on the original sample grid'),
    }
    output = reference[0].with_name(reference[0].stem + '_synced.npy')
    np.save(output, merged)
    output.with_suffix('.txt').write_text(
        f"# Acquisition rate: {1/dt:.12g} Hz\n"
        f"# Carrier, LSB, USB; synchronized using shared {shared_role}; "
        "see synchronization JSON for provenance.\n",
        encoding='utf-8',
    )
    output.with_name(output.stem + '_synchronization.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    return output
