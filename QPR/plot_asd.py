"""Plot the latest sibling-QPR recording after excluding signal dropouts.

Run: python QPR/plot_asd.py [optional_measurement.npy]
Save ASD/time-series PNG and PDF, a full-record lock diagnostic, and analysis
settings in QPR/plots. Source measurements are never modified.
The top panel shows frequency ASD; the bottom panel shows the linearly
detrended frequency time series.
Welch segments default to one third of the retained duration, so the first
nonzero frequency is approximately 3/T, with five overlapping averages.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import detrend, firwin, freqz, kaiserord, resample_poly, welch

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE.parent.parent / "QPR"
COLORS = ("#D50039","#0072B2",  "#0DA862", "#EDD234")
CHANNEL_ALPHA = 0.55
CLOCK_TIMEZONE = ZoneInfo("Europe/Berlin")
LISA_REQUIREMENT_SOURCE = (
    "https://ntrs.nasa.gov/api/citations/20260001338/downloads/"
    "PUBLISHED-2026-Class-Quantum-Grav-43-035016.pdf"
)


def mask_intervals(mask):
    """Return half-open sample intervals where mask is true."""
    changes = np.diff(np.r_[False, mask, False].astype(int))
    return list(zip(np.flatnonzero(changes == 1), np.flatnonzero(changes == -1)))


def read_acquisition_time(source):
    header = source.with_suffix(".txt").read_text(encoding="utf-8-sig")
    match = re.search(r"Acquired (\S+) UTC", header)
    if not match:
        raise ValueError(f"Missing acquisition timestamp in {source.with_suffix('.txt')}")
    return datetime.fromisoformat(match[1][:26]).replace(tzinfo=timezone.utc)


def add_clock_axis(ax, acquisition_time):
    """Display local clock time above elapsed seconds, including date rollover."""
    origin_day = mdates.date2num(acquisition_time)
    clock_axis = ax.secondary_xaxis(
        "top", functions=(lambda seconds: origin_day + seconds / 86400,
                          lambda days: (days - origin_day) * 86400),
    )
    clock_axis.xaxis.set_major_locator(
        mdates.AutoDateLocator(tz=CLOCK_TIMEZONE, minticks=4, maxticks=9)
    )
    clock_axis.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=CLOCK_TIMEZONE))
    clock_axis.set_xlabel("time")
    clock_axis.tick_params(direction="in")
    return clock_axis


def plot_lock_inspection(time, frequency_offset, amplitude, bad_intervals, retained, path,
                         acquisition_time=None):
    """Display bins preserve amplitude minima/maxima in the full-record diagnostic."""
    fig, axes = plt.subplots(2, 1, figsize=(12.8, 6), sharex=True)
    fig.set_facecolor("white")
    edges = np.linspace(0, len(time), min(2500, len(time)) + 1, dtype=int)
    x = (time[edges[:-1]] + time[edges[1:] - 1]) / 2
    for channel, color in enumerate(COLORS):
        for ax, values in zip(axes, (frequency_offset[:, channel],
                                    amplitude[:, channel] * 1e6)):
            low = np.minimum.reduceat(values, edges[:-1])
            high = np.maximum.reduceat(values, edges[:-1])
            mean = np.add.reduceat(values, edges[:-1]) / np.diff(edges)
            ax.fill_between(x, low, high, color=color, alpha=.12)
            ax.plot(x, mean, color=color, lw=.8, alpha=CHANNEL_ALPHA,
                    label=f"Channel {channel + 1}")
    for ax in axes:
        ax.set_facecolor("white")
        for start, stop in bad_intervals:
            ax.axvline(time[start], color=".4", linestyle=":", linewidth=.8)
        ax.grid(alpha=.25)
        if acquisition_time is not None:
            add_clock_axis(ax, acquisition_time)
    axes[0].set_ylabel("Frequency − setpoint (Hz)")
    axes[0].legend(ncol=4, fontsize=9)
    axes[1].set(xlabel="Time (s)", ylabel="Amplitude (µV)")
    fig.tight_layout(h_pad=2.5)
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path)
    parser.add_argument("--output-dir", type=Path, default=BASE / "plots")
    parser.add_argument("--fmin", type=float, default=None,
                        help="Target first spectral bin in Hz; default is 3 / retained duration")
    parser.add_argument("--plot-fmin", type=float, default=1e-4,
                        help="Lower frequency axis limit in Hz, independent of spectral resolution")
    parser.add_argument("--fmax", type=float, default=5.0)
    args = parser.parse_args()
    source = args.source or max(DATA_DIR.glob("*.npy"), key=lambda path: path.name)
    acquisition_time = read_acquisition_time(source)
    data = np.load(source, allow_pickle=False, mmap_mode="r")
    time = data["Time (s)"]
    if len(time) < 32 or not np.isfinite(time).all():
        raise ValueError("Need at least 32 finite timestamps")
    intervals = np.diff(time)
    dt = float(np.median(intervals))
    if dt <= 0 or not np.allclose(intervals, dt, rtol=1e-6, atol=1e-10):
        raise ValueError("Expected increasing, uniformly sampled timestamps")
    fs = 1.0 / dt
    if not 0 < args.fmax < fs / 2:
        raise ValueError("Require 0 < fmax < the input Nyquist frequency")
    if args.fmin is not None and not 0 < args.fmin < args.fmax:
        raise ValueError("Require 0 < fmin < fmax")
    if not 0 < args.plot_fmin < args.fmax:
        raise ValueError("Require 0 < plot-fmin < fmax")
    frequency = np.column_stack([data[f"Input {c} Frequency (Hz)"] for c in range(1, 5)])
    setpoint = np.column_stack([data[f"Input {c} Set Frequency (Hz)"] for c in range(1, 5)])
    frequency_offset = frequency - setpoint
    amplitude = np.column_stack([
        np.hypot(data[f"Input {c} I (V)"], data[f"Input {c} Q (V)"])
        for c in range(1, 5)
    ])
    if not all(np.isfinite(values).all() for values in (frequency, setpoint, amplitude)):
        raise ValueError("Non-finite channel measurements")

    # Frequency can continue smoothly when the signal disappears. Detect
    # signal loss in I/Q magnitude before filtering or choosing spectra.
    baseline = np.median(amplitude[time < time[0] + 20], axis=0)
    if np.any(baseline <= 0):
        raise ValueError("Cannot establish a positive I/Q amplitude reference")
    smooth_amplitude = uniform_filter1d(
        amplitude, size=max(1, round(.1 * fs)), axis=0, mode="nearest"
    )
    bad = np.any(smooth_amplitude < .35 * baseline, axis=1)
    bad_intervals = mask_intervals(bad)
    good_intervals = mask_intervals(~bad)
    if not good_intervals:
        raise ValueError("No valid interval found")
    first, last = max(good_intervals, key=lambda span: span[1] - span[0])

    # New Nyquist stays well above 5 Hz. The linear-phase FIR passes fmax
    # and has a >=100 dB stopband from the new Nyquist frequency onward.
    down = max(1, int(fs // (4 * args.fmax)))
    output_fs = fs / down
    if down > 1:
        transition = output_fs / 2 - args.fmax
        taps_count, beta = kaiserord(105, transition / (fs / 2))
        taps_count += 1 - taps_count % 2
        taps = firwin(taps_count, (args.fmax + output_fs / 2) / 2,
                      window=("kaiser", beta), fs=fs)
        filter_support_s = (len(taps) - 1) / (2 * fs)
        response_f, response = freqz(taps, worN=131072, fs=fs)
        stop_peak = np.max(np.abs(response[response_f >= output_fs / 2]))
        pass_error = np.max(np.abs(np.abs(response[response_f <= args.fmax]) - 1))
        stop_db = float(-20 * np.log10(stop_peak))
        if stop_db < 100 or pass_error > 1e-4:
            raise ValueError("Anti-alias filter does not meet its design requirements")
    else:
        taps, filter_support_s, stop_db, pass_error = np.ones(1), 0., None, 0.

    # Filter one contiguous good interval. Trim more than the FIR half-length
    # so no padding or lost-lock samples enter the retained series.
    guard_s = max(1., filter_support_s + 1 / output_fs)
    start_s, stop_s = time[first] + guard_s, time[last - 1] - guard_s
    if stop_s - start_s < 10:
        raise ValueError("Clean interval is too short after edge guards")
    native = frequency[first:last].copy()
    offsets = native[0].copy()
    native = native - offsets
    filtered = (resample_poly(native, 1, down, axis=0, window=taps, padtype="line")
                if down > 1 else native)
    output_time = time[first] + np.arange(len(filtered)) / output_fs
    selected = (output_time >= start_s) & (output_time <= stop_s)
    output_time, filtered = output_time[selected], filtered[selected]
    retained = [float(output_time[0]), float(output_time[-1])]
    clean_frequency = filtered + offsets
    clean_frequency_residual = detrend(
        clean_frequency - np.mean(clean_frequency, axis=0), axis=0, type="linear"
    )
    duration_s = len(filtered) / output_fs
    theoretical_min_hz = 1 / duration_s
    target_min_hz = 3 * theoretical_min_hz if args.fmin is None else args.fmin
    # Set the actual spectral resolution, rather than only cropping the axes.
    # Round down to an even segment length for exactly 50% overlap.
    nperseg = (2 * (len(filtered) // 6) if args.fmin is None else
               2 * int(min(len(filtered), output_fs / target_min_hz) // 2))
    if nperseg < 8:
        raise ValueError("Requested minimum frequency gives fewer than eight samples per segment")
    minimum_frequency_hz = output_fs / nperseg
    if minimum_frequency_hz >= args.fmax:
        raise ValueError("Retained recording is too short for the requested spectral band")
    noverlap = nperseg // 2
    count = 1 + (len(filtered) - nperseg) // (nperseg - noverlap)
    beatnote_mhz = float(np.mean(clean_frequency) / 1e6)

    fig, (asd_axis, time_axis) = plt.subplots(2, 1, figsize=(11, 8.5))
    fig.set_facecolor("white")
    for channel, color in enumerate(COLORS):
        centered = clean_frequency[:, channel] - np.mean(clean_frequency[:, channel])
        f, psd = welch(centered, fs=output_fs, window="hann",
                       nperseg=nperseg, noverlap=noverlap, detrend="constant",
                       scaling="density", return_onesided=True, average="mean")
        show = (f > 0) & (f <= args.fmax)
        asd_axis.loglog(f[show], np.sqrt(psd[show]), color=color,
                        lw=1.1, alpha=CHANNEL_ALPHA, label=f"Channel {channel + 1}")
    asd_axis.set(title="Frequency ASD", xlabel="Fourier frequency (Hz)",
                 ylabel="ASD (Hz/√Hz)", xlim=(args.plot_fmin, args.fmax))
    # LISA laser prestabilization ASD, specified over 0.1 mHz–1 Hz.
    # Compare directly in Hz/sqrt(Hz); no beatnote-frequency scaling.
    requirement_start = max(args.plot_fmin, 1e-4)
    requirement_stop = min(args.fmax, 1.)
    if requirement_start < requirement_stop:
        requirement_f = np.geomspace(requirement_start, requirement_stop, 300)
        requirement_asd = 30 * np.sqrt(1 + (2e-3 / requirement_f)**4)
        asd_axis.loglog(requirement_f, requirement_asd, "k--", lw=1.5,
                        label="LISA laser requirement")
    asd_axis.legend(fontsize=9)
    for channel, color in enumerate(COLORS):
        time_axis.plot(output_time, clean_frequency_residual[:, channel],
                       color=color, lw=1., alpha=CHANNEL_ALPHA, label=f"Channel {channel + 1}")
    time_axis.set(xlabel="Time (s)", xlim=retained,
                  ylabel="Detrended frequency (Hz)")
    time_axis.legend(ncol=4, fontsize=9)
    for ax in (asd_axis, time_axis):
        ax.set_facecolor("white")
        ax.grid(which="major", color=".82", lw=.7)
        ax.grid(which="minor", color=".93", lw=.4)
        ax.tick_params(which="both", direction="in", top=True, right=True)
    add_clock_axis(time_axis, acquisition_time)
    fig.suptitle(f"Duration: {duration_s:.0f} s,  Beatnote: {beatnote_mhz:.0f} MHz",
                 fontsize=13, y=.98)
    fig.subplots_adjust(left=.085, right=.98, bottom=.08, top=.91,
                        wspace=.30, hspace=.52)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    stem = args.output_dir / f"{source.stem}_four_channel_asd"
    for suffix in (".png", ".pdf"):
        destination = stem.with_suffix(suffix)
        fig.savefig(destination, dpi=200, bbox_inches="tight")
        print(destination.resolve())
    plt.close(fig)
    diagnostic_path = args.output_dir / f"{source.stem}_lock_inspection.png"
    plot_lock_inspection(time, frequency_offset, amplitude, bad_intervals, retained, diagnostic_path,
                         acquisition_time=acquisition_time)
    summary = dict(
        source=str(source.resolve()), input_fs_Hz=fs, output_fs_Hz=output_fs,
        acquired_utc=acquisition_time.isoformat(), clock_timezone=str(CLOCK_TIMEZONE),
        downsample_factor=down, displayed_min_frequency_Hz=args.plot_fmin,
        minimum_calculated_frequency_Hz=minimum_frequency_hz,
        theoretical_min_frequency_Hz=theoretical_min_hz,
        target_min_frequency_Hz=target_min_hz,
        minimum_frequency_rule="3/T by default; rounded up to the first actual Welch bin",
        displayed_max_frequency_Hz=args.fmax,
        full_record_interval_s=[float(time[0]), float(time[-1])],
        signal_loss_intervals_s=[[float(time[i]), float(time[min(j, len(time)-1)])]
                                 for i, j in bad_intervals],
        detection="Any channel's 0.1 s mean I/Q magnitude below 35% of its first-20-s median",
        baseline_IQ_amplitude_V=baseline.tolist(),
        selection="Longest contiguous interval above threshold, with boundary guards",
        guard_s=guard_s, retained_interval_s=retained, retained_duration_s=duration_s,
        anti_alias=dict(method="Kaiser FIR before polyphase decimation",
                        taps=len(taps), passband_end_Hz=args.fmax,
                        stopband_start_Hz=output_fs / 2,
                        measured_stopband_attenuation_dB=stop_db,
                        maximum_passband_amplitude_error=float(pass_error),
                        filter_half_length_s=filter_support_s),
        welch=dict(window="Hann", segment_samples=nperseg,
                   segment_duration_s=nperseg / output_fs, averages=count,
                   overlap_fraction=.5, bin_spacing_Hz=output_fs / nperseg,
                   frequency_detrend="Mean per segment"),
        asd_panels=["Frequency ASD"], channel_opacity=CHANNEL_ALPHA,
        time_series="Linear frequency trend removed independently from each channel over the retained interval; same anti-alias filtering",
        removed_mean_frequency_Hz=np.mean(clean_frequency, axis=0).tolist(),
        lisa_laser_requirement=dict(
            frequency_ASD_Hz_per_sqrtHz="30 * sqrt(1 + (0.002 / f_Hz)**4)",
            specified_band_Hz=[1e-4, 1.], source=LISA_REQUIREMENT_SOURCE,
            display="Frequency ASD panel, within the specified band",
        ),
    )
    stem.with_suffix(".json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
