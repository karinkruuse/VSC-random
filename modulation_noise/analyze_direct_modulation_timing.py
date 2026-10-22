"""Compare a directly measured modulation tone with the optical sideband readout.

The direct tone timing ASD is its recorded phase ASD divided by the tone
frequency.  When a matching optical phase-ASD file and synchronized NPY are
available, the script also compares the simultaneously recorded
``(USB - LSB) / 2`` phase and estimates their coherence.
"""

from pathlib import Path
import argparse
from datetime import datetime
import json
import re

import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.signal import coherence, welch

from plot_two_pm_absolute_time import recording_role_pair, unwrap_phase_counter
from proper_3signal import infer_lsb_polarity
from sync_phasemeters import estimate_offset


ASD_KEY = "all_(USB - LSB) / 2"
DEFAULT_SEARCH_DIR = Path(__file__).resolve().parent / "data" / "multi_PM"


def direct_recording_info(path):
    """Read acquisition time and the carrier,fmod channel labels."""
    text = Path(path).with_suffix(".txt").read_text(encoding="utf-8")
    acquired_match = re.search(
        r"Acquired\s+(\d{4}-\d{2}-\d{2})\s+T\s+"
        r"(\d{2}:\d{2}:\d{2})\s+([+-]\d{4})",
        text,
    )
    roles_match = re.search(
        r"^#\s*%\s*(carrier|fmod)\s*,\s*(carrier|fmod)\s*$",
        text,
        flags=re.IGNORECASE | re.MULTILINE,
    )
    if acquired_match is None or roles_match is None:
        raise ValueError(f"No carrier,fmod role label or acquisition time in {path}")
    acquired = datetime.strptime(
        " ".join(acquired_match.groups()), "%Y-%m-%d %H:%M:%S %z",
    )
    roles = tuple(role.lower() for role in roles_match.groups())
    return acquired, roles


def scalar(saved, key):
    value = np.asarray(saved[key])
    if value.size != 1:
        raise ValueError(f"Expected scalar metadata {key}")
    return value.reshape(()).item()


def direct_tone_files(search_dir):
    files = []
    for path in search_dir.rglob("*.npy"):
        if path.stem.endswith("_synced") or not path.with_suffix(".txt").is_file():
            continue
        try:
            _, roles = direct_recording_info(path)
        except (OSError, ValueError):
            continue
        if "fmod" in roles:
            files.append(path.resolve())
    return sorted(files, key=lambda item: str(item).lower())


def choose_direct_tone(search_dir):
    files = direct_tone_files(search_dir)
    if not files:
        raise FileNotFoundError(f"No carrier,fmod recording found below {search_dir}")
    if len(files) == 1:
        return files[0]
    print("Direct modulation-tone recordings:")
    for number, path in enumerate(files, 1):
        print(f"  {number:2d}. {path.relative_to(search_dir)}")
    while True:
        try:
            selected = int(input("Select recording number: ").strip())
        except (EOFError, ValueError):
            selected = 0
        if 1 <= selected <= len(files):
            return files[selected - 1]
        print(f"Enter a number from 1 to {len(files)}.")


def matching_optical_asd(direct_path, modulation_frequency):
    candidates = []
    for path in direct_path.parent.glob("*_phase_asd_direct.npz"):
        try:
            with np.load(path, allow_pickle=False) as saved:
                if ASD_KEY not in saved or "modulation_frequency_Hz" not in saved:
                    continue
                measured = abs(float(scalar(saved, "modulation_frequency_Hz")))
        except (OSError, ValueError, KeyError):
            continue
        relative_error = abs(measured - modulation_frequency) / modulation_frequency
        candidates.append((relative_error, path.resolve()))
    if not candidates:
        return None
    relative_error, path = min(candidates)
    return path if relative_error < 0.01 else None


