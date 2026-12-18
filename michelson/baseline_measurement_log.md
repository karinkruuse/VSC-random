# Baseline measurement log · 16–18 December 2026

**Physical splitters are first documented in the single-PM series at 20:27:17 on 16 December.** The operator recorded “splitters in HW on both sides” and identified the phasemeter as the source. The 20:12 note does not describe the split. These files establish the hardware configuration at 20:27, but cannot date its installation or establish whether the earlier setup used digital routing inside the Moku.

This log covers all 17 Baseline exports available in the source directory on 18 December, grouped into nine acquisitions. Times below are filename times in Berlin (CET, UTC+1). The [metadata archive](baseline_measurement_metadata.json) contains the original headers, including exact UTC acquisition timestamps, operator notes, input and output settings, and measured channel summaries. Earlier exports absent from that directory and the separate RIN measurement are outside this inventory.

## Single phasemeter

The PM generated the 27 MHz source on output 3 at 500 mVpp. All five headers specify an external 10 MHz clock, 149.01161194 samples/s, phase wrapping and automatic phase reset off, and 10 kHz tracking bandwidth. The external clock and the recorded SYSREF channel are separate entries. Here C means delayed carrier and R means undelayed carrier, both at 27 MHz. Reference frequencies are measured means in MHz.

| Filename stem | Span (s) | CH1 | CH2 | CH3 | CH4 | Recorded setup |
|---|---:|---|---|---|---|---|
| Baseline_20261216_201217 | 346.42 | C | R | SYSREF 10 | Off | PM source. Splitter placement unspecified. |
| Baseline_20261216_202717 | 330.89 | C | R | PT 40.998459 | Off | Hardware splitters on both sides. |
| Baseline_20261216_204107 | 4357.57 | C | R | PT 40.998459 | SYSREF 41.095890 | Hardware splitters on both sides. Both references recorded simultaneously. |
| Baseline_20261217_115913 | 7601.13 | C | R | PT 40.998459 | SYSREF 41.095890 | Hardware splitters on both sides. Delay line returned to the rack since the previous measurement. |
| Baseline_20261218_183418 | 118.08 | Off | R | C | SYSREF 41.095890 | Hardware splitting documented for input. Delay line in rack. Pola Moku off. Output splitting unspecified. |

### Changes that affect comparisons

- **16 Dec, 20:12 → 20:27.** CH3 changed from 10 MHz SYSREF at 4 Vpp range to PT at 400 mVpp. CH1 mean amplitude dropped from 146.06 to 68.58 mV (−6.57 dB), while CH2 stayed near 116.3 mV. The measured change alone cannot identify splitter insertion loss. The reference, input range and documented routing changed together.
- **16 Dec, 20:27 → 20:41.** CH4 was enabled with DC coupling and 400 mVpp range. The other three inputs used AC coupling. This is the first single-PM run here that directly compares PT and SYSREF under simultaneous conditions. Its SYSREF frequency differs from the 20:12 run.
- **17 Dec, 11:59.** Channel roles and ranges match 20:41. The rack change is documented. No temperature or warm-up time is recorded in the header.
- **18 Dec, 18:34.** CH1 was disabled. CH3 changed from PT to the delayed carrier with auto-acquire on. CH2 remained undelayed and CH4 remained SYSREF. There is no recorded PT. Input and output numbers are independent, so output 3 was still enabled.

### Analysis conventions

[Single-PM analysis](plot_single_pm_sysref.py) maps header labels to the active inputs in numerical order. The earlier three-channel assumption mislabeled the 20:27 PT curve as SYSREF. Its gain used the measured frequency. For the 18 December export, the order in the file is R, C, SYSREF. No raw channels were rewritten.

The single-PM delay of 7 s comes from the experiment settings supplied during analysis. These five headers do not specify it. The main plot normally omits 20 minutes, with a fallback to zero minutes for short files. Edge guards and delayed history further reduce usable time. Section plots use the whole eligible recording. Durations below describe the source exports before any cuts.

## Three-PM sets

Each set comprises three files launched seconds apart. The A inputs carry the 27 MHz carrier. The B inputs are listed in instrument order below. Grouping follows filename proximity and matching operator notes. The headers specify 100 kHz tracking bandwidth, an external 10 MHz clock and 7 s in the Baseline1 notes.

