"""Align four PM recordings from two Mokus and save all eight inputs in one NPZ.

Run from any directory::

    python "DL Baseline/sync_two_mokus.py"

SC1/ref1 and SC2/ref2 are the same-device pairs. Shared inputs are inferred
from their set frequencies (SC A / ref B in the December 2026 recording).
The two devices are aligned ONLY using the early SC input-B pilot turn-on.
Only constant time offsets are fitted; no clock-rate correction is applied.

Output keys: time_s, {SC1,ref1,SC2,ref2}_{A,B}_{frequency_Hz,phase_cyc,
set_frequency_Hz,I_V,Q_V}, and metadata_json. Load with np.load(...,
allow_pickle=False); json.loads(str(data['metadata_json'])) gives provenance.
The time axis starts at the first common sample. Phase zeros and ramps are
preserved. Fractional shifts use cubic interpolation; setpoints use nearest
neighbors. Interpolation changes the response near Nyquist, so retain the
original files for analyses sensitive to that band.
"""

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import zipfile

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize_scalar
from scipy.signal import butter, correlate, correlation_lags, sosfiltfilt


QUANTITIES = {
    'Frequency (Hz)': 'frequency_Hz',
    'Phase (cyc)': 'phase_cyc',
    'Set Frequency (Hz)': 'set_frequency_Hz',
    'I (V)': 'I_V',
    'Q (V)': 'Q_V',
}
LABELS = ('SC1', 'ref1', 'SC2', 'ref2')


def load_record(path):
    path = Path(path).resolve()
    data = np.load(path, mmap_mode='r', allow_pickle=False)
    inputs = tuple(re.findall(r'^Input (\w+) Frequency \(Hz\)$', '\n'.join(data.dtype.names or ()), re.MULTILINE))
    if not inputs:
        raise ValueError(f'{path.name}: no named PM inputs')
    required = ['Time (s)'] + [f'Input {ch} {q}' for ch in inputs for q in QUANTITIES]
    if data.ndim != 1 or len(data) < 100:
        raise ValueError(f'{path.name}: expected a one-dimensional PM record')
    if not data.dtype.names or any(key not in data.dtype.names for key in required):
        raise ValueError(f'{path.name}: missing PM columns: {required}')
    header = path.with_suffix('.txt').read_text(encoding='utf-8-sig')
    rate = re.search(r'Acquisition rate:\s*([\d.eE+-]+)', header)
    if not rate:
        raise ValueError(f'{path.name}: missing acquisition rate in TXT header')
    dt = 1 / float(rate.group(1))
    t = data['Time (s)']
    if not np.all(np.isfinite(t)) or not np.allclose(np.diff(t), dt, rtol=1e-6, atol=1e-9):
        raise ValueError(f'{path.name}: timestamps must be finite and uniformly spaced')
    # Prefer stored spacing to the rounded decimal rate in the header.
    dt = float((t[-1] - t[0]) / (len(t) - 1))
    for key in required[1:]:
        if not np.all(np.isfinite(data[key])):
            raise ValueError(f'{path.name}: non-finite values in {key}')
    acquired = re.search(r'^#\s*%\s*Acquired\s+(.+)$', header, re.MULTILINE)
    clock = re.search(r'^#\s*%\s*((?:External|Internal) 10 MHz clock)', header, re.MULTILINE)
    return dict(path=path, data=data, dt=dt, header=header, inputs=inputs,
                acquired=acquired.group(1).strip() if acquired else None,
                clock=clock.group(1) if clock else None)


def shared_inputs(sc, ref):
    """Infer the one shared tone; do not assume both files use input A."""
    matches = []
    for a in 'AB':
        for b in 'AB':
            fa = np.median(sc['data'][f'Input {a} Set Frequency (Hz)'][::100])
            fb = np.median(ref['data'][f'Input {b} Set Frequency (Hz)'][::100])
            if abs(fa - fb) < 1000:
                matches.append((a, b))
    if len(matches) != 1:
        raise ValueError(f'Cannot infer a unique shared tone: {matches}. Check the device pairings.')
    return matches[0]


