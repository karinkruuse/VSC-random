"""Compare simultaneous carrier/USB phasemeter data at two PLL bandwidths."""
from pathlib import Path
import argparse
import re

import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import median_filter
from scipy.signal import welch

from sync_phasemeters import _best_shared_alignment


def pll_bandwidth(path):
    header = Path(path).with_suffix(".txt").read_text(encoding="utf-8")
    match = re.search(r"Input A .*?,\s*([0-9. ]+)\s*([kM]?)Hz bandwidth", header)
    if not match:
        return Path(path).stem
    value = float(match.group(1).replace(" ", ""))
    return f"{value:g} {match.group(2)}Hz PLL"


def asd(values, fs, nperseg, noverlap):
    frequency, density = welch(
        values, fs=fs, nperseg=nperseg, noverlap=noverlap,
        detrend="linear")
    return frequency, np.sqrt(density)


def transient_mask(series_collection, window=11, absolute_threshold=5):
    """Flag only gross local frequency excursions in simultaneous traces."""
    bad = np.zeros(len(series_collection[0]), dtype=bool)
    for series in series_collection:
        residual = series - median_filter(series, size=window, mode="nearest")
        center = np.median(residual)
        bad |= np.abs(residual - center) > absolute_threshold
    return bad


def interpolate_masked(series, bad):
    sample = np.arange(len(series))
    good = ~bad
    return np.interp(sample, sample[good], series[good])


