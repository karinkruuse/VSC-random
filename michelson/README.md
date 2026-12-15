# Clock-transfer and carrier analysis

For `Baseline1/2/3` exports with delayed carrier on all A inputs and B inputs
PT / undelayed carrier / SYSREF respectively, run:

```powershell
python -X utf8 michelson/analyze_delay_only_baseline.py --sysref-baseline 20261215_2007
```

Shared A traces synchronize the PM starts, preserving the programmed 7 s
delay. One clean archive retains all six channels. `pt_vs_sysref_phase_asd.png`
(also the usual `delay_only_nulls_phase_asd.png`) compares the uncorrected
`C-D(R)`, the PT-corrected null, the SYSREF-corrected null, and the old baseline.
Each correction uses `C-D(R)-(fC/fref)*ref+(fR/fref)*D(ref)`, with measured
full-record frequency ratios: approximately 2.25016 for the 11.99913 MHz PT
and 2.7 for the 10 MHz SYSREF at 27 MHz carrier. Both references are assumed
to witness board-clock phase relative to the PM clock. Signals are globally
detrended before combinations; all three current spectra use identical
valid samples, delayed masks and growing Welch windows. No signs, gains or
delay are optimized. `comparison_timeseries.png` shows the carrier pair,
PT, SYSREF and both corrected residuals in phase/frequency. Results are saved
under `plots/cancellation_search/<prefix>_sysref_baseline/`.

To range the physical delay and compare two saved clean runs:

```powershell
python -X utf8 michelson/analyze_delay_only_baseline.py --fit-delay michelson/plots/cancellation_search/20261214_184103_two_pm_baseline --compare-run michelson/plots/cancellation_search/comparison_20261214_134520_delay_only_baseline
```

This fits only the constant delay in
`C-D_tau(R)-(fC/fP)*P+(fR/fP)*D_tau(P)` over 6.5–7.5 s, minimizing integrated
phase PSD over 0.02–1 Hz. Pilot frequency ratios and the existing shared-A
start-time synchronization stay fixed. First-half fits are frozen for
second-half validation; separate second-half fits diagnose stability.
Delay histories in the validation block also remain in that block. Current
and delayed invalid samples are excluded across the entire search range.

Both runs use identical Welch window durations (300 s by default, shorter
if necessary), with matching frequency grids for the clock-related export
rates. Their different durations still give different averaging counts.
`delay_ranging_comparison_phase_asd.png` compares nominal and fitted nulls
over the full recordings and held-out halves. `delay_ranging_profiles.png`
shows the independent half-record fit profiles, and
`delay_ranging_inputs_phase_asd.png` compares raw-carrier readouts and
frequency-scaled pilots. No empirical gains or extra subtraction terms are
fitted. A shallow delay minimum need not precisely identify hardware delay.
`pilot_transfer_comparison_phase_asd.png` compares each uncorrected carrier
residual with the actual PT correction `fC/fP*P - fR/fP*D(P)` and the remaining
null, at the nominal delay. Correlation/coherence and matched-band RMS levels
are diagnostic only; they do not separate intrinsic PT measurement noise
from the physical clock fluctuations carried by that measurement.
Results and numerical provenance are embedded in PNG metadata, without
changing either clean archive. Refresh the standard analysis first if more
raw data have been downloaded.

For two PM1 instances with the same delayed carrier on both A inputs,
PM1_1 B as PT, and PM1_2 B as raw carrier:

```powershell
python -X utf8 michelson/analyze_delay_only_baseline.py --two-pm 20261214_184103
```

Only the duplicated A signal sets the constant start-time offset. Five
0.1–2 Hz phase-correlation windows validate it against the acquisition
timestamps; no physical raw-to-output delay is fitted out. The same-Moku
sample rate is preserved. The clean archive retains all four channels.
`carrier_and_null_phase_asd.png` (also `delay_only_nulls_phase_asd.png`)
shows the raw carrier, delayed carrier, `C-D(R)` before PT correction,
the corrected null, and the old baseline. Every current curve uses identical
valid samples and Welch windows after the first 7 s of delay history.
`comparison_timeseries.png` shows the carrier pair, pilot, and residuals.
Results are under `plots/cancellation_search/<prefix>_two_pm_baseline/`.
Add `--carriers` in other analysis modes to include individual carrier ASDs.

For a single-phasemeter comparison with input 1 raw carrier, input 2 delayed
carrier, and input 3 board-reference pilot, run:

