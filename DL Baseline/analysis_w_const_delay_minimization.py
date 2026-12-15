import numpy as np
from plot_frequency_labels import annotate_beat_notes
import matplotlib.pyplot as plt
from pathlib import Path
from scipy.signal import detrend, welch
from scipy.optimize import minimize_scalar
from pytdi.dsp import timeshift

# ── CONFIG ────────────────────────────────────────────────────────────────
filename = '2xBW_test/ADS250_DAC125_20261125_085950'
delay_s_init = 6.1
fmin = 8e-4
fmax = 1
# Fit where the phase changes constrain delay. Low-frequency residual noise
# dominates the integrated 1e-4--1 Hz power and biases the delay estimate.
fit_fmin = 0.1
fit_fmax = 5.0
fit_resolution = 1e-3
original_channel = 1
delayed_channels = (2, 3)
channel_labels = {2: 'mixed', 3: 'unmixed'}
PT_channel = 4
search_width = 0.1
interpolation_order = 31

base_dir = Path(__file__).resolve().parent
plot_prefix = base_dir / 'plots' / filename
plot_prefix.parent.mkdir(parents=True, exist_ok=True)

# ── 1. LOAD ───────────────────────────────────────────────────────────────
data = np.load(base_dir / 'data' / f'{filename}.npy')

def col(name):
    return data[name].copy()

t  = col('Time (s)')
fs = 1.0 / np.median(np.diff(t))

start_time = 0 * 60 * 60
end_time   = 0 * 60 * 60

print(f"Samples: {len(t)} | fs ≈ {fs:.4f} Hz | duration ≈ {t[-1]-t[0]:.1f} s or {(t[-1]-t[0])/3600:.2f} hours")

def load_channel(ch):
    pfx = f'Input {ch} '
    return {
        'freq':  col(pfx + 'Frequency (Hz)'),
        'phase': col(pfx + 'Phase (cyc)'),
    }

channels = {ch: load_channel(ch) for ch in
            {original_channel, *delayed_channels, PT_channel}}

# ── 2. INITIAL CROPPING ───────────────────────────────────────────────────
def crop_time(t, data_dict, t_start=0, t_end=0):
    i0 = np.searchsorted(t, t[0] + t_start)
    i1 = np.searchsorted(t, t[-1] - t_end)

    if i0 >= i1:
        raise ValueError("Cropping removed entire dataset")

    sl = slice(i0, i1)
    t_new = t[sl]

    out = {}
    for ch in data_dict:
        out[ch] = {k: v[sl] for k, v in data_dict[ch].items()}

    return t_new, out

t, channels = crop_time(t, channels, start_time, end_time)

# ── 3. DERIVED SIGNAL ─────────────────────────────────────────────────────

print("Computing jitter from channel {}".format(PT_channel))
t_jitter = channels[PT_channel]['phase'] / channels[PT_channel]['freq']

# ── 4. GLOBAL FIXES (CRITICAL) ────────────────────────────────────────────

# ---- FIXED PSD SETTINGS (no dependency on delay!)
nperseg_fixed = int(fs / fmin)
nperseg_fit = int(fs / fit_resolution)

# ---- FIXED CROPPING (use worst-case delay)
delay_bounds = (delay_s_init - search_width, delay_s_init + search_width)
max_delay = max(abs(bound) for bound in delay_bounds)
max_delay_samples = max_delay * fs
# Include the interpolation stencil as well as the largest tested delay.
n_crop_fixed = int(np.ceil(max_delay_samples)) + (interpolation_order + 1) // 2
if 2 * n_crop_fixed >= len(t):
    raise ValueError("Dataset too short for the requested delay search")

# ── 5. CORE PIPELINE ──────────────────────────────────────────────────────
def compute_tdi(delay_s, delayed_channel):

    delay_samples = delay_s * fs

    # Both measured delayed channels already contain the physical delay:
    # delay Ch1 to align with the selected channel.
    # Ch4 is used only to estimate timing jitter.
    original_phase_dly = timeshift(
        channels[original_channel]['phase'], -delay_samples, order=interpolation_order)
    original_freq_dly = timeshift(
        channels[original_channel]['freq'], -delay_samples, order=interpolation_order)
    tj_dly = timeshift(t_jitter, -delay_samples, order=interpolation_order)

    # --- FIXED cropping
    sl = slice(n_crop_fixed, -n_crop_fixed)

    delayed_phase = channels[delayed_channel]['phase'][sl]

    original_phase_dly = original_phase_dly[sl]
    original_freq_dly = original_freq_dly[sl]

    tj     = t_jitter[sl]
    tj_dly = tj_dly[sl]

    # --- better detrending (important for low-f sanity)
    delayed_phase_d = detrend(delayed_phase, type='linear')
    original_phase_d = detrend(original_phase_dly, type='linear')
    tj_d        = detrend(tj, type='linear')
    tj_dly_d    = detrend(tj_dly, type='linear')

    # --- TDI
    tdi = (
        delayed_phase_d
        - original_phase_d
        - original_freq_dly * (tj_d - tj_dly_d)
    )

    return tdi

