# Baseline measurements and residual-shape investigation

Report date: 19 December 2026. All acquisition times are Europe/Berlin local time.
This report covers 29 recovered recordings from December 14–19, plus the old baseline CSV. It uses fresh saved spectra and preserved headers; it does not change or reprocess clean recordings.

## Findings supported by the measurements

- New routing clarification: the delayed carrier, USB and PT share one physical SMA/ADC before digital splitting, at 400 mVpp range. The range constrains the composite waveform, not each tone separately. Shared-front-end nonlinearity/clipping is now a concrete hypothesis to test; individual tone levels do not establish headroom. It is not yet a confirmed root cause.
- The strongest timing clue is in the complex cross spectrum: the correlated carrier−USB residual leads the carrier/delayed-raw residual by almost exactly 7 s and has the opposite sign. This survives either conditional sideband PT model. The observed relation constrains where a common contribution can enter relative to the programmed delay; it is not just similar ASD shapes.
- The latest roughly 20-hour run has a broad low-frequency shelf, a shoulder/roll-off around 0.1 Hz, a further sharp reduction around 0.7–2 Hz, then a different higher-frequency floor. The two corrected nulls share this profile to a substantial degree.
- Carrier−USB is approximately 3.7–4 times larger in ASD than carrier−delayed-raw over much of 0.003–0.8 Hz. Cross-spectral coherence is moderate, about 0.55–0.6 over much of 0.02–1 Hz: there is correlated content, but not one perfectly common noise term.
- A simple white additive readout floor cannot explain the entire coloured shelf/roll-off. Weak USB amplitude can still raise the high-frequency floor. The broad knee suggests a source or coupling shaped by a frequency response, whose location is not yet identified.
- The latest curve does not show the strong regular 7 s comb characteristic of some earlier reference-corrected spectra. A single delayed-reference-noise explanation is therefore incomplete for the whole latest residual.
- The noon December 17 run remained quiet in 1–10 Hz until its end at 18:15. The large high-frequency excess is present in the 19:02, 20:47 and 21:24 recordings. Source swap and PLL-bandwidth change did not remove it.
- Rack placement is not isolated as the cause: the December 17 morning run was already back in the rack yet retained low noise. The later user-reported improvement after another rack removal is useful evidence, but cable routing, grounding and thermal conditions need separating.
- Baseline_Temp is a separate setup in another room; its lower noise is not evidence that the original setup recovered. The old topology-change claim is unconfirmed because the user reported improper programming.

## Definitions and numerical conventions

The raw-carrier null is N_X=C−D(R)−(fC/fX)X+(fR/fX)D(X), with D(x)=x(t−τ). PT and SYSREF use their actual measured RF frequencies. Phases are cycles; all ASD table entries below are **µcycles/√Hz**.
For the latest 27 MHz carrier and 37 MHz USB, the signed coefficient (fC−fUSB)/fPT is −0.2439116074. Board-derived modulation uses C−USB−((fC−fUSB)/fPT)PT; measuring-PM-derived modulation uses C−USB−((fC−fUSB)/fPT)(PT−D(PT)). Both remain conditional because the modulation source is unconfirmed.
Each target value is log-log interpolated inside its saved spectrum only, rounded to two significant figures. An em dash means insufficient Fourier-frequency support; no extrapolation. LPSD is used when fresh, otherwise the preserved Welch curve. Different durations/windows/averaging counts mean these point values are descriptive, not a controlled common-resolution comparison.
**1 Hz and 10 Hz are nominal delay-transfer zeros for 7 s and 1 s delays.** Readings there can depend strongly on spectral resolution and noise filling the dips. The CSV also provides 0.93 Hz and 3 Hz to aid interpretation; those are not universally off-dip for every delay. Use the matched band-RMS comparisons below for the strongest change claims.
The old baseline is kept in its original phase units, with no RF-frequency rescaling; its exact original acquisition and spectral settings are not encoded in the CSV.

## What changed in each baseline test