def amplitude_diagnostics(path, data, label):
    """Summarize whether large frequency excursions coincide with low I/Q."""
    lines = [f"{label}: {path.name}"]
    for channel in ("A", "B"):
        frequency = np.asarray(data[f"Input {channel} Frequency (Hz)"])
        amplitude = np.hypot(data[f"Input {channel} I (V)"],
                             data[f"Input {channel} Q (V)"])
        local = frequency - median_filter(frequency, size=11, mode="nearest")
        local -= np.median(local)
        excursions = np.abs(local) > 5
        percentile_1 = np.quantile(amplitude, .01)
        if np.any(excursions):
            event_median = np.median(amplitude[excursions])
            low_fraction = np.mean(amplitude[excursions] <= percentile_1)
        else:
            event_median = np.nan
            low_fraction = np.nan
        lines.append(
            f"  Input {channel}: amplitude median={np.median(amplitude):.9g} V, "
            f"1st percentile={percentile_1:.9g} V, min={np.min(amplitude):.9g} V; "
            f"local frequency excursions >5 Hz={excursions.sum()}, "
            f"excursion amplitude median={event_median:.9g} V, "
            f"fraction in lowest amplitude percentile={low_fraction:.6g}"
        )
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wide", type=Path,
                        help="Carrier/USB recording with the wider PLL")
    parser.add_argument("narrow", type=Path,
                        help="Carrier/USB recording with the narrower PLL")
    parser.add_argument("reference", type=Path,
                        help="Simultaneous LSB/USB reference recording")
    parser.add_argument("--min-frequency", type=float, default=5e-4, metavar="HZ",
                        help="Target first positive Welch bin (default: 5e-4 Hz)")
    parser.add_argument("--cut", nargs=2, type=float, default=(0, 0),
                        metavar=("START_SECONDS", "END_SECONDS"))
    parser.add_argument("--output-prefix", type=Path)
    args = parser.parse_args()
    if args.min_frequency <= 0 or min(args.cut) < 0:
        parser.error("Minimum frequency must be positive and cuts nonnegative")

    paths = [path.resolve() for path in (args.wide, args.narrow, args.reference)]
    wide_path, narrow_path, reference_path = paths
    wide, narrow, reference = [np.load(path, allow_pickle=False) for path in paths]
    dt = float(np.median(np.diff(reference["Time (s)"])))
    fs = 1 / dt
    for path, data in zip(paths, (wide, narrow, reference)):
        if not np.allclose(np.diff(data["Time (s)"]), dt, rtol=1e-6, atol=1e-9):
            raise ValueError(f"Sampling rate mismatch or nonuniform samples: {path}")
    alignments = {
        "wide": _best_shared_alignment(reference, wide, "B", "B", dt, "USB"),
        "narrow": _best_shared_alignment(reference, narrow, "B", "B", dt, "USB"),
    }
    indices = np.arange(len(reference))
    keep = np.ones(len(indices), dtype=bool)
    for name, data in (("wide", wide), ("narrow", narrow)):
        mapped = indices - alignments[name]["shift_samples"]
        keep &= (mapped >= 0) & (mapped <= len(data) - 1)
    start_cut, end_cut = args.cut
    reference_time = reference["Time (s)"]
    keep &= reference_time >= reference_time[0] + start_cut
    keep &= reference_time <= reference_time[-1] - end_cut
    indices = indices[keep]
    if len(indices) < 4:
        raise ValueError("Cuts leave too few common samples")

    def resample(data, field, shift):
        values = np.asarray(data[field])
        offset = np.median(values)
        return (CubicSpline(np.arange(len(values)), values - offset)
                (indices - shift) + offset)

    c_wide = resample(wide, "Input A Frequency (Hz)",
                      alignments["wide"]["shift_samples"])
    u_wide = resample(wide, "Input B Frequency (Hz)",
                      alignments["wide"]["shift_samples"])
    c_narrow = resample(narrow, "Input A Frequency (Hz)",
                        alignments["narrow"]["shift_samples"])
    u_narrow = resample(narrow, "Input B Frequency (Hz)",
                        alignments["narrow"]["shift_samples"])
    l_reference = np.asarray(reference["Input A Frequency (Hz)"])[indices]
    u_reference = np.asarray(reference["Input B Frequency (Hz)"])[indices]

    raw_traces = (c_wide, u_wide, c_narrow, u_narrow,
                  l_reference, u_reference)

    def signal_groups(traces):
        c_w, u_w, c_n, u_n, l_ref, u_ref = traces
        return {
            "wide": {
                "Carrier": c_w,
                "USB": u_w,
                "USB - Carrier": u_w - c_w,
                "Three-signal residual": u_ref + l_ref - 2 * c_w,
            },
            "narrow": {
                "Carrier": c_n,
                "USB": u_n,
                "USB - Carrier": u_n - c_n,
                "Three-signal residual": u_ref + l_ref - 2 * c_n,
            },
            "difference": {
                "Carrier: narrow - wide": c_n - c_w,
                "USB: narrow - wide": u_n - u_w,
                "(USB - Carrier): narrow - wide":
                    (u_n - c_n) - (u_w - c_w),
            },
        }
    raw_signal_groups = signal_groups(raw_traces)
    cleaned_signal_groups = {}
    transient_counts = {}
    for group_name, signals in raw_signal_groups.items():
        cleaned_signal_groups[group_name] = {}
        for name, values in signals.items():
            bad = transient_mask((values,))
            cleaned_signal_groups[group_name][name] = interpolate_masked(
                values, bad)
            transient_counts[(group_name, name)] = int(bad.sum())

    nperseg = min(len(indices), int(np.ceil(fs / args.min_frequency)))
    if nperseg < 4:
        raise ValueError("Requested minimum frequency is too high")
    if len(indices) == nperseg:
        noverlap = 0
    else:
        target_windows = max(
            2, round(1 + (len(indices) - nperseg) / (nperseg / 2)))
        step = max(1, (len(indices) - nperseg) // (target_windows - 1))
        noverlap = nperseg - step
    frequency = None
    all_spectra = {}
    for processing, groups in (("raw", raw_signal_groups),
                               ("cleaned", cleaned_signal_groups)):
        all_spectra[processing] = {}
        for group_name, signals in groups.items():
            all_spectra[processing][group_name] = {}
            for name, values in signals.items():
                frequency, values_asd = asd(values, fs, nperseg, noverlap)
                all_spectra[processing][group_name][name] = values_asd
    positive = frequency > 0
    frequency = frequency[positive]
    for spectra in all_spectra.values():
        for group in spectra.values():
            for name in group:
                group[name] = group[name][positive]
    spectra = all_spectra["cleaned"]
    raw_spectra = all_spectra["raw"]

    wide_label, narrow_label = pll_bandwidth(wide_path), pll_bandwidth(narrow_path)
    prefix = (args.output_prefix.resolve() if args.output_prefix else
              wide_path.with_name(wide_path.stem + "_pll_bandwidth_comparison"))
    prefix.parent.mkdir(parents=True, exist_ok=True)

    comparison_names = ("Carrier", "USB", "USB - Carrier", "Three-signal residual")
    fig, axes = plt.subplots(2, 2, figsize=(13, 9), sharex=True)
    for ax, name in zip(axes.flat, comparison_names):
        ax.loglog(frequency, raw_spectra["wide"][name],
                  color="tab:blue", linewidth=.7, alpha=.25)
        ax.loglog(frequency, raw_spectra["narrow"][name],
                  color="tab:orange", linewidth=.7, alpha=.25)
        ax.loglog(frequency, spectra["wide"][name], label=wide_label,
                  color="tab:blue", linewidth=1)
        ax.loglog(frequency, spectra["narrow"][name], label=narrow_label,
                  color="tab:orange", linewidth=1)
        ax.set_title(name)
        ax.set_ylabel(r"Frequency ASD (Hz/$\sqrt{Hz}$)")
        ax.grid(True, which="both", alpha=.25)
        ax.legend()
    for ax in axes[-1]:
        ax.set_xlabel("Fourier frequency (Hz)")
    fig.suptitle(
        f"PLL-bandwidth comparison; common overlap {len(indices)/fs:.1f} s; "
        f"Welch bin {frequency[0]:.6g} Hz\n"
        "solid: gross excursions cleaned independently; faint: raw")
    fig.tight_layout(rect=(0, 0, 1, .96))
    comparison_output = prefix.with_name(prefix.name + "_asd.png")
    fig.savefig(comparison_output, dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    colors = ("black", "#821770", "tab:green")
    for (name, values), color in zip(spectra["difference"].items(), colors):
        ax.loglog(frequency, raw_spectra["difference"][name],
                  color=color, linewidth=.7, alpha=.25)
        ax.loglog(frequency, values, label=name, color=color, linewidth=1)
    ax.set(xlabel="Fourier frequency (Hz)",
           ylabel=r"Difference ASD (Hz/$\sqrt{Hz}$)",
           title="PLL readout disagreement: simultaneous narrow minus wide")
    ax.grid(True, which="both", alpha=.25)
    ax.legend()
    fig.tight_layout()
    difference_output = prefix.with_name(prefix.name + "_differences.png")
    fig.savefig(difference_output, dpi=200)
    plt.close(fig)

    windows = 1 + (len(indices) - nperseg) // (nperseg - noverlap)
    used_samples = nperseg + (windows - 1) * (nperseg - noverlap)
    lines = [
        f"Wide: {wide_path.name} ({wide_label})",
        f"Narrow: {narrow_path.name} ({narrow_label})",
        f"Reference: {reference_path.name}",
        f"Common samples: {len(indices)}; duration: {(len(indices)-1)/fs:.9g} s",
        f"Cuts: start={start_cut:g} s, end={end_cut:g} s",
        f"Wide USB alignment: {alignments['wide']['shift_seconds']:.9g} s; correlation={alignments['wide']['quality']:.9g}",
        f"Narrow USB alignment: {alignments['narrow']['shift_seconds']:.9g} s; correlation={alignments['narrow']['quality']:.9g}",
        f"Welch: {nperseg} samples; overlap={noverlap} samples; first bin={frequency[0]:.9g} Hz; windows={windows}; trailing unused samples={len(indices)-used_samples}; linear detrend",
        "Transient cleaning: each plotted signal cleaned independently; rolling median=11 samples; absolute local-residual threshold=5 Hz",
        "Flagged samples: " + "; ".join(
            f"{group}/{name}={count}"
            for (group, name), count in transient_counts.items()),
        "Plots use solid cleaned spectra and faint raw spectra.",
        "",
        "Amplitude/excursion diagnostics from each original recording:",
        *amplitude_diagnostics(wide_path, wide, "Wide"),
        *amplitude_diagnostics(narrow_path, narrow, "Narrow"),
        *amplitude_diagnostics(reference_path, reference, "Reference"),
        "",
        "Median transient-cleaned ASDs and narrow/wide ratio:",
    ]
    bands = ((5e-4, 1e-3), (1e-3, 1e-2), (1e-2, 1e-1),
             (1e-1, 1), (1, 10))
    for low, high in bands:
        select = (frequency >= low) & (frequency < high)
        if not np.any(select):
            continue
        lines.append(f"{low:g}-{high:g} Hz:")
        for name in comparison_names:
            wide_value = np.median(spectra["wide"][name][select])
            narrow_value = np.median(spectra["narrow"][name][select])
            lines.append(
                f"  {name}: wide={wide_value:.9g}, narrow={narrow_value:.9g} "
                f"Hz/sqrt(Hz), ratio={narrow_value/wide_value:.6g}"
            )
            raw_wide = np.median(raw_spectra["wide"][name][select])
            raw_narrow = np.median(raw_spectra["narrow"][name][select])
            lines.append(
                f"    raw: wide={raw_wide:.9g}, narrow={raw_narrow:.9g}, "
                f"ratio={raw_narrow/raw_wide:.6g}"
            )
        for name, values in spectra["difference"].items():
            lines.append(f"  {name}: {np.median(values[select]):.9g} Hz/sqrt(Hz)")
    summary_output = prefix.with_suffix(".txt")
    summary_output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"Saved: {comparison_output}")
    print(f"Saved: {difference_output}")
    print(f"Saved: {summary_output}")


if __name__ == "__main__":
    main()