# ── 6. COST FUNCTION ──────────────────────────────────────────────────────
def band_power(x, low, high, nperseg):
    f, psd = welch(x, fs=fs, nperseg=min(nperseg, len(x)), detrend='constant')
    mask = (f >= low)
    if high is not None:
        mask &= (f <= high)
    if np.count_nonzero(mask) < 2:
        raise ValueError("Frequency band contains fewer than two PSD bins")
    return np.trapezoid(psd[mask], f[mask])


def tdi_cost(delay_s, delayed_channel):
    return band_power(compute_tdi(delay_s, delayed_channel), fit_fmin, fit_fmax, nperseg_fit)

# ── 7. OPTIMIZATION ───────────────────────────────────────────────────────
def optimize_channel(delayed_channel):
    initial_cost = tdi_cost(delay_s_init, delayed_channel)
    cost_scale = max(initial_cost, np.finfo(float).tiny)
    # Search a small offset so the full ~6 s delay does not limit precision.
    result = minimize_scalar(
        lambda offset: tdi_cost(delay_s_init + offset, delayed_channel) / cost_scale,
        bounds=(-search_width, search_width),
        method='bounded',
        options={'xatol': 1e-9, 'maxiter': 500}
    )
    if not result.success:
        raise RuntimeError(f"Ch{delayed_channel} delay optimization failed: {result.message}")
    result.x += delay_s_init
    result.fun *= cost_scale
    return {'optimization': result, 'delay_opt': result.x,
            'initial_fit_rms': np.sqrt(initial_cost),
            'fit_rms': np.sqrt(result.fun)}


results = {ch: optimize_channel(ch) for ch in delayed_channels}

# ── 8. COST LANDSCAPE (TURN THIS ON IF CONFUSED) ───────────────────────────
if False:
    delays = np.linspace(delay_s_init - search_width, delay_s_init + search_width, 40)
    plt.figure()
    for ch in delayed_channels:
        costs = [tdi_cost(d, ch) for d in delays]
        line, = plt.plot(delays, costs, '-o', ms=3, label=f'Ch{ch}')
        plt.axvline(results[ch]['delay_opt'], color=line.get_color(), ls=':')
    plt.xlabel('Delay (s)')
    plt.ylabel(f'Integrated PSD ({fit_fmin:g}--{fit_fmax:g} Hz)')
    plt.legend()
    plt.tight_layout()
    annotate_beat_notes(plt.gcf(), data, roles={original_channel: 'input', **{ch: 'delayed output' for ch in delayed_channels}, PT_channel: 'timing reference'})
    plt.savefig(f'{plot_prefix}_delay_scan.png', dpi=200)

# ── 9. FINAL ASD ──────────────────────────────────────────────────────────
def compute_asd(x, nperseg=nperseg_fixed):
    f, psd = welch(x, fs=fs, nperseg=min(nperseg, len(x)), detrend='constant')
    return f, np.sqrt(psd)

print(f"\nFit band: {fit_fmin:g}--{fit_fmax:g} Hz | reporting band: {fmin:g}--{fmax:g} Hz")
report_resolution = fs / min(nperseg_fixed, len(t) - 2 * n_crop_fixed)
print(f"Reporting PSD bin spacing: {report_resolution:.6g} Hz "
      f"(lowest included bin: {np.ceil(fmin / report_resolution) * report_resolution:.6g} Hz)")
print(f"Initial delay for both channels: {delay_s_init:.10f} s")
for ch, result in results.items():
    result['tdi_opt'] = compute_tdi(result['delay_opt'], ch)
    result['tdi_init'] = compute_tdi(delay_s_init, ch)
    result['initial_reporting_rms'] = np.sqrt(band_power(
        result['tdi_init'], fmin, fmax, nperseg_fixed))
    result['reporting_rms'] = np.sqrt(band_power(
        result['tdi_opt'], fmin, fmax, nperseg_fixed))
    # Plot long segments down to fmin, independently of the shorter fit PSD.
    f, result['asd_opt'] = compute_asd(result['tdi_opt'], nperseg=nperseg_fixed)
    _, result['asd_init'] = compute_asd(result['tdi_init'], nperseg=nperseg_fixed)
    _, result['asd_input'] = compute_asd(
        detrend(channels[ch]['phase'][n_crop_fixed:-n_crop_fixed]),
        nperseg=nperseg_fixed)
    print(f"\nCh{ch} ({channel_labels[ch]}): optimal delay {result['delay_opt']:.10f} s")
    print(f"  Fit-band RMS: {result['initial_fit_rms']:.6e} -> {result['fit_rms']:.6e} cyc")
    print(f"  Reporting-band RMS: {result['initial_reporting_rms']:.6e} -> {result['reporting_rms']:.6e} cyc")

