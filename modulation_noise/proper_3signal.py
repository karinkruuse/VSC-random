"""Three-signal frequency ASD, recorded-phase ASD and optional derived phase ASD."""
from pathlib import Path
import argparse
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import welch
from scipy.ndimage import median_filter
from moku_download import download_selected_recordings


def frequency_asd(x, fs, nperseg):
    """Pass the full trace to Welch using SciPy's default segmentation.

    SciPy uses Hann windows, its default 50% overlap and mean averaging.
    Linear detrending is applied independently to each window.
    Only amplitude densities are returned.
    """
    frequency, density = welch(x, fs=fs, nperseg=nperseg,
                               detrend="linear")
    return frequency, np.sqrt(density)


def detect_spikes(series, sigma_threshold, absolute_threshold, window):
    """Detect isolated local outliers using a rolling median and robust scale."""
    local_residual = series - median_filter(series, size=window, mode="nearest")
    center = np.median(local_residual)
    robust_sigma = 1.4826 * np.median(np.abs(local_residual - center))
    if robust_sigma == 0:
        robust = np.zeros(len(series), dtype=bool)
    else:
        robust = np.abs(local_residual - center) > sigma_threshold * robust_sigma
    absolute = np.abs(local_residual - center) > absolute_threshold
    return robust | absolute, robust_sigma, local_residual


def interpolate_masked(series, bad):
    """Replace flagged samples by linear interpolation on the original grid."""
    if not np.any(bad):
        return series.copy()
    good = ~bad
    if np.count_nonzero(good) < 2:
        raise ValueError("Too few unflagged samples to interpolate spikes")
    sample = np.arange(len(series))
    return np.interp(sample, sample[good], series[good])


