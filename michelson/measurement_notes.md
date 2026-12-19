# Baseline measurement setup notes

For the complete December 14–18 inventory, including older runs and source
headers, see [baseline_run_history.md](baseline_run_history.md) and its
[CSV table](baseline_run_history.csv). This file retains the detailed user
notes and the selected-run LPSD comparison.

## December 19: shared physical input and suspected composite overrange

User confirms the delayed carrier, delayed USB and PT all arrive on one
physical SMA input and are split digitally into the three PM measurements.
The shared analogue range is 400 mVpp. Therefore independent analogue PM
paths are not an explanation for differences between these three tones;
the common input/ADC, upstream tone generation and digital readout remain.
The user now suspects that the summed waveform is clipping. This is a
specific hypothesis, not a confirmed observation from the phasemeter logs.

The input range constrains the sum, not individual tones. If logged I/Q
magnitudes are peak voltages, 147+71+17 mV permits an upper envelope around
470 mVpp. Actual RF phases and the I/Q amplitude convention require checking
the composite waveform before declaring overrange. A short 4 Vpp-range test
with the same tones/wiring tests front-end headroom without boosting USB or
optical power. Range changes also alter sensitivity. Clipping/nonlinearity
could amplify level/phase cycling but does not itself identify its driver.

`estimate_usb_am_phase_coupling.py` measures USB fractional RF amplitude and
carrier−USB phase with common spectral windows. At the two slow cyclic
components, observational coupling magnitudes are about 0.31–0.38 rad per
unit fractional RF amplitude, with opposite signs at the two components.
Near 0.1 Hz the amplitude-coherent phase ASD is about 7 µcycles/√Hz versus
62 µcycles/√Hz total, coherence 0.0128. Thus the low-frequency AM association
does not explain the complete broadband phase residual. Ideal pure AM gives
zero direct phase error; these cross spectra are not a causal calibration.
Results are in `usb_amplitude_phase_coupling.md/.png` under the run folder.

## December 19: slow carrier/delayed-raw phase oscillations

The recorded low-frequency phase structure survives proper anti-alias
filtering and uses channels with zero detected counter crossings. Strong
components are approximately 0.530 and 0.433 mHz (31.4 and 38.5 min).
Their difference corresponds to a 171 min beat envelope; apparent AM
does not by itself establish modulation of a single oscillator.

The uncorrected phase already follows PT amplitude: bandpass correlation
r=0.968 over 0.2–2 mHz, excluding two hours at each edge. Four-hour Welch
phase/amplitude coherence is about 0.990 and 0.987 near the two peaks.
The PT-corrected phase gives almost the same correlation. Raw-input
amplitude correlation is only 0.052; delayed-output amplitude is 0.511.
This supports a shared electronics/reference/output disturbance and makes
temperature/airflow or supply/gain cycling worth testing. It does not
identify temperature or prove causal AM-to-PM conversion.

The diagnostic PNG `carrier_null_phase_inspection.png` embeds filtered
display traces and provenance. Canonical full-rate ASDs, sync, delay and
the clean archive are unchanged. The consolidated report includes this
finding when its source signature is current.

## December 19: consolidated report and long-run cross-phase clue

[baseline_comparison_report.md](baseline_comparison_report.md) now covers
29 recovered recordings, their setup changes, point phase-ASD levels at
10, 1, 0.1, 0.01, 0.001 and 0.0001 Hz, and the earlier matched comparisons.
The CSV includes additional 0.93/3 Hz readings and source provenance.
Unsupported frequencies are blank; stale spectra are not reused.

The current 18_2158 clean archive extends through December 19 17:52:33 CET,
about 19.9 h. Its carrier/USB and carrier/delayed-raw null ASDs have a similar
coloured shelf and knee, with an ASD ratio around 3.7–4 below 0.8 Hz.
Fresh 128 s cross spectra show coherence approximately 0.55–0.6 across much
of 0.02–1 Hz. The correlated part has opposite sign and SB leads the raw
null by almost exactly 7 s: transfer phase approximately +2πf(7 s)−π.
The 0.1–0.5 Hz phase slopes give 7.004 s for the conditional board modulation
model and 6.981 s for the PM model; both give about 6.99 s over 0.5–1 Hz.
These are timing diagnostics, not precision delay-ranging uncertainties.

