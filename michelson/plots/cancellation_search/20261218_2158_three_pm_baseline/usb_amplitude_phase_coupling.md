# USB amplitude-to-phase coupling and cyclic-noise investigation

The carrier, delayed USB and PT share one physical SMA/ADC before digital splitting (user clarification). Input range is 400 mVpp. Separate analogue PM input paths are therefore not an explanation for differences between these three tones; frequency-dependent shared-front-end, source and digital-tracking effects remain possible.

Ideal amplitude changes alone do not change phase. For a real conversion coefficient alpha_A=d(phi_rad)/d ln(A), predicted phase ASD is |alpha_A| times fractional RF-amplitude ASD divided by 2π. This alpha is not the optical-power AM-to-PM coefficient unless the relationship between optical power and RF amplitude is separately known.

The table uses matched windows for phase and amplitude. Low-frequency lines use 4 h Hann windows after anti-alias reduction to about 0.2 Sa/s; other points use full-rate 128 s Hann windows. The actual bin is shown because narrow-line ASD heights depend on resolution. None of these measured transfers is a causal calibration.

| Component | Actual Fourier bin [Hz] | Fractional AM ASD [1/√Hz] | C−USB phase ASD [µcycles/√Hz] | Required alpha [rad/fraction] | Observed alpha magnitude | Coherence | Relative phase [rad] |
|---|---:|---:|---:|---:|---:|---:|---:|
| 39 min component | 0.000416699 | 0.0451 | 2.77e+03 | 0.386 | 0.376 | 0.9520 | -0.275 |
| 31 min component | 0.000555599 | 0.0559 | 2.83e+03 | 0.319 | 0.315 | 0.9755 | 3.054 |
| 1 mHz | 0.000972298 | 0.00429 | 2.54e+03 | 3.72 | 2.95 | 0.6306 | -0.189 |
| 10 mHz | 0.0100008 | 0.000674 | 57.2 | 0.534 | 0.0372 | 0.0049 | -2.976 |
| 0.1 Hz | 0.101565 | 0.000634 | 62.4 | 0.618 | 0.07 | 0.0128 | -3.113 |
| 1 Hz | 1.00003 | 8.68e-05 | 11.9 | 0.859 | 0.0907 | 0.0111 | 3.064 |
| 10 Hz | 10.0003 | 6.85e-06 | 1.82 | 1.66 | 0.0152 | 0.0001 | -1.918 |

At the two slow cyclic components, equivalent cross-spectral coupling magnitudes are about 0.31–0.38 rad per unit fractional RF amplitude, but the signs differ between the two components. One constant, instantaneous AM-to-PM coefficient cannot explain both. A shared disturbance driving amplitude and phase through different responses is also consistent with the data.
Near 0.1 Hz, only roughly 1% of phase-noise power is coherent with USB amplitude. The estimated coherent ASD is about 7 µcycles/√Hz versus about 62 µcycles/√Hz total, using the matched 128 s estimate. Low-frequency amplitude cycling therefore does not explain the complete broadband residual.
The periods alone do not identify an external cause. Room/HVAC temperature cycling, local thermal/supply/gain control, or an environmentally modulated shared front end remain candidates. Log room/board/Moku temperatures and HVAC state; compare both periods with thermal lag. No temperature/HVAC/supply log has been found alongside this run.
At 400 mVpp shared input range, inspect the composite RF waveform before ascribing everything to the room. Under a peak-voltage interpretation of logged I/Q magnitudes, 147+71+17 mV yields a possible 470 mVpp upper envelope. This is a conditional headroom check, not evidence that clipping occurred. Check the actual waveform or compare a short 4 Vpp-range recording with unchanged tones; range changes also change sensitivity.
No increase in optical power or sideband amplitude is required for the temperature-logging and headroom tests. No fitted witness is subtracted from any canonical null.
[Amplitude/phase diagnostic](usb_amplitude_phase_coupling.png)