| Run | Start CET | PM / PLL [kHz] / delay [s] | Recorded change, user context and limits |
|---|---|---|---|
| `14_110` | 2026-12-14 11:03:36 | 3 PM instances / MIM / 10 / 7 | Carrier/38 MHz USB/raw-PD series, with an enabled 11 MHz modulation output. Source type not explicit in headers. Original exports absent; clean data and embedded headers survive. |
| `14_123` | 2026-12-14 12:37:30 | 3 PM instances / MIM / 10 / 7 | Same recorded channel layout and 10 kHz PLL settings as 14_110; short repeat. No physical change documented. |
| `14_133329` | 2026-12-14 13:33:31 | 1 standalone PM / 100 / 7 | Separate standalone comparison: raw/delayed carrier/PT; outputs off. The source type and exact physical board are not identified in these headers. |
| `14_134520` | 2026-12-14 13:45:22 | 1 standalone PM / 100 / 7 | Header says "using the other topology bitstream", but user clarified on December 18 that programming was improper, so an actual topology change is unconfirmed; no effect was remembered. User previously reported different physical board/location in the comparison; hardware IDs are not recorded. |
| `14_141` | 2026-12-14 14:17:19 | 3 PM instances / MIM / 100 / 7 | Three-instance USB/raw series returns with 100 kHz PLL bandwidth instead of the earlier 10 kHz. Overlaps the standalone comparison in wall-clock time; do not assume one sequential bench. Data cut before a cable-disconnection interruption (user confirmed disconnecting cables). |
| `14_184103` | 2026-12-14 18:41:05 | 2 PM instances / MIM / 100 / 7 | Two PM instances replace the three-instance USB layout; no USB recorded. Enabled source changes to 27 MHz/800 mVpp. Source identity/routing beyond the header is not fully documented. |
| `15_2007` | 2026-12-15 20:07:55 | 3 PM instances / MIM / 100 / 7 | Third PM added for 10 MHz SYSREF; PT remains about 12 MHz. Enabled 27 MHz output is 300 mVpp. Physical source, splitter and board location not explicit in headers. |
| `16_104` | 2026-12-16 10:47:32 | 3 PM instances / MIM / 100 / 7 | Same recorded frequencies, source-output settings and PLL as 15_2007, but delayed-carrier and PT magnitudes are about 10x lower; raw and SYSREF levels remain similar. Cause of the level change is unrecorded. |
| `16_122` | 2026-12-16 12:27:46 | 3 PM instances / MIM / 100 / 7 | Delayed-carrier/PT magnitudes restored by about 10x relative to 16_104. Same exported PLL and frequencies. This precedes the reported move from internal to external hardware splitting. |
| `16_142` | 2026-12-16 14:26:33 | 3 PM instances / MIM / 100 / 7 | User: electrical Moku 27 MHz signal split in hardware, one branch raw and one to delay board; previously split internally. PT off, two 10 MHz SYSREF readouts. User confirmed direct Rb clock reference and that the measured 10 MHz comes from board SYSREF, not directly from Rb. |
| `16_144` | 2026-12-16 14:46:24 | 3 PM instances / MIM (archived diagnostics) / not preserved / 7 | Recovered archived diagnostic only: optical input replaces electrical input; raw magnitude about 34 mV. User confirmed same direct Rb clock reference as 16_142, recorded board SYSREF, and PT off. Clean/native files absent; PLL/physical frontends cannot be recovered from this archived report. |
| `16_154` | 2026-12-16 15:43:58 | 3 PM instances / MIM / 100 / 7 | User increased optical beat amplitude: raw magnitude about 170 mV versus 34 mV in 16_144. Two 10 MHz SYSREF readouts remain; no actual PT despite stale PT label. |
| `16_161` | 2026-12-16 16:12:08 | 3 PM instances / MIM / 100 / 7 | Same optical-series levels; both reference readouts are still SYSREF. Their recorded median frequency is about 9,999,992.104 Hz, not exactly 10 MHz. No other physical change is documented. |
| `16_1618` | 2026-12-16 16:18:26 | 3 PM instances / MIM / 100 / 7 | Separate PT restored at about 12 MHz; SYSREF about 10 MHz. Other recorded settings/levels similar. Source type and board location not explicit in this header; optical continuity from the preceding series is plausible but unconfirmed. |
| `16_164` | 2026-12-16 16:49:14 | 3 PM instances / MIM / 100 / 7 | SYSREF magnitude increased from about 46.8 to 60.2 mV. Matches the user report of increasing SYSREF to its 30% setting; output percentage itself is not recorded in PM headers. |
| `16_170` | 2026-12-16 17:07:24 | 3 PM instances / MIM / 100 / 7 | PT changes from about 12 MHz to 40.998 MHz. SYSREF remains 10 MHz. Delay still 7 s. |
| `16_171` | 2026-12-16 17:14:03 | 3 PM instances / MIM / 100 / 1 | User changed delay from 7 s to 1 s; saved metadata and prior physical ranging agree. Reference frequencies and recorded levels otherwise similar. |
| `16_173` | 2026-12-16 17:32:26 | 3 PM instances / MIM / 100 / 1 | Still 1 s delay. Raw magnitude about 178 mV versus 171 mV previously. User recalls working in the lab around this period and probably moving the DL board onto the table, but cannot date the move; location during this recording is unknown. |
| `16_204107` | 2026-12-16 20:41:10 | 1 standalone PM / 10 / 7 | Standalone four-input PM replaces three MIM instances; PLL 100 to 10 kHz; delay back to 7 s. Electrical source is Moku output 3 at 27 MHz/500 mVpp. SYSREF changes 10 to 41.096 MHz; PT stays 40.998 MHz. User: delay board on optical table, Moku in rack; hardware splitters on both sides. |
| `17_115913` | 2026-12-17 11:59:15 | 1 standalone PM / 10 / 7 | Delay board moved back into rack (header); exported PM/source/frontends match 16_204107 and recorded levels are nearly unchanged. Another Moku:Pro powered on around 14:00 CET during this run (user). |
| `17_1902` | 2026-12-17 19:02:20 | 3 PM instances / MIM / 100 / 7 | User: optical input, three PM instances in MIM, different carrier splitter. PLL back to 100 kHz. Header mentions Moku Pol on and a physical splitter on SYSREF for attenuation; exact timing of these changes is not established. PT-off/LSB comments are stale: measured references are 40.998/41.096 MHz. Rack location presumed retained; global input settings not exported. |
| `17_2047` | 2026-12-17 20:47:51 | 3 PM instances / MIM / 100 / 7 | User electrical source-swap comparison; splitter/MIM retained. PM3 output A newly enabled at 27 MHz/240 mVpp. Raw magnitude falls from about 191 to 63 mV. PM1 27 MHz/300 mVpp output remains enabled. |
| `17_2124` | 2026-12-17 21:24:22 | 3 PM instances / MIM / 10 / 7 | User confirmed only PLL bandwidth changed from 100 to 10 kHz relative to 17_2047; source/splitter/routing retained. Overnight run, approximately 11.75 h. |
| `18_093539` | 2026-12-18 09:35:40 | 1 standalone PM / 10 / 7 | User migrated to standalone PM. Input 1 off; 2 raw, 3 delayed carrier, 4 SYSREF; PT omitted. 10 kHz PLL retained. Source now output 3 at 500 mVpp; raw magnitude about 133 mV rather than 63 mV. Header: DL in rack, "Moku Pola is off". Identity relative to the additional Moku and switch-off time remain unknown. |
| `18_115604` | 2026-12-18 11:56:07 | 1 standalone PM / 10 / 7 | Same standalone raw/delayed/SYSREF layout as 18_093539. Header says starting with palisede.bit rather than the topology version, PT enabled but not measured; hardware programming/state not independently verified. |
| `18_120701` | 2026-12-18 12:07:04 | 1 standalone PM / 10 / 7 | Continuation/repeat of the 18_115604 standalone raw/delayed/SYSREF layout and header-described bitstream. PT enabled but not measured. No additional deliberate change documented. |
| `18_121525` | 2026-12-18 12:15:26 | 1 standalone PM / 100 / 7 | User: separate comparison setup in another room, not recovery of the original setup. Header: delayed carrier/PT/raw carrier on inputs 1/2/4, radiator nearby; 100 kHz PLL, output 1 at 27 MHz/250 mVpp. Do not assign original-setup location or firmware history to this recording. |
| `18_174404` | 2026-12-18 17:44:07 | 1 standalone PM / 10 / 7 | Standalone raw/delayed/SYSREF comparison, 10 kHz PLL, no PT measured. Physical changes not independently documented in this header; do not infer rack movement time from the later user statement. |
| `18_2158` | 2026-12-18 21:58:19 | 3 PM instances / MIM / 100 / 7 | Latest roughly 20 h three-PM run: delayed 27 MHz carrier, 37 MHz USB and 40.998459 MHz PT share one physical SMA/ADC before digital splitting (user); shared input range 400 mVpp. Raw 27 MHz carrier is also recorded; PLL 100 kHz. User suspects summed-waveform clipping; not confirmed by an RF waveform/range comparison. User reports DL removal from rack before proceeding, exact move time unknown. Modulation-clock provenance unconfirmed; two conditional USB/PT models retained. Source type not explicit in headers. Separate from Baseline_Temp in another room. |

