"""Overlay frequency, direct-phase, and equivalent timing ASDs.

Run without positional arguments to find every compatible ASD NPZ below
data/multi_PM. Files or directories can instead be supplied explicitly.
"""

from pathlib import Path
import argparse
import re

import matplotlib.pyplot as plt
import numpy as np


ASD_KEY = "all_(USB - LSB) / 2"
FREQUENCY_SUFFIX = "_frequency_asd.npz"
PHASE_SUFFIX = "_phase_asd_direct.npz"
ASD_SUFFIXES = (FREQUENCY_SUFFIX, PHASE_SUFFIX)
DEFAULT_SEARCH_DIR = Path(__file__).resolve().parent / "data" / "multi_PM"


def paired_file(path, wanted_suffix):
    """Map an explicitly supplied ASD file to the same run's other ASD type."""
    for suffix in ASD_SUFFIXES:
        if path.name.endswith(suffix):
            base = path.name[:-len(suffix)]
            return path.with_name(base + wanted_suffix)
    return path


def find_asd_files(inputs, search_dir, suffix):
    """Return unique compatible ASD files in stable path order."""
    roots = inputs or [search_dir]
    candidates = []
    for root in roots:
        root = root.expanduser()
        if root.is_dir():
            candidates.extend(root.rglob(f"*{suffix}"))
        elif root.is_file():
            candidate = paired_file(root, suffix)
            if candidate.is_file():
                candidates.append(candidate)
        else:
            raise FileNotFoundError(f"Input does not exist: {root}")

    files = []
    seen = set()
    for path in sorted(candidates, key=lambda item: str(item).lower()):
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        try:
            with np.load(resolved, allow_pickle=False) as saved:
                compatible = "frequency_Hz" in saved and ASD_KEY in saved
        except (OSError, ValueError):
            compatible = False
        if compatible:
            files.append(resolved)
    return files


def scalar(saved, key):
    """Read a scalar NPZ value, returning None for old files without it."""
    if key not in saved:
        return None
    value = np.asarray(saved[key])
    if value.size != 1:
        return None
    return value.reshape(()).item()


def infer_modulation_frequency(path):
    """Infer old files' modulation frequency from a name such as mod27."""
    match = re.search(
        r"(?:^|[^A-Za-z0-9])mod(?P<frequency>\d+(?:\.\d+)?)"
        r"(?:[^0-9.]|$)",
        path.as_posix(),
        flags=re.IGNORECASE,
    )
    if match is None:
        return None
    return float(match.group("frequency")) * 1e6


def format_frequency(value):
    value = abs(float(value))
    if value >= 1e6:
        return f"{value / 1e6:g} MHz"
    if value >= 1e3:
        return f"{value / 1e3:g} kHz"
    return f"{value:g} Hz"


def run_name(path):
    name = path.name
    for suffix in ASD_SUFFIXES:
        if name.endswith(suffix):
            name = name[:-len(suffix)]
            break
    return name.removesuffix("_synced")


def load_measurements(files):
    measurements = []
    for path in files:
        with np.load(path, allow_pickle=False) as saved:
            frequency = np.asarray(saved["frequency_Hz"], dtype=float)
            asd = np.asarray(saved[ASD_KEY], dtype=float)
            modulation_frequency = scalar(saved, "modulation_frequency_Hz")
            carrier_frequency = scalar(saved, "carrier_beat_frequency_Hz")
        if frequency.ndim != 1 or asd.ndim != 1 or frequency.shape != asd.shape:
            raise ValueError(f"Mismatched one-dimensional ASD arrays in {path}")
        inferred = modulation_frequency is None
        if inferred:
            modulation_frequency = infer_modulation_frequency(path)
        measurements.append({
            "path": path,
            "frequency": frequency,
            "asd": asd,
            "modulation": modulation_frequency,
            "carrier": carrier_frequency,
            "inferred": inferred,
        })

    measurements.sort(key=lambda item: (
        np.inf if item["modulation"] is None else abs(item["modulation"]),
        str(item["path"]).lower(),
    ))
    return measurements