def source_start_time(source):
    report_path = source.with_name(source.stem + "_synchronization.json")
    if not report_path.is_file():
        raise FileNotFoundError(f"Missing synchronization report: {report_path}")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    reference = report.get("reference_file")
    if reference is None:
        reference = report.get("source_files", [None])[0]
    if reference is None:
        raise ValueError(f"No reference source in {report_path}")
    acquired, _ = recording_role_pair(Path(reference))
    return acquired


def channel(path, role):
    try:
        _, roles = recording_role_pair(path)
    except ValueError:
        _, roles = direct_recording_info(path)
    roles = tuple(item.lower() for item in roles)
    role = role.lower()
    return "AB"[roles.index(role)]


def phase_series(data, prefix, time):
    phase = np.asarray(data[f"{prefix} Phase (cyc)"], dtype=float)
    residual = (
        np.asarray(data[f"{prefix} Frequency (Hz)"], dtype=float)
        - np.asarray(data[f"{prefix} Set Frequency (Hz)"], dtype=float)
    )
    return unwrap_phase_counter(phase, residual, time)


def common_optical_interval(direct_path, direct, optical_source):
    """Return direct-grid optical modulation phase and carrier-sync quality."""
    direct_start, _ = direct_recording_info(direct_path)
    optical_start = source_start_time(optical_source)
    start_offset = (direct_start - optical_start).total_seconds()

    optical = np.load(optical_source, mmap_mode="r", allow_pickle=False)
    optical_time = np.asarray(optical["Time (s)"], dtype=float)
    direct_time = np.asarray(direct["Time (s)"], dtype=float)
    dt = float(np.median(np.diff(optical_time)))
    if not np.isclose(dt, np.median(np.diff(direct_time)), rtol=1e-5):
        raise ValueError("Direct and optical recordings have different sample rates")

    initial_index = int(round((start_offset + direct_time[0] - optical_time[0]) / dt))
    if initial_index < 0 or initial_index + len(direct) > len(optical):
        raise ValueError("Direct modulation-tone recording does not overlap optical data")

    direct_carrier_channel = channel(direct_path, "carrier")
    max_lag = min(int(round(10 / dt)), len(direct) // 4)
    alignment_candidates = []
    for quantity in ("Frequency (Hz)", "I (V)", "Q (V)"):
        optical_carrier = np.asarray(
            optical[f"Input 1 {quantity}"][initial_index:initial_index + len(direct)],
            dtype=float,
        )
        direct_carrier = np.asarray(
            direct[f"Input {direct_carrier_channel} {quantity}"], dtype=float,
        )
        if quantity == "Frequency (Hz)":
            optical_carrier = optical_carrier - np.asarray(
                optical["Input 1 Set Frequency (Hz)"][initial_index:initial_index + len(direct)],
                dtype=float,
            )
            direct_carrier = direct_carrier - np.asarray(
                direct[f"Input {direct_carrier_channel} Set Frequency (Hz)"], dtype=float,
            )
        try:
            candidate = estimate_offset(
                optical_carrier, direct_carrier, max_lag, minimum_correlation=-1,
            )
        except (ValueError, FloatingPointError):
            continue
        alignment_candidates.append((candidate[1], quantity, candidate))
    if not alignment_candidates:
        raise ValueError("No usable shared-carrier observable for time alignment")
    quality, sync_quantity, (shift, quality, block_shifts) = max(alignment_candidates)
    positions = initial_index + np.arange(len(direct), dtype=float) + shift
    if positions[0] < 0 or positions[-1] > len(optical) - 1:
        raise ValueError("Carrier-refined common interval lies outside optical data")

    first = max(0, int(np.floor(positions[0])) - 2)
    last = min(len(optical), int(np.ceil(positions[-1])) + 3)
    local = optical[first:last]
    local_time = np.asarray(local["Time (s)"], dtype=float)
    carrier_frequency = np.asarray(local["Input 1 Frequency (Hz)"], dtype=float)
    lower_frequency = np.asarray(local["Input 2 Frequency (Hz)"], dtype=float)
    upper_frequency = np.asarray(local["Input 3 Frequency (Hz)"], dtype=float)
    polarity = infer_lsb_polarity(carrier_frequency, lower_frequency, upper_frequency)
    lower_phase = polarity * phase_series(local, "Input 2", local_time)
    upper_phase = phase_series(local, "Input 3", local_time)
    optical_modulation_phase = (upper_phase - lower_phase) / 2
    interpolation_grid = np.arange(first, last, dtype=float)
    sampled_phase = CubicSpline(interpolation_grid, optical_modulation_phase)(positions)
    return (sampled_phase, quality, sync_quantity, np.asarray(block_shifts) * dt,
            start_offset + shift * dt)


def amplitude_asd(values, fs, nperseg):
    frequency, density = welch(
        values, fs=fs, nperseg=nperseg, detrend="linear",
    )
    keep = frequency > 0
    return frequency[keep], np.sqrt(density[keep])


def band_statistics(frequency, direct_timing, optical_timing, coherence_frequency,
                    coherence_values):
    bands = ((1e-3, 1e-2), (1e-2, 1e-1), (1e-1, 1), (1, 10))
    rows = []
    for low, high in bands:
        keep = (frequency >= low) & (frequency < high)
        coherence_keep = (coherence_frequency >= low) & (coherence_frequency < high)
        if not np.any(keep):
            continue
        direct_level = float(np.median(direct_timing[keep]))
        optical_level = float(np.median(optical_timing[keep]))
        coherence_level = (float(np.median(coherence_values[coherence_keep]))
                           if np.any(coherence_keep) else float("nan"))
        rows.append((low, high, direct_level, optical_level,
                     direct_level / optical_level, coherence_level))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("direct", nargs="?", type=Path,
                        help="carrier,fmod NPY recording; omit to choose from a menu")
    parser.add_argument("--optical-phase-asd", type=Path,
                        help="Matching *_phase_asd_direct.npz (auto-detected by default)")
    parser.add_argument("--search-dir", type=Path, default=DEFAULT_SEARCH_DIR)
    parser.add_argument("--welch-min-frequency", type=float, default=1e-3,
                        metavar="HZ", help="Target first ASD bin (default: 1e-3 Hz)")
    parser.add_argument("--coherence-min-frequency", type=float, default=1e-2,
                        metavar="HZ", help="Target first coherence bin (default: 1e-2 Hz)")
    parser.add_argument("--output", type=Path, help="Output PNG path")
    args = parser.parse_args()
    if min(args.welch_min_frequency, args.coherence_min_frequency) <= 0:
        parser.error("Frequency limits must be positive")

    direct_path = ((args.direct.resolve()) if args.direct is not None
                   else choose_direct_tone(args.search_dir.resolve()))
    direct = np.load(direct_path, allow_pickle=False)
    direct_time = np.asarray(direct["Time (s)"], dtype=float)
    fs = 1 / float(np.median(np.diff(direct_time)))
    fmod_channel = channel(direct_path, "fmod")
    tone_frequency = float(np.median(
        direct[f"Input {fmod_channel} Set Frequency (Hz)"]
    ))
    direct_phase = phase_series(direct, f"Input {fmod_channel}", direct_time)

    optical_asd_path = (args.optical_phase_asd.resolve()
                        if args.optical_phase_asd is not None else
                        matching_optical_asd(direct_path, abs(tone_frequency)))
    if optical_asd_path is None:
        raise FileNotFoundError(
            "No matching optical direct-phase ASD file was found; run "
            "proper_3signal.py with --save-data-files or pass --optical-phase-asd"
        )
    with np.load(optical_asd_path, allow_pickle=False) as saved:
        optical_source = Path(str(scalar(saved, "source_file"))).resolve()
        optical_modulation_frequency = abs(float(scalar(saved, "modulation_frequency_Hz")))

    (optical_phase, sync_quality, sync_quantity, block_offsets,
     overlap_offset) = common_optical_interval(direct_path, direct, optical_source)
    nperseg = min(len(direct), int(np.ceil(fs / args.welch_min_frequency)))
    frequency, direct_phase_asd = amplitude_asd(direct_phase, fs, nperseg)
    optical_frequency, optical_phase_asd = amplitude_asd(optical_phase, fs, nperseg)
    if not np.array_equal(frequency, optical_frequency):
        raise RuntimeError("Direct and optical Welch frequency grids differ")
    direct_timing = direct_phase_asd / abs(tone_frequency) * 1e12
    optical_timing = optical_phase_asd / optical_modulation_frequency * 1e12

    coherence_nperseg = min(
        len(direct), int(np.ceil(fs / args.coherence_min_frequency)),
    )
    coherence_frequency, coherence_values = coherence(
        direct_phase / abs(tone_frequency),
        optical_phase / optical_modulation_frequency,
        fs=fs, nperseg=coherence_nperseg, detrend="linear",
    )
    coherence_keep = coherence_frequency > 0
    coherence_frequency = coherence_frequency[coherence_keep]
    coherence_values = coherence_values[coherence_keep]

    output = (args.output.resolve() if args.output is not None else
              direct_path.with_name(direct_path.stem + "_direct_fmod_timing_comparison.png"))
    fig, axes = plt.subplots(2, 1, figsize=(9, 8), sharex=True,
                             gridspec_kw={"height_ratios": (2, 1)})
    axes[0].loglog(
        frequency, direct_timing, color="tab:green", linewidth=.9,
        label=f"Direct {abs(tone_frequency) / 1e6:g} MHz electrical tone",
    )
    axes[0].loglog(
        frequency, optical_timing, color="tab:blue", linewidth=.9,
        label=r"Optical $(USB-LSB)/2$",
    )
    axes[0].set_ylabel(r"Equivalent timing ASD (ps/$\sqrt{Hz}$)")
    axes[0].legend()
    axes[0].grid(True, which="both", alpha=.25)
    axes[1].semilogx(coherence_frequency, coherence_values, color="tab:purple",
                     linewidth=.9)
    axes[1].set(xlabel="Fourier frequency (Hz)",
                ylabel="Magnitude-squared\ncoherence", ylim=(0, 1.02))
    axes[1].grid(True, which="both", alpha=.25)
    fig.suptitle(
        "Direct modulation-tone timing versus optical sideband timing\n"
        f"{abs(tone_frequency) / 1e6:g} MHz; simultaneous {direct_time[-1] / 60:.1f} min interval; "
        f"carrier {sync_quantity} alignment r={sync_quality:.3f}"
    )
    fig.tight_layout(rect=(0, 0, 1, .93))
    fig.savefig(output, dpi=200)
    plt.close(fig)

    print(f"Direct tone: {direct_path}")
    print(f"Optical source: {optical_source}")
    print(f"Output: {output}")
    print(f"Carrier alignment: {sync_quantity}; correlation={sync_quality:.6f}")
    print(f"Optical time at direct start: {overlap_offset:.6f} s")
    print("Carrier alignment offsets by thirds (s): "
          + ", ".join(f"{value:.6f}" for value in block_offsets))
    print("Band                 direct tone       optical sidebands   direct/optical   coherence")
    for low, high, direct_level, optical_level, ratio, coherence_level in band_statistics(
            frequency, direct_timing, optical_timing,
            coherence_frequency, coherence_values):
        print(f"{low:7.3g}-{high:<7.3g} Hz  {direct_level:10.4g} ps/rtHz  "
              f"{optical_level:10.4g} ps/rtHz  {ratio:10.4g}       "
              f"{coherence_level:7.4f}")
    for low, high in ((1e-3, 1), (1e-3, 10)):
        keep = (frequency >= low) & (frequency <= high)
        direct_rms = np.sqrt(np.trapezoid(direct_timing[keep] ** 2, frequency[keep]))
        optical_rms = np.sqrt(np.trapezoid(optical_timing[keep] ** 2, frequency[keep]))
        print(f"Integrated {low:g}-{high:g} Hz: direct={direct_rms:.5g} ps RMS; "
              f"optical={optical_rms:.5g} ps RMS")


if __name__ == "__main__":
    main()