ch_a, ch_b = delayed_channels
print(f"\nCh{ch_b} - Ch{ch_a} fitted delay: "
      f"{(results[ch_b]['delay_opt'] - results[ch_a]['delay_opt']) * 1e6:.3f} us")

fig, axes = plt.subplots(2, 2, figsize=(13, 9), sharex=True)
for ax, ch in zip(axes[0], delayed_channels):
    result = results[ch]
    ax.loglog(f[1:], result['asd_input'][1:], label='Before cancellation', alpha=0.6)
    ax.loglog(f[1:], result['asd_init'][1:], label=f'Initial: {delay_s_init:.7f} s', alpha=0.7)
    ax.loglog(f[1:], result['asd_opt'][1:], label=f"Optimized: {result['delay_opt']:.10f} s", lw=1.2)
    ax.set_title(f'Ch{ch} ({channel_labels[ch]}) vs Ch{original_channel}')
    ax.set_ylabel('ASD (cyc / √Hz)')
axes[0, 1].set_ylim(axes[0, 0].get_ylim())

for ch in delayed_channels:
    axes[1, 0].loglog(f[1:], results[ch]['asd_opt'][1:],
                       label=f'Ch{ch} ({channel_labels[ch]})', lw=1)
axes[1, 0].set_title('Clock-corrected residuals, independently fitted delays')
axes[1, 0].set_ylabel('ASD (cyc / √Hz)')
ratio = np.divide(results[ch_b]['asd_opt'], results[ch_a]['asd_opt'],
                  out=np.full_like(f, np.nan), where=results[ch_a]['asd_opt'] > 0)
axes[1, 1].loglog(f[1:], ratio[1:], lw=0.8, label=f'Ch{ch_b} / Ch{ch_a}')
axes[1, 1].axhline(1, color='k', ls='--', lw=0.8, label='Equal ASD')
axes[1, 1].set_title(f'Residual ASD ratio (>1: Ch{ch_b} higher)')
axes[1, 1].set_ylabel('ASD ratio')
for ax in axes.flat:
    ax.grid(True, which='both', ls='--', alpha=0.4)
    ax.legend(fontsize=8)
for ax in axes[1]:
    ax.set_xlabel('Frequency (Hz)')
asd_segment_samples = min(nperseg_fixed, len(t) - 2 * n_crop_fixed)
asd_segment_s = asd_segment_samples / fs
fig.suptitle(f'{Path(filename).name}: fit {fit_fmin:g}--{fit_fmax:g} Hz, timing reference Ch{PT_channel}\n'
             f'ASD segments: {asd_segment_s:.1f} s; bin spacing: {fs / asd_segment_samples:.6g} Hz')
fig.tight_layout()
annotate_beat_notes(fig, data, roles={original_channel: 'input', **{ch: 'delayed output' for ch in delayed_channels}, PT_channel: 'timing reference'})
fig.savefig(f'{plot_prefix}_opt_const_delay.png', dpi=200)

# Keep both spectra and fitted parameters for comparisons without rerunning.
spectra = {'f': f, 'fs': fs, 'fit_band': [fit_fmin, fit_fmax],
           'reporting_band': [fmin, fmax], 'asd_segment_s': asd_segment_s,
           'duration_s': t[-1] - t[0], 'asd_segment_samples': asd_segment_samples}
summary = []
for ch, result in results.items():
    for key in ['asd_opt', 'asd_init', 'asd_input', 'delay_opt']:
        spectra[f'{key}_ch{ch}'] = result[key]
    summary.append([ch, result['delay_opt'], result['initial_fit_rms'],
                    result['fit_rms'], result['initial_reporting_rms'],
                    result['reporting_rms']])
np.savez(f'{plot_prefix}_asd.npz', **spectra)
np.savetxt(f'{plot_prefix}_channel_comparison.csv', summary, delimiter=',',
           header='channel,delay_s,initial_fit_rms_cyc,optimized_fit_rms_cyc,'
                  'initial_reporting_rms_cyc,optimized_reporting_rms_cyc',
           comments='')
