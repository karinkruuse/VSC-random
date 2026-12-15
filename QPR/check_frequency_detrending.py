"""Temporary comparison using the latest main plot's saved analysis settings.

Run: python QPR/check_frequency_detrending.py
Compare the current frequency ASD with the ASD of the globally linearly
detrended time trace. Welch removes the segment mean in both cases.
The main plotting script and its outputs are not changed.
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import detrend, firwin, kaiserord, resample_poly, welch

from plot_asd import BASE, COLORS, mask_intervals


def main():
    settings_path = max((BASE / "plots").glob("*_four_channel_asd.json"),
                        key=lambda path: path.name)
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    data = np.load(settings["source"], allow_pickle=False)
    fs, output_fs = settings["input_fs_Hz"], settings["output_fs_Hz"]
    # Match the recording used by the existing plot, even if it has since grown.
    data = data[data["Time (s)"] <= settings["full_record_interval_s"][1] + .25 / fs]
    time = data["Time (s)"]
    frequency = np.column_stack([data[f"Input {c} Frequency (Hz)"] for c in range(1, 5)])
    amplitude = np.column_stack([
        np.hypot(data[f"Input {c} I (V)"], data[f"Input {c} Q (V)"])
        for c in range(1, 5)
    ])
    smoothed = uniform_filter1d(amplitude, size=max(1, round(.1 * fs)),
                                axis=0, mode="nearest")
    baseline = np.array(settings["baseline_IQ_amplitude_V"])
    good = ~np.any(smoothed < .35 * baseline, axis=1)
    first, last = max(mask_intervals(good), key=lambda span: span[1] - span[0])
    down = settings["downsample_factor"]
    centered = frequency[first:last] - frequency[first]
    if down > 1:
        fmax = settings["displayed_max_frequency_Hz"]
        _, beta = kaiserord(105, (output_fs / 2 - fmax) / (fs / 2))
        taps = firwin(settings["anti_alias"]["taps"], (fmax + output_fs / 2) / 2,
                      window=("kaiser", beta), fs=fs)
        centered = resample_poly(centered, 1, down, axis=0, window=taps, padtype="line")
    output_time = time[first] + np.arange(len(centered)) / output_fs
    start, stop = settings["retained_interval_s"]
    keep = (output_time >= start - .01 / output_fs) & (output_time <= stop + .01 / output_fs)
    output_time, centered = output_time[keep], centered[keep]
    # Restore the same absolute frequencies before centering, as the main plot.
    clean = centered + frequency[first]
    clean -= clean.mean(axis=0)
    linear_residual = detrend(clean, axis=0, type="linear")
    assert abs(len(clean) / output_fs - settings["retained_duration_s"]) < 1e-8
    assert np.max(np.abs(linear_residual.mean(axis=0))) < 1e-9

    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5), sharex=True, sharey=True)
    metrics = {}
    for channel, (ax, color) in enumerate(zip(axes.flat, COLORS)):
        spectra = []
        for values, label, style in (
            (clean, "Current", "-"),
            (linear_residual, "Linear trend removed", "--"),
        ):
            f, psd = welch(values[:, channel], fs=output_fs, window="hann",
                           nperseg=settings["welch"]["segment_samples"],
                           noverlap=settings["welch"]["segment_samples"] // 2,
                           detrend="constant", scaling="density",
                           return_onesided=True, average="mean")
            show = (f > 0) & (f <= settings["displayed_max_frequency_Hz"])
            asd = np.sqrt(psd)
            spectra.append(asd)
            ax.loglog(f[show], asd[show], color=color, ls=style, lw=1.2, label=label)
        ax.set(title=f"Channel {channel + 1}",
               xlim=(settings["displayed_min_frequency_Hz"],
                     settings["displayed_max_frequency_Hz"]))
        ax.grid(which="both", alpha=.22)
        ax.legend(fontsize=9)
        metrics[f"channel_{channel + 1}"] = dict(
            first_bin_Hz=float(f[1]),
            first_bin_current_ASD=float(spectra[0][1]),
            first_bin_detrended_ASD=float(spectra[1][1]),
            first_bin_reduction_factor=float(spectra[0][1] / spectra[1][1]),
        )
    fig.supxlabel("Fourier frequency (Hz)")
    fig.supylabel("Frequency ASD (Hz/√Hz)")
    fig.suptitle(f"Duration: {settings['retained_duration_s']:.0f} s,  Beatnote: 15 MHz",
                 fontsize=13)
    fig.tight_layout()
    stem = settings_path.with_name(settings_path.stem.replace(
        "_four_channel_asd", "_frequency_detrending_check"))
    for suffix in (".png", ".pdf"):
        destination = stem.with_suffix(suffix)
        fig.savefig(destination, dpi=190, bbox_inches="tight")
        print(destination)
    plt.close(fig)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