This constrains a shared contribution to enter the combinations at different
positions relative to the known delay. It is not explained by a same-time
carrier-output additive error alone. Shared carrier/PT terms prevent unique
source attribution; independent fibre motion, clock/readout errors, actual
modulation-clock routing and RF processing must still be distinguished.
No empirical subtraction or change of PM synchronization has been applied.
The full-run residual persists beyond the initial settling interval. Earlier
15-minute-trim images from the short export are stale for the long archive.

## December 18, 21:58 run: provisional startup exclusion

The longer exports now retain 21:58:19.652–22:25:22.727 CET (27.05 min).
Five-minute section plots show the largest low-frequency residuals in the
first three sections, followed by substantially lower values around 22:13.
On the user's settling-time request, separate `_trimmed` analyses exclude
the first 900 s from the clean start. Including the necessary delayed-input
history gives spectral support 22:13:26.662–22:25:22.727 CET, 11.93 min.

The full clean archive and untrimmed plots are retained. The cut is applied
to the whole-record trend fits and current/delayed validity masks; no samples
are stitched across gaps. Both conditional USB/PT models are retained until
the modulation source is confirmed. Three trimmed section plots (5, 5 and
1.94 minutes) are also saved. This is a practical exclusion of the observed
startup decline, not proof of thermal settling or full subsequent stationarity.

```powershell
python -X utf8 michelson/analyze_delay_only_baseline.py --clean michelson/plots/cancellation_search/20261218_2158_three_pm_baseline --start-seconds 900 --sideband-clock both --corrected-only --lpsd --len 5
```

## December 18, 21:58: three-PM USB baseline after reported rack removal

The user reports that removing the DL board from the rack appears to help,
and proceeded to a new three-PM measurement. Exact move time is not recorded;
this statement is not a controlled attribution of the improvement.
Do not conflate this recording with the separate-room Baseline_Temp setup.

Sources: Baseline1_20261218_215816, Baseline2_20261218_215818 and
Baseline3_20261218_215818. Shared A inputs are the delayed 27 MHz carrier;
B inputs are respectively 37 MHz USB, 40.998459 MHz PT, and 27 MHz raw
carrier. All PLL bandwidths are 100 kHz, with external 10 MHz reference.
Delay 7 s retained from the preceding setup; a coarse independent physical
delay check favored 7 s over 1 s. Start offsets relative to Baseline2:
Baseline1 -1.145980732 s; Baseline3 +0.731029028 s, shared-A correlations
above 0.99995. Clean overlap 21:58:19.652–22:05:07.386 CET, 6.80 minutes.
No interruption was detected. Original phase ramps are kept; analysis uses
whole-record linear detrending and full exported sample rate.

The modulation source is pending user clarification. Two conditional
carrier-minus-USB PT corrections are therefore plotted: board/SYSREF-derived
modulation uses the current PT, measuring-PM-derived modulation uses PT-D(PT).
The signed measured gain (fC-fUSB)/fPT is -0.2439116074. Both models are
physical assumptions, not empirically fitted noise subtraction. The raw
carrier combination remains C-D(R)-(fC/fPT)PT+(fR/fPT)D(PT).
Outputs and one clean archive are under
`plots/cancellation_search/20261218_2158_three_pm_baseline/`.

## Requested noon split at 13:40, plus the full 21:24 run

See [dec17_noon_split_comparison.md](dec17_noon_split_comparison.md) and
regenerate with `python -X utf8 michelson/compare_dec17_baseline_sections.py`.
The first section is 12:19:15–13:40 (20 minutes after the noon clean start);
the second is 13:40–18:15:30 and includes the known 13:49 disturbance.
The 19:02, 20:47 and full 21:24 overnight recordings are included for context.
These are full requested intervals, not equal-duration snippets. Band RMS
uses the same 128 s Welch windows; LPSD uses each section's own duration.

| Selection | PT null 1–10 Hz [µcycles RMS] | SYSREF null | Carrier-free difference |
|---|---:|---:|---:|
| Noon run, 12:19–13:40 | 0.630 | 0.819 | 0.851 |
| Noon run, 13:40–18:15 | 0.641 | 0.840 | 0.869 |
| 19:02 optical | 3.047 | 1.931 | 4.004 |
| 20:47 electrical | 3.001 | 1.890 | 3.977 |
| 21:24 electrical, full 11.75 h | 3.040 | 1.902 | 4.029 |

