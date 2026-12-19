# December 17 noon sections and evening comparisons

The first noon section starts 20 minutes after the clean start (12:19:15 CET) and stops at 13:40; the second runs from 13:40 to the end. The later evening recordings use their full valid delayed support. No new cuts inside these sections; the 13:49 disturbance is included.

Whole-record phase detrending before forming delayed combinations. Measured-frequency gains, actual 7 s delay, no fitted subtraction. Welch RMS uses identical 128 s Hann windows with 50% overlap and linear window detrending. Durations and averaging counts differ; each LPSD curve retains its own low-frequency limit.

| Selection | Duration [h] | Welch averages | PT null 0.02–1 Hz | SYSREF null 0.02–1 Hz | Carrier-free difference 0.02–1 Hz | PT null 1–10 Hz | SYSREF null 1–10 Hz | Carrier-free difference 1–10 Hz |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 17 Dec 12:19–13:40 | 1.346 | 74 | 0.602 | 1.200 | 1.132 | 0.630 | 0.819 | 0.851 |
| 17 Dec 13:40–18:15 | 4.592 | 257 | 0.953 | 1.950 | 1.594 | 0.641 | 0.840 | 0.869 |
| 17 Dec 19:02, optical | 1.408 | 78 | 4.045 | 2.905 | 5.034 | 3.047 | 1.931 | 4.004 |
| 17 Dec 20:47, electrical | 0.411 | 22 | 3.835 | 2.476 | 5.125 | 3.001 | 1.890 | 3.977 |
| 17 Dec 21:24, electrical | 11.753 | 660 | 3.809 | 2.382 | 5.120 | 3.040 | 1.902 | 4.029 |

RMS units: µcycles. The carrier-free difference is the PT-corrected null minus the SYSREF-corrected null, so both carrier time streams cancel exactly.

[Welch spectra](plots/cancellation_search/Baseline_20261217_115913_delay_only_baseline/noon_split_vs_evening_nulls_phase_asd.png)

[LPSD spectra](plots/cancellation_search/Baseline_20261217_115913_delay_only_baseline/noon_split_vs_evening_nulls_phase_asd_lpsd.png)