```powershell
python -X utf8 michelson/analyze_delay_only_baseline.py --comparison ../QPR/comparison_20261214_133329.npy --reference-run michelson/plots/cancellation_search/20261214_110_delay_only_baseline
```

The recorded header must confirm that channel mapping. No synchronization
shift is applied to these simultaneous channels. The phase ASD shows
`C-D(R)` before and after the physical PT correction
`-(fC/fP)*P+(fR/fP)*D(P)`, plus the old baseline. The optional `--reference-run`
overlays the previous corrected raw-carrier spectrum on its original frequency
grid; this is a visual comparison of different recording durations, not a
matched-window noise ratio. `comparison_timeseries.png` shows the raw/delayed
carriers, PT, and residuals in phase/frequency. One verified clean archive and
the PNGs are kept under `plots/cancellation_search/<file_stem>_delay_only_baseline/`.
The delay defaults to 7 s; use `--delay` if the programmed delay changed.

For the PM1-only **pure-delay baseline**, without mixing the delayed signal
with an undelayed optical phase, run:

```powershell
python -X utf8 michelson/analyze_delay_only_baseline.py --prefix 20261214_104
```

For the newer exports, use `--prefix 20261214_110`. If the original exports
for a prefix have been removed, the script verifies and reuses that run's
existing clean archive. You can also select saved data explicitly:

```powershell
python -X utf8 michelson/analyze_delay_only_baseline.py --clean michelson/plots/cancellation_search/20261214_104_delay_only_baseline
```

Keep `analyze_delay_only_baseline.py`, `clock_run_utils.py`,
`phase_counter_unwrap.py`, `DL Baseline/sync_two_mokus.py`, and the baseline
CSV. This workflow does not import the older carrier/model/plotting scripts.

This layout has the same delayed carrier on all three input A channels,
USB on PM1_1 B, the board-reference pilot on PM1_2 B, and the undelayed
raw carrier on PM1_3 B. Five independent shared-A phase-correlation windows
set each constant start offset; acquisition headers validate the result.
The physical delay is preserved, with no clock-rate fitting. Channels are
checked for amplitude loss and phase-counter discontinuities before saving
one verified `synchronized_clean.npz` under
`plots/cancellation_search/<prefix>_delay_only_baseline/`.

Fixed-tone baseline runs are now cut automatically before the first sustained
runaway or amplitude loss: frequency departure above the larger of 1 Hz and
20 robust standard deviations, or amplitude below 30%, lasting at least one
second. A `delay + 2 s` guard precedes the cut. The test uses recorded signal
health, not the cancellation residual. Timing fits use only the retained
quiet interval. Original source exports are not modified.
Verified counter wraps inside retained data are unwrapped, with crossing and
interpolation guards saved as `affine_<role>_phase_valid` masks. Global trend
fits exclude invalid samples; spectral windows touching either current or
delayed invalid samples are omitted, without joining data across gaps.

The script now makes one phase ASD figure, saved under the usual
`delay_only_nulls_phase_asd.png` name and also under
`carrier_minus_usb_vs_baseline_phase_asd.png`, with three lines:
PM1_1 input A minus input B (carrier minus USB, without PT correction),
the PT-corrected carrier-minus-delayed-raw-carrier null (blue), and the old
`measured noises/baseline.csv` measurement. The raw-carrier null uses
`PM1_3 A - D(PM1_3 B) - (fC/fP)*PM1_2 B + (fR/fP)*D(PM1_2 B)` with
full-record measured frequency ratios and the nominal delay. Use `--baseline PATH`
to supply a different reference. The baseline is plotted in its stored
cycles/sqrt(Hz) units; the CSV does not document its original RF frequency,
so no frequency rescaling is applied. Display averaging operates on power.

All phase channels are linearly detrended once over the whole record before
delays and subtraction; Welch windows also use linear detrending. Both current
curves use identical windows after excluding the first delay interval, where
delayed raw-carrier and pilot history is unavailable. Original phase ramps
and all channels remain in the clean archive. The default physical delay is
7 s (`--delay` changes it when synchronizing a new run). This mode does not
produce standalone PT/raw-carrier spectra or time-series plots.