The two noon sections agree in 1–10 Hz. Below 0.1 Hz the second section is
noisier: 0.02–1 Hz PT RMS 0.602 to 0.953 µcycles, SYSREF 1.200 to 1.950,
and the carrier-free difference 1.132 to 1.594. This comparison includes
the disturbance and does not establish a stationary change at 13:40.
The much larger 1–10 Hz excess is present in all three evening recordings.

## December 18 check: onset of the evening excess and separate-room comparison

Equal 28.40 minute selections, 128 s Hann Welch windows, 50% overlap and
25 averages, measured-frequency correction and 7 s physical delay. Phase
is detrended once per full recording after the initial five minutes.
Values below are integrated phase RMS in microcycles, not ASD at one frequency.

| Interval CET | PT, 0.02–1 Hz | SYSREF, 0.02–1 Hz | PT, 1–10 Hz |
|---|---:|---:|---:|
| Dec 17 13:00–13:29, 11:59 run | 0.625 | 1.211 | 0.634 |
| Dec 17 14:31–15:00, same run | 0.709 | 1.932 | 0.632 |
| Dec 17 17:47–18:15, same run | 0.724 | 1.938 | 0.639 |
| Dec 17 19:07–19:35, 19:02 run | 3.769 | 2.494 | 3.026 |
| Dec 18 15:34–16:02, Baseline_Temp_121525, separate setup/room | 0.630 | Not measured | 0.614 |

Thus the large PT-null degradation appeared between the end of the 11:59
run (18:15) and the start of the 19:02 run; the first five minutes of the
19:02 run are excluded here. The underlying low PT residual persisted
through the afternoon, despite an increase in the low-frequency SYSREF
residual. Source, splitter and instrument configuration changed across
the evening gap, so its physical cause remains unidentified.

User clarification: Baseline_Temp is another setup in another room, recorded
for comparison. Its low residual does NOT establish recovery of the original
setup. The earlier recovery claim was incorrect. Its header
says delayed carrier / PT / raw carrier on inputs 1 / 2 / 4, radiator nearby;
100 kHz PLL, output 1 at 27 MHz/250 mVpp, external 10 MHz reference.
Do not attribute the between-setup difference to temperature or firmware
without a controlled comparison. Prior SYSREF-only December 18 runs do not
provide a simultaneous PT recovery measurement.

### Carrier-independent PT versus SYSREF check

For exactly the same late-afternoon and 19:02-run selections above, form
U=C-D(R), K_P=(fC/fPT)PT-(fR/fPT)D(PT), and the corresponding K_S using SYSREF.
Then N_P=U-K_P and N_S=U-K_S. Subtracting these nulls removes both carrier
traces exactly: N_P-N_S=K_S-K_P. All cross spectra use the same 128 s Hann
windows and 25 averages, with linear window detrending.

| 1–10 Hz phase RMS [µcycles] | Dec 17 17:47–18:15 | Dec 17 19:07–19:35 |
|---|---:|---:|
| PT-corrected null | 0.639 | 3.026 |
| SYSREF-corrected null | 0.837 | 1.913 |
| Difference of the two nulls; carriers cancel | 0.881 | 3.996 |

In 0.1–1 Hz the carrier-free difference rises from 0.765 to 3.593 µcycles.
The PT-corrected residual worsening rules out SYSREF-only noise as the sole
explanation. However, the reference-only disagreement also grew substantially:
an additive carrier-only noise change with unchanged reference behavior cannot
explain the full change. This does not identify which reference path is at
fault or distinguish physical clock-path differences from readout, timing,
or coupling errors. Carrier-path noise can still contribute, including via
coupling into the reference channels; no empirical correction is applied.

Adding the 20:47 electrical-source run requires shorter common selections:
19.6733 minutes each, with the same 128 s Hann windows and 17 averages.
All three are recomputed below; these supersede the 28.40 minute values
for this three-run comparison only.