def estimate_shift(x, y, dt, max_shift_s, low_hz=.01, high_hz=2., guard_s=30.):
    """Return shift s in seconds: moving y(u) was acquired at reference u+s.

    Bandpass frequency fluctuations, use overlap-normalized FFT correlation,
    then maximize correlation with a fractional-sample cubic shift. Independent
    frequency offsets and positive gains do not affect the fit.
    """
    if not 0 < low_hz < high_hz < .5 / dt:
        raise ValueError('Require 0 < low_hz < high_hz < Nyquist')
    sos = butter(3, [low_hz, high_hz], btype='bandpass', fs=1 / dt, output='sos')
    filtered = []
    for values in (x, y):
        values = np.asarray(values, dtype=float)
        if not np.all(np.isfinite(values)):
            raise ValueError('Non-finite synchronization samples')
        values = sosfiltfilt(sos, values - np.mean(values))
        guard = max(1, int(round(guard_s / dt)))
        if len(values) <= 2 * guard + int(2 * max_shift_s / dt) + 32:
            raise ValueError('Alignment window too short for the maximum shift and filter guards')
        values = values[guard:-guard]
        scale = np.std(values)
        if scale < 1e-12:
            raise ValueError('Shared tone has no usable fluctuations for synchronization')
        filtered.append((values - np.mean(values)) / scale)
    x, y = filtered
    all_lags = correlation_lags(len(x), len(y))
    max_lag = int(np.ceil(max_shift_s / dt))
    valid = np.abs(all_lags) <= max_lag
    lags = all_lags[valid]
    cross = correlate(x, y, method='fft')[valid]
    x0, x1 = np.maximum(0, lags), np.minimum(len(x), len(y) + lags)
    y0, y1 = x0 - lags, x1 - lags
    n = x1 - x0

    def sums(values, lo, hi):
        integral = np.r_[0., np.cumsum(values)]
        return integral[hi] - integral[lo]

    sx, sy = sums(x, x0, x1), sums(y, y0, y1)
    vx = np.maximum(0, sums(x * x, x0, x1) - sx * sx / n)
    vy = np.maximum(0, sums(y * y, y0, y1) - sy * sy / n)
    norm = np.sqrt(vx * vy)
    quality = np.divide(cross - sx * sy / n, norm, out=np.full_like(cross, -np.inf), where=norm > 0)
    best = int(np.argmax(quality))
    lag = int(lags[best])
    if best < 2 or best >= len(lags) - 2:
        raise ValueError('Shared-tone correlation peak at search boundary; increase --max-pair-shift-s')
    indices = np.arange(max(0, lag + 2), min(len(x), len(y) + lag - 2))
    target = x[indices] - np.mean(x[indices])
    spline = CubicSpline(np.arange(len(y)), y, extrapolate=False)

    def cost(shift):
        other = spline(indices - shift)
        other -= np.mean(other)
        return 1 - np.dot(target, other) / (np.linalg.norm(target) * np.linalg.norm(other))

    fit = minimize_scalar(cost, bounds=(lag - 1, lag + 1), method='bounded',
                          options={'xatol': 1e-6})
    if not fit.success:
        raise ValueError('Fractional alignment did not converge')
    return {'shift_s': float(fit.x * dt), 'correlation': float(1 - fit.fun)}


def align_pair(sc, ref, max_shift_s=300., window_s=1800., n_windows=5,
               minimum_correlation=.8):
    a, b = shared_inputs(sc, ref)
    dt = sc['dt']
    n = min(len(sc['data']), len(ref['data']))
    window = int(round(window_s / dt))
    first = int(round(300 / dt))
    last = n - window
    if n_windows < 2 or last <= first:
        raise ValueError('Need at least two alignment windows and enough data for them')
    fits = []
    for start in np.linspace(first, last, n_windows).astype(int):
        fit = estimate_shift(sc['data'][f'Input {a} Frequency (Hz)'][start:start + window],
                             ref['data'][f'Input {b} Frequency (Hz)'][start:start + window],
                             dt, max_shift_s)
        fit['window_start_s'] = float(start * dt)
        if fit['correlation'] < minimum_correlation:
            raise ValueError(f"Poor {sc['path'].stem}/{ref['path'].stem} alignment: {fit}")
        fits.append(fit)
    shifts = np.array([fit['shift_s'] for fit in fits])
    spread = float(np.ptp(shifts))
    if spread > dt:
        raise ValueError(f'Pair shifts vary by {spread:.6g} s (> one sample). '
                         'A constant start offset is insufficient; investigate drift or ambiguous correlation.')
    # Times below are relative to each recording's FIRST SAMPLE, even if its
    # stored Time (s) does not start at zero.
    return dict(sc_input=a, ref_input=b, shift_s=float(np.median(shifts)),
                spread_s=spread, windows=fits,
                method='0.01-2 Hz frequency correlation; fractional cubic refinement; median across windows')