Welch windows now grow with the measurement: by default each window uses
half the longest continuous valid interval, with 50% overlap. Thus the first
nonzero frequency is approximately `2 / duration`, without the old 300 s cap.
Longer windows extend frequency coverage at the cost of fewer independent
averages. To choose a duration explicitly, add `--window-seconds 10000`
(or `--window-seconds 300` for the older averaging). Requested windows are
limited to the available data. The console reports the actual duration,
window length, first spectral bin, and number of accepted windows.

To audit exported frequency against frequency calculated by differentiating
phase, on the saved data without changing synchronization or the default plot:

```powershell
python -X utf8 michelson/analyze_delay_only_baseline.py --check-phase-frequency michelson/plots/cancellation_search/20261214_104_delay_only_baseline
```

This also regenerates the carrier-minus-USB / old-baseline phase plot, then
writes `phase_frequency_consistency.png`, comparing the carrier,
shared-A subtraction and both physical PT nulls on identical 120 s Welch
windows. All quantities are detrended across the full record, and these
audit windows use the same linear detrending for phase and frequency. The
numerical phase derivative is also checked against `2*pi*f*phase_ASD` and
against the coherence with exported frequency. Phase units are cycles.
The audit does not assume the separately logged frequency differences resolve
the much smaller phase differences, and does not infer a particular
instrument filtering/aliasing mechanism from these exported data alone.

Run the current analysis from the workspace root, using the date/time prefix
of the downloaded exports:

```powershell
python -X utf8 michelson/analyze_carrier_run.py --prefix 20261211_1441
```

The default input directory is `C:/Users/kakruu/Desktop/stuff/QPR`.
The script identifies the three PM1 instances from their channel frequencies,
synchronizes PM1 instances from duplicate inputs, and uses the shared pilots
for synchronization between machines. It saves one verified
`synchronized_clean.npz`, the time series, carrier phase/frequency ASDs,
pilot-corrected carrier ASDs, and baseline diagnostics under
`plots/cancellation_search/<prefix>_carriers/`.

Intentional frequency excursions stay in the synchronized data and full-record
spectra. For a run with deliberate excursions, record that fact with
`--excursions-intentional`. Quiet-section diagnostics are separate figures.
There are no JSON sidecars, intermediate data archives, or PDF outputs.

The newer carrier/USB, carrier/PT, raw-PD/PT layout is detected from the
export headers, for example:

```powershell
python -X utf8 michelson/analyze_carrier_run.py --prefix 20261213_18464 --direct-modulation 11000000 14000000
```

Here the raw PD channel is saved and plotted only as a time series (also
`raw_pd_timeseries.png`), and is excluded from all ASDs and model combinations.
The two pilot copies validate same-Moku header timing; the pilot off/on marker
sets between-Moku timing. The initial marker and settling interval are cut.
Short exports use shorter Welch windows and have correspondingly coarse
frequency resolution. There is no assumed PM1 LSB in this layout.

For `carrier BN + raw PD - delayed raw PD` (delay 7 s), use:

```powershell
python -X utf8 michelson/analyze_carrier_run.py --subtract-raw-pd michelson/plots/cancellation_search/20261213_18464_carriers
```

This defaults to the PM1 carrier BN; add `--carrier-role C2` for PM2. It
adds the undelayed PD and subtracts the delayed PD; `--pd-local-sign -1`
reproduces the earlier minus/minus version. It
globally detrends the source channels before the delay and subtraction, then
plots time series and phase/frequency ASDs against the uncorrected carrier
on identical support. The first 7 s are omitted where delayed PD history is
unavailable. The raw PD still has no standalone ASD in the usual workflow.

To fit raw-PD coefficients and range the delay for this combination:

```powershell
python -X utf8 michelson/range_good_clock_run.py --fit-raw-pd michelson/plots/cancellation_search/20261213_18464_carriers
```

It fits `C+a*PD-b*PD(t-tau)` over 0.02–1 Hz phase-noise power, keeping the
carrier coefficient at one. It compares delay only, a shared PD gain, and
two independent PD gains over 6.5–7.5 s. Fits from the first half are frozen
for second-half phase/frequency ASDs and time series; independent second-half
fits check stability. The shared-gain delay profile is also saved. No source
data, synchronization parameters, or nominal-delay plots are changed. These
effective spectral coefficients are not an independent hardware calibration.

To add physical PT correction to that frozen raw-PD fit:

```powershell
python -X utf8 michelson/range_good_clock_run.py --raw-pd-pilot-correction michelson/plots/cancellation_search/20261213_18464_carriers
```

