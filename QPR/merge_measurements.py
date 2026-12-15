"""Trim lock loss and merge two QPR recordings while preserving their gap.

Run: python QPR/merge_measurements.py
Optional: python QPR/merge_measurements.py first.npy second.npy
Outputs go to QPR/plots/QPR_20261210_combined. The NPZ contains full native
records and filtered frequency traces, with real elapsed time and segment IDs.
Welch windows stay within individual recordings; powers are averaged with
weights equal to the number of windows, then converted to ASD.
"""

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import firwin, freqz, kaiserord, resample_poly, welch

from plot_asd import (BASE, DATA_DIR, COLORS, CHANNEL_ALPHA,
                      LISA_REQUIREMENT_SOURCE, mask_intervals, plot_lock_inspection)


def header_info(path):
    header = path.with_suffix(".txt").read_text(encoding="utf-8-sig")
    match = re.search(r"Acquired (\S+) UTC", header)
    if not match:
        raise ValueError(f"Missing acquisition timestamp: {path}")
    # datetime keeps microseconds; the sub-microsecond difference is negligible
    # relative to the 6.7 ms native sample interval.
    timestamp = datetime.fromisoformat(match[1][:26]).replace(tzinfo=timezone.utc)
    settings = [line for line in header.splitlines() if any(
        key in line for key in ("Input ", "Acquisition rate:", "Advanced settings:", "clock")
    ) and "Time (s)" not in line]
    return timestamp, settings