def plot_measurements(measurements, output, title, ylabel, fmin, fmax,
                      observable="(USB - LSB) / 2", reference_lines=()):
    base_labels = [
        (format_frequency(item["modulation"])
         if item["modulation"] is not None else run_name(item["path"]))
        for item in measurements
    ]
    repeated = {label for label in base_labels if base_labels.count(label) > 1}

    figure, axis = plt.subplots(figsize=(9.2, 5.8))
    colors = plt.colormaps["viridis"](
        np.linspace(0.08, 0.92, len(measurements))
    )
    plotted = 0
    for item, base_label, color in zip(measurements, base_labels, colors):
        frequency = item["frequency"]
        asd = item["asd"]
        keep = np.isfinite(frequency) & np.isfinite(asd) & (frequency > 0) & (asd > 0)
        if fmin is not None:
            keep &= frequency >= fmin
        if fmax is not None:
            keep &= frequency <= fmax
        if not np.any(keep):
            print(f"Skipped {item['path']}: no points in the requested range")
            continue
        label = base_label
        if base_label in repeated:
            label = f"{base_label} — {run_name(item['path'])}"
        axis.loglog(frequency[keep], asd[keep], color=color,
                    linewidth=1.35, alpha=0.9, label=label)
        plotted += 1

        source = "inferred from path" if item["inferred"] else "saved metadata"
        carrier = ("unknown" if item["carrier"] is None
                   else format_frequency(item["carrier"]))
        print(f"{label}: carrier={carrier}; modulation source={source}; {item['path']}")

    if plotted == 0:
        plt.close(figure)
        raise ValueError("No finite, positive ASD samples remain in the requested range")

    for value, label in reference_lines:
        if not np.isfinite(value) or value <= 0:
            raise ValueError(f"Reference-line value must be finite and positive: {value}")
        axis.axhline(value, color="black", linestyle="--", linewidth=1.2,
                     alpha=0.8, label=label)

    axis.set_title(f"{title}\nObservable: {observable}")
    axis.set_xlabel("Fourier frequency (Hz)")
    axis.set_ylabel(ylabel)
    axis.grid(True, which="both", alpha=0.25)
    axis.legend(fontsize="small")
    figure.tight_layout()

    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output, dpi=200)
    plt.close(figure)
    print(f"Saved {plotted} overlaid ASD traces to {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "inputs", nargs="*", type=Path,
        help=("ASD NPZ files or directories to search. If omitted, "
              "data/multi_PM is searched recursively."),
    )
    parser.add_argument(
        "--search-dir", type=Path, default=DEFAULT_SEARCH_DIR,
        help="Directory searched when no inputs are supplied",
    )
    parser.add_argument(
        "--frequency-output", "--output", dest="frequency_output", type=Path,
        help="Frequency ASD PNG output",
    )
    parser.add_argument("--phase-output", type=Path,
                        help="Direct-phase ASD PNG output")
    parser.add_argument("--timing-output", type=Path,
                        help="Equivalent timing-noise ASD PNG output")
    parser.add_argument("--fmin", type=float, help="Lowest plotted Fourier frequency in Hz")
    parser.add_argument("--fmax", type=float, help="Highest plotted Fourier frequency in Hz")
    parser.add_argument(
        "--benchmark-displacement-pm", type=float, default=1.0, metavar="PM",
        help="Optical path-length ASD used for the timing benchmark (default: 1 pm/sqrt(Hz))",
    )
    parser.add_argument(
        "--benchmark-wavelength-nm", type=float, default=1064.0, metavar="NM",
        help="Laser wavelength used for the timing benchmark (default: 1064 nm)",
    )
    parser.add_argument(
        "--benchmark-heterodyne-mhz", type=float, default=18.0, metavar="MHZ",
        help="Heterodyne frequency used for the timing benchmark (default: 18 MHz)",
    )
    args = parser.parse_args()

    if args.fmin is not None and args.fmin <= 0:
        parser.error("--fmin must be positive")
    if args.fmax is not None and args.fmax <= 0:
        parser.error("--fmax must be positive")
    if (args.fmin is not None and args.fmax is not None
            and args.fmin >= args.fmax):
        parser.error("--fmin must be lower than --fmax")
    if min(args.benchmark_displacement_pm, args.benchmark_wavelength_nm,
           args.benchmark_heterodyne_mhz) <= 0:
        parser.error("Benchmark displacement, wavelength, and heterodyne frequency must be positive")

    frequency_files = find_asd_files(args.inputs, args.search_dir, FREQUENCY_SUFFIX)
    phase_files = find_asd_files(args.inputs, args.search_dir, PHASE_SUFFIX)
    if not frequency_files and not phase_files:
        parser.error("No compatible frequency or direct-phase ASD NPZ files were found")

    if frequency_files:
        frequency_output = (
            args.frequency_output
            if args.frequency_output is not None
            else args.search_dir / "cumulative_usb_lsb_half_asd.png"
        )
        plot_measurements(
            load_measurements(frequency_files), frequency_output,
            "Modulation-noise frequency ASD comparison",
            r"Frequency ASD (Hz/$\sqrt{\mathrm{Hz}}$)",
            args.fmin, args.fmax,
        )
    else:
        print("No compatible frequency ASD files found; skipped frequency plot")

    if phase_files:
        phase_measurements = load_measurements(phase_files)
        phase_output = (
            args.phase_output
            if args.phase_output is not None
            else args.search_dir / "cumulative_usb_lsb_half_phase_asd.png"
        )
        plot_measurements(
            phase_measurements, phase_output,
            "Modulation-noise direct-phase ASD comparison",
            r"Phase ASD (cycles/$\sqrt{\mathrm{Hz}}$)",
            args.fmin, args.fmax,
        )
        timing_measurements = []
        for item in phase_measurements:
            if item["modulation"] is None or item["modulation"] == 0:
                print(f"Skipped timing conversion without modulation frequency: {item['path']}")
                continue
            converted = dict(item)
            converted["asd"] = item["asd"] / abs(item["modulation"]) * 1e12
            timing_measurements.append(converted)
        timing_output = (
            args.timing_output
            if args.timing_output is not None
            else args.search_dir / "cumulative_usb_lsb_half_timing_asd.png"
        )
        benchmark_timing_ps = (
            args.benchmark_displacement_pm * 1e-12
            / (args.benchmark_wavelength_nm * 1e-9)
            / (args.benchmark_heterodyne_mhz * 1e6)
            * 1e12
        )
        benchmark_label = f"{args.benchmark_displacement_pm:g} pm"
        plot_measurements(
            timing_measurements, timing_output,
            "Cumulative modulation timing-jitter ASD",
            r"Timing ASD (ps/$\sqrt{\mathrm{Hz}}$)",
            args.fmin, args.fmax,
            observable=r"[(USB - LSB) / 2] / $\nu_m$",
            reference_lines=((benchmark_timing_ps, benchmark_label),),
        )
        print(
            "Timing benchmark: "
            f"{args.benchmark_displacement_pm:g} pm/sqrt(Hz) optical path at "
            f"{args.benchmark_wavelength_nm:g} nm and "
            f"{args.benchmark_heterodyne_mhz:g} MHz = "
            f"{benchmark_timing_ps:.9g} ps/sqrt(Hz)"
        )
    else:
        print("No compatible direct-phase ASD files found; skipped phase plot")


if __name__ == "__main__":
    main()