| 1–10 Hz phase RMS [µcycles] | 11:59 run, 17:55:50–18:15:30 | 19:02 run, 19:07:28–19:27:08 | 20:47 run, 20:52:59–21:12:39 |
|---|---:|---:|---:|
| PT-corrected null | 0.637 | 3.020 | 3.002 |
| SYSREF-corrected null | 0.840 | 1.918 | 1.893 |
| Difference of the two nulls; carriers cancel | 0.877 | 3.981 | 3.969 |

In 0.1–1 Hz the carrier-free difference is 0.771, 3.582 and 3.691 µcycles,
respectively. The reference disagreement and corrected residuals remain
almost unchanged between the 19:02 optical and 20:47 electrical runs;
the electrical source swap did not remove this excess.

## December 18 clarification: table move and negative tests

The user considers the bandwidth, programmed-delay and electrical/optical
source comparisons negative tests: no important residual change was seen.
The purported earlier topology change may not have happened because the
bitstream programming was improper. A header describing the intended
bitstream is therefore not confirmation that the hardware topology changed.

The user recalls working in the lab around `16_173` (17:32–18:05 CET) and
probably moving the DL board to the optical table during that session,
but cannot identify the exact time. Its location during that recording is
unknown. It was definitely on the table by `16_204107` (20:41 CET), and the
next-day `17_115913` header confirms it was back in the rack by 11:59 CET.

A new equal-duration, equal-Welch-settings comparison is in
[board_location_comparison.md](board_location_comparison.md), with spectra
and exact intervals. Every selection is about 28.40 minutes, with 128 s
Hann windows, 50% overlap, whole-record phase detrending, measured-frequency
gains and the actual physical delay. No empirical subtraction is used.
The comparison excludes the initial five minutes; the rack selection ends
before the 13:49 disturbance and approximately 14:00 extra-Moku switch-on.

| Interval / location | PT RMS, 0.02–1 Hz [µcycles] | SYSREF RMS [µcycles] |
|---|---:|---:|
| Dec 16 17:37–18:05, location unknown | 3.701 | 3.939 |
| Dec 16 20:46–21:14, table early | 1.363 | 1.766 |
| Dec 17 10:01–10:30, table late | 0.720 | 1.215 |
| Dec 17 13:00–13:29, back in rack | 0.625 | 1.211 |

The low residual persisted after return to the rack. Therefore rack placement
alone does not explain the later high floor. Improvement across the evening
gap is real, but cannot be uniquely assigned to moving the board: the earlier
location is unknown and recorded PM mode, delay, bandwidth, SYSREF frequency
and levels also differ. In the 1–10 Hz band, table-late versus rack RMS is
0.628 versus 0.634 µcycles (PT), and 0.810 versus 0.824 µcycles (SYSREF).

## 2026-12-18: return from MIM to one PM instrument

Run `Baseline_20261218_093539_delay_only_baseline`: the user reports migrating
to the standalone PM instrument with no other deliberate setup changes.
Input 1 is off; input 2 is undelayed 27 MHz carrier, input 3 is delayed
carrier, input 4 is 41.096 MHz SYSREF. No PT is measured. Headers show 10 kHz
PLL bandwidth, external 10 MHz reference, 50 ohm/400 mVpp frontends, AC on
the carriers and DC on SYSREF. Delay remains 7 s.

The source is standalone output 3 at 27 MHz/500 mVpp, replacing the MIM PM3
output at 240 mVpp. Logged raw amplitude is approximately 0.133 V versus
0.063 V in `17_2124`; therefore the recorded carrier levels differ even
though the user intended mainly an instrument-mode change.

The header also states "DL back in the rack. Moku Pola is off". It is not
confirmed whether "Moku Pola" is the additional Moku switched on around
14:00 on December 17, or when it was turned off. Keep these records separate.

A short SYSREF-null comparison excludes the first 5 minutes plus delay
history in both runs, uses the earliest remaining standalone interval and
the last equal-length `17_2124` interval (nearest in wall-clock time), and
uses identical 64 s Welch windows. Phase RMS:

| Band | Standalone | MIM, 17_2124 |
|---|---:|---:|
| 0.1–1 Hz | 1.891 µcycles | 1.751 µcycles |
| 1–10 Hz | 1.866 µcycles | 1.905 µcycles |
| 10–70 Hz | 2.308 µcycles | 3.017 µcycles |

