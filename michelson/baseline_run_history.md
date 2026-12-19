# Baseline setup history, December 14–19, 2026

Reconstructed 29 recordings: 28 preserved clean archives and 1 archived-only recording. Times are Europe/Berlin local time.
Sources: original/embedded acquisition headers, clean-archive metadata, saved spectral reports, and explicitly identified user statements from the session.
Physical source, splitter, board identity, firmware and location are marked unknown where not recorded. An enabled generator output alone is not proof that it supplied the measured carrier.
The December 14 comparison and current-baseline recordings overlap in time. Chronological rows compare configurations; they are not necessarily consecutive changes to one physical bench.

## Chronological configuration table

Reference frequencies below are actual measured values from saved metadata, in MHz. Short run IDs link to full evidence below.

| Run / folder | Retained start CET | Minutes | PM configuration | PLL [kHz] | Delay [s] | References: R1 / SYSREF [MHz] | Recorded difference or context |
|---|---|---:|---|---|---:|---|---|
| [14_110](#20261214_110_delay_only_baseline) | 14 Dec 11:03:36 | 90.79 | 3 PM instances / MIM | 10 | 7 | PT 11.99913 | Carrier/38 MHz USB/raw-PD series, with an enabled 11 MHz modulation output. Source type not explicit in headers. Original exports absent; clean data and embedded headers survive. |
| [14_123](#20261214_123_delay_only_baseline) | 14 Dec 12:37:30 | 3.58 | 3 PM instances / MIM | 10 | 7 | PT 11.99913 | Same recorded channel layout and 10 kHz PLL settings as 14_110; short repeat. No physical change documented. |
| [14_133329](#comparison_20261214_133329_delay_only_baseline) | 14 Dec 13:33:31 | 2.95 | 1 standalone PM | 100 | 7 | PT 11.99913 | Separate standalone comparison: raw/delayed carrier/PT; outputs off. The source type and exact physical board are not identified in these headers. |
| [14_134520](#comparison_20261214_134520_delay_only_baseline) | 14 Dec 13:45:22 | 119.93 | 1 standalone PM | 100 | 7 | PT 11.99913 | Header says "using the other topology bitstream", but user clarified on December 18 that programming was improper, so an actual topology change is unconfirmed; no effect was remembered. User previously reported different physical board/location in the comparison; hardware IDs are not recorded. |
| [14_141](#20261214_141_delay_only_baseline) | 14 Dec 14:17:19 | 247.85 | 3 PM instances / MIM | 100 | 7 | PT 11.99913 | Three-instance USB/raw series returns with 100 kHz PLL bandwidth instead of the earlier 10 kHz. Overlaps the standalone comparison in wall-clock time; do not assume one sequential bench. Data cut before a cable-disconnection interruption (user confirmed disconnecting cables). |
| [14_184103](#20261214_184103_two_pm_baseline) | 14 Dec 18:41:05 | 36.50 | 2 PM instances / MIM | 100 | 7 | PT 11.99913 | Two PM instances replace the three-instance USB layout; no USB recorded. Enabled source changes to 27 MHz/800 mVpp. Source identity/routing beyond the header is not fully documented. |
| [15_2007](#20261215_2007_sysref_baseline) | 15 Dec 20:07:55 | 804.07 | 3 PM instances / MIM | 100 | 7 | PT 11.99913; SYSREF 10 | Third PM added for 10 MHz SYSREF; PT remains about 12 MHz. Enabled 27 MHz output is 300 mVpp. Physical source, splitter and board location not explicit in headers. |
| [16_104](#20261216_104_sysref_baseline) | 16 Dec 10:47:32 | 4.66 | 3 PM instances / MIM | 100 | 7 | PT 11.99913; SYSREF 10 | Same recorded frequencies, source-output settings and PLL as 15_2007, but delayed-carrier and PT magnitudes are about 10x lower; raw and SYSREF levels remain similar. Cause of the level change is unrecorded. |
| [16_122](#20261216_122_sysref_baseline) | 16 Dec 12:27:46 | 49.28 | 3 PM instances / MIM | 100 | 7 | PT 11.99913; SYSREF 10 | Delayed-carrier/PT magnitudes restored by about 10x relative to 16_104. Same exported PLL and frequencies. This precedes the reported move from internal to external hardware splitting. |
| [16_142](#20261216_142_sysref_baseline) | 16 Dec 14:26:33 | 14.01 | 3 PM instances / MIM | 100 | 7 | SYSREF 10 x2; PT off | User: electrical Moku 27 MHz signal split in hardware, one branch raw and one to delay board; previously split internally. PT off, two 10 MHz SYSREF readouts. User confirmed direct Rb clock reference and that the measured 10 MHz comes from board SYSREF, not directly from Rb. |
| [16_144](#20261216_144_sysref_baseline) | 16 Dec 14:46:24 | 5.71 | 3 PM instances / MIM (archived diagnostics) | not preserved | 7 | SYSREF 10 x2; PT off | Recovered archived diagnostic only: optical input replaces electrical input; raw magnitude about 34 mV. User confirmed same direct Rb clock reference as 16_142, recorded board SYSREF, and PT off. Clean/native files absent; PLL/physical frontends cannot be recovered from this archived report. |
| [16_154](#20261216_154_sysref_baseline) | 16 Dec 15:43:58 | 12.97 | 3 PM instances / MIM | 100 | 7 | SYSREF 10 x2; PT off | User increased optical beat amplitude: raw magnitude about 170 mV versus 34 mV in 16_144. Two 10 MHz SYSREF readouts remain; no actual PT despite stale PT label. |
| [16_161](#20261216_161_sysref_baseline) | 16 Dec 16:12:08 | 3.52 | 3 PM instances / MIM | 100 | 7 | SYSREF 9.999992 x2; PT off | Same optical-series levels; both reference readouts are still SYSREF. Their recorded median frequency is about 9,999,992.104 Hz, not exactly 10 MHz. No other physical change is documented. |
| [16_1618](#20261216_1618_sysref_baseline) | 16 Dec 16:18:26 | 14.50 | 3 PM instances / MIM | 100 | 7 | PT 11.99913; SYSREF 10 | Separate PT restored at about 12 MHz; SYSREF about 10 MHz. Other recorded settings/levels similar. Source type and board location not explicit in this header; optical continuity from the preceding series is plausible but unconfirmed. |
| [16_164](#20261216_164_sysref_baseline) | 16 Dec 16:49:14 | 16.05 | 3 PM instances / MIM | 100 | 7 | PT 11.99913; SYSREF 10 | SYSREF magnitude increased from about 46.8 to 60.2 mV. Matches the user report of increasing SYSREF to its 30% setting; output percentage itself is not recorded in PM headers. |
| [16_170](#20261216_170_sysref_baseline) | 16 Dec 17:07:24 | 5.32 | 3 PM instances / MIM | 100 | 7 | PT 40.998459; SYSREF 10 | PT changes from about 12 MHz to 40.998 MHz. SYSREF remains 10 MHz. Delay still 7 s. |
| [16_171](#20261216_171_sysref_baseline) | 16 Dec 17:14:03 | 11.83 | 3 PM instances / MIM | 100 | 1 | PT 40.998459; SYSREF 10 | User changed delay from 7 s to 1 s; saved metadata and prior physical ranging agree. Reference frequencies and recorded levels otherwise similar. |
| [16_173](#20261216_173_sysref_baseline) | 16 Dec 17:32:26 | 33.41 | 3 PM instances / MIM | 100 | 1 | PT 40.998459; SYSREF 10 | Still 1 s delay. Raw magnitude about 178 mV versus 171 mV previously. User recalls working in the lab around this period and probably moving the DL board onto the table, but cannot date the move; location during this recording is unknown. |
| [16_204107](#baseline_20261216_204107_delay_only_baseline) | 16 Dec 20:41:10 | 828.93 | 1 standalone PM | 10 | 7 | PT 40.998459; SYSREF 41.09589 | Standalone four-input PM replaces three MIM instances; PLL 100 to 10 kHz; delay back to 7 s. Electrical source is Moku output 3 at 27 MHz/500 mVpp. SYSREF changes 10 to 41.096 MHz; PT stays 40.998 MHz. User: delay board on optical table, Moku in rack; hardware splitters on both sides. |
| [17_115913](#baseline_20261217_115913_delay_only_baseline) | 17 Dec 11:59:15 | 376.25 | 1 standalone PM | 10 | 7 | PT 40.998459; SYSREF 41.09589 | Delay board moved back into rack (header); exported PM/source/frontends match 16_204107 and recorded levels are nearly unchanged. Another Moku:Pro powered on around 14:00 CET during this run (user). |
| [17_1902](#20261217_1902_sysref_baseline) | 17 Dec 19:02:20 | 84.57 | 3 PM instances / MIM | 100 | 7 | PT 40.998459; SYSREF 41.09589 | User: optical input, three PM instances in MIM, different carrier splitter. PLL back to 100 kHz. Header mentions Moku Pol on and a physical splitter on SYSREF for attenuation; exact timing of these changes is not established. PT-off/LSB comments are stale: measured references are 40.998/41.096 MHz. Rack location presumed retained; global input settings not exported. |
| [17_2047](#20261217_2047_sysref_baseline) | 17 Dec 20:47:51 | 24.79 | 3 PM instances / MIM | 100 | 7 | PT 40.998459; SYSREF 41.09589 | User electrical source-swap comparison; splitter/MIM retained. PM3 output A newly enabled at 27 MHz/240 mVpp. Raw magnitude falls from about 191 to 63 mV. PM1 27 MHz/300 mVpp output remains enabled. |
| [17_2124](#20261217_2124_sysref_baseline) | 17 Dec 21:24:22 | 705.31 | 3 PM instances / MIM | 10 | 7 | PT 40.998459; SYSREF 41.09589 | User confirmed only PLL bandwidth changed from 100 to 10 kHz relative to 17_2047; source/splitter/routing retained. Overnight run, approximately 11.75 h. |
| [18_093539](#baseline_20261218_093539_delay_only_baseline) | 18 Dec 09:35:40 | 137.30 | 1 standalone PM | 10 | 7 | SYSREF 41.09589 only | User migrated to standalone PM. Input 1 off; 2 raw, 3 delayed carrier, 4 SYSREF; PT omitted. 10 kHz PLL retained. Source now output 3 at 500 mVpp; raw magnitude about 133 mV rather than 63 mV. Header: DL in rack, "Moku Pola is off". Identity relative to the additional Moku and switch-off time remain unknown. |
| [18_115604](#baseline_20261218_115604_delay_only_baseline) | 18 Dec 11:56:07 | 3.69 | 1 standalone PM | 10 | 7 | SYSREF 41.09589 only | Same standalone raw/delayed/SYSREF layout as 18_093539. Header says starting with palisede.bit rather than the topology version, PT enabled but not measured; hardware programming/state not independently verified. |
| [18_120701](#baseline_20261218_120701_delay_only_baseline) | 18 Dec 12:07:04 | 241.75 | 1 standalone PM | 10 | 7 | SYSREF 41.09589 only | Continuation/repeat of the 18_115604 standalone raw/delayed/SYSREF layout and header-described bitstream. PT enabled but not measured. No additional deliberate change documented. |
| [18_121525](#baseline_temp_20261218_121525_delay_only_baseline) | 18 Dec 12:15:26 | 227.42 | 1 standalone PM | 100 | 7 | PT 40.998459 | User: separate comparison setup in another room, not recovery of the original setup. Header: delayed carrier/PT/raw carrier on inputs 1/2/4, radiator nearby; 100 kHz PLL, output 1 at 27 MHz/250 mVpp. Do not assign original-setup location or firmware history to this recording. |
| [18_174404](#baseline_20261218_174404_delay_only_baseline) | 18 Dec 17:44:07 | 14.04 | 1 standalone PM | 10 | 7 | SYSREF 41.09589 only | Standalone raw/delayed/SYSREF comparison, 10 kHz PLL, no PT measured. Physical changes not independently documented in this header; do not infer rack movement time from the later user statement. |
| [18_2158](#20261218_2158_three_pm_baseline) | 18 Dec 21:58:19 | 1194.22 | 3 PM instances / MIM | 100 | 7 | PT 40.998459 | Latest roughly 20 h three-PM run: delayed 27 MHz carrier, 37 MHz USB and 40.998459 MHz PT share one physical SMA/ADC before digital splitting (user); shared input range 400 mVpp. Raw 27 MHz carrier is also recorded; PLL 100 kHz. User suspects summed-waveform clipping; not confirmed by an RF waveform/range comparison. User reports DL removal from rack before proceeding, exact move time unknown. Modulation-clock provenance unconfirmed; two conditional USB/PT models retained. Source type not explicit in headers. Separate from Baseline_Temp in another room. |

## Recorded signal levels

Median magnitude sqrt(I²+Q²), volts. These are logged instrument values, not independently calibrated RF amplitudes. Mode/range/loading changes can affect their interpretation. R1 is the primary reference; in the SYSREF-only layout, R1 and SYSREF refer to the same measurement.

| Run | Raw carrier | Delayed carrier | Primary reference R1 | SYSREF | USB | Reference identity |
|---|---:|---:|---:|---:|---:|---|
| `14_110` | 0.24609 | 0.14584 | 0.073994 | — | 0.016272 | PT |
| `14_123` | 0.24609 | 0.14648 | 0.074662 | — | 0.018019 | PT |
| `14_133329` | 0.11117 | 0.14524 | 0.073253 | — | — | PT |
| `14_134520` | 0.11115 | 0.14475 | 0.073018 | — | — | PT |
| `14_141` | 0.24351 | 0.14582 | 0.073999 | — | 0.016342 | PT |
| `14_184103` | 0.078051 | 0.1476 | 0.075533 | — | — | PT |
| `15_2007` | 0.15 | 0.14767 | 0.075564 | 0.045091 | — | PT + SYSREF |
| `16_104` | 0.15 | 0.014298 | 0.0072509 | 0.047052 | — | PT + SYSREF |
| `16_122` | 0.15 | 0.14599 | 0.07503 | 0.047048 | — | PT + SYSREF |
| `16_142` | 0.082707 | 0.14538 | 0.046736 | 0.046736 | — | SYSREF measured twice; PT off |
| `16_144` | 0.034297 | 0.14597 | 0.046743 | 0.046743 | — | SYSREF measured twice; PT off |
| `16_154` | 0.17002 | 0.14604 | 0.046754 | 0.046754 | — | SYSREF measured twice; PT off |
| `16_161` | 0.17024 | 0.14602 | 0.04676 | 0.04676 | — | SYSREF measured twice; PT off |
| `16_1618` | 0.17032 | 0.14617 | 0.075109 | 0.046757 | — | PT + SYSREF |
| `16_164` | 0.17077 | 0.14617 | 0.075109 | 0.060188 | — | PT + SYSREF |
| `16_170` | 0.17073 | 0.14804 | 0.072823 | 0.060198 | — | PT + SYSREF |
| `16_171` | 0.17081 | 0.14802 | 0.072816 | 0.060191 | — | PT + SYSREF |
| `16_173` | 0.17839 | 0.14803 | 0.072819 | 0.060186 | — | PT + SYSREF |
| `16_204107` | 0.11638 | 0.068661 | 0.033565 | 0.19039 | — | PT + SYSREF |
| `17_115913` | 0.11634 | 0.068493 | 0.033458 | 0.18962 | — | PT + SYSREF |
| `17_1902` | 0.19051 | 0.14823 | 0.072823 | 0.19219 | — | PT + SYSREF |
| `17_2047` | 0.062937 | 0.14833 | 0.072861 | 0.19226 | — | PT + SYSREF |
| `17_2124` | 0.063037 | 0.14847 | 0.072919 | 0.19237 | — | PT + SYSREF |
| `18_093539` | 0.13273 | 0.14834 | 0.19016 | 0.19016 | — | SYSREF only; no PT |
| `18_115604` | 0.13273 | 0.14832 | 0.19022 | 0.19022 | — | SYSREF only; no PT |
| `18_120701` | 0.13275 | 0.14831 | 0.19017 | 0.19017 | — | SYSREF only; no PT |
| `18_121525` | 0.06834 | 0.080319 | 0.037992 | — | — | PT |
| `18_174404` | 0.13296 | 0.14826 | 0.19016 | 0.19016 | — | SYSREF only; no PT |
| `18_2158` | 0.15251 | 0.14726 | 0.071053 | — | 0.017375 | PT |

## Saved null-noise metrics

Historical phase RMS over 0.02–1 Hz, µcycles. These use each saved standard full-clean spectrum and its own window/duration; they are not matched-window performance comparisons and do not replace the separately trimmed LPSD table in measurement_notes.md.
PT results are omitted when that label actually denoted a second SYSREF copy. The archived 16_144 value comes from the earlier 128 s diagnostic.

| Run | PT RMS [µcycles] | SYSREF RMS [µcycles] | Spectral window [s] | Provenance |
|---|---:|---:|---:|---|
| `14_110` | 94.8 | — | 2720.1 | [current saved full-clean spectrum](plots/cancellation_search/20261214_110_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `14_123` | 95.8 | — | 103.99 | [current saved full-clean spectrum](plots/cancellation_search/20261214_123_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `14_133329` | 1.39 | — | 84.946 | [current saved full-clean spectrum](plots/cancellation_search/comparison_20261214_133329_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `14_134520` | 1.83 | — | 3594.5 | [current saved full-clean spectrum](plots/cancellation_search/comparison_20261214_134520_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `14_141` | 126 | — | 7432.1 | [current saved full-clean spectrum](plots/cancellation_search/20261214_141_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `14_184103` | 3.58 | — | 1091.6 | [current saved full-clean spectrum](plots/cancellation_search/20261214_184103_two_pm_baseline/delay_only_nulls_phase_asd.png) |
| `15_2007` | 4.25 | 3.25 | 24119 | [current saved full-clean spectrum](plots/cancellation_search/20261215_2007_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_104` | 2.8 | 2.97 | 136.22 | [current saved full-clean spectrum](plots/cancellation_search/20261216_104_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_122` | 3.81 | 3.17 | 1475 | [current saved full-clean spectrum](plots/cancellation_search/20261216_122_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_142` | — | 3.73 | 416.68 | [current saved full-clean spectrum](plots/cancellation_search/20261216_142_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_144` | — | 4.18 | 128 | [archived 128 s Welch diagnostic; cannot regenerate](plots/cancellation_search/20261216_142_sysref_baseline/splitter_vs_optical_SYSREF_phase_asd.png) |
| `16_154` | — | 4.3 | 385.71 | [current saved full-clean spectrum](plots/cancellation_search/20261216_154_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_161` | — | 3.2 | 102.17 | [current saved full-clean spectrum](plots/cancellation_search/20261216_161_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_1618` | 3.08 | 4.68 | 431.43 | [current saved full-clean spectrum](plots/cancellation_search/20261216_1618_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_164` | 3.26 | 2.87 | 478.14 | [current saved full-clean spectrum](plots/cancellation_search/20261216_164_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_170` | 4.04 | 3.69 | 156.1 | [current saved full-clean spectrum](plots/cancellation_search/20261216_170_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_171` | 3.32 | 3.38 | 354.36 | [current saved full-clean spectrum](plots/cancellation_search/20261216_171_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_173` | 3.72 | 3.88 | 1001.9 | [current saved full-clean spectrum](plots/cancellation_search/20261216_173_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `16_204107` | 0.751 | 1.28 | 24864 | [current saved full-clean spectrum](plots/cancellation_search/Baseline_20261216_204107_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `17_115913` | 0.975 | 1.94 | 11284 | [current saved full-clean spectrum](plots/cancellation_search/Baseline_20261217_115913_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `17_1902` | 4.03 | 2.87 | 2533.6 | [current saved full-clean spectrum](plots/cancellation_search/20261217_1902_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `17_2047` | 3.91 | 2.57 | 740.2 | [current saved full-clean spectrum](plots/cancellation_search/20261217_2047_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `17_2124` | 3.83 | 2.41 | 21156 | [current saved full-clean spectrum](plots/cancellation_search/20261217_2124_sysref_baseline/delay_only_nulls_phase_asd.png) |
| `18_093539` | — | 2.38 | 4115.5 | [current saved full-clean spectrum](plots/cancellation_search/Baseline_20261218_093539_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `18_115604` | — | 2.21 | 107.13 | [current saved full-clean spectrum](plots/cancellation_search/Baseline_20261218_115604_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `18_120701` | — | 2.4 | 7249.1 | [current saved full-clean spectrum](plots/cancellation_search/Baseline_20261218_120701_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `18_121525` | 0.713 | — | 6819.2 | [current saved full-clean spectrum](plots/cancellation_search/Baseline_Temp_20261218_121525_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `18_174404` | — | 2.33 | 417.67 | [current saved full-clean spectrum](plots/cancellation_search/Baseline_20261218_174404_delay_only_baseline/delay_only_nulls_phase_asd.png) |
| `18_2158` | 8.87 | — | 35823 | [current saved full-clean spectrum](plots/cancellation_search/20261218_2158_three_pm_baseline/delay_only_nulls_phase_asd.png) |

## Physical and environmental facts not captured consistently in headers

- User: the contemporary December 14 baseline and comparison_20261214_134520 used different physical boards/locations. Exact hardware IDs and which later recordings retained each bitstream are not recorded.
- December 18 clarification: the intended topology programming was improper, so the topology change is not established by its header. User recalls no important effect from bandwidth, delay, or electrical/optical source tests; these are negative observations, not proof that those mechanisms contribute zero noise.
- User previously reported taking the delay board to another lab that might be up to 5 degrees C warmer. No precise timestamp ties that move to a particular pair in this inventory; it must not be silently equated with the later table-to-rack move.
- User: 16_142 used a physical split of the Moku 27 MHz output, replacing earlier internal splitting. In 16_142 and 16_144 the external reference was directly Rb, while the recorded 10 MHz witness came from board SYSREF.
- User: optical amplitude was improved before 16_154; PT was restored before 16_1618; SYSREF output was increased to 30% before the higher-amplitude SYSREF recordings. The exact gain setting is not exported in PM headers.
- User: 16_204107 had the delay board on the optical table and Moku in the rack. Header: board back in rack by 17_115913. User later reports removing the board again before proceeding to 18_2158; exact move time is unknown. Do not assume the latest run is still in the rack.
- User recalls probably moving the board to the table during the December 16 lab session around 16_173, but not the exact time. Its location during 17:32–18:05 is unknown; do not treat that run as a confirmed pre-move rack control.
- User: another Moku:Pro was powered on around 14:00 CET on December 17, during 17_115913. Identity/connections/power-off time are unconfirmed. The 13:49 noisy block precedes this approximate time.
- User: a different carrier splitter was used for 17_1902, retained for the 17_2047 source swap. User explicitly confirmed only PLL bandwidth changed for 17_2124.
- Header: Moku Pol on in 17_1902/2047; Moku Pola off in 18_093539. Do not identify it with the extra Moku without confirmation.
- Three-instance MIM headers do not record global physical input range, termination or coupling. Standalone comparison headers do record these. Do not assume they matched.
- Slot start times differ in MIM; shared A inputs were used to synchronize. This acquisition-time correction is separate from the programmed physical 7 s or 1 s delay.
- Baseline1/PT/LSB comments are stale in several files. Measured witness frequencies and user statements take precedence over those labels.

## Missing records and limits

- `20261216_112_sysref_baseline`: directory exists but no clean archive/recoverable metadata found. It is not assigned guessed settings.
- `20261216_144_sysref_baseline`: recovered only from the metadata of the saved 16_142 comparison PNG; original data and standalone archive are absent.
- User has additional short recordings on another PC, including a possible December 16 run around 19:02. Those records are unavailable here and cannot be reconstructed from adjacent runs.
- Firmware hashes, exact board/device serials, splitter models, complete clock wiring and exact room/board temperatures were generally not recorded.
- Full headers and available file paths for each recovered recording follow.

## Per-run evidence

### 20261214_110_delay_only_baseline

Carrier/38 MHz USB/raw-PD series, with an enabled 11 MHz modulation output. Source type not explicit in headers. Original exports absent; clean data and embedded headers survive.

- Retained interval: 2026-12-14T11:03:36.535248+01:00 to 2026-12-14T12:34:23.708052+01:00.
- Reference identity: PT.
- Storage: Clean archive available; original exports: some/all absent; headers retained in archive.
- Clock declaration: external 10 MHz.
- Enabled outputs: PM1_1: Output A (on) - Sine wave, 11.000 000 000 000 MHz, 200 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: PM1_3 A, PM1_3 B.
- [Clean archive](plots/cancellation_search/20261214_110_delay_only_baseline/synchronized_clean.npz)
- PM1_1 original export: `PM1_1_20261214_110333.npy` (absent here).
- PM1_2 original export: `PM1_2_20261214_110334.npy` (absent here).
- PM1_3 original export: `PM1_3_20261214_110335.npy` (absent here).

<details><summary>Embedded original headers</summary>

```text
PM1_1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input B (on), set frequency 38.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Acquisition rate: 3.7252902985e+01 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 11.000 000 000 000 MHz, 200 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T10:03:32.947674003200 UTC
# % carrier, USB
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
PM1_2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 987 125 MHz, auto-acquire off, 10 kHz bandwidth
# % Input B (on), set frequency 11.999 130 200 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Acquisition rate: 3.7252902985e+01 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T10:03:33.743519936000 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
PM1_3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 995 172 MHz, auto-acquire on, 10 kHz bandwidth
# % Input B (on), set frequency 26.999 999 988 560 MHz, auto-acquire on, 10 kHz bandwidth
# % Acquisition rate: 3.7252902985e+01 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T10:03:34.517231046400 UTC
# % carrier, PD carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261214_123_delay_only_baseline

Same recorded channel layout and 10 kHz PLL settings as 14_110; short repeat. No physical change documented.

- Retained interval: 2026-12-14T12:37:30.431756+01:00 to 2026-12-14T12:41:05.448556+01:00.
- Reference identity: PT.
- Storage: Clean archive available; original exports: some/all absent; headers retained in archive.
- Clock declaration: external 10 MHz.
- Enabled outputs: PM1_1: Output A (on) - Sine wave, 11.000 000 000 000 MHz, 200 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: PM1_2 A, PM1_3 A, PM1_3 B.
- [Clean archive](plots/cancellation_search/20261214_123_delay_only_baseline/synchronized_clean.npz)
- PM1_1 original export: `PM1_1_20261214_123727.npy` (absent here).
- PM1_2 original export: `PM1_2_20261214_123728.npy` (absent here).
- PM1_3 original export: `PM1_3_20261214_123728.npy` (absent here).

<details><summary>Embedded original headers</summary>

```text
PM1_1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input B (on), set frequency 38.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Acquisition rate: 3.7252902985e+01 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 11.000 000 000 000 MHz, 200 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T11:37:26.548901984000 UTC
# % carrier, USB
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
PM1_2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 004 351 MHz, auto-acquire on, 10 kHz bandwidth
# % Input B (on), set frequency 11.999 130 200 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Acquisition rate: 3.7252902985e+01 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T11:37:27.452122099200 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
PM1_3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 991 881 MHz, auto-acquire on, 10 kHz bandwidth
# % Input B (on), set frequency 26.999 999 999 742 MHz, auto-acquire on, 10 kHz bandwidth
# % Acquisition rate: 3.7252902985e+01 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T11:37:28.411333638400 UTC
# % carrier, PD carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### comparison_20261214_133329_delay_only_baseline

Separate standalone comparison: raw/delayed carrier/PT; outputs off. The source type and exact physical board are not identified in these headers.

- Retained interval: 2026-12-14T13:33:31.583399+01:00 to 2026-12-14T13:36:28.482365+01:00.
- Reference identity: PT.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: none recorded.
- Auto-acquire on: comparison 1, comparison 2, comparison 3, comparison 4.
- [Clean archive](plots/cancellation_search/comparison_20261214_133329_delay_only_baseline/synchronized_clean.npz)
- comparison original export: `comparison_20261214_133329.npy` (available).
- comparison [current header](C:/Users/kakruu/Desktop/stuff/QPR/comparison_20261214_133329.txt)

<details><summary>Embedded original headers</summary>

```text
comparison
# % Moku:Pro Phasemeter
# % Input 1 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 26.999 994 013 397 MHz, auto-acquire on, 100 kHz bandwidth
# % Input 2 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 26.999 994 159 609 MHz, auto-acquire on, 100 kHz bandwidth
# % Input 3 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 11.999 130 249 487 MHz, auto-acquire on, 100 kHz bandwidth
# % Input 4 (off), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 1.000 000 000 000 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output 1 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 2 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 3 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 4 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T12:33:29.576844409600 UTC
# % raw, delayed carrier, PT
# % Time (s), Input 1 Set Frequency (Hz), Input 1 Frequency (Hz), Input 1 Phase (cyc), Input 1 I (V), Input 1 Q (V), Input 2 Set Frequency (Hz), Input 2 Frequency (Hz), Input 2 Phase (cyc), Input 2 I (V), Input 2 Q (V), Input 3 Set Frequency (Hz), Input 3 Frequency (Hz), Input 3 Phase (cyc), Input 3 I (V), Input 3 Q (V)
```

</details>

### comparison_20261214_134520_delay_only_baseline

Header says "using the other topology bitstream", but user clarified on December 18 that programming was improper, so an actual topology change is unconfirmed; no effect was remembered. User previously reported different physical board/location in the comparison; hardware IDs are not recorded.

- Retained interval: 2026-12-14T13:45:22.991044+01:00 to 2026-12-14T15:45:18.973867+01:00.
- Reference identity: PT.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: none recorded.
- Auto-acquire on: comparison 1, comparison 2, comparison 3, comparison 4.
- [Clean archive](plots/cancellation_search/comparison_20261214_134520_delay_only_baseline/synchronized_clean.npz)
- comparison original export: `comparison_20261214_134520.npy` (available).
- comparison [current header](C:/Users/kakruu/Desktop/stuff/QPR/comparison_20261214_134520.txt)

<details><summary>Embedded original headers</summary>

```text
comparison
# % Moku:Pro Phasemeter
# % Input 1 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 26.999 994 164 827 MHz, auto-acquire on, 100 kHz bandwidth
# % Input 2 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 26.999 994 077 541 MHz, auto-acquire on, 100 kHz bandwidth
# % Input 3 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 11.999 130 248 990 MHz, auto-acquire on, 100 kHz bandwidth
# % Input 4 (off), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 1.000 000 000 000 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output 1 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 2 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 3 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 4 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T12:45:20.984489900800 UTC
# % raw, delayed carrier, PT; using the other topology bitstream
# % Time (s), Input 1 Set Frequency (Hz), Input 1 Frequency (Hz), Input 1 Phase (cyc), Input 1 I (V), Input 1 Q (V), Input 2 Set Frequency (Hz), Input 2 Frequency (Hz), Input 2 Phase (cyc), Input 2 I (V), Input 2 Q (V), Input 3 Set Frequency (Hz), Input 3 Frequency (Hz), Input 3 Phase (cyc), Input 3 I (V), Input 3 Q (V)
```

</details>

### 20261214_141_delay_only_baseline

Three-instance USB/raw series returns with 100 kHz PLL bandwidth instead of the earlier 10 kHz. Overlaps the standalone comparison in wall-clock time; do not assume one sequential bench. Data cut before a cable-disconnection interruption (user confirmed disconnecting cables).

- Retained interval: 2026-12-14T14:17:19.334153+01:00 to 2026-12-14T18:25:10.524198+01:00.
- Reference identity: PT.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: PM1_1: Output A (on) - Sine wave, 11.000 000 000 000 MHz, 200 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: PM1_2 A, PM1_3 A, PM1_3 B.
- [Clean archive](plots/cancellation_search/20261214_141_delay_only_baseline/synchronized_clean.npz)
- Saved clean data end before interruption: {'record': 'PM1_1', 'input': 'B', 'reason': 'sustained_frequency_departure', 'local_time_s': 14884.0212594688, 'reference_time_s': 14882.9569774688, 'run_duration_s': 641.6681140224, 'frequency_reference_Hz': 37999999.99517301, 'frequency_threshold_Hz': 4.596600196033716, 'amplitude_reference_V': 0.01635014594349183}
- PM1_1 original export: `PM1_1_20261214_141716.npy` (available).
- PM1_1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/PM1_1_20261214_141716.txt)
- PM1_2 original export: `PM1_2_20261214_141717.npy` (available).
- PM1_2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/PM1_2_20261214_141717.txt)
- PM1_3 original export: `PM1_3_20261214_141717.npy` (available).
- PM1_3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/PM1_3_20261214_141717.txt)

<details><summary>Embedded original headers</summary>

```text
PM1_1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input B (on), set frequency 38.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 3.7252902985e+01 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 11.000 000 000 000 MHz, 200 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T13:17:15.504986617600 UTC
# % carrier, USB
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
PM1_2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 999 417 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 11.999 130 200 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 3.7252902985e+01 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T13:17:16.569268006400 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
PM1_3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 998 427 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 27.000 000 003 765 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 3.7252902985e+01 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T13:17:17.326433257600 UTC
# % carrier, PD carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261214_184103_two_pm_baseline

Two PM instances replace the three-instance USB layout; no USB recorded. Enabled source changes to 27 MHz/800 mVpp. Source identity/routing beyond the header is not fully documented.

- Retained interval: 2026-12-14T18:41:05.322271+01:00 to 2026-12-14T19:17:35.594531+01:00.
- Reference identity: PT.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: PM1_1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 800 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: PM1_1 A, PM1_2 A, PM1_2 B.
- [Clean archive](plots/cancellation_search/20261214_184103_two_pm_baseline/synchronized_clean.npz)
- PM1_1 original export: `PM1_1_20261214_184103.npy` (available).
- PM1_1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/PM1_1_20261214_184103.txt)
- PM1_2 original export: `PM1_2_20261214_184103.npy` (available).
- PM1_2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/PM1_2_20261214_184103.txt)

<details><summary>Embedded original headers</summary>

```text
PM1_1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 997 219 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 11.999 130 250 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 3.7252902985e+01 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 800 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T17:41:02.513159468800 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
PM1_2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 002 948 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 27.000 000 000 239 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 3.7252902985e+01 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-14T17:41:03.309005401600 UTC
# % carrier, raw
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261215_2007_sysref_baseline

Third PM added for 10 MHz SYSREF; PT remains about 12 MHz. Enabled 27 MHz output is 300 mVpp. Physical source, splitter and board location not explicit in headers.

- Retained interval: 2026-12-15T20:07:55.816753+01:00 to 2026-12-16T09:32:00.070382+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B, Baseline3 A, Baseline3 B.
- [Clean archive](plots/cancellation_search/20261215_2007_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261215_200752.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261215_200752.txt)
- Baseline2 original export: `Baseline2_20261215_200753.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261215_200753.txt)
- Baseline3 original export: `Baseline3_20261215_200754.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261215_200754.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 006 456 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 11.999 130 240 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-15T19:07:52.335402332800 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 003 246 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 26.999 999 999 995 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-15T19:07:53.159242828800 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 084 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 9.999 999 999 368 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-15T19:07:53.815872198400 UTC
# % carrier, SYSREF
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261216_104_sysref_baseline

Same recorded frequencies, source-output settings and PLL as 15_2007, but delayed-carrier and PT magnitudes are about 10x lower; raw and SYSREF levels remain similar. Cause of the level change is unrecorded.

- Retained interval: 2026-12-16T10:47:32.330280+01:00 to 2026-12-16T10:52:11.771590+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B, Baseline3 A, Baseline3 B.
- [Clean archive](plots/cancellation_search/20261216_104_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261216_104728.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261216_104728.txt)
- Baseline2 original export: `Baseline2_20261216_104728.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261216_104728.txt)
- Baseline3 original export: `Baseline3_20261216_104729.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261216_104729.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 999 013 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 11.999 130 240 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T09:47:28.768398764800 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 998 059 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 26.999 999 999 995 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T09:47:29.625793692800 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 004 072 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 918 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T09:47:30.329706003200 UTC
# % carrier, SYSREF
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261216_122_sysref_baseline

Delayed-carrier/PT magnitudes restored by about 10x relative to 16_104. Same exported PLL and frequencies. This precedes the reported move from internal to external hardware splitting.

- Retained interval: 2026-12-16T12:27:46.029403+01:00 to 2026-12-16T13:17:02.980169+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B, Baseline3 A, Baseline3 B.
- [Clean archive](plots/cancellation_search/20261216_122_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261216_122743.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261216_122743.txt)
- Baseline2 original export: `Baseline2_20261216_122742.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261216_122742.txt)
- Baseline3 original export: `Baseline3_20261216_122741.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261216_122741.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 998 827 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 11.999 130 240 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T11:27:44.024447200000 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 004 280 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 26.999 999 999 999 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T11:27:43.016215708800 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 001 394 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 9.999 999 999 861 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T11:27:42.270576556800 UTC
# % carrier, SYSREF
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261216_142_sysref_baseline

User: electrical Moku 27 MHz signal split in hardware, one branch raw and one to delay board; previously split internally. PT off, two 10 MHz SYSREF readouts. User confirmed direct Rb clock reference and that the measured 10 MHz comes from board SYSREF, not directly from Rb.

- Retained interval: 2026-12-16T14:26:33.247811+01:00 to 2026-12-16T14:40:33.605138+01:00.
- Reference identity: SYSREF measured twice; PT off.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B.
- [Clean archive](plots/cancellation_search/20261216_142_sysref_baseline/synchronized_clean.npz)
- Saved clean data end before interruption: {'record': 'Baseline2', 'input': 'B', 'reason': 'sustained_frequency_departure', 'local_time_s': 1043.3280868352, 'reference_time_s': 1043.3280868352, 'run_duration_s': 63.2568152064, 'frequency_reference_Hz': 26999999.9999726, 'frequency_threshold_Hz': 1.0, 'amplitude_reference_V': 0.08271246533159751}
- Baseline1 original export: `Baseline1_20261216_142629.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261216_142629.txt)
- Baseline2 original export: `Baseline2_20261216_142630.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261216_142630.txt)
- Baseline3 original export: `Baseline3_20261216_142631.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261216_142631.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 998 929 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T13:26:29.249721510400 UTC
# % carrier, Sysref. PT off
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 999 755 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 27.000 000 000 084 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T13:26:30.214490620800 UTC
# % carrier, undelayed
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T13:26:31.241619737600 UTC
# % carrier, sysref
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261216_144_sysref_baseline

Recovered archived diagnostic only: optical input replaces electrical input; raw magnitude about 34 mV. User confirmed same direct Rb clock reference as 16_142, recorded board SYSREF, and PT off. Clean/native files absent; PLL/physical frontends cannot be recovered from this archived report.

- Retained interval: 2026-12-16T14:46:24.658317+01:00 to 2026-12-16T14:52:07.376574+01:00.
- Reference identity: SYSREF measured twice; PT off.
- Storage: Archive/native files missing; archived diagnostic only; original exports: absent.
- Clock declaration: Rb external reference (user).
- Enabled outputs: none recorded.
- Auto-acquire on: none recorded/unknown.
- [Archived diagnostic metadata](plots/cancellation_search/20261216_142_sysref_baseline/splitter_vs_optical_SYSREF_phase_asd.png)

### 20261216_154_sysref_baseline

User increased optical beat amplitude: raw magnitude about 170 mV versus 34 mV in 16_144. Two 10 MHz SYSREF readouts remain; no actual PT despite stale PT label.

- Retained interval: 2026-12-16T15:43:58.995099+01:00 to 2026-12-16T15:56:57.424367+01:00.
- Reference identity: SYSREF measured twice; PT off.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B.
- [Clean archive](plots/cancellation_search/20261216_154_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261216_154354.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261216_154354.txt)
- Baseline2 original export: `Baseline2_20261216_154355.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261216_154355.txt)
- Baseline3 original export: `Baseline3_20261216_154356.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261216_154356.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 989 386 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T14:43:54.782261510400 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 995 345 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 26.999 999 983 448 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T14:43:55.800717712000 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T14:43:56.991887340800 UTC
# % carrier, SYSREF
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261216_161_sysref_baseline

Same optical-series levels; both reference readouts are still SYSREF. Their recorded median frequency is about 9,999,992.104 Hz, not exactly 10 MHz. No other physical change is documented.

- Retained interval: 2026-12-16T16:12:08.709053+01:00 to 2026-12-16T16:15:40.061709+01:00.
- Reference identity: SYSREF measured twice; PT off.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B.
- [Clean archive](plots/cancellation_search/20261216_161_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261216_161206.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261216_161206.txt)
- Baseline2 original export: `Baseline2_20261216_161205.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261216_161205.txt)
- Baseline3 original export: `Baseline3_20261216_161204.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261216_161204.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 003 605 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T15:12:06.704097132800 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 995 279 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 27.000 000 004 525 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T15:12:05.742841846400 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T15:12:05.041541510400 UTC
# % carrier, SYSREF
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261216_1618_sysref_baseline

Separate PT restored at about 12 MHz; SYSREF about 10 MHz. Other recorded settings/levels similar. Source type and board location not explicit in this header; optical continuity from the preceding series is plausible but unconfirmed.

- Retained interval: 2026-12-16T16:18:26.008508+01:00 to 2026-12-16T16:32:55.887025+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B.
- [Clean archive](plots/cancellation_search/20261216_1618_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261216_161822.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261216_161822.txt)
- Baseline2 original export: `Baseline2_20261216_161822.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261216_161822.txt)
- Baseline3 original export: `Baseline3_20261216_161823.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261216_161823.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 995 350 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 11.999 130 250 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T15:18:22.641242374400 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 007 029 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 27.000 000 008 610 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T15:18:23.431528438400 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T15:18:24.005296518400 UTC
# % carrier, SYSREF
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261216_164_sysref_baseline

SYSREF magnitude increased from about 46.8 to 60.2 mV. Matches the user report of increasing SYSREF to its 30% setting; output percentage itself is not recorded in PM headers.

- Retained interval: 2026-12-16T16:49:14.837579+01:00 to 2026-12-16T17:05:18.131635+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B.
- [Clean archive](plots/cancellation_search/20261216_164_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261216_164910.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261216_164910.txt)
- Baseline2 original export: `Baseline2_20261216_164911.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261216_164911.txt)
- Baseline3 original export: `Baseline3_20261216_164912.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261216_164912.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 010 649 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 11.999 130 250 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T15:49:11.315962528000 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 006 390 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 26.999 999 999 520 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T15:49:12.059272387200 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T15:49:12.835784624000 UTC
# % carrier, SYSREF
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261216_170_sysref_baseline

PT changes from about 12 MHz to 40.998 MHz. SYSREF remains 10 MHz. Delay still 7 s.

- Retained interval: 2026-12-16T17:07:24.222479+01:00 to 2026-12-16T17:12:43.425791+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B.
- [Clean archive](plots/cancellation_search/20261216_170_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261216_170719.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261216_170719.txt)
- Baseline2 original export: `Baseline2_20261216_170720.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261216_170720.txt)
- Baseline3 original export: `Baseline3_20261216_170721.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261216_170721.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 993 604 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 40.998 458 860 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T16:07:20.506247020800 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 994 373 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 26.999 999 989 648 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T16:07:21.383774608000 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T16:07:22.220684822400 UTC
# % carrier, SYSREF
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261216_171_sysref_baseline

User changed delay from 7 s to 1 s; saved metadata and prior physical ranging agree. Reference frequencies and recorded levels otherwise similar.

- Retained interval: 2026-12-16T17:14:03.634305+01:00 to 2026-12-16T17:25:53.377651+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B.
- [Clean archive](plots/cancellation_search/20261216_171_sysref_baseline/synchronized_clean.npz)
- Saved clean data end before interruption: {'record': 'Baseline2', 'input': 'B', 'reason': 'sustained_frequency_departure', 'local_time_s': 715.4006228992, 'reference_time_s': 715.4006228992, 'run_duration_s': 150.9077024768, 'frequency_reference_Hz': 27000000.000132475, 'frequency_threshold_Hz': 1.8016639917343855, 'amplitude_reference_V': 0.17080677426443386}
- Baseline1 original export: `Baseline1_20261216_171359.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261216_171359.txt)
- Baseline2 original export: `Baseline2_20261216_171400.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261216_171400.txt)
- Baseline3 original export: `Baseline3_20261216_171401.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261216_171401.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 297 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 40.998 458 860 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T16:14:00.032157958400 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 005 111 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 27.000 000 001 509 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T16:14:00.983505296000 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T16:14:01.632510691200 UTC
# % carrier, SYSREF
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261216_173_sysref_baseline

Still 1 s delay. Raw magnitude about 178 mV versus 171 mV previously. User recalls working in the lab around this period and probably moving the DL board onto the table, but cannot date the move; location during this recording is unknown.

- Retained interval: 2026-12-16T17:32:26.105434+01:00 to 2026-12-16T18:05:50.996168+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B.
- [Clean archive](plots/cancellation_search/20261216_173_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261216_173221.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261216_173221.txt)
- Baseline2 original export: `Baseline2_20261216_173222.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261216_173222.txt)
- Baseline3 original export: `Baseline3_20261216_173223.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261216_173223.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 001 185 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 40.998 458 860 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T16:32:22.281827385600 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 010 822 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 27.000 000 011 435 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T16:32:23.320416246400 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input B (on), set frequency 10.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T16:32:24.100665478400 UTC
# % carrier, SYSREF
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### Baseline_20261216_204107_delay_only_baseline

Standalone four-input PM replaces three MIM instances; PLL 100 to 10 kHz; delay back to 7 s. Electrical source is Moku output 3 at 27 MHz/500 mVpp. SYSREF changes 10 to 41.096 MHz; PT stays 40.998 MHz. User: delay board on optical table, Moku in rack; hardware splitters on both sides.

- Retained interval: 2026-12-16T20:41:10.900679+01:00 to 2026-12-17T10:30:06.447484+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: comparison: Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: none recorded/unknown.
- [Clean archive](plots/cancellation_search/Baseline_20261216_204107_delay_only_baseline/synchronized_clean.npz)
- comparison original export: `Baseline_20261216_204107.npy` (available).
- comparison [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline_20261216_204107.txt)

<details><summary>Embedded original headers</summary>

```text
comparison
# % Moku:Pro Phasemeter
# % Input 1 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 2 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 3 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 40.998 458 867 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 4 (on), DC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 41.095 890 410 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output 1 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 2 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 4 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-16T19:41:08.894124550400 UTC
# % carrier, undelayed, PT, sysref. PM is also the source, splitters in HW on both sides
# % Time (s), Input 1 Set Frequency (Hz), Input 1 Frequency (Hz), Input 1 Phase (cyc), Input 1 I (V), Input 1 Q (V), Input 2 Set Frequency (Hz), Input 2 Frequency (Hz), Input 2 Phase (cyc), Input 2 I (V), Input 2 Q (V), Input 3 Set Frequency (Hz), Input 3 Frequency (Hz), Input 3 Phase (cyc), Input 3 I (V), Input 3 Q (V), Input 4 Set Frequency (Hz), Input 4 Frequency (Hz), Input 4 Phase (cyc), Input 4 I (V), Input 4 Q (V)
```

</details>

### Baseline_20261217_115913_delay_only_baseline

Delay board moved back into rack (header); exported PM/source/frontends match 16_204107 and recorded levels are nearly unchanged. Another Moku:Pro powered on around 14:00 CET during this run (user).

- Retained interval: 2026-12-17T11:59:15.187452+01:00 to 2026-12-17T18:15:30.267046+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: comparison: Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: none recorded/unknown.
- [Clean archive](plots/cancellation_search/Baseline_20261217_115913_delay_only_baseline/synchronized_clean.npz)
- comparison original export: `Baseline_20261217_115913.npy` (available).
- comparison [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline_20261217_115913.txt)

<details><summary>Embedded original headers</summary>

```text
comparison
# % Moku:Pro Phasemeter
# % Input 1 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 2 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 3 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 40.998 458 867 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 4 (on), DC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 41.095 890 410 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output 1 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 2 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 4 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-17T10:59:13.180897670400 UTC
# % carrier, undelayed, PT, sysref. PM is also the source, splitters in HW on both sides. put the DL back in the rack since previous measurement
# % Time (s), Input 1 Set Frequency (Hz), Input 1 Frequency (Hz), Input 1 Phase (cyc), Input 1 I (V), Input 1 Q (V), Input 2 Set Frequency (Hz), Input 2 Frequency (Hz), Input 2 Phase (cyc), Input 2 I (V), Input 2 Q (V), Input 3 Set Frequency (Hz), Input 3 Frequency (Hz), Input 3 Phase (cyc), Input 3 I (V), Input 3 Q (V), Input 4 Set Frequency (Hz), Input 4 Frequency (Hz), Input 4 Phase (cyc), Input 4 I (V), Input 4 Q (V)
```

</details>

### 20261217_1902_sysref_baseline

User: optical input, three PM instances in MIM, different carrier splitter. PLL back to 100 kHz. Header mentions Moku Pol on and a physical splitter on SYSREF for attenuation; exact timing of these changes is not established. PT-off/LSB comments are stale: measured references are 40.998/41.096 MHz. Rack location presumed retained; global input settings not exported.

- Retained interval: 2026-12-17T19:02:20.677613+01:00 to 2026-12-17T20:26:54.845929+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B, Baseline3 B.
- [Clean archive](plots/cancellation_search/20261217_1902_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261217_190216.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261217_190216.txt)
- Baseline2 original export: `Baseline2_20261217_190217.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261217_190217.txt)
- Baseline3 original export: `Baseline3_20261217_190219.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261217_190219.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 993 103 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 40.998 458 860 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-17T18:02:15.642713702400 UTC
# % carrier, Sysref. PT off, ref coming from Rb, 7s; moku pol turned on. physical splitter on SYSref signal for attenuation
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 996 740 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 26.999 999 997 757 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-17T18:02:16.731612748800 UTC
# % carrier, undelayed optical
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input B (on), set frequency 41.095 890 409 406 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-17T18:02:18.671452521600 UTC
# % carrier, LSB
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261217_2047_sysref_baseline

User electrical source-swap comparison; splitter/MIM retained. PM3 output A newly enabled at 27 MHz/240 mVpp. Raw magnitude falls from about 191 to 63 mV. PM1 27 MHz/300 mVpp output remains enabled.

- Retained interval: 2026-12-17T20:47:51.546225+01:00 to 2026-12-17T21:12:38.960509+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset; Baseline3: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 240 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B, Baseline3 B.
- [Clean archive](plots/cancellation_search/20261217_2047_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261217_204746.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261217_204746.txt)
- Baseline2 original export: `Baseline2_20261217_204747.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261217_204747.txt)
- Baseline3 original export: `Baseline3_20261217_204748.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261217_204748.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 221 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 40.998 458 860 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-17T19:47:47.101883622400 UTC
# % carrier, Sysref. PT off, ref coming from Rb, 7s; moku pol turned on. physical splitter on SYSref signal for attenuation. PM3 is signal source
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 665 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 26.999 999 999 862 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-17T19:47:48.318289510400 UTC
# % carrier, undelayed optical
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input B (on), set frequency 41.095 890 412 746 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 240 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-17T19:47:49.540064438400 UTC
# % carrier, LSB
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### 20261217_2124_sysref_baseline

User confirmed only PLL bandwidth changed from 100 to 10 kHz relative to 17_2047; source/splitter/routing retained. Overnight run, approximately 11.75 h.

- Retained interval: 2026-12-17T21:24:22.154029+01:00 to 2026-12-18T09:09:40.976824+01:00.
- Reference identity: PT + SYSREF.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset; Baseline3: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 240 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline2 B, Baseline3 B.
- [Clean archive](plots/cancellation_search/20261217_2124_sysref_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261217_212418.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261217_212418.txt)
- Baseline2 original export: `Baseline2_20261217_212418.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261217_212418.txt)
- Baseline3 original export: `Baseline3_20261217_212419.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261217_212419.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 221 MHz, auto-acquire on, 10 kHz bandwidth
# % Input B (on), set frequency 40.998 458 860 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-17T20:24:18.582102860800 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 001 722 MHz, auto-acquire on, 10 kHz bandwidth
# % Input B (on), set frequency 26.999 999 999 959 MHz, auto-acquire on, 10 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-17T20:24:19.315324928000 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input B (on), set frequency 41.095 890 410 374 MHz, auto-acquire on, 10 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 240 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-17T20:24:20.147868444800 UTC
# % carrier, SYSREF
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

### Baseline_20261218_093539_delay_only_baseline

User migrated to standalone PM. Input 1 off; 2 raw, 3 delayed carrier, 4 SYSREF; PT omitted. 10 kHz PLL retained. Source now output 3 at 500 mVpp; raw magnitude about 133 mV rather than 63 mV. Header: DL in rack, "Moku Pola is off". Identity relative to the additional Moku and switch-off time remain unknown.

- Retained interval: 2026-12-18T09:35:40.912411+01:00 to 2026-12-18T11:52:58.961675+01:00.
- Reference identity: SYSREF only; no PT.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: comparison: Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: comparison 3.
- [Clean archive](plots/cancellation_search/Baseline_20261218_093539_delay_only_baseline/synchronized_clean.npz)
- comparison original export: `Baseline_20261218_093539.npy` (available).
- comparison [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline_20261218_093539.txt)

<details><summary>Embedded original headers</summary>

```text
comparison
# % Moku:Pro Phasemeter
# % Input 1 (off), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 2 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 3 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 001 682 MHz, auto-acquire on, 10 kHz bandwidth
# % Input 4 (on), DC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 41.095 890 410 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output 1 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 2 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 4 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-18T08:35:38.905856422400 UTC
# % undelayed, carrier, sysref. PM is also the source, splitters in HW for input. DL back in the rack. Moku Pola is off
# % Time (s), Input 2 Set Frequency (Hz), Input 2 Frequency (Hz), Input 2 Phase (cyc), Input 2 I (V), Input 2 Q (V), Input 3 Set Frequency (Hz), Input 3 Frequency (Hz), Input 3 Phase (cyc), Input 3 I (V), Input 3 Q (V), Input 4 Set Frequency (Hz), Input 4 Frequency (Hz), Input 4 Phase (cyc), Input 4 I (V), Input 4 Q (V)
```

</details>

### Baseline_20261218_115604_delay_only_baseline

Same standalone raw/delayed/SYSREF layout as 18_093539. Header says starting with palisede.bit rather than the topology version, PT enabled but not measured; hardware programming/state not independently verified.

- Retained interval: 2026-12-18T11:56:07.517988+01:00 to 2026-12-18T11:59:48.796045+01:00.
- Reference identity: SYSREF only; no PT.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: comparison: Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: comparison 3.
- [Clean archive](plots/cancellation_search/Baseline_20261218_115604_delay_only_baseline/synchronized_clean.npz)
- comparison original export: `Baseline_20261218_115604.npy` (available).
- comparison [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline_20261218_115604.txt)

<details><summary>Embedded original headers</summary>

```text
comparison
# % Moku:Pro Phasemeter
# % Input 1 (off), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 2 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 3 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 001 429 MHz, auto-acquire on, 10 kHz bandwidth
# % Input 4 (on), DC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 41.095 890 410 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output 1 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 2 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 4 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-18T10:56:05.511433088000 UTC
# % raw carrier, delayed carrier, SYSREF. now staring a measurement w the palisede.bit (not the _tolpoplogy). PT is turned on but not measured
# % Time (s), Input 2 Set Frequency (Hz), Input 2 Frequency (Hz), Input 2 Phase (cyc), Input 2 I (V), Input 2 Q (V), Input 3 Set Frequency (Hz), Input 3 Frequency (Hz), Input 3 Phase (cyc), Input 3 I (V), Input 3 Q (V), Input 4 Set Frequency (Hz), Input 4 Frequency (Hz), Input 4 Phase (cyc), Input 4 I (V), Input 4 Q (V)
```

</details>

### Baseline_20261218_120701_delay_only_baseline

Continuation/repeat of the 18_115604 standalone raw/delayed/SYSREF layout and header-described bitstream. PT enabled but not measured. No additional deliberate change documented.

- Retained interval: 2026-12-18T12:07:04.721804+01:00 to 2026-12-18T16:08:49.846417+01:00.
- Reference identity: SYSREF only; no PT.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: comparison: Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: comparison 3.
- [Clean archive](plots/cancellation_search/Baseline_20261218_120701_delay_only_baseline/synchronized_clean.npz)
- comparison original export: `Baseline_20261218_120701.npy` (available).
- comparison [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline_20261218_120701.txt)

<details><summary>Embedded original headers</summary>

```text
comparison
# % Moku:Pro Phasemeter
# % Input 1 (off), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 2 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 3 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 001 429 MHz, auto-acquire on, 10 kHz bandwidth
# % Input 4 (on), DC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 41.095 890 410 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output 1 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 2 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 4 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-18T11:07:02.715249126400 UTC
# % raw carrier, delayed carrier, SYSREF. now staring a measurement w the palisede.bit (not the _tolpoplogy). PT is turned on but not measured
# % Time (s), Input 2 Set Frequency (Hz), Input 2 Frequency (Hz), Input 2 Phase (cyc), Input 2 I (V), Input 2 Q (V), Input 3 Set Frequency (Hz), Input 3 Frequency (Hz), Input 3 Phase (cyc), Input 3 I (V), Input 3 Q (V), Input 4 Set Frequency (Hz), Input 4 Frequency (Hz), Input 4 Phase (cyc), Input 4 I (V), Input 4 Q (V)
```

</details>

### Baseline_Temp_20261218_121525_delay_only_baseline

User: separate comparison setup in another room, not recovery of the original setup. Header: delayed carrier/PT/raw carrier on inputs 1/2/4, radiator nearby; 100 kHz PLL, output 1 at 27 MHz/250 mVpp. Do not assign original-setup location or firmware history to this recording.

- Retained interval: 2026-12-18T12:15:26.590703+01:00 to 2026-12-18T16:02:52.064190+01:00.
- Reference identity: PT.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: comparison: Output 1 (on) - Sine wave, 27.000 000 000 000 MHz, 250 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: comparison 1, comparison 4.
- [Clean archive](plots/cancellation_search/Baseline_Temp_20261218_121525_delay_only_baseline/synchronized_clean.npz)
- comparison original export: `Baseline_Temp_20261218_121525.npy` (available).
- comparison [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline_Temp_20261218_121525.txt)

<details><summary>Embedded original headers</summary>

```text
comparison
# % Moku:Pro Phasemeter
# % Input 1 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 001 647 MHz, auto-acquire on, 100 kHz bandwidth
# % Input 2 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 40.998 458 860 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input 3 (off), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 40.998 458 855 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Input 4 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 106 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output 1 (on) - Sine wave, 27.000 000 000 000 MHz, 250 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 2 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 3 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 4 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-18T11:15:24.584148624000 UTC
# % delayed carrier, PT, raw carrier; radiator near by
# % Time (s), Input 1 Set Frequency (Hz), Input 1 Frequency (Hz), Input 1 Phase (cyc), Input 1 I (V), Input 1 Q (V), Input 2 Set Frequency (Hz), Input 2 Frequency (Hz), Input 2 Phase (cyc), Input 2 I (V), Input 2 Q (V), Input 4 Set Frequency (Hz), Input 4 Frequency (Hz), Input 4 Phase (cyc), Input 4 I (V), Input 4 Q (V)
```

</details>

### Baseline_20261218_174404_delay_only_baseline

Standalone raw/delayed/SYSREF comparison, 10 kHz PLL, no PT measured. Physical changes not independently documented in this header; do not infer rack movement time from the later user statement.

- Retained interval: 2026-12-18T17:44:07.239773+01:00 to 2026-12-18T17:58:09.603656+01:00.
- Reference identity: SYSREF only; no PT.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: comparison: Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: comparison 3.
- [Clean archive](plots/cancellation_search/Baseline_20261218_174404_delay_only_baseline/synchronized_clean.npz)
- comparison original export: `Baseline_20261218_174404.npy` (available).
- comparison [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline_20261218_174404.txt)

<details><summary>Embedded original headers</summary>

```text
comparison
# % Moku:Pro Phasemeter
# % Input 1 (off), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 2 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 000 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Input 3 (on), AC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 27.000 000 002 921 MHz, auto-acquire on, 10 kHz bandwidth
# % Input 4 (on), DC, 300 MHz, 50 Ohm, 400 mVpp, set frequency 41.095 890 410 000 MHz, auto-acquire off, 10 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output 1 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 2 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 3 (on) - Sine wave, 27.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output 4 (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-18T16:44:05.233218022400 UTC
# % raw carrier, delayed carrier, SYSREF. now staring a measurement w the palisede.bit (not the _tolpoplogy). PT is turned on but not measured
# % Time (s), Input 2 Set Frequency (Hz), Input 2 Frequency (Hz), Input 2 Phase (cyc), Input 2 I (V), Input 2 Q (V), Input 3 Set Frequency (Hz), Input 3 Frequency (Hz), Input 3 Phase (cyc), Input 3 I (V), Input 3 Q (V), Input 4 Set Frequency (Hz), Input 4 Frequency (Hz), Input 4 Phase (cyc), Input 4 I (V), Input 4 Q (V)
```

</details>

### 20261218_2158_three_pm_baseline

Latest roughly 20 h three-PM run: delayed 27 MHz carrier, 37 MHz USB and 40.998459 MHz PT share one physical SMA/ADC before digital splitting (user); shared input range 400 mVpp. Raw 27 MHz carrier is also recorded; PLL 100 kHz. User suspects summed-waveform clipping; not confirmed by an RF waveform/range comparison. User reports DL removal from rack before proceeding, exact move time unknown. Modulation-clock provenance unconfirmed; two conditional USB/PT models retained. Source type not explicit in headers. Separate from Baseline_Temp in another room.

- Retained interval: 2026-12-18T21:58:19.652313+01:00 to 2026-12-19T17:52:33.054763+01:00.
- Reference identity: PT.
- Storage: Clean archive available; original exports: all available.
- Clock declaration: external 10 MHz.
- Enabled outputs: Baseline1: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset; Baseline3: Output A (on) - Sine wave, 27.000 000 000 000 MHz, 240 mVpp, 0.000 000 deg, 0.000 0 V offset.
- Auto-acquire on: Baseline1 A, Baseline2 A, Baseline3 A, Baseline3 B.
- [Clean archive](plots/cancellation_search/20261218_2158_three_pm_baseline/synchronized_clean.npz)
- Baseline1 original export: `Baseline1_20261218_215816.npy` (available).
- Baseline1 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline1_20261218_215816.txt)
- Baseline2 original export: `Baseline2_20261218_215818.npy` (available).
- Baseline2 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline2_20261218_215818.txt)
- Baseline3 original export: `Baseline3_20261218_215818.npy` (available).
- Baseline3 [current header](C:/Users/kakruu/Desktop/stuff/QPR/Baseline3_20261218_215818.txt)

<details><summary>Embedded original headers</summary>

```text
Baseline1
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 000 288 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 37.000 000 000 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 300 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-18T20:58:15.775046688000 UTC
# % carrier, USB
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline2
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 26.999 999 997 321 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 40.998 458 700 000 MHz, auto-acquire off, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-18T20:58:16.920982070400 UTC
# % carrier, PT
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
Baseline3
# % Moku:Pro Phasemeter
# % Input A (on), set frequency 27.000 000 001 127 MHz, auto-acquire on, 100 kHz bandwidth
# % Input B (on), set frequency 27.000 000 006 341 MHz, auto-acquire on, 100 kHz bandwidth
# % Acquisition rate: 1.4901161194e+02 Hz
# % Advanced settings: phase wrapping at Off, phase auto-reset at Off
# % Output A (on) - Sine wave, 27.000 000 000 000 MHz, 240 mVpp, 0.000 000 deg, 0.000 0 V offset
# % Output B (off) - Sine wave, 1.000 000 000 000 MHz, 500 mVpp, 0.000 000 deg, 0.000 0 V offset
# % External 10 MHz clock
# % Acquired 2026-12-18T20:58:17.652015059200 UTC
# % carrier, undelayed carrier
# % Time (s), Input A Set Frequency (Hz), Input A Frequency (Hz), Input A Phase (cyc), Input A I (V), Input A Q (V), Input B Set Frequency (Hz), Input B Frequency (Hz), Input B Phase (cyc), Input B I (V), Input B Q (V)
```

</details>