def minmax_envelope(t, x, max_bins=6000):
    """Compact a dense trace for plotting while retaining every bin extreme."""
    if len(x) <= 2 * max_bins:
        return t, x
    edges = np.linspace(0, len(x), max_bins + 1, dtype=int)
    out_t = np.empty(2 * max_bins)
    out_x = np.empty(2 * max_bins)
    for i, (start, stop) in enumerate(zip(edges[:-1], edges[1:])):
        block = x[start:stop]
        out_t[2*i:2*i+2] = t[(start + stop - 1) // 2]
        out_x[2*i:2*i+2] = (np.min(block), np.max(block))
    return out_t, out_x


def infer_lsb_polarity(carrier, lower, upper):
    """Return -1 when the LSB beat has crossed zero and is read as |f|.

    A phasemeter reports a positive RF beat frequency. If the modulation
    frequency exceeds the carrier beat, the optical LSB difference is
    negative even though its measured RF magnitude remains positive. Choose
    the LSB sign that best satisfies USB + LSB = 2 carrier.
    """
    carrier_frequency = float(np.median(carrier))
    lower_frequency = float(np.median(lower))
    upper_frequency = float(np.median(upper))
    normal_error = abs(upper_frequency + lower_frequency - 2 * carrier_frequency)
    folded_error = abs(upper_frequency - lower_frequency - 2 * carrier_frequency)
    return -1 if folded_error < normal_error else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", nargs="?", type=Path,
                        help="NPY file or directory containing a two- or three-PM set; omit for menu")
    parser.add_argument("--second-pm", type=Path,
                        help="Second phasemeter file; synchronize using common input B")
    parser.add_argument("--third-pm", type=Path,
                        help="Third file for a carrier/LSB, LSB/USB, carrier/USB set")
    parser.add_argument(
        "--sync-min-correlation", type=float, metavar="R",
        help=("Minimum shared-tone correlation accepted during PM synchronization "
              "(default: 0.8, or 0.7 for recovered interleaved streams)"),
    )
    parser.add_argument(
        "--search-dir", type=Path,
        default=Path(__file__).resolve().parent / "data",
        help="Directory searched recursively in interactive mode (default: modulation_noise/data)",
    )
    parser.add_argument(
        "--download", "--download-from-moku", type=int, choices=(0, 1),
        default=0, metavar="{0,1}",
        help=("After selecting a raw measurement, download its two or three logs "
              "again from their Mokus before synchronization (default: 0)"),
    )
    parser.add_argument("--channels", nargs=3, type=int, metavar=("CARRIER", "LSB", "USB"))
    parser.add_argument(
        "--cut", nargs=2, type=float, default=(0, 0),
        metavar=("START_SECONDS", "END_SECONDS"),
        help="Seconds discarded from the start and end (default: 0 0)",
    )
    parser.add_argument(
        "--welch-min-frequency", "--asd-min-frequency", "--fmin",
        dest="welch_min_frequency",
        type=float, default=5e-5, metavar="HZ",
        help=("Target lowest nonzero Welch frequency in Hz; determines the "
              "Welch window length automatically (default: 5e-5)"),
    )
    parser.add_argument("--transient-threshold", type=float, default=5,
                        help="Absolute local spike threshold in Hz (default: 5)")
    parser.add_argument("--exclude-spikes", action="store_true",
                        help="Detect isolated spikes and interpolate them before Welch")
    parser.add_argument("--spike-sigma", type=float, default=7,
                        help="Robust local spike threshold (default: 7 sigma)")
    parser.add_argument("--spike-window", type=int, default=11,
                        help="Odd rolling-median window in samples (default: 11)")
    parser.add_argument("--debug", action="store_true",
                        help="Save difference time series, and difference ASD plots")
    parser.add_argument(
        "--save-data-files", action="store_true",
        help="Save the calculated ASD arrays and their metadata as compressed NPZ files",
    )
    parser.add_argument(
        "--save-auxiliary", dest="save_data_files", action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--phase-from-frequency", action="store_true",
        help="Also derive phase ASD by integrating the frequency ASD",
    )
    parser.add_argument("--direct-phase", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.cut_start, args.cut_end = args.cut
    if min(args.cut_start, args.cut_end) < 0 or min(args.welch_min_frequency,
                                                    args.transient_threshold,
                                                    args.spike_sigma) <= 0:
        parser.error("Cuts must be nonnegative; Welch minimum frequency and thresholds must be positive")
    if (args.sync_min_correlation is not None and
            not -1 <= args.sync_min_correlation <= 1):
        parser.error("--sync-min-correlation must be between -1 and 1")
    if args.spike_window < 3 or args.spike_window % 2 == 0:
        parser.error("--spike-window must be an odd integer of at least 3")
    files = None
    if args.data is None:
        if args.second_pm is not None or args.third_pm is not None:
            parser.error("Explicit PM paths require the first NPY path, or omit all paths for the menu")
        from plot_two_pm_absolute_time import choose_measurement
        files = choose_measurement(args.search_dir)
    else:
        data = args.data.resolve()
    if args.third_pm is not None and args.second_pm is None:
        parser.error("--third-pm requires --second-pm")
    if files is not None or data.is_dir() or args.second_pm or args.third_pm:
        from sync_phasemeters import synchronize, synchronize_three
        if files is not None:
            pass
        elif data.is_dir():
            from plot_two_pm_absolute_time import is_recovered_interleaving_source
            files = sorted(
                p for p in data.glob("*.npy")
                if (not p.stem.endswith("_synced") and
                    not is_recovered_interleaving_source(p))
            )
            if len(files) not in (2, 3) or args.second_pm or args.third_pm:
                parser.error(
                    "Supply a directory with exactly two or three raw NPY files, "
                    "or a file plus --second-pm and optional --third-pm"
                )
        else:
            files = [data, args.second_pm]
            if args.third_pm is not None:
                files.append(args.third_pm)
        if args.download:
            download_selected_recordings(files)
        sync_min_correlation = args.sync_min_correlation
        if sync_min_correlation is None:
            sync_min_correlation = (
                .7 if any("_recovered_" in path.stem for path in files) else .8
            )
        data = (synchronize_three(files, sync_min_correlation)
                if len(files) == 3 else
                synchronize(*files, minimum_correlation=sync_min_correlation))
    elif args.download:
        parser.error(
            "--download 1 requires an interactive or explicit raw PM set, "
            "not an already synchronized NPY"
        )
    arr = np.load(data, allow_pickle=False)
    t = arr["Time (s)"]
    fs = 1 / np.median(np.diff(t))
    header = data.with_suffix(".txt")
    if header.exists():
        for line in header.read_text(encoding="utf-8").splitlines():
            if "Acquisition rate:" in line:
                fs = float(line.split("Acquisition rate:")[1].split("Hz")[0])
                break
    if not np.all(np.isfinite(t)) or not np.allclose(np.diff(t), 1 / fs, rtol=1e-4, atol=1e-8):
        raise ValueError("Time samples must be finite and uniformly spaced")
    if args.channels:
        carrier, lower, upper = args.channels
    else:
        inputs = [int(n.split()[1]) for n in arr.dtype.names
                  if n.startswith("Input ") and n.endswith(" Frequency (Hz)") and "Set Frequency" not in n]
        if len(inputs) != 3:
            raise ValueError("Specify --channels CARRIER LSB USB for this file")
        if data.stem.endswith("_synced") and set(inputs) == {1, 2, 3}:
            # Both two- and three-PM synchronizers write this canonical order.
            # Frequency sorting fails when f_mod exceeds the carrier beat and
            # the negative optical LSB is reported as a positive RF magnitude.
            carrier, lower, upper = 1, 2, 3
        else:
            lower, carrier, upper = sorted(
                inputs,
                key=lambda ch: np.median(arr[f"Input {ch} Frequency (Hz)"]),
            )
    keep = (t >= t[0] + args.cut_start) & (t <= t[-1] - args.cut_end)
    t = t[keep]
    c_raw, l_raw, u_raw = [np.asarray(arr[f"Input {ch} Frequency (Hz)"][keep])
                           for ch in (carrier, lower, upper)]
    if not all(np.all(np.isfinite(x)) for x in (c_raw, l_raw, u_raw)):
        raise ValueError("Non-finite frequency samples")
    lsb_polarity = infer_lsb_polarity(c_raw, l_raw, u_raw)
    l_raw = lsb_polarity * l_raw
    aux_frequency_fields = [f"Aux {role} Frequency (Hz)"
                            for role in ("Carrier", "LSB", "USB")]
    is_three_pm = all(field in arr.dtype.names for field in aux_frequency_fields)
    if any(field in arr.dtype.names for field in aux_frequency_fields) and not is_three_pm:
        raise ValueError("Incomplete three-PM auxiliary frequency fields")
    if is_three_pm:
        aux_c_raw, aux_l_raw, aux_u_raw = [
            np.asarray(arr[field][keep]) for field in aux_frequency_fields
        ]
        if not all(np.all(np.isfinite(x))
                   for x in (aux_c_raw, aux_l_raw, aux_u_raw)):
            raise ValueError("Non-finite three-PM auxiliary frequency samples")
        aux_l_raw = lsb_polarity * aux_l_raw
    if len(t) < 256:
        raise ValueError("Need at least 256 samples; reduce the cuts")
    # Round the window length upward so the first Welch bin is never above
    # the requested minimum, unless the recording itself is too short.
    requested_nperseg = int(np.ceil(fs / args.welch_min_frequency))
    nperseg = min(len(t), requested_nperseg)
    if nperseg < 4:
        raise ValueError(
            "Welch minimum frequency is too high for this sample rate; "
            f"choose at most {fs / 4:.9g} Hz"
        )
    noverlap = nperseg // 2
    welch_segments = 1 + (len(t) - nperseg) // (nperseg - noverlap)
    uc_raw, cl_raw = u_raw - c_raw, c_raw - l_raw
    modulation_raw = (u_raw - l_raw) / 2
    raw_signals = {"Carrier": c_raw, "LSB": l_raw, "USB": u_raw,
                   "USB - Carrier": uc_raw, "Carrier - LSB": cl_raw,
                   "(USB - LSB) / 2": modulation_raw,
                   "USB + LSB - 2 Carrier": uc_raw - cl_raw}
    spike_diagnostics = {}
    bad = np.zeros(len(t), dtype=bool)
    for name in ("USB - Carrier", "Carrier - LSB", "(USB - LSB) / 2"):
        found, robust_sigma, local_residual = detect_spikes(
            raw_signals[name], args.spike_sigma,
            args.transient_threshold, args.spike_window)
        bad |= found
        spike_diagnostics[name] = (robust_sigma, local_residual)
    if args.exclude_spikes:
        c, l, u = [interpolate_masked(x, bad) for x in (c_raw, l_raw, u_raw)]
        if is_three_pm:
            aux_c, aux_l, aux_u = [
                interpolate_masked(x, bad)
                for x in (aux_c_raw, aux_l_raw, aux_u_raw)
            ]
    else:
        c, l, u = c_raw, l_raw, u_raw
        if is_three_pm:
            aux_c, aux_l, aux_u = aux_c_raw, aux_l_raw, aux_u_raw
    uc, cl = u - c, c - l
    signals = {"Carrier": c, "LSB": l, "USB": u,
               "USB - Carrier": uc, "Carrier - LSB": cl,
               "(USB - LSB) / 2": (u - l) / 2,
               "USB + LSB - 2 Carrier": uc - cl}
    full = {}
    for name, x in signals.items():
        frequency, asd = frequency_asd(x, fs, nperseg)
        band = frequency > 0
        full[name] = asd[band]
    if not np.any(band):
        raise ValueError("Welch produced no positive-frequency bins")
    f = frequency[band]
    three_pm_frequency_asd = None
    if is_three_pm:
        three_pm_frequency_signals = {
            "Carrier duplicate difference": aux_c - c,
            "LSB duplicate difference": aux_l - l,
            "USB duplicate difference": aux_u - u,
            "Triangle closure": ((aux_u - c) + (aux_c - aux_l) - (u - l)),
        }
        three_pm_frequency_asd = {}
        for name, values in three_pm_frequency_signals.items():
            _, asd = frequency_asd(values, fs, nperseg)
            three_pm_frequency_asd[name] = asd[band]
    prefix = data.with_suffix("")
    cut_note = f"Data cuts — start: {args.cut_start:g} s; end: {args.cut_end:g} s"

    def format_measurement_frequency(value):
        value = float(value)
        if abs(value) >= 1e6:
            return f"{value / 1e6:.9g} MHz"
        if abs(value) >= 1e3:
            return f"{value / 1e3:.9g} kHz"
        return f"{value:.9g} Hz"

    carrier_beat_frequency = float(np.median(c_raw))
    modulation_frequency = float(np.median(modulation_raw))
    measurement_note = (
        f"Carrier beat note: {format_measurement_frequency(carrier_beat_frequency)}; "
        f"modulation frequency: {format_measurement_frequency(modulation_frequency)}"
    )
    if lsb_polarity < 0:
        measurement_note += "\nLSB beat crossed zero and is treated as signed negative"
    colors = {"Carrier": "black", "LSB": "#295f24", "USB": "#821770",
              "USB - Carrier": "#821770", "Carrier - LSB": "#295f24",
              "(USB - LSB) / 2": "tab:blue", "USB + LSB - 2 Carrier": "tab:orange",
              "Carrier duplicate difference": "black",
              "LSB duplicate difference": "#295f24",
              "USB duplicate difference": "#821770",
              "Triangle closure": "tab:orange"}

    if args.debug:
        hours = (t - t[0]) / 3600
        raw_names = ["Carrier", "LSB", "USB", "(USB - LSB) / 2"]
        fig, axes = plt.subplots(4, 1, figsize=(11, 9), sharex=True)
        for ax, name in zip(axes, raw_names):
            offset = np.median(raw_signals[name])
            residual = raw_signals[name] - offset
            plot_t, plot_x = minmax_envelope(hours, residual)
            ax.plot(plot_t, plot_x, color=colors[name], linewidth=.5)
            if np.any(bad):
                ax.scatter(hours[bad], residual[bad], s=10, color="red", zorder=3,
                           label="excluded sample (flagged in a difference)")
                ax.legend(fontsize=8, loc="upper right")
            ax.set_ylabel("Residual (Hz)")
            ax.set_title(f"{name}; median removed: {offset:.9g} Hz", fontsize=9)
            ax.grid(True, alpha=.25)
        axes[-1].set_xlabel("Time since synchronized start (hours)")
        fig.suptitle("Raw synchronized frequency data\n"
                     "Min/max envelope for display; no detrending or spike replacement\n"
                     f"{cut_note}")
        fig.tight_layout(rect=(0, 0, 1, .92))
        fig.savefig(f"{prefix}_raw_frequency_timeseries.png", dpi=200)
        plt.close(fig)

        # Difference views use raw samples. The right column clips only the
        # vertical plotting range, making slow changes and outliers visible.
        fig, axes = plt.subplots(4, 2, figsize=(13, 10), sharex=True)
        for row, name in enumerate(list(raw_signals)[3:]):
            offset = np.median(raw_signals[name])
            residual = raw_signals[name] - offset
            plot_t, plot_x = minmax_envelope(hours, residual)
            lo, hi = np.quantile(residual, [.001, .999])
            margin = max((hi - lo) * .15, 1e-6)
            for col in range(2):
                ax = axes[row, col]
                ax.plot(plot_t, plot_x, color=colors[name], linewidth=.5)
                if np.any(bad):
                    ax.scatter(hours[bad], residual[bad], s=8, color="red", zorder=3)
                ax.set_ylabel("Frequency residual (Hz)")
                ax.set_title(f"{name}; median removed: {offset:.9g} Hz", fontsize=9)
                ax.grid(True, alpha=.25)
                ax.set_xlim(hours[0], hours[-1])
            axes[row, 1].set_ylim(lo - margin, hi + margin)
        for ax in axes[-1]:
            ax.set_xlabel("Time since synchronized start (hours)")
        fig.suptitle("Raw frequency differences: full scale (left), vertical zoom (right)\n"
                     "Red points are detected outliers; no detrending or replacement\n"
                     f"{cut_note}")
        fig.tight_layout(rect=(0, 0, 1, .92))
        fig.savefig(f"{prefix}_freq_differences_timeseries.png", dpi=200)
        plt.close(fig)

    def plot(values, names, suffix, title,
             ylabel=r"Frequency ASD (Hz/$\sqrt{Hz}$)", faint_names=()):
        fig, ax = plt.subplots(figsize=(9, 5))
        for name in names:
            faint = name in faint_names
            ax.loglog(f, values[name], label=name, color=colors[name],
                      linewidth=.8 if faint else 1,
                      alpha=.4 if faint else 1)
        ax.set(xlabel="Fourier frequency (Hz)", ylabel=ylabel,
               title=f"{title}\n{measurement_note}\n{cut_note}",
               xlim=(f[0], f[-1]))
        ax.grid(True, which="both", alpha=.25)
        ax.legend(fontsize=9)
        fig.tight_layout()
        fig.savefig(f"{prefix}_{suffix}.png", dpi=200)
        plt.close(fig)

    main_asd_names = list(signals)[:3] + [
        "(USB - LSB) / 2", "USB - Carrier", "Carrier - LSB"
    ]
    faint_beat_names = ("USB - Carrier", "Carrier - LSB")
    plot(full, main_asd_names, "asd_freq",
         "Welch: measured frequency noise (linear detrending)",
         faint_names=faint_beat_names)
    if three_pm_frequency_asd is not None:
        plot(three_pm_frequency_asd, list(three_pm_frequency_asd),
             "three_pm_frequency_diagnostics",
             "Three-phasemeter duplicate disagreements and triangle closure")
    phase_from_frequency = None
    if args.phase_from_frequency:
        # d(phi_cycles)/dt = frequency_Hz, so the ASD transfer is 1/(2*pi*f).
        # This integrates the frequency spectrum, not the phasemeter phase columns.
        phase_from_frequency = {
            name: value / (2 * np.pi * f) for name, value in full.items()
        }
        plot(phase_from_frequency, main_asd_names,
             "asd_phase_from_frequency",
             "Welch: phase noise derived from frequency ASD",
             r"Phase ASD (cycles/$\sqrt{Hz}$)",
             faint_names=faint_beat_names)
    if args.debug:
        plot(full, list(signals)[3:], "asd_freq_differences", "Welch: modulation estimates and closure residual")
        if phase_from_frequency is not None:
            plot(phase_from_frequency, list(signals)[3:],
                 "asd_phase_from_frequency_differences",
                 "Phase differences derived from frequency ASD",
                 r"Phase ASD (cycles/$\sqrt{Hz}$)")
        if args.exclude_spikes and np.any(bad):
            raw_full = {}
            for name, x in raw_signals.items():
                _, raw_asd = frequency_asd(x, fs, nperseg)
                raw_full[name] = raw_asd[band]
            fig, ax = plt.subplots(figsize=(9, 5))
            for name in list(signals)[3:]:
                ax.loglog(f, raw_full[name], color=colors[name], alpha=.3,
                          linewidth=.7)
                ax.loglog(f, full[name], color=colors[name], linewidth=1,
                          label=f"{name} (cleaned)")
            ax.set(xlabel="Fourier frequency (Hz)",
                   ylabel=r"Frequency ASD (Hz/$\sqrt{Hz}$)",
                   title=("Spike exclusion comparison (faint: raw)\n"
                          f"{measurement_note}\n{cut_note}"),
                   xlim=(f[0], f[-1]))
            ax.grid(True, which="both", alpha=.25)
            ax.legend(fontsize=8)
            fig.tight_layout()
            fig.savefig(f"{prefix}_asd_freq_spike_comparison.png", dpi=200)
            plt.close(fig)
    phase_channels = (carrier, lower, upper)
    phase_fields = [f"Input {ch} Phase (cyc)" for ch in phase_channels]
    phase_support_fields = [f"Input {ch} {quantity}" for ch in phase_channels
                            for quantity in ("Frequency (Hz)", "Set Frequency (Hz)")]
    aux_phase_fields = [f"Aux {role} Phase (cyc)"
                        for role in ("Carrier", "LSB", "USB")] if is_three_pm else []
    aux_phase_support_fields = [
        f"Aux {role} {quantity}"
        for role in ("Carrier", "LSB", "USB")
        for quantity in ("Frequency (Hz)", "Set Frequency (Hz)")
    ] if is_three_pm else []
    missing = [field for field in (phase_fields + phase_support_fields
                                   + aux_phase_fields + aux_phase_support_fields)
               if field not in arr.dtype.names]
    if missing:
        raise ValueError(f"Direct phase analysis requires columns: {missing}")
    from plot_two_pm_absolute_time import unwrap_phase_counter
    full_time = np.asarray(arr["Time (s)"])
    phase_series = []
    for channel, field in zip(phase_channels, phase_fields):
        raw_phase = np.asarray(arr[field])
        frequency_residual = (
            np.asarray(arr[f"Input {channel} Frequency (Hz)"])
            - np.asarray(arr[f"Input {channel} Set Frequency (Hz)"])
        )
        phase_series.append(
            unwrap_phase_counter(raw_phase, frequency_residual, full_time)[keep]
        )
    pc, pl, pu = phase_series
    pl = lsb_polarity * pl
    if not all(np.all(np.isfinite(x)) for x in (pc, pl, pu)):
        raise ValueError("Non-finite recorded phase samples")
    if is_three_pm:
        aux_phase_series = []
        for role, field in zip(("Carrier", "LSB", "USB"), aux_phase_fields):
            raw_phase = np.asarray(arr[field])
            frequency_residual = (
                np.asarray(arr[f"Aux {role} Frequency (Hz)"])
                - np.asarray(arr[f"Aux {role} Set Frequency (Hz)"])
            )
            aux_phase_series.append(
                unwrap_phase_counter(raw_phase, frequency_residual, full_time)[keep]
            )
        aux_pc, aux_pl, aux_pu = aux_phase_series
        aux_pl = lsb_polarity * aux_pl
        if not all(np.all(np.isfinite(x))
                   for x in (aux_pc, aux_pl, aux_pu)):
            raise ValueError("Non-finite three-PM auxiliary phase samples")
    if args.exclude_spikes:
        pc, pl, pu = [interpolate_masked(x, bad) for x in (pc, pl, pu)]
        if is_three_pm:
            aux_pc, aux_pl, aux_pu = [
                interpolate_masked(x, bad)
                for x in (aux_pc, aux_pl, aux_pu)
            ]
    phase_signals = {"Carrier": pc, "LSB": pl, "USB": pu,
                     "USB - Carrier": pu - pc, "Carrier - LSB": pc - pl,
                     "(USB - LSB) / 2": (pu - pl) / 2,
                     "USB + LSB - 2 Carrier": (pu - pc) - (pc - pl)}
    direct_phase = {}
    for name, x in phase_signals.items():
        _, asd = frequency_asd(x, fs, nperseg)
        direct_phase[name] = asd[band]
    three_pm_phase_asd = None
    if is_three_pm:
        three_pm_phase_signals = {
            "Carrier duplicate difference": aux_pc - pc,
            "LSB duplicate difference": aux_pl - pl,
            "USB duplicate difference": aux_pu - pu,
            "Triangle closure": ((aux_pu - pc) + (aux_pc - aux_pl) - (pu - pl)),
        }
        three_pm_phase_asd = {}
        for name, values in three_pm_phase_signals.items():
            _, asd = frequency_asd(values, fs, nperseg)
            three_pm_phase_asd[name] = asd[band]
    plot(direct_phase, main_asd_names, "asd_phase_direct",
         "Welch: recorded phase (counter rollover corrected)",
         r"Phase ASD (cycles/$\sqrt{Hz}$)",
         faint_names=faint_beat_names)
    if three_pm_phase_asd is not None:
        plot(three_pm_phase_asd, list(three_pm_phase_asd),
             "three_pm_phase_diagnostics",
             "Three-phasemeter recorded-phase disagreements and triangle closure",
             r"Phase ASD (cycles/$\sqrt{Hz}$)")
    if args.debug:
        plot(direct_phase, list(signals)[3:], "asd_phase_direct_differences",
             "Welch: recorded phase differences", r"Phase ASD (cycles/$\sqrt{Hz}$)")
    asd_metadata = {
        "source_file": np.array(str(data.resolve())),
        "carrier_beat_frequency_Hz": np.array(carrier_beat_frequency),
        "modulation_frequency_Hz": np.array(modulation_frequency),
        "lsb_polarity": np.array(lsb_polarity),
        "sample_rate_Hz": np.array(fs),
        "duration_s": np.array(t[-1] - t[0]),
        "cut_start_s": np.array(args.cut_start),
        "cut_end_s": np.array(args.cut_end),
        "welch_nperseg": np.array(nperseg),
        "welch_first_positive_frequency_Hz": np.array(f[0]),
        "spike_exclusion_applied": np.array(args.exclude_spikes),
    }
    if args.save_data_files:
        direct_phase_output = {f"all_{name}": x
                               for name, x in direct_phase.items()}
        if three_pm_phase_asd is not None:
            direct_phase_output.update(
                {f"three_pm_{name}": x
                 for name, x in three_pm_phase_asd.items()})
        np.savez_compressed(
            f"{prefix}_phase_asd_direct.npz",
            frequency_Hz=f,
            asd_unit=np.array("cycles/sqrt(Hz)"),
            **asd_metadata,
            **direct_phase_output,
        )
    print("Saved direct recorded-phase ASD plot; phase-counter rollover corrected.")

    lines = [f"Source: {data.name}", f"Channels: carrier={carrier}, LSB={lower}, USB={upper}",
             f"Carrier beat-note frequency: {carrier_beat_frequency:.12g} Hz",
             f"Modulation frequency (USB - LSB) / 2: {modulation_frequency:.12g} Hz",
             f"LSB frequency/phase polarity factor: {lsb_polarity:+d}",
             f"fs={fs:.12g} Hz; samples={len(t)}; duration={t[-1]-t[0]:.6f} s",
             f"Cuts: start={args.cut_start:g} s, end={args.cut_end:g} s",
             "Direct recorded-phase analysis: True (default); phase-counter rollover corrected before Welch",
             f"Phase ASD derived from frequency: {args.phase_from_frequency}",
             f"Requested Welch minimum frequency: {args.welch_min_frequency:.8g} Hz; achieved first positive bin: {f[0]:.8g} Hz",
             f"SciPy Welch: {nperseg} samples ({nperseg/fs:.6f} s) per Hann window; 50% overlap; {welch_segments} windows; linear detrend per window; mean averaging",
             f"Frequency spacing: {frequency[1]-frequency[0]:.8g} Hz",
             f"Spike rule: local residual > {args.spike_sigma:g} robust sigma or > {args.transient_threshold:g} Hz; rolling median window={args.spike_window} samples",
             f"Detected spike samples: {bad.sum()} ({100*bad.mean():.9f}%)",
             f"Spike exclusion applied: {args.exclude_spikes}; flagged samples are linearly interpolated to preserve uniform sampling.",
             "Full selected traces are passed to scipy.signal.welch after optional spike replacement.",
             "Closure = USB + LSB - 2 Carrier: ideal common carrier and opposite modulation terms both cancel.",
             "Residual spectra include source noise, readout noise and differential path effects.", ""]
    if is_three_pm:
        lines.extend([
            "Three-PM diagnostics: enabled.",
            "Duplicate differences cancel the shared optical tone and expose relative phasemeter/readout/path noise.",
            "Triangle closure = (USB - carrier)_carrier/USB + (carrier - LSB)_carrier/LSB - (USB - LSB)_LSB/USB.",
            "Triangle closure cancels all three optical tones; its residual contains readout, path and synchronization errors.",
            "A duplicate-difference ASD divided by sqrt(2) estimates one instrument only if both readouts have equal independent noise.",
            "Cubic synchronization interpolation can affect the upper-frequency diagnostic floor, especially the carrier difference because both carrier copies are interpolated.",
            "",
        ])
    if args.phase_from_frequency:
        lines.extend([
            "Derived phase ASD (cycles/sqrt(Hz)) = frequency ASD / (2*pi*Fourier frequency).",
            "Multiply derived phase ASD by 2*pi for rad/sqrt(Hz); DC is excluded.", "",
        ])
    for name, (robust_sigma, _) in spike_diagnostics.items():
        lines.append(f"Local residual robust sigma, {name}: {robust_sigma:.9g} Hz")
    lines.append("")
    for name, x in signals.items():
        residual = x - np.median(x)
        lines.append(f"{name}: median={np.median(x):.12g} Hz; std={np.std(x):.8g} Hz; residual 1/50/99 percentiles={np.quantile(residual,[.01,.5,.99])} Hz; max absolute residual={np.max(abs(residual)):.8g} Hz")
    lines.append("\nMedian ASD in bands (Hz/sqrt(Hz)); these are band summaries, not integrated RMS:")
    for lo, hi in ((5e-5, 1e-3), (1e-3, .01), (.01, .1), (.1, 1), (1, 10)):
        pick = (f >= lo) & (f < hi)
        if np.any(pick):
            for name in list(signals)[3:]:
                lines.append(f"{lo:g}-{hi:g} Hz, {name}: all={np.median(full[name][pick]):.6g}")
            if three_pm_frequency_asd is not None:
                for name, values in three_pm_frequency_asd.items():
                    lines.append(
                        f"{lo:g}-{hi:g} Hz, three-PM {name}: "
                        f"all={np.median(values[pick]):.6g}"
                    )
    if args.save_data_files:
        frequency_output = {f"all_{name}": x for name, x in full.items()}
        if three_pm_frequency_asd is not None:
            frequency_output.update(
                {f"three_pm_{name}": x
                 for name, x in three_pm_frequency_asd.items()})
        np.savez_compressed(
            f"{prefix}_frequency_asd.npz",
            frequency_Hz=f,
            asd_unit=np.array("Hz/sqrt(Hz)"),
            **asd_metadata,
            **frequency_output,
        )
        if phase_from_frequency is not None:
            np.savez_compressed(
                f"{prefix}_phase_asd_from_frequency.npz",
                frequency_Hz=f,
                asd_unit=np.array("cycles/sqrt(Hz)"),
                **asd_metadata,
                **{f"all_{name}": x
                   for name, x in phase_from_frequency.items()},
            )
    print("\n".join(lines))
    products = "frequency and direct recorded-phase ASD plots"
    if phase_from_frequency is not None:
        products += ", plus the phase ASD derived from frequency"
    if args.save_data_files:
        products += "; also saved compressed ASD data files"
    print(f"Saved {products} beside {data.name}")


if __name__ == "__main__":
    main()