The main 1–10 Hz residual is essentially unchanged. There is a modest
improvement in the 10–70 Hz integrated band, without restoring the earlier
baseline. This weakens MIM itself as the sole explanation, but this short
comparison does not establish a physical noise source.
See `plots/cancellation_search/Baseline_20261218_093539_delay_only_baseline/standalone_vs_MIM_SYSREF_matched.png`.

## Environmental event: another Moku:Pro powered on

The user reports powering on another Moku:Pro in the room at approximately
**14:00 CET on 2026-12-17**. The time is approximate; device location,
connections, clock sharing, operating configuration and subsequent power-off
time have not been recorded.

This event occurred during `Baseline_20261217_115913`, whose retained data
span 11:59:15–18:15:30 CET. It should be considered when comparing spectra
before and after 14:00. The known noisy five-minute section starting at
13:49 precedes the reported switch-on time, so the two events must not be
identified as the same event without a more precise timestamp.

The `16_204107` recording ended before this event. The `17_1902`, `17_2047`
and `17_2124` recordings began after it, but continued operation of the
additional Moku during those later recordings has not been confirmed.
This is a recorded experimental event, not an established cause of noise.

## Earlier run: 2026-12-16 16:18

`20261216_1618_sysref_baseline` is preserved, including native exports and
the clean synchronized archive. Retained interval: 16:18:26–16:32:56 CET,
approximately 14.5 minutes. No automatic interruption or counter wraps were
detected.

- Three PM instances on one Moku, in MIM, with 100 kHz PLL bandwidth.
- All A inputs measure the shared delayed approximately 27 MHz carrier.
- Baseline1 B measures PT at 11.999130 MHz.
- Baseline2 B measures the undelayed approximately 27 MHz carrier.
- Baseline3 B measures SYSREF at 10 MHz.
- Programmed delay 7 s, 149.0116 Sa/s export rate, external 10 MHz reference.
- Baseline1 output A is enabled at 27 MHz / 300 mVpp; the other PM outputs
  are disabled. This alone does not establish whether the recorded carrier
  came directly from that output or was an optical beat.
- Physical input frontend settings and delay-board location are not recorded
  in the saved PM headers. Optical versus electrical carrier is not explicitly
  stated in those headers.

Median logged I/Q magnitudes: delayed carrier 0.146169 V, raw carrier
0.170323 V, PT 0.075109 V, SYSREF 0.046757 V.

The saved phase ASD reports 0.02–1 Hz RMS of 3.076 µcycles (PT corrected)
and 4.682 µcycles (SYSREF corrected), using 431.43 s Welch windows and three
averages. These are historical settings, not a duration-matched comparison
with the later overnight recording.

Consequently, the three-instance MIM / 100 kHz configuration already existed
on the 16th. The later sequence returned to it at `17_1902`, after the
single-four-input-PM / 10 kHz runs. Between `16_1618` and `16_204107`, the
recorded witness frequencies changed from approximately 12/10 MHz to
40.998/41.096 MHz as well as the change of PM configuration and bandwidth.

## Timeline: December 16–17 baseline runs

| Run | Carrier source | PM configuration | PLL bandwidth | Delay-board location |
|---|---|---|---|---|
| `20261216_1618` | Source type not explicit in headers | Three PM instances in MIM | 100 kHz | Not recorded |
| `20261216_204107` | Electrical, Moku output 3 at 27 MHz / 500 mVpp | Single four-input PM | 10 kHz | Optical table, outside the rack containing the Moku; explicitly confirmed by user |
| `20261217_115913` | Electrical, same output settings | Single four-input PM | 10 kHz | Returned to rack; explicitly recorded in header comment |
| `20261217_1902` | Optical beat, approximately 27 MHz | Three PM instances in MIM | 100 kHz | No further move reported; presumed retained in rack |
| `20261217_2047` | Electrical, Baseline3 output A at 27 MHz / 240 mVpp | Three PM instances in MIM | 100 kHz | No further move reported; presumed retained in rack |
| `20261217_2124` | Electrical, same PM3 output at 27 MHz / 240 mVpp | Three PM instances in MIM | 10 kHz | Retained from 2047; presumed in rack |