Exact enabled outputs, input settings, RF levels and preserved headers are in [baseline_run_history.md](baseline_run_history.md). Undocumented fields are not inferred from neighbouring runs.

## Old baseline reference

| Run | Correction | 10 Hz | 1 Hz | 0.1 Hz | 0.01 Hz | 0.001 Hz | 0.0001 Hz |
|---|---|---:|---:|---:|---:|---:|---:|
| `old_baseline` | stored phase ASD | 0.12 | 0.35 | 1.3 | 4.7 | 25 | — |

## Full-record carrier/delayed-carrier null ASDs

| Run | Correction | 10 Hz | 1 Hz | 0.1 Hz | 0.01 Hz | 0.001 Hz | 0.0001 Hz |
|---|---|---:|---:|---:|---:|---:|---:|
| `14_110` | PT | 1.9 | 42 | 1e+02 | 74 | 1.3e+02 | — |
| `14_123` | PT | 1.7 | 39 | 1.4e+02 | 83 | — | — |
| `14_133329` | PT | 0.32 | 0.63 | 2.6 | — | — | — |
| `14_134520` | PT | 0.34 | 0.8 | 2.9 | 5.3 | 17 | — |
| `14_141` | PT | 2.5 | 78 | 1.3e+02 | 1.4e+02 | 3e+02 | — |
| `14_184103` | PT | 1 | 0.8 | 4.6 | 17 | 72 | — |
| `15_2007` | PT | 0.76 | 2.5 | 5.9 | 15 | 98 | 2.5e+02 |
| `15_2007` | SYSREF | 0.68 | 2.5 | 4.1 | 11 | 98 | 2.5e+02 |
| `16_104` | PT | 2.6 | 2.1 | 2.2 | 15 | — | — |
| `16_104` | SYSREF | 0.71 | 2.1 | 6.8 | 22 | — | — |
| `16_122` | PT | 0.72 | 2.5 | 7.3 | 8.1 | 66 | — |
| `16_122` | SYSREF | 0.66 | 2.5 | 4.8 | 9.9 | 65 | — |
| `16_142` | SYSREF | 0.62 | 0.44 | 7.6 | 8.1 | — | — |
| `16_144` | SYSREF | 0.83 | 1.1 | 5.9 | 6.7 | — | — |
| `16_154` | SYSREF | 0.82 | 0.79 | 5 | 8.3 | — | — |
| `16_161` | SYSREF | 1.1 | 0.4 | 5.2 | 6 | — | — |
| `16_1618` | PT | 0.64 | 1.1 | 5.3 | 7.3 | — | — |
| `16_1618` | SYSREF | 0.82 | 1.5 | 7.5 | 11 | — | — |
| `16_164` | PT | 0.64 | 1.2 | 4.9 | 4.8 | — | — |
| `16_164` | SYSREF | 0.54 | 1.2 | 4.1 | 5.2 | — | — |
| `16_170` | PT | 0.75 | 1.1 | 10 | 17 | — | — |
| `16_170` | SYSREF | 0.66 | 1.3 | 9.2 | 17 | — | — |
| `16_171` | PT | 0.44 | 1.2 | 3.8 | 8.3 | — | — |
| `16_171` | SYSREF | 0.42 | 1.2 | 2.6 | 8.1 | — | — |
| `16_173` | PT | 0.42 | 1.3 | 3.8 | 9.8 | 34 | — |
| `16_173` | SYSREF | 0.43 | 1.3 | 5.6 | 9.6 | 33 | — |
| `16_204107` | PT | 0.19 | 0.29 | 2 | 8.5 | 78 | 1.1e+02 |
| `16_204107` | SYSREF | 0.19 | 0.33 | 2.5 | 9.3 | 78 | 1.1e+02 |
| `17_115913` | PT | 0.19 | 0.28 | 1.2 | 10 | 54 | 7.5e+02 |
| `17_115913` | SYSREF | 0.19 | 0.31 | 2.2 | 12 | 55 | 7.5e+02 |
| `17_1902` | PT | 0.7 | 1.3 | 6.6 | 13 | 53 | — |
| `17_1902` | SYSREF | 0.47 | 1.3 | 5 | 12 | 52 | — |
| `17_2047` | PT | 0.67 | 1.3 | 6.8 | 11 | — | — |
| `17_2047` | SYSREF | 0.4 | 1.2 | 3.7 | 10 | — | — |
| `17_2124` | PT | 0.68 | 1.2 | 6.8 | 12 | 35 | 1.7e+02 |
| `17_2124` | SYSREF | 0.42 | 1.1 | 4.2 | 12 | 34 | 1.7e+02 |
| `18_093539` | SYSREF | 0.41 | 1.2 | 3.9 | 12 | 31 | — |
| `18_115604` | SYSREF | 0.5 | 1.3 | 3.1 | 9 | — | — |
| `18_120701` | SYSREF | 0.41 | 1.1 | 3.7 | 12 | 40 | — |
| `18_121525` | PT | 0.18 | 0.26 | 1 | 8.2 | 52 | — |
| `18_174404` | SYSREF | 0.41 | 1.1 | 3.2 | 9.3 | — | — |
| `18_2158` | PT | 0.54 | 2.5 | 16 | 15 | 2.5e+02 | 83 |