Each readout is first corrected by subtracting `(RF frequency / pilot
frequency)` times its paired pilot. The carrier uses its own PM pilot; the
raw PD uses the pilot recorded in the raw-PD PM instance. The complete added
correction is `-kc*PT_C-a*kr*PT_PD+b*kr*delayed(PT_PD)`. Frequency ratios are
measured in the training half, then frozen. PD gains, delay and synchronization
remain unchanged, and the same second-half validation spectra are compared.

For the Dec 13 PM1-only comparison (PM1_1/PM1_2 digital copies of one carrier
input, PM1_3 another physical output from the same delay board):

```powershell
python -X utf8 michelson/analyze_carrier_run.py --prefix 20261213_17305 --pm1-carriers-only
```

Same-Moku acquisition timestamps align the recordings. The digital-copy pair
validates timing; no waveform alignment is fitted between physical board
outputs, preserving any actual signal delay. It saves one verified clean
archive, carrier/difference time series, and phase/frequency ASDs. The earlier
PM2 carrier difference is shown as a reference using the same Welch window
duration, with its recording kept separate.

For the configuration with an unmodulated reference and direct 11/14 MHz
EOM drives, use:

```powershell
python -X utf8 michelson/analyze_carrier_run.py --prefix 20261211_180 --direct-modulation 11000000 14000000
```

The broad `180` prefix groups the PM2 export starting at 18:05:59 with PM1
exports starting just after 18:06. In this configuration the model uses
PM1 USB minus carrier and PM2 LSB minus carrier, with gains 27/14 and 27/11.
It also checks the four discrete sign combinations on separate training and
validation halves, while retaining the literal physical signs in the main
plots. Gains and the programmed 7 s delay remain fixed.

For a long direct-EOM recording, add `--low-frequency` to also save null
comparison ASDs with up to 20000 s Welch windows (50 microhertz bin spacing
when the run is long enough). These are separate `_low_frequency` PNGs;
the usual 300 s comparison plots retain their original settings.

Short recordings are supported. A shared pilot off/on feature can set the
time offset; pilot frequency ratios outside that feature set the clock-rate
conversion. A pilot outage does not cut otherwise valid optical channels.
Pilot-invalid samples have explicit masks in the same clean archive, and
spectral windows touching the outage, settling interval, or required delayed
outage are omitted. Disjoint stretches are never concatenated.

Before forming combinations or delayed copies, the current pipeline removes
one linear trend from each phase and frequency channel across the full retained
record. All valid samples participate in this fit; pilot outages are excluded.
The original ramps remain in `synchronized_clean.npz`, and trend coefficients
are recorded in analysis metadata. Welch windows still use linear phase
detrending and mean frequency subtraction to control spectral leakage.

To redraw only the time series or pilot-corrected spectra:

```powershell
python -X utf8 michelson/plot_good_clock_timeseries.py --run-dir michelson/plots/cancellation_search/20261211_1441_carriers
python -X utf8 michelson/plot_carrier_pilot_nulls.py --run-dir michelson/plots/cancellation_search/20261211_1441_carriers
```

Carrier-minus-sideband time series and ASDs are included in new analyses.
To recreate only these plots from the saved synchronized data:

```powershell
python -X utf8 michelson/analyze_carrier_run.py --carrier-sideband-only michelson/plots/cancellation_search/20261211_180_carriers
```

These differences use the carrier from each sideband's own PM instance when
available. Time series show the original differences. When modulation
frequencies are recorded, the ASDs also show dashed PT-corrected curves using
the physical modulation/pilot ratio and local PT minus the remote PT delayed
by 7 s. Raw and corrected ASDs use identical windows excluding pilot dropouts,
settling and delayed dropout intervals. No signs or coefficients are fitted.
The ASD zoom marks the expected `n/7 Hz` zeros of a 7 s delayed difference.

To check the physical delay on a saved direct-EOM run:

```powershell
python -X utf8 michelson/range_good_clock_run.py --run-dir michelson/plots/cancellation_search/20261211_1857_carriers
```

This fits the full-model null and the two PT-assisted nulls separately over
6.5–7.5 s, minimizing 0.02–1 Hz phase-noise power. It fits the first half and
validates the frozen delay on the second half, with independent second-half
fits to check stability. Pilot timing, physical gains and signs stay fixed.
It saves fit profiles and validation ASDs without changing the saved data or
the nominal-delay analysis plots. A boundary minimum or inconsistent halves
does not establish a better physical delay.