| Date | Baseline1 / 2 / 3 start times | B1 (MHz) | B2 (MHz) | B3 (MHz) |
|---|---|---|---|---|
| 16 Dec | 19:05:40 / 19:05:42 / 19:05:43 | 40.998459 | 27 | 9.954545 |
| 16 Dec | 19:14:59 / 19:15:00 / 19:15:01 | 40.998459 | 27 | 9.954545 |
| 17 Dec | 20:46:20 / 20:46:21 / 20:46:22 | 40.998459 | 27 | 41.095890 |
| 17 Dec | 20:47:46 / 20:47:47 / 20:47:48 | 40.998459 | 27 | 41.095890 |

- **Reference identity.** All four Baseline1 notes label B as SYSREF, state that PT was off, and identify a rubidium reference. The earlier 19:15 amplitude analysis called B1 the pilot. Treat that name as a software label pending wiring confirmation. The same frequency was labeled PT in later single-PM runs.
- **Optical input.** Baseline2 identifies B as undelayed optical. Its mean amplitude was 6.09 mV in the short 17 December 20:46 export and 62.92 mV in the following run.
- **Sideband identity.** Baseline3 labels B as LSB in all four sets. On 17 December it measured 41.095890 MHz, above the 27 MHz carrier. Verify the mixing convention or wiring before assigning an LSB sign from the note alone.
- **17 December hardware.** Both evening Baseline1 notes record the polarization Moku on, a physical splitter attenuating SYSREF, and PM3 as the source. Output A was enabled on both PM1 (300 mVpp) and PM3 (240 mVpp). Enabled outputs alone cannot establish cable routing.

## Source inventory

Span is the last timestamp minus the first. Each channel entry gives the measured mean frequency in MHz and mean I/Q magnitude in mV, computed as the mean of √(I² + Q²) over all samples. These magnitudes are distinct from configured input ranges and source peak-to-peak voltages.

| Export stem | Samples | Span (s) | Recorded inputs (MHz / mV) |
|---|---:|---:|---|
| Baseline1_20261216_190540 | 40,894 | 274.43 | A 27.000000 / 146.19 · B 40.998459 / 70.74 |
| Baseline2_20261216_190542 | 40,646 | 272.76 | A 27.000000 / 146.19 · B 27.000000 / 199.87 |
| Baseline3_20261216_190543 | 40,450 | 271.45 | A 27.000000 / 146.19 · B 9.954545 / 19.04 |
| Baseline1_20261216_191459 | 196,815 | 1320.80 | A 27.000000 / 146.16 · B 40.998459 / 70.73 |
| Baseline2_20261216_191500 | 196,583 | 1319.24 | A 27.000000 / 146.16 · B 27.000000 / 174.72 |
| Baseline3_20261216_191501 | 196,328 | 1317.53 | A 27.000000 / 146.16 · B 9.954545 / 19.04 |
| Baseline_20261216_201217 | 51,621 | 346.42 | 1 27.000000 / 146.06 · 2 27.000000 / 116.34 · 3 10.000000 / 349.67 |
| Baseline_20261216_202717 | 49,308 | 330.89 | 1 27.000000 / 68.58 · 2 27.000000 / 116.31 · 3 40.998459 / 33.52 |
| Baseline_20261216_204107 | 649,330 | 4357.57 | 1 27.000000 / 68.57 · 2 27.000000 / 116.32 · 3 40.998459 / 33.52 · 4 41.095890 / 190.18 |
| Baseline_20261217_115913 | 1,132,657 | 7601.13 | 1 27.000000 / 68.67 · 2 27.000000 / 116.43 · 3 40.998459 / 33.56 · 4 41.095890 / 190.05 |
| Baseline1_20261217_204620 | 2,832 | 19.00 | A 27.000000 / 148.26 · B 40.998459 / 72.84 |
| Baseline2_20261217_204621 | 2,163 | 14.51 | A 27.000000 / 148.26 · B 27.000000 / 6.09 |
| Baseline3_20261217_204622 | 2,181 | 14.63 | A 27.000000 / 148.26 · B 41.095890 / 192.20 |
| Baseline1_20261217_204746 | 34,395 | 230.81 | A 27.000000 / 148.28 · B 40.998459 / 72.84 |
| Baseline2_20261217_204747 | 34,198 | 229.49 | A 27.000000 / 148.28 · B 27.000000 / 62.92 |
| Baseline3_20261217_204748 | 33,985 | 228.06 | A 27.000000 / 148.28 · B 41.095890 / 192.24 |
| Baseline_20261218_183418 | 17,597 | 118.08 | 2 27.000000 / 132.75 · 3 27.000000 / 149.68 · 4 41.095890 / 190.14 |