For `17_2124`, the user explicitly confirmed on December 18 that only the
PLL bandwidth changed from `17_2047`. The carrier splitter, source, routing
and physical setup were retained. This is not a splitter-swap measurement.

The 16th-to-17th morning change has matching exported instrument settings;
the recorded setup change is moving the delay board from the optical table
to the rack. This does not establish that no unrecorded cable/connection
changes occurred.

At `1902`, the user also changed the carrier splitter relative to the earlier
electrical configuration. The `2047` source swap is understood to retain
that splitter; no subsequent splitter replacement has yet been reported.
Several channels use auto-acquisition in the MIM runs, whereas all four
inputs used manual acquisition in the preceding standalone runs.

All six runs use a 7 s delay, approximately 27 MHz carrier, 149.0116 Sa/s
export rate and an external 10 MHz reference. From `16_204107` onward, PT
is 40.998 MHz and SYSREF 41.096 MHz; `16_1618` uses approximately 12/10 MHz.
The exact external-reference distribution is not established by those headers.
Standalone headers specify 50 ohm, 400 mVpp, 300 MHz input frontends, AC for
carrier/raw/PT and DC for SYSREF. Individual MIM PM headers omit the global
physical input settings, so matching range/termination/coupling is unverified.

Median logged I/Q magnitudes, in volts (not an independent RF calibration):

| Run | Raw carrier | Delayed carrier | PT | SYSREF |
|---|---:|---:|---:|---:|
| `16_1618` | 0.170323 | 0.146169 | 0.075109 | 0.046757 |
| `16_204107` | 0.116382 | 0.068661 | 0.033565 | 0.190388 |
| `17_115913` | 0.116338 | 0.068493 | 0.033458 | 0.189617 |
| `17_1902` | 0.190506 | 0.148231 | 0.072823 | 0.192187 |
| `17_2047` | 0.062937 | 0.148328 | 0.072861 | 0.192258 |
| `17_2124` | 0.063037 | 0.148468 | 0.072919 | 0.192367 |

The delayed-carrier and PT logged magnitudes both increase by about 2.2x
at the move to the optical/MIM configuration; this observation does not
identify whether physical signal levels, loading or calibration changed.
Baseline1's 27 MHz / 300 mVpp output is enabled in both MIM runs; Baseline3's
27 MHz / 240 mVpp output is newly enabled for `2047` as the electrical source.

## 2026-12-17: optical run and planned electrical comparison

Optical run: `20261217_1902_sysref_baseline`, from
`Baseline1_20261217_190216`, `Baseline2_20261217_190217` and
`Baseline3_20261217_190219`.

User-reported changes relative to the preceding electrical baseline:

- The raw carrier is an optical beat note.
- The measurement uses three PM instances in multi-instrument mode.
- A different carrier splitter is used for the branches feeding the Moku
  measurement input and delay-line board. The splitter model is not recorded.

The export headers also show 100 kHz PLL bandwidth, compared with 10 kHz in
`Baseline_20261217_115913`. The programmed delay is 7 s. Physical input range,
termination and coupling are not recorded in the individual MIM PM headers.

The user plans to start a new measurement by replacing only the optical
signal with an electrical signal. For this comparison, interpret the current
splitter and MIM configuration as retained unless the user reports another
change.

Follow-up: the user started the electrical comparison and reports that it
looks very similar to the optical run. The `20261217_2047_sysref_baseline`
run is the electrical comparison (its old "undelayed optical" header comment
is stale; Baseline3 now has a 27 MHz output enabled as the source).

A matched comparison uses the first 19.67 minutes after excluding the first
5 minutes plus the 7 s delay history in each run, with identical 128 s Welch
windows and 17 averages. Integrated phase RMS over 0.02–1 Hz:

| Correction | Optical 1902 | Electrical 2047 |
|---|---:|---:|
| PT | 3.688 µcycles | 3.745 µcycles |
| SYSREF | 2.557 µcycles | 2.459 µcycles |

The electrical run reproduces the residual to within about 4% in this band.
No loss of lock or phase-counter wraps were detected in its retained data.
The logged raw-carrier amplitude is lower in the electrical run:
0.06294 V versus 0.19051 V in the optical run, so input levels are not matched.
See `plots/cancellation_search/20261217_2047_sysref_baseline/electrical_vs_optical_nulls_matched.png`.