## Latest carrier/USB null ASDs: conditional clock models

| Run | Correction | 10 Hz | 1 Hz | 0.1 Hz | 0.01 Hz | 0.001 Hz | 0.0001 Hz |
|---|---|---:|---:|---:|---:|---:|---:|
| `18_2158` | USB/PT, board modulation (conditional) | 1.4 | 11 | 56 | 58 | 1.7e+03 | 3.8e+03 |
| `18_2158` | USB/PT, pm modulation (conditional) | 1.6 | 12 | 56 | 63 | 1.7e+03 | 3.7e+03 |

## Previously selected quieter intervals

| Run | Correction | 10 Hz | 1 Hz | 0.1 Hz | 0.01 Hz | 0.001 Hz | 0.0001 Hz |
|---|---|---:|---:|---:|---:|---:|---:|
| `16_1618` | PT | 0.64 | 1.1 | 5.3 | 7.3 | — | — |
| `16_1618` | SYSREF | 0.82 | 1.5 | 7.5 | 11 | — | — |
| `16_204107` | PT | 0.19 | 0.26 | 1.2 | 6.6 | 24 | 93 |
| `16_204107` | SYSREF | 0.18 | 0.3 | 2.1 | 7.8 | 24 | 93 |
| `17_115913` | PT | 0.19 | 0.27 | 0.97 | 6.9 | 45 | — |
| `17_115913` | SYSREF | 0.19 | 0.3 | 2 | 10 | 47 | — |
| `17_1902` | PT | 0.71 | 1.3 | 6.4 | 15 | 52 | — |
| `17_1902` | SYSREF | 0.47 | 1.3 | 4.7 | 13 | 51 | — |
| `17_2047` | PT | 0.66 | 1.4 | 6 | 12 | — | — |
| `17_2047` | SYSREF | 0.41 | 1.3 | 3.5 | 11 | — | — |
| `17_2124` | PT | 0.68 | 1.2 | 6.8 | 12 | 35 | 1.7e+02 |
| `17_2124` | SYSREF | 0.42 | 1.1 | 4.2 | 12 | 34 | 1.7e+02 |