def pilot_onset(record, window_s=30.):
    """Measure the early positive amplitude step, including sub-sample area.

    For a sampled/integrated step, the centroid of its signed first difference
    estimates the step time even when it falls between samples. A one-sample
    resolution floor is reported because the two PLLs can respond differently.
    """
    dt = record['dt']
    data = record['data']
    n = min(len(data), int(window_s / dt) + 1)
    amplitude = np.hypot(data['Input B I (V)'][:n], data['Input B Q (V)'][:n])
    if n < 100:
        raise ValueError('Too few samples for the pilot onset search')
    edge = int(np.argmax(np.diff(amplitude)))
    radius = max(3, int(round(.15 / dt)))
    lo, hi = max(0, edge - radius), min(n - 1, edge + radius + 1)
    if lo < 5 or hi + 5 >= n:
        raise ValueError('Pilot onset too close to search boundary; enlarge --pilot-window-s or inspect raw data')
    before = amplitude[:lo]
    after = amplitude[hi + 1:]
    baseline, plateau = float(np.median(before)), float(np.median(after))
    noise = max(float(np.std(before)), float(np.std(after)), 1e-12)
    if plateau - baseline < 20 * noise or plateau < 2 * max(baseline, noise):
        raise ValueError('No clear off-to-on pilot amplitude step in SC input B')
    normalized = (amplitude - baseline) / (plateau - baseline)
    if abs(normalized[lo]) > .1 or abs(normalized[hi] - 1) > .1:
        raise ValueError('Pilot transition does not settle locally; inspect input B before synchronizing')
    weights = np.diff(normalized[lo:hi + 1])
    centers = (np.arange(lo, hi) + .5) * dt
    time_s = float(np.dot(centers, weights) / np.sum(weights))
    thresholds = {}
    for fraction in (.1, .5, .9):
        candidates = np.flatnonzero((normalized[lo:hi] < fraction) & (normalized[lo + 1:hi + 1] >= fraction))
        if len(candidates) != 1:
            raise ValueError('Pilot turn-on has ambiguous threshold crossings')
        i = lo + int(candidates[0])
        thresholds[str(fraction)] = float((i + (fraction - normalized[i]) /
                                                (normalized[i + 1] - normalized[i])) * dt)
    return dict(time_s=time_s, resolution_floor_s=dt, baseline_V=baseline,
                plateau_V=plateau, step_snr=(plateau - baseline) / noise,
                threshold_times_s=thresholds,
                method='SC input-B hypot(I,Q) turn-on; signed edge centroid')


def common_grid(records, offsets, reference_label='SC1'):
    """Reference native elapsed sample grid restricted to the intersection."""
    dt = records[reference_label]['dt']
    start = max(offsets.values())
    stop = min(offsets[label] + (len(record['data']) - 1) * record['dt']
               for label, record in records.items())
    first = int(np.ceil(start / dt))
    last = int(np.floor(stop / dt))
    if last - first < 100:
        raise ValueError('Insufficient common overlap')
    return np.arange(first, last + 1, dtype=float) * dt


def resampled_chunks(values, positions, nearest=False, chunk_size=200_000):
    """Bounded-memory interpolation with no extrapolation or phase detrending."""
    if positions[0] < -1e-7 or positions[-1] > len(values) - 1 + 1e-7:
        raise ValueError('Resampling would extrapolate outside the input recording')
    for start in range(0, len(positions), chunk_size):
        p = np.clip(positions[start:start + chunk_size], 0, len(values) - 1)
        if nearest:
            yield np.asarray(values[np.rint(p).astype(int)], dtype='<f8')
        elif np.max(np.abs(p - np.rint(p))) < 1e-8:
            yield np.asarray(values[np.rint(p).astype(int)], dtype='<f8')
        else:
            # Padding makes the local spline boundary effect negligible.
            lo, hi = max(0, int(np.floor(p[0])) - 24), min(len(values), int(np.ceil(p[-1])) + 25)
            spline = CubicSpline(np.arange(lo, hi), values[lo:hi], extrapolate=False)
            yield np.asarray(spline(p), dtype='<f8')


def write_float_array(archive, key, n, chunks):
    with archive.open(key + '.npy', 'w', force_zip64=True) as member:
        np.lib.format.write_array_header_2_0(member, dict(descr='<f8', fortran_order=False, shape=(n,)))
        count = 0
        for chunk in chunks:
            if not np.all(np.isfinite(chunk)):
                raise ValueError(f'Non-finite output values: {key}')
            member.write(np.asarray(chunk, dtype='<f8').tobytes())
            count += len(chunk)
        if count != n:
            raise ValueError(f'Output length mismatch: {key}')