def prepare_run(path, output_dir):
    data = np.load(path, allow_pickle=False)
    time = data["Time (s)"]
    dt = float(np.median(np.diff(time)))
    if dt <= 0 or not np.isfinite(time).all() or not np.allclose(np.diff(time), dt, rtol=1e-6):
        raise ValueError(f"Invalid or nonuniform time axis: {path}")
    fs = 1 / dt
    origin, settings = header_info(path)
    frequency = np.column_stack([data[f"Input {c} Frequency (Hz)"] for c in range(1, 5)])
    setpoint = np.column_stack([data[f"Input {c} Set Frequency (Hz)"] for c in range(1, 5)])
    amplitude = np.column_stack([
        np.hypot(data[f"Input {c} I (V)"], data[f"Input {c} Q (V)"]) for c in range(1, 5)
    ])
    if not all(np.isfinite(values).all() for values in (frequency, setpoint, amplitude)):
        raise ValueError(f"Non-finite channel data: {path}")
    baseline = np.median(amplitude[time < time[0] + 20], axis=0)
    if np.any(baseline <= 0):
        raise ValueError("Invalid I/Q baseline")
    smoothed = uniform_filter1d(amplitude, size=max(1, round(.1 * fs)), axis=0, mode="nearest")
    bad = np.any(smoothed < .35 * baseline, axis=1)
    losses = [(i, j) for i, j in mask_intervals(bad) if (j-i) / fs >= .5]
    loss_index = None
    if losses:
        candidate = losses[0][0]
        # Refine the moving-average crossing using the simultaneous amplitude
        # collapse in at least three channels in the surrounding one second.
        raw_bad = np.sum(amplitude < .35 * baseline, axis=1) >= 3
        nearby = np.flatnonzero(raw_bad & (time >= time[candidate] - 1)
                                & (time <= time[candidate] + 1))
        loss_index = int(nearby[0]) if len(nearby) else candidate
    last = loss_index if loss_index is not None else len(time)
    if last < 32:
        raise ValueError("Not enough data before lock loss")

    down = max(1, int(fs // 20))
    output_fs = fs / down
    transition = output_fs / 2 - 5.
    if down > 1:
        taps_count, beta = kaiserord(105, transition / (fs / 2))
        taps_count += 1 - taps_count % 2
        taps = firwin(taps_count, (5. + output_fs / 2) / 2,
                      window=("kaiser", beta), fs=fs)
        rf, response = freqz(taps, worN=131072, fs=fs)
        stop_db = float(-20 * np.log10(np.max(np.abs(response[rf >= output_fs / 2]))))
        pass_error = float(np.max(np.abs(np.abs(response[rf <= 5.]) - 1)))
        if stop_db < 100 or pass_error > 1e-4:
            raise ValueError("Anti-alias filter failed validation")
    else:
        taps, stop_db, pass_error = np.ones(1), None, 0.
    support_s = (len(taps) - 1) / (2 * fs)
    guard_s = max(1., support_s + 1/output_fs)
    start_s, stop_s = time[0] + guard_s, time[last-1] - guard_s
    offsets = frequency[0].copy()
    values = frequency[:last] - offsets
    filtered = (resample_poly(values, 1, down, axis=0, window=taps, padtype="line")
                if down > 1 else values)
    output_time = time[0] + np.arange(len(filtered)) / output_fs
    keep = (output_time >= start_s) & (output_time <= stop_s)
    output_time, filtered = output_time[keep], filtered[keep] + offsets
    if len(filtered) < 32:
        raise ValueError("Not enough data after boundary trimming")
    native_keep = (time >= output_time[0]) & (time <= output_time[-1])
    records = data[native_keep].copy()
    loss_s = float(time[loss_index]) if loss_index is not None else None
    loss_utc = (origin + timedelta(seconds=loss_s)) if loss_s is not None else None
    inspection = output_dir / f"{path.stem}_lock_inspection.png"
    plot_lock_inspection(time, frequency-setpoint, amplitude,
                         [(loss_index, len(time))] if loss_index is not None else [],
                         [float(output_time[0]), float(output_time[-1])], inspection)
    info = dict(
        source=str(path.resolve()), acquired_utc=origin.isoformat(),
        input_fs_Hz=fs, output_fs_Hz=output_fs,
        source_interval_s=[float(time[0]), float(time[-1])], source_samples=len(time),
        lock_loss_s=loss_s, lock_loss_utc=loss_utc.isoformat() if loss_utc else None,
        removed_tail_duration_s=float((len(time)-last)/fs),
        retained_local_interval_s=[float(output_time[0]), float(output_time[-1])],
        retained_duration_s=len(filtered)/output_fs,
        retained_native_samples=len(records), retained_filtered_samples=len(filtered),
        baseline_IQ_amplitude_V=baseline.tolist(),
        lock_detection="First >=0.5 s I/Q collapse below 35% baseline; refine at >=3-channel raw collapse",
        boundary_guard_s=guard_s,
        anti_alias=dict(taps=len(taps), downsample_factor=down, passband_end_Hz=5.,
                        stopband_start_Hz=output_fs/2, stopband_attenuation_dB=stop_db,
                        maximum_passband_amplitude_error=pass_error),
        mean_frequency_Hz=filtered.mean(axis=0).tolist(),
        median_IQ_amplitude_V=np.median(amplitude[:last], axis=0).tolist(),
    )
    print(json.dumps(info, indent=2), flush=True)
    return dict(origin=origin, settings=settings, records=records,
                time=output_time, frequency=filtered, info=info)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="*", type=Path)
    parser.add_argument("--output-dir", type=Path,
                        default=BASE / "plots" / "QPR_20261210_combined")
    args = parser.parse_args()
    sources = args.sources or [DATA_DIR / f"QPR1_20261210_{stamp}.npy"
                               for stamp in ("145410", "165245")]
    if len(sources) != 2:
        parser.error("Provide exactly two measurement files")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    runs = [prepare_run(path, args.output_dir) for path in sources]
    runs.sort(key=lambda run: run["origin"])
    if runs[0]["settings"] != runs[1]["settings"]:
        raise ValueError("Acquisition settings differ; inspect before pooling spectra")
    fs = runs[0]["info"]["output_fs_Hz"]
    if not np.isclose(fs, runs[1]["info"]["output_fs_Hz"], rtol=1e-8):
        raise ValueError("Filtered sample rates differ")
    origin = runs[0]["origin"]
    offsets = [(run["origin"]-origin).total_seconds() for run in runs]
    gap_s = offsets[1] + runs[1]["info"]["source_interval_s"][0] - runs[0]["info"]["source_interval_s"][1]
    if gap_s <= 0:
        raise ValueError("Recordings overlap; avoid counting overlapping samples twice")
    for offset, run in zip(offsets, runs):
        run["time"] = run["time"] + offset
        run["records"]["Time (s)"] += offset

    # Target 3 / total usable duration, but never let a Welch window span a
    # recording boundary. Pool PSDs by window count, rather than averaging ASDs.
    total_samples = sum(len(run["frequency"]) for run in runs)
    nperseg = min(2*(total_samples//6), *(2*(len(run["frequency"])//2) for run in runs))
    noverlap = nperseg//2
    powers, counts = [], []
    for run in runs:
        values = run["frequency"] - np.mean(run["frequency"], axis=0)
        f, power = welch(values, fs=fs, axis=0, window="hann", nperseg=nperseg,
                          noverlap=noverlap, detrend="constant", scaling="density",
                          return_onesided=True, average="mean")
        powers.append(power)
        counts.append(1+(len(values)-nperseg)//(nperseg-noverlap))
    combined_power = np.average(powers, axis=0, weights=counts)
    if not np.isfinite(combined_power).all() or np.any(combined_power < 0):
        raise ValueError("Invalid pooled spectrum")
    time = np.concatenate([run["time"] for run in runs])
    frequency = np.concatenate([run["frequency"] for run in runs])
    segment_id = np.concatenate([np.full(len(run["time"]), i, dtype=np.int8)
                                  for i, run in enumerate(runs)])
    centered_time = time - np.mean(time)
    # Subtract a reference first, avoiding loss of precision when averaging
    # small deviations on top of a 15 MHz carrier over a long recording.
    centered_frequency = frequency - frequency[0]
    centered_frequency -= np.mean(centered_frequency, axis=0)
    slope = centered_time @ centered_frequency / np.dot(centered_time, centered_time)
    residual = centered_frequency - centered_time[:, None]*slope
    duration_s = total_samples/fs
    retained_gap = [float(runs[0]["time"][-1]), float(runs[1]["time"][0])]
    assert np.all(np.diff(time) > 0)
    assert len(time) == sum(len(run["frequency"]) for run in runs)
    assert all(len(run["frequency"]) >= nperseg for run in runs)

    fig, (asd_ax, time_ax) = plt.subplots(2, 1, figsize=(11, 8.5))
    show = (f > 0) & (f <= 5.)
    for channel, color in enumerate(COLORS):
        asd_ax.loglog(f[show], np.sqrt(combined_power[show, channel]), color=color,
                       alpha=CHANNEL_ALPHA, lw=1.1, label=f"Channel {channel+1}")
        for i in range(len(runs)):
            selected = segment_id == i
            time_ax.plot(time[selected], residual[selected, channel], color=color,
                         alpha=CHANNEL_ALPHA, lw=.8,
                         label=f"Channel {channel+1}" if i == 0 else None)
    rf = np.geomspace(1e-4, 1., 400)
    asd_ax.loglog(rf, 30*np.sqrt(1+(2e-3/rf)**4), "k--", lw=1.5,
                   label="LISA laser requirement")
    asd_ax.set(title="Frequency ASD", xlabel="Fourier frequency (Hz)",
               ylabel="ASD (Hz/√Hz)", xlim=(1e-4, 5.))
    asd_ax.legend(fontsize=9)
    time_ax.axvspan(*retained_gap, color=".5", alpha=.15)
    time_ax.axvline(np.mean(retained_gap), color=".45", ls=":", lw=.9)
    time_ax.set(xlabel="Time since first recording (s)", ylabel="Detrended frequency (Hz)",
                xlim=(float(time[0]), float(time[-1])))
    time_ax.legend(ncol=4, fontsize=9)
    for ax in (asd_ax, time_ax):
        ax.grid(which="major", color=".82", lw=.7)
        ax.grid(which="minor", color=".93", lw=.4)
        ax.tick_params(which="both", direction="in", top=True, right=True)
    fig.suptitle(f"Duration: {duration_s:.0f} s,  Beatnote: {np.mean(frequency)/1e6:.0f} MHz",
                 fontsize=13, y=.98)
    fig.subplots_adjust(left=.085, right=.98, bottom=.08, top=.91, hspace=.36)
    stem = args.output_dir / "QPR_20261210_combined"
    for suffix in (".png", ".pdf"):
        fig.savefig(stem.with_suffix(suffix), dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Native records preserve all 21 source fields, including independently
    # recorded phase. Only the time column is shifted to the shared origin.
    # Phase must not be interpreted as continuous across the acquisition gap.
    records = np.concatenate([run["records"] for run in runs])
    native_segment_id = np.concatenate([np.full(len(run["records"]), i, dtype=np.int8)
                                         for i, run in enumerate(runs)])
    metadata = dict(
        origin_utc=origin.isoformat(), runs=[run["info"] for run in runs],
        acquisition_settings_match=True, source_end_to_start_gap_s=gap_s,
        retained_gap_elapsed_s=retained_gap, usable_duration_s=duration_s,
        elapsed_span_s=float(time[-1]-time[0]), output_fs_Hz=fs,
        gap_handling="Real elapsed timestamps; no gap filling, offset matching, or gap-crossing Welch windows",
        native_records="All 21 source fields retained; Time (s) relative to origin_utc; phase independent per segment",
        native_segment_start_indices=np.flatnonzero(np.r_[True, np.diff(native_segment_id)!=0]).tolist(),
        welch=dict(segment_samples=nperseg, segment_duration_s=nperseg/fs,
                   overlap_fraction=.5, window="Hann", detrend="mean per segment",
                   windows_per_run=counts, total_windows=sum(counts),
                   aggregation="Mean of PSDs weighted by window count; square root after pooling",
                   minimum_frequency_Hz=float(f[1]), target_minimum_frequency_Hz=3/duration_s),
        time_series_detrend="One linear fit per channel over valid samples, using actual elapsed time",
        removed_frequency_slope_Hz_per_s=slope.tolist(),
        lisa_requirement_source=LISA_REQUIREMENT_SOURCE,
    )
    stem.with_suffix(".json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print("Writing merged native records and filtered traces...", flush=True)
    np.savez_compressed(
        stem.with_suffix(".npz"), native_records=records, native_segment_id=native_segment_id,
        time_s=time, frequency_Hz=frequency, segment_id=segment_id,
        detrended_frequency_Hz=residual, fourier_frequency_Hz=f,
        frequency_PSD=combined_power, per_run_frequency_PSD=np.array(powers),
        metadata_json=np.array(json.dumps(metadata)),
    )
    print(json.dumps(dict(usable_duration_s=duration_s, gap_s=gap_s,
                         retained_gap_s=retained_gap, first_bin_Hz=float(f[1]),
                         Welch_windows_per_run=counts, output=str(stem)), indent=2), flush=True)


if __name__ == "__main__":
    main()