These selected intervals retain the historical exclusions listed in [measurement_notes.md](measurement_notes.md). They are separate from the full-record table. Omitted stale/missing selections: none.

## Matched comparisons that most strongly constrain explanations

The following are previously computed common-window results, not differences of the point-ASD table. RMS units are µcycles.

| Comparison | Matched result | Interpretation |
|---|---|---|
| Table late → back in rack, Dec 17 morning | 0.02–1 Hz PT 0.720 → 0.625; SYSREF 1.215 → 1.211 | Moving back into rack did not immediately restore high noise. 28.40 min selections, 128 s windows. |
| Noon-run late → 19:02 → 20:47 | 1–10 Hz PT 0.637 → 3.020 → 3.002; SYSREF 0.840 → 1.918 → 1.893 | Large evening excess; optical/electrical source swap leaves it essentially unchanged. 19.67 min selections, 128 s windows. |
| Carrier-free PT/SYSREF disagreement, same selections | 1–10 Hz 0.877 → 3.981 → 3.969 | Carrier-only additive noise with unchanged reference behaviour cannot explain the entire change. |
| Full noon split 12:19–13:40 / 13:40–18:15 | 1–10 Hz PT 0.630 / 0.641; SYSREF 0.819 / 0.840 | Same high-frequency level in both sections. Later low-frequency excess includes the 13:49 disturbance. |
| Full 19:02 / 20:47 / 21:24 | 1–10 Hz PT 3.047 / 3.001 / 3.040; SYSREF 1.931 / 1.890 / 1.902 | Overnight 10 kHz PLL run retains the evening excess. Full intervals, fixed 128 s windows; durations unequal. |
| MIM late → standalone, Dec 18 | 1–10 Hz SYSREF 1.905 → 1.866 | Returning to one PM does not restore the old low floor. Matched 5.56 min, 64 s windows. |