To extract the differential ADC input-noise ASD from PM2 carrier minus wrong
carrier, assuming the reciprocal topology `(1+D)*(p1-p2)`:

```powershell
python -X utf8 michelson/plot_pm2_wrong_carrier.py --extract-input-noise michelson/plots/cancellation_search/20261211_1857_carriers
```

It divides the unbinned PSD by `4*cos(pi*f*tau)^2`, using the programmed 7 s
delay and the same valid Welch windows as the null comparison. Bins with
transfer magnitude below 0.5 or within two frequency bins of a transfer zero
are omitted, without interpolation. This gives differential input-equivalent
noise assuming negligible additional output noise; it does not separate the
two input noises. Only phase/frequency PNGs are saved, with numerical spectra
embedded in their metadata. The clean data remain unchanged.

For interpretation, the confirmed reciprocal routing is
`B229=D(p1)-p2`, `B231=D(p2)-p1`. Their difference is
`(1+D)*(p1-p2)`, so differing ADC input phases produce half-integer dips
without an incorrect mixer sign. The file-model zero for the carrier
difference assumes identical input phases. Likewise, the plotted
round-trip combination can retain differential input noise; its label
does not imply that this contribution must vanish in the actual setup.

If the identical additive input phase fluctuation is shared coherently by
carrier and sidebands at each ADC input, it cancels in each carrier–sideband
difference. Its round-trip contribution is then `(1+D)^2*(p1-p2)` (up to
overall output-order sign). The ASD gain is `4*cos(pi*f*tau)^2` from the
extracted input difference, or `2*abs(cos(pi*f*tau))` from the raw PM2 carrier
difference. Compare this fixed prediction with the measured round-trip ASD:

```powershell
python -X utf8 michelson/plot_pm2_wrong_carrier.py --compare-roundtrip michelson/plots/cancellation_search/20261211_1857_carriers
```

This compares existing spectra on identical windows without refitting any
coefficient. Equal noise levels in carrier and sideband bands alone are a
weaker assumption: their phase coherence and any frequency scaling matter.

## Retained analyses

| Script | Purpose |
|---|---|
| `analyze_carrier_run.py` | Current four-export carrier workflow |
| `analyze_long_clock_transfer.py` | Original good 27.66-hour run, full fixed-gain model |
| `restyle_good_clock_run.py` | Good-run presentation ASDs; `--window-seconds 20000` extends the frequency range |
| `range_good_clock_run.py` | Physical common-delay and independent-path delay fits with held-out validation |
| `analyze_27mhz_file_model.py` | Numbered model intermediate combinations from a clean archive |
| `cut_latest_clock_run.py` | Dec 10–11 sustained sideband-loss detection and pre-loss crop |
| `analyze_unwrapped_clock_run.py` | Frequency-verified counter unwrapping and spectra for that cropped run |
| `plot_good_clock_timeseries.py` | Clean phase/frequency time series, carriers and their same-PM2 difference |
| `plot_carrier_pilot_nulls.py` | Carrier comparisons with physical pilot clock correction |
| `plot_pm2_wrong_carrier.py` | Good-run PM2 carrier, wrong carrier, and difference ASDs |
| `plot_carrier_baseline_diagnostics.py` | Good-run baseline and phase/amplitude diagnostics |
| `compare_dec11_carriers.py` | Matched-window comparison of the two Dec 11 runs and the good run |

Shared functions live in `clock_run_utils.py`, `clock_transfer_model.py`, and
`phase_counter_unwrap.py`. The `DL Baseline` synchronization and spectral
helpers are also required; retain that directory.

The eight original reference scripts from earlier experiments are retained:
`asd_clocknoise_corr.py`, `first_look_at_data.py`, `load_phasemeter_data.py`,
`load_phasemeter_data copy.py`, `sync_clocknoise_corr.py`,
`sync_clocknoise_corr_corr2ref.py`, `sync_phasemeters.py`, and
`unequal_fitted_delays.py`. These are historical references and have their own
older dataset paths. Superseded exploratory scripts and their obsolete tests
have been removed. Existing measurement files and figures are unchanged.

## Checks

```powershell
python -X utf8 -m unittest discover -s michelson -p "test_*.py"
```

The remaining tests cover physical model cancellation with both modulation
configurations, physical-delay and pilot-marker recovery, lock-loss selection,
counter unwrapping, spectral gaps, and archive verification.