def save_aligned(output, records, offsets, times, metadata, compress=False):
    # Write a temporary archive, then atomically replace it only on success.
    partial = output.with_name(output.name + '.partial')
    if partial.exists():
        raise FileExistsError(f'Remove or rename stale temporary output first: {partial}')
    try:
        compression = zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED
        with zipfile.ZipFile(partial, 'x', compression=compression, allowZip64=True,
                             compresslevel=1 if compress else None) as archive:
            write_float_array(archive, 'time_s', len(times), [times - times[0]])
            for label, record in records.items():
                print(f'Writing {label}: {len(record.get("inputs", ("A", "B")))} inputs, all five quantities...', flush=True)
                positions = (times - offsets[label]) / record['dt']
                for ch in record.get('inputs', ('A', 'B')):
                    for quantity, suffix in QUANTITIES.items():
                        chunks = resampled_chunks(record['data'][f'Input {ch} {quantity}'], positions,
                                                  nearest=quantity == 'Set Frequency (Hz)')
                        write_float_array(archive, f'{label}_{ch}_{suffix}', len(times), chunks)
            with archive.open('metadata_json.npy', 'w') as member:
                np.lib.format.write_array(member, np.array(json.dumps(metadata, indent=2)), allow_pickle=False)
        partial.replace(output)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise


def plot_diagnostics(output, records, pairs, onsets, offsets, times):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(13, 8), constrained_layout=True)
    for ax, label in zip(axes[0], ('SC1', 'SC2')):
        onset, record = onsets[label], records[label]
        n = int(8 / record['dt'])
        amp = np.hypot(record['data']['Input B I (V)'][:n], record['data']['Input B Q (V)'][:n])
        ax.plot(np.arange(len(amp)) * record['dt'], amp)
        ax.axvline(onset['time_s'], color='C1', ls='--', label=f"onset {onset['time_s']:.4f} s")
        ax.set(title=f'{label}: pilot turn-on', xlabel='Local time (s)', ylabel='Input B amplitude (V)')
        ax.legend()
    for label, fit in pairs.items():
        axes[1, 0].plot([v['window_start_s'] / 3600 for v in fit['windows']],
                        [(v['shift_s'] - fit['shift_s']) * 1000 for v in fit['windows']],
                        'o-', label=f'{label}: median {fit["shift_s"]:.6f} s')
    axes[1, 0].set(xlabel='Window start (h)', ylabel='Offset minus median (ms)', title='Within-device offset stability')
    axes[1, 0].legend()
    grid = times[:int(300 / records['SC1']['dt'])]
    for sc, ref in (('SC1', 'ref1'), ('SC2', 'ref2')):
        a, b = pairs[sc]['sc_input'], pairs[sc]['ref_input']
        vals = []
        for label, ch in ((sc, a), (ref, b)):
            record = records[label]
            pos = (grid - offsets[label]) / record['dt']
            v = np.concatenate(list(resampled_chunks(record['data'][f'Input {ch} Frequency (Hz)'], pos)))
            vals.append(v - np.mean(v))
        axes[1, 1].plot(grid - grid[0], vals[0] - vals[1], lw=.5, label=f'{sc} - {ref}')
    axes[1, 1].set(xlabel='Common time (s)', ylabel='Frequency residual (Hz)', title='Shared-tone residual after alignment (means removed)')
    axes[1, 1].legend()
    fig.savefig(output, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data-dir', type=Path, default=Path(__file__).resolve().parent / 'data' / '2 PM tests')
    for label in LABELS:
        parser.add_argument('--' + label.lower(), type=Path, help=f'Explicit {label} NPY file')
    parser.add_argument('--output', type=Path, help='Default: DATA_DIR/synchronized_2pm.npz')
    parser.add_argument('--max-pair-shift-s', type=float, default=300.)
    parser.add_argument('--fit-window-s', type=float, default=1800.)
    parser.add_argument('--fit-windows', type=int, default=5)
    parser.add_argument('--minimum-correlation', type=float, default=.8)
    parser.add_argument('--pilot-window-s', type=float, default=30.)
    parser.add_argument('--compress', action='store_true', help='Smaller NPZ; slower to write')
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    output = (args.output or args.data_dir / 'synchronized_2pm.npz').resolve()
    plot_path = output.with_suffix('.png')
    if output.suffix.lower() != '.npz':
        parser.error('--output must end in .npz')
    if any(p.exists() for p in (output, plot_path)) and not args.overwrite:
        parser.error('Output or diagnostics exist; use --overwrite to replace them')
    if args.max_pair_shift_s <= 0 or args.fit_window_s <= 0 or args.fit_windows < 2:
        parser.error('Positive shift/window lengths and at least two fit windows are required')
    records = {}
    for label in LABELS:
        path = getattr(args, label.lower())
        if path is None:
            found = list(args.data_dir.glob(label + '_*.npy'))
            if len(found) != 1:
                parser.error(f'Expected one {label}_*.npy in {args.data_dir}; found {len(found)}. Use --{label.lower()}.')
            path = found[0]
        print(f'Loading {label}: {path.name}', flush=True)
        records[label] = load_record(path)
    if len({r['path'] for r in records.values()}) != 4:
        parser.error('Four distinct input files are required')
    if not all(np.isclose(r['dt'], records['SC1']['dt'], rtol=1e-9) for r in records.values()):
        parser.error('This script requires equal nominal sample rates')
    if output in {r['path'] for r in records.values()}:
        parser.error('Output must differ from the input files')
    pairs = {}
    for sc, ref in (('SC1', 'ref1'), ('SC2', 'ref2')):
        print(f'Estimating {sc}/{ref} shared-tone shift in {args.fit_windows} windows...', flush=True)
        pairs[sc] = align_pair(records[sc], records[ref], args.max_pair_shift_s,
                               args.fit_window_s, args.fit_windows, args.minimum_correlation)
        print(f'  {ref} starts {pairs[sc]["shift_s"]:+.6f} s relative to {sc}; '
              f'window spread {pairs[sc]["spread_s"] * 1000:.3f} ms', flush=True)
    onsets = {label: pilot_onset(records[label], args.pilot_window_s) for label in ('SC1', 'SC2')}
    device_shift = onsets['SC1']['time_s'] - onsets['SC2']['time_s']
    offsets = dict(SC1=0., ref1=pairs['SC1']['shift_s'], SC2=device_shift,
                   ref2=device_shift + pairs['SC2']['shift_s'])
    times = common_grid(records, offsets)
    source_info = {}
    for label, record in records.items():
        source_info[label] = dict(path=str(record['path']), samples=len(record['data']),
                                  acquired=record['acquired'], clock=record['clock'],
                                  header=record['header'], stored_time_start_s=float(record['data']['Time (s)'][0]),
                                  dt_s=record['dt'], start_offset_relative_to_SC1_s=offsets[label])
    metadata = dict(schema_version=1, sources=source_info, pairs=pairs, pilot_onsets=onsets,
                    offset_convention='SC1-relative acquisition time = local elapsed time + start offset',
                    device_2_start_relative_to_device_1_s=device_shift,
                    device_alignment_resolution_floor_s=max(r['dt'] for r in records.values()),
                    device_alignment_note='Single pilot onset; inter-device clock drift is not measured or corrected. '
                                          'Subsample onset timing depends on PLL response and is approximate.',
                    output=dict(samples=len(times), dt_s=records['SC1']['dt'],
                                start_relative_to_SC1_s=float(times[0]),
                                end_relative_to_SC1_s=float(times[-1]), duration_s=float(times[-1] - times[0]),
                                time_zero='First common sample; add start_relative_to_SC1_s for SC1 local elapsed time',
                                interpolation='Cubic for measured quantities; nearest sample for set frequency; no extrapolation',
                                phase_processing='No phase zero, drift, or ramp removed; phase assumed unwrapped as recorded',
                                keys=['time_s'] + [f'{label}_{ch}_{suffix}' for label in LABELS for ch in 'AB'
                                                  for suffix in QUANTITIES.values()]))
    # Human header timestamps are only a sanity check; offsets come from signals.
    metadata['header_start_differences_s'] = {}
    if all(r['acquired'] for r in records.values()):
        acquired = {label: datetime.strptime(r['acquired'], '%Y-%m-%d T %H:%M:%S %z') for label, r in records.items()}
        metadata['header_start_differences_s'] = {label: (t - acquired['SC1']).total_seconds() for label, t in acquired.items()}
        if any(abs(metadata['header_start_differences_s'][label] - offsets[label]) > 5 for label in LABELS):
            raise ValueError('Signal shifts disagree with header start times by >5 s; check recording pairings')
    output.parent.mkdir(parents=True, exist_ok=True)
    print(f'SC2 start relative to SC1: {device_shift:+.6f} s (pilot onset, approximate)', flush=True)
    print(f'Common overlap: {len(times):,} samples, {(times[-1] - times[0]) / 3600:.4f} h', flush=True)
    plot_diagnostics(plot_path, records, pairs, onsets, offsets, times)
    save_aligned(output, records, offsets, times, metadata, args.compress)
    print(f'Saved {output} (alignment metadata included)\nPlot: {plot_path}', flush=True)


if __name__ == '__main__':
    main()