Sources: [board-location comparison](board_location_comparison.md), [noon/evening comparison](dec17_noon_split_comparison.md), and the matched plots linked from [measurement notes](measurement_notes.md).

## What the distinctive shape does and does not imply

### Shape similarity and measured correlation

| Band [Hz] | Median USB/raw-null ASD ratio | Interquartile range |
|---|---:|---|
| 0.003–0.03 | 3.68 | 3.47–3.84 |
| 0.03–0.3 | 3.78 | 3.63–3.88 |
| 0.3–0.8 | 3.99 | 3.91–4.06 |
| 3–10 | 2.65 | 2.61–2.68 |

These are direct ratios of saved ASDs, not fitted/subtracted noise coefficients. Coherence below uses fresh common 128 s Hann windows on the full-rate phases, approximately 50% overlap and linear per-window detrending.

| Band [Hz] | Median coherence, board-modulation model | Power-weighted coherence | Cross-spectral transfer magnitude |
|---|---:|---:|---:|
| 0.02–0.1 Hz | 0.552 | 0.559 | 2.75 |
| 0.1–0.5 Hz | 0.566 | 0.575 | 3.00 |
| 0.5–1 Hz | 0.567 | 0.575 | 3.03 |
| 1–3 Hz | 0.594 | 0.553 | 2.48 |
| 3–10 Hz | 0.482 | 0.499 | 1.81 |

**Shared terms matter:** both nulls contain the same carrier and PT contributions by construction. Coherence cannot independently identify the laser, board clock, reference readout or electronics as the source. Moderate coherence also leaves significant content outside a single coherent relation.

### The 7 s, opposite-sign cross-phase relation

With Sxy=conj(X)Y, the measured transfer G=S_raw,SB/S_raw,raw has phase approximately +2πf(7 s)−π. Thus the coherent component behaves like N_SB(t) related to −N_raw(t+7 s), or equivalently N_raw(t) related to −N_SB(t−7 s). This states a relation between components of the nulls, not an exact equality of the complete noisy time streams.

| Band [Hz] | SB lead from phase slope, board model [s] | PM model [s] |
|---|---:|---:|
| 0.1–0.5 Hz | 7.004 | 6.981 |
| 0.5–1 Hz | 6.994 | 6.992 |
| 1–3 Hz | 6.999 | 7.000 |

These are diagnostic cross-phase slopes, not precision ranging estimates or fitted noise subtraction. No acquisition sync, programmed delay, or gain is changed.
A common contribution η entering N_SB as +aη(t) and N_raw as −bη(t−τ) would produce exactly this phase relation. By contrast, a single additive carrier-output error entering both at the same time would not produce a 7 s phase slope. An isolated PT readout error enters the two models with different 1−D factors and also does not generically produce this simple phase relation over a broad band. Mixed and correlated clock/readout terms remain possible. The three output tones are now confirmed to share one physical SMA/ADC; the modulation source and full upstream routing are still needed to identify which physical η applies.
The phase relation therefore shifts priority toward noise shared by the undelayed input/readout or modulation chain and appearing at different delay positions, rather than independent fibre motion or a same-time carrier-output error alone.

### Delay-comb check

A reference error entering as e(t)−e(t−τ) has ASD transfer 2|sin(πfτ)|; for 7 s, zeros occur at 0.142857, 0.285714, 0.428571 Hz, etc. A 1+D term has half-integer zeros, the first at 0.071429 Hz. Those are different from one broad shelf followed by a knee near 1 Hz.
A single roll-off near 1 Hz is not enough to identify a 7 s delay: 1 Hz happens to be the seventh 1−D zero, but neighbouring regularly spaced zeros should also be checked. Additive noise, window resolution and correlations can fill dips; lack of deep dips does not rule out a delayed contribution.
For the latest record, Nyquist is 74.5058 Hz and the native sample rate is 149.0116 Sa/s. A broad knee near 1 Hz is therefore not the exported Nyquist boundary. Whole-record linear detrending and multi-minute/hour spectral windows also do not naturally create that fixed 1 Hz corner. A physical control response, coloured input noise, or an unmodelled signal-processing stage remains plausible; its location needs measurement.

