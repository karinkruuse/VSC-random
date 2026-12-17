"""Seven-second QPR baseline with a simultaneous SYSREF-derived sideband."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
from analyze_delay_only_baseline import (
    BASE, STYLE, estimate_run_delay, log_average_power, plt, reference_corrected_null,
    synchronize, whole_record_detrend, windowed_psd,
)

LABELS = {'raw': 'Carrier − delayed raw', 'pt': 'Carrier − delayed raw (PT corrected)',
          'sb_raw': 'Carrier − SB', 'sb': 'Carrier − SB (PT corrected)',
          'opposite': 'Carrier − SB (opposite PT sign)'}
COLORS = ['#646b73', '#3231b7', '#b57920', '#007550', '#9c4a99']


def combinations(t, data, freq, delay):
    def delayed(role):
        return CubicSpline(t, data[role], extrapolate=False)(t-delay)

    raw, pilot = delayed('PD1'), delayed('P1')
    pt = reference_corrected_null(data['C1'], raw, data['P1'], pilot,
                                  freq['C1'], freq['PD1'], freq['P1'])
    # Use the carrier on the same instrument as SB. Board-minus-PM
    # timing noise enters C-SB with coefficient f_C-f_SB.
    diff = data['C1_duplicate_SB'] - data['SB']
    correction = (freq['C1_duplicate_SB']-freq['SB'])/freq['P1'] * data['P1']
    return dict(raw=data['C1']-raw, pt=pt, sb_raw=diff,
                sb=diff-correction, opposite=diff+correction)


def analyze(source, args):
    fit = estimate_run_delay(source) if args.estimate_delay else None
    out = source.parent / 'delay_fit' if fit else source.parent
    out.mkdir(exist_ok=True)
    with np.load(source, allow_pickle=False) as z:
        meta = json.loads(str(z['metadata_json']))
        delay = fit['applied_s'] if fit else meta['delay_s']
        t = z['time_s']
        fs = 1/meta['dt_s']
        roles = ('C1', 'PD1', 'P1', 'C1_duplicate_SB', 'SB')
        amplitudes = {k: np.hypot(z[f'affine_{k}_I_V'], z[f'affine_{k}_Q_V'])
                      for k in ('C1_duplicate_sync', 'P1', 'C1', 'PD1', 'C1_duplicate_SB', 'SB')}
        masks = {k: z[f'affine_{k}_phase_valid'] > .5 for k in roles}
        freq = {k: float(z[f'affine_{k}_frequency'][masks[k]].mean()) for k in roles}
        valid = np.logical_and.reduce(list(masks.values()))
        for k in ('PD1', 'P1'):
            valid &= np.interp(t-delay, t, masks[k].astype(float), left=0, right=0) > .999
        traces = {}
        for quantity in ('phase', 'frequency'):
            data = {k: whole_record_detrend(t, z[f'affine_{k}_{quantity}'], valid=masks[k])[0]
                    for k in roles}
            traces[quantity] = combinations(t, data, freq, delay)
    edges = np.diff(np.r_[False, valid, False].astype(int))
    longest = int(np.max(np.flatnonzero(edges == -1)-np.flatnonzero(edges == 1), initial=0))
    n = min(longest, round(args.window_seconds*fs)) if args.window_seconds else 2*(longest//4)
    if n < 8:
        raise ValueError('Insufficient continuous support for a spectral window')
    gain = (freq['SB']-freq['C1_duplicate_SB'])/freq['P1']
    sideband = "LSB" if gain < 0 else "USB"
    report = dict(sideband=sideband, delay_s=delay, delay_fit=fit, frequencies_Hz=freq, SB_pilot_gain=gain,
                  SB_formula='C3-SB+(fSB-fC3)/fPT*PT',
                  PT_formula='C2-D(R)-fC2/fPT*PT+fR/fPT*D(PT)',
                  RMS_cycles_0p02_to_1_Hz={})
    spectra = {}
    for key, x in traces['phase'].items():
        f, power, settings = windowed_psd(x, fs, n, valid=valid, detrend='linear')
        band = (f >= .02) & (f <= 1)
        if band.sum() > 1:
            report['RMS_cycles_0p02_to_1_Hz'][key] = float(np.sqrt(np.trapezoid(power[band], f[band])))
        spectra[key] = log_average_power(f, power)
    report['windows'] = settings
    if args.baseline.is_file():
        b = np.loadtxt(args.baseline, delimiter=',', skiprows=1, ndmin=2)
        b = b[np.isfinite(b).all(axis=1) & (b[:, 0]>0) & (b[:, 1]>0)]
        if not len(b) or np.any(np.diff(b[:, 0])<=0):
            raise ValueError('Invalid baseline frequency grid')
        old = log_average_power(b[:, 0], b[:, 1]**2)
        label = 'Old baseline'
    else:
        old = np.loadtxt(BASE/'baseline_knots.txt', unpack=True)
        label = 'Old baseline (reconstructed)'
    report['baseline'] = label
    print(json.dumps(report, indent=2))
    (out/'analysis.json').write_text(json.dumps(report, indent=2)+'\n')
    lines = {k:dict(frequency_Hz=x.tolist(), ASD=y.tolist()) for k,(x,y) in spectra.items()}
    lines['old_baseline' if args.baseline.is_file() else 'reconstructed_baseline'] = dict(
        frequency_Hz=old[0].tolist(), ASD=old[1].tolist())
    title = f'{(t[-1]-t[0])/60:.2f} min, {delay:.9g} s delay     •     {sideband} null = C − {sideband} {gain:+.6f} PT'
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(10, 6), constrained_layout=True)
        for key, color in zip(LABELS, COLORS):
            ax.loglog(*spectra[key], color=color, label=LABELS[key], lw=1.1,
                      ls='--' if key in ('raw','sb_raw') else ':' if key=='opposite' else '-',
                      zorder=4 if key in ('pt','sb') else 2)
        ax.loglog(*old, color='#c73439', ls='-' if args.baseline.is_file() else '--', label=label)
        ax.set(title=title, xlabel='Frequency [Hz]', ylabel='Phase ASD [cycles/√Hz]',
               xlim=(min(f[1],old[0][0]), min(30.,f[-1])))
        ax.grid(alpha=.25); ax.legend(fontsize=9)
        fig.savefig(out/'pt_vs_sideband_phase_asd.png', dpi=200,
                    metadata={'Description':json.dumps(dict(report=report,lines=lines))})
        plt.close(fig)
        fig, axes = plt.subplots(7, 2, figsize=(13, 15), sharex=True, constrained_layout=True)
        for row, (key, color) in enumerate(zip(list(LABELS)[:4], COLORS)):
            for ax, quantity, unit in zip(axes[row], traces, ('cycles','Hz')):
                x = whole_record_detrend(t, traces[quantity][key], valid=valid)[0]
                ax.plot((t-t[0])/60, np.where(valid,x,np.nan), color=color, lw=.6)
                ax.set_title(f'{LABELS[key]} · {quantity} [{unit}]', fontsize=10)
                ax.grid(alpha=.25)
        # Amplitudes belong to physical inputs, not the derived phase nulls.
        for i, (ax, (role, amplitude)) in enumerate(zip(axes[4:].flat, amplitudes.items())):
            instrument, channel = divmod(i, 2)
            signal = ('Pilot tone', 'Raw carrier', sideband)[instrument] if channel else 'Delayed carrier'
            slot, port = meta['roles'][role]
            ax.plot((t-t[0])/60, amplitude, lw=.6, color=('#254766', '#9c4a99')[channel])
            ax.set_title(f'{slot} {port} · {signal} amplitude [V]', fontsize=10)
            ax.ticklabel_format(axis='y', useOffset=False)
            ax.grid(alpha=.25)
        fig.suptitle(title); fig.supxlabel('Elapsed time [min]')
        fig.savefig(out/'comparison_timeseries.png', dpi=180)
        plt.close(fig)
    print(out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix','--sideband-baseline',required=True)
    parser.add_argument('--root',type=Path,default=BASE.parent.parent/'QPR')
    parser.add_argument('--delay',type=float,default=7.)
    parser.add_argument('--estimate-delay',action='store_true')
    parser.add_argument('--window-seconds',type=float)
    parser.add_argument('--baseline',type=Path,default=BASE.parent/'measured noises/baseline.csv')
    args = parser.parse_args()
    for value in (args.delay,args.window_seconds):
        if value is not None and not (np.isfinite(value) and value>0):
            parser.error('Delay and window length must be positive and finite')
    output = BASE/'plots/cancellation_search'/f'{args.prefix}_sideband_baseline'
    output.mkdir(parents=True,exist_ok=True)
    source = synchronize(args.root.resolve(),args.prefix,output,args.delay,sideband=True)
    analyze(source,args)