The user is considering testing the carrier splitter next. No further
splitter change has been reported; the user confirmed it was retained in
the `17_2124` PLL-bandwidth comparison.

This source-swap comparison can test whether the excess follows the optical
input under the current configuration. It does not by itself isolate the
effect of the splitter change relative to earlier electrical baselines.

<!-- BEGIN BASELINE ASD TABLE -->
## Phase ASD comparison at selected Fourier frequencies

Each cell is **PT / SYSREF**, in **µcycles/√Hz** (multiply by 1e-6 for cycles/√Hz).
Values are log-log interpolated from the selected LPSD curves, rounded to two significant figures.
An em dash means the target frequency lies below the available spectral range; no extrapolation is used.
The repeated 10^-3 frequency in the request is treated as one entry.

| Run | 1 Hz | 0.1 Hz | 0.01 Hz | 0.001 Hz | 0.0001 Hz |
|---|---:|---:|---:|---:|---:|
| `16_1618` | 1.1 / 1.5 | 5.3 / 7.5 | 7.3 / 11 | — / — | — / — |
| `16_204107` | 0.26 / 0.3 | 1.2 / 2.1 | 6.6 / 7.8 | 24 / 24 | 93 / 93 |
| `17_115913` | 0.27 / 0.3 | 0.97 / 2 | 6.9 / 10 | 45 / 47 | — / — |
| `17_1902` | 1.3 / 1.3 | 6.4 / 4.7 | 15 / 13 | 52 / 51 | — / — |
| `17_2047` | 1.4 / 1.3 | 6 / 3.5 | 12 / 11 | — / — | — / — |
| `17_2124` | 1.2 / 1.1 | 6.8 / 4.2 | 12 / 12 | 35 / 34 | 170 / 170 |

### Data selections and frequency support

| Run | Usable duration [h] | Selection | Lowest LPSD frequency [Hz] | Source plot |
|---|---:|---|---:|---|
| `16_1618` | 0.240 | Full clean record | 0.00232 | [PNG](plots/cancellation_search/20261216_1618_sysref_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `16_204107` | 11.838 | First 118.4 min section excluded | 4.69e-05 | [PNG](plots/cancellation_search/Baseline_20261216_204107_delay_only_baseline/delay_only_nulls_phase_asd_lpsd_trimmed.png) |
| `17_115913` | 6.098 | Five-minute sections at 11:59 and 13:49 CET excluded | 0.000128 | [PNG](plots/cancellation_search/Baseline_20261217_115913_delay_only_baseline/delay_only_nulls_phase_asd_lpsd_excluded_sections.png) |
| `17_1902` | 1.324 | First 5 min excluded | 0.00042 | [PNG](plots/cancellation_search/20261217_1902_sysref_baseline/delay_only_nulls_phase_asd_lpsd_trimmed.png) |
| `17_2047` | 0.328 | First 5 min excluded | 0.00169 | [PNG](plots/cancellation_search/20261217_2047_sysref_baseline/delay_only_nulls_phase_asd_lpsd_trimmed.png) |
| `17_2124` | 11.753 | Full clean record | 4.73e-05 | [PNG](plots/cancellation_search/20261217_2124_sysref_baseline/delay_only_nulls_phase_asd_lpsd.png) |

The same exclusions are used for PT and SYSREF within a run, including affected delayed histories. Gaps are not concatenated.
These are readings from each run’s own LPSD spectrum, not a comparison with identical spectral resolution across all runs. Window lengths and averaging counts vary with recording duration.
At 1 Hz, the nominal 7 s (1-D) transfer has a zero. The reported value can depend strongly on dip depth, spectral bandwidth and interpolation; it is not a broadband noise-floor estimate.
For the two long records, 0.0001 Hz is represented by only a few cycles and spectral averages. For 17_115913, the excluded internal section limits the longest continuous interval, so 0.0001 Hz remains unsupported despite six hours of usable data.
17_2124 retains the electrical source, splitter and MIM setup from 17_2047; only the PLL bandwidth changed from 100 kHz to 10 kHz (confirmed by the user).
<!-- END BASELINE ASD TABLE -->