### Time dependence

The initial 27-minute export showed strong improvement during the first 15 minutes. The current roughly 20-hour section spectra still show a residual in every two-hour section; initial settling alone cannot explain the full run. Earlier `_trimmed` plots made from the short export have stale source signatures and are not used here as long-run trimmed results.

### Slow phase oscillations and their envelope

Anti-alias-filtered carrier/delayed-raw phase retains strong components at 0.530 and 0.433 mHz, periods 31.4 and 38.5 min. Beating between them would give an approximately 171 min (2.8 h) envelope. This can resemble amplitude modulation without proving one oscillator's amplitude is changing.
The uncorrected carrier-minus-delayed-raw phase correlates with PT amplitude at r=0.968 after bandpassing both to 0.2–2 mHz and excluding two hours at each edge. Phase/amplitude coherence is 0.990 near 31 min and 0.987 near 39 min. The pattern is already present before PT correction; the correction did not create it.
In the same band, phase/raw-input-amplitude correlation is only about 0.05; phase/delayed-output-amplitude correlation is about 0.51. A shared disturbance in the board/reference/output or measurement electronics is therefore more directly indicated than the raw optical amplitude alone. Correlation does not distinguish direct AM-to-PM conversion from a common temperature, supply or gain disturbance.
Temperature/airflow or thermostat cycling is a reasonable environmental hypothesis at these periods. Log room/board/Moku temperatures and airflow-related state, then compare phase and temperature coherence including thermal lag; keep wiring fixed. No environmental sensor record currently identifies the cause.
[Filtered phase and amplitude inspection](plots/cancellation_search/20261218_2158_three_pm_baseline/carrier_null_phase_inspection.png)

### Most discriminating next checks

0. Inspect the complete multitone input waveform and compare a short 4 Vpp-range recording with unchanged signals/wiring. Carrier, USB and PT share the 400 mVpp analogue range; digital splitting happens after that front end. This tests overrange/nonlinearity without raising optical or USB power. The larger range also changes sensitivity, so judge the cyclic feature separately from the white floor.
1. Inject a known small common phase modulation and measure each path’s complex response at, for example, 0.03, 0.1, 0.3, 0.7, 1, 2 and 5 Hz. Test whether the shared shelf/knee follows the source or a transfer function, without fitting it out of the noise.
2. Measure the actual 10 MHz EOM drive relative to PT/SYSREF and confirm its source. Compare carrier−USB before and after the board.
3. Change only USB signal level. Its logged amplitude is about 17 mV versus 147 mV carrier, an 8.5x difference; equal additive voltage noise predicts inverse-amplitude phase-noise scaling. This mainly tests the floor, not automatically the whole coloured shelf.
4. Repeat PT/SYSREF simultaneously and duplicate references on independent physical inputs. Separate reference-readout errors from differences already present upstream of a digital split.
5. Hold wiring fixed while logging temperature and switching unused RF sources one at a time. Rack movement changes several couplings and is not by itself a thermal or EMI diagnosis.

Thermal and optical-power dependence of EOM sideband phase is documented in [Barke et al.](https://link.springer.com/article/10.1007/s00340-009-3682-x). Amplitude-to-phase conversion is an established mechanism ([NIST](https://www.nist.gov/publications/characterization-power-phase-conversion-high-speed-p-i-n-photodiodes)); neither source supplies a calibrated coefficient for this particular setup.

## Quantitative USB amplitude/phase check and shared-input headroom

Pure low-frequency RF amplitude modulation does not inherently change phase in an ideal quadrature detector. A real conversion coefficient alpha_A=d(phi_rad)/d ln(A) predicts phase ASD in cycles/√Hz as |alpha_A| times fractional RF-amplitude ASD divided by 2π. This is not a universal coefficient and must not be copied from optical-power or GHz photodiode measurements.
Matched spectra give observational coupling magnitudes about 0.31–0.38 rad per unit fractional USB RF amplitude at the 31/39-minute components. Their relative signs differ, so one constant instantaneous conversion coefficient does not explain both. A shared disturbance affecting amplitude and phase through separate transfer functions remains possible.
Near 0.1 Hz, the amplitude-coherent carrier−USB phase ASD is about 7 µcycles/√Hz versus about 62 µcycles/√Hz total (128 s common-window estimate). Only about 1.3% of power is coherent with USB amplitude there. This is a statistical association, not proof that AM drives that phase noise.
With logged tone magnitudes approximately 147, 71 and 17 mV, interpreting them as peak voltages would allow a composite upper envelope around 470 mVpp. I/Q calibration conventions and relative RF phases prevent confirming clipping from these logs alone. The shared 400 mVpp setting, user suspicion and waveform/range test should be recorded separately from an established diagnosis. Static clipping also does not by itself identify the external/internal driver of the 31–39 minute cycles.
[Detailed coupling calculation](plots/cancellation_search/20261218_2158_three_pm_baseline/usb_amplitude_phase_coupling.md) · [Diagnostic plot](plots/cancellation_search/20261218_2158_three_pm_baseline/usb_amplitude_phase_coupling.png)

## Spectral provenance and reproducibility

| Run | Usable duration [h] | Saved estimator | Source |
|---|---:|---|---|
| `14_110` | 1.513 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261214_110_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `14_123` | 0.060 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261214_123_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `14_133329` | 0.049 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/comparison_20261214_133329_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `14_134520` | 1.999 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/comparison_20261214_134520_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `14_141` | 4.131 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261214_141_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `14_184103` | 0.608 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261214_184103_two_pm_baseline/delay_only_nulls_phase_asd.png) |
| `15_2007` | 13.401 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261215_2007_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_104` | 0.078 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261216_104_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_122` | 0.821 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261216_122_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_142` | 0.233 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261216_142_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_144` | 0.095 | Archived Welch, 128 s | [PNG](plots/cancellation_search/20261216_142_sysref_baseline/splitter_vs_optical_SYSREF_phase_asd.png) |
| `16_154` | 0.216 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261216_154_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_161` | 0.059 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261216_161_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_1618` | 0.240 | LPSD | [PNG](plots/cancellation_search/20261216_1618_sysref_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `16_164` | 0.268 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261216_164_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_170` | 0.089 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261216_170_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_171` | 0.197 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261216_171_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_173` | 0.557 | Welch (log-averaged display PSD) | [PNG](plots/cancellation_search/20261216_173_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_204107` | 13.815 | LPSD | [PNG](plots/cancellation_search/Baseline_20261216_204107_delay_only_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `17_115913` | 6.269 | LPSD | [PNG](plots/cancellation_search/Baseline_20261217_115913_delay_only_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `17_1902` | 1.408 | LPSD | [PNG](plots/cancellation_search/20261217_1902_sysref_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `17_2047` | 0.411 | LPSD | [PNG](plots/cancellation_search/20261217_2047_sysref_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `17_2124` | 11.753 | LPSD | [PNG](plots/cancellation_search/20261217_2124_sysref_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `18_093539` | 2.286 | LPSD | [PNG](plots/cancellation_search/Baseline_20261218_093539_delay_only_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `18_115604` | 0.060 | LPSD | [PNG](plots/cancellation_search/Baseline_20261218_115604_delay_only_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `18_120701` | 4.027 | LPSD | [PNG](plots/cancellation_search/Baseline_20261218_120701_delay_only_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `18_121525` | 3.788 | LPSD | [PNG](plots/cancellation_search/Baseline_Temp_20261218_121525_delay_only_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `18_174404` | 0.232 | LPSD | [PNG](plots/cancellation_search/Baseline_20261218_174404_delay_only_baseline/delay_only_nulls_phase_asd_lpsd.png) |
| `18_2158` | 19.902 | LPSD | [PNG](plots/cancellation_search/20261218_2158_three_pm_baseline/delay_only_nulls_phase_asd_lpsd.png) |

[Historical comparison plot](baseline_test_comparison_phase_asd.png)
[Long-run shape and coherence diagnostic](plots/cancellation_search/20261218_2158_three_pm_baseline/long_run_residual_shape_diagnostics.png)
[Machine-readable ASD table](baseline_asd_levels.csv)

The CSV includes exact unrounded point readings, estimator, selection, frequency support, source plot and archive signature. Archived 16_144 is explicitly marked unrecoverable as a waveform. No stale spectrum is silently mixed with current data.

```powershell
python -X utf8 michelson/audit_baseline_history.py
python -X utf8 michelson/diagnose_long_baseline_shape.py
python -X utf8 michelson/build_baseline_comparison_report.py
```
