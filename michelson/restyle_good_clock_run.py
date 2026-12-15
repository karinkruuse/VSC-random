"""Presentation plots of the good 27.66-hour run, without data changes.

Reproduce the original spectra with its saved timing calibration, source
signatures, sample interval, physical gains, delay and Welch settings. Check
every band RMS against the original report when using its Welch settings.
An optional longer window extends the spectra to lower frequencies.
Save only presentation PNGs.
Rendered line coordinates are embedded in those PNGs for future restyling.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.signal import welch

from analyze_long_clock_transfer import BASE
from sync_two_mokus import resampled_chunks
from clock_transfer_model import build_stages,pilot_stages
from plot_two_moku_timeseries_asd import log_average_power

RUN=BASE/'plots/cancellation_search/20261209_100223_27MHz_long'
ORDER=('carrier_difference','PM1_null','PM2_null','model_null','direct_pilot')
LABELS=dict(carrier_difference='carrier-carrier',PM1_null='PM1null',PM2_null='PM2 null',model_null='round-trip null',
    direct_pilot='PT (27 MHz)')
COLORS=dict(carrier_difference='black',PM1_null='#d71b2f',PM2_null='#295f24',model_null='#821770',
    direct_pilot='#2d13b4')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--window-seconds',type=float,default=None,
        help='Welch window duration; omit to reproduce the original spectra.')
    args=parser.parse_args()
    archive_path=RUN/'synchronized_clean.npz'
    signature=(archive_path.stat().st_size,archive_path.stat().st_mtime_ns)
    with np.load(archive_path,allow_pickle=False) as archive:
        meta=json.loads(str(archive['metadata_json']))
    roles=meta['roles'];records={}
    for label,info in meta['source_records'].items():
        path=Path(info['path'])
        if (path.stat().st_size,path.stat().st_mtime_ns)!=(info['size'],info['mtime_ns']):
            raise ValueError('Original source changed; cannot guarantee a cosmetic-only replot')
        records[label]=np.load(path,mmap_mode='r',allow_pickle=False)
    dt=meta['dt_s'];fs=1/dt
    first=int(round(meta['clean_interval_s'][0]/dt));last=int(round(meta['clean_interval_s'][1]/dt))
    settings=meta['analysis']['welch'];nseg=settings['nperseg'];step=nseg-settings['overlap']
    original_settings=args.window_seconds is None
    if not original_settings:
        if not np.isfinite(args.window_seconds) or args.window_seconds<=0:
            raise ValueError('Window duration must be positive and finite')
        nseg=int(round(args.window_seconds*fs));step=nseg//2
        if nseg<2:raise ValueError('Window must contain at least two samples')
    delay=meta['analysis']['physical_delay_s'];frequency=meta['frequencies_Hz']
    fc,nu1,nu2,fp=(frequency[k] for k in ('carrier','mod1','mod2','pilot'))
    calibration=meta['timing_fits']['PM2']['calibrations']
    curve=PchipInterpolator([r['center_s'] for r in calibration],[r['shift_s'] for r in calibration],extrapolate=True)
    def sample(role,quantity,t):
        label,ch=roles[role]
        if label=='PM2':
            local=t-curve(t)
            for _ in range(3):local=t-curve(local)
        else:local=t-meta['offsets_s'][label]
        positions=local/meta['source_records'][label]['dt_s']
        return np.concatenate(list(resampled_chunks(records[label][f'Input {ch} {quantity}'],positions)))
    starts=np.arange(first+int(np.ceil(14/dt)),last-nseg+2,step,dtype=np.int64)
    if not len(starts):raise ValueError('Window is longer than the usable data')
    if original_settings and len(starts)!=settings['windows']:raise ValueError('Original spectral window count differs')
    print(f'Welch: {nseg/fs:g} s windows, {fs/nseg:.6g} Hz resolution, {len(starts)} windows',flush=True)
    sums={q:{k:None for k in ORDER} for q in ('phase','frequency')}
    for i,start in enumerate(starts):
        t=(start+np.arange(nseg))*dt
        for q,quantity in [('phase','Phase (cyc)'),('frequency','Frequency (Hz)')]:
            raw={k:sample(k,quantity,t) for k in ('C1','C2','LSB1','S1','S2','P1','P2')}
            delayed={k:sample(k,quantity,t-delay) for k in ('C1','C2','P1','P2')}
            model=build_stages(raw,delayed,fc,nu1,nu2)
            values=dict(carrier_difference=model['carrier_difference'],model_null=model['N'],
                PM1_null=pilot_stages(raw,delayed,1,nu2,fp)['null'],
                PM2_null=pilot_stages(raw,delayed,2,nu1,fp)['null'],
                direct_pilot=(fc/fp)*raw['P2'])
            for key,value in values.items():
                f,p=welch(value,fs=fs,nperseg=nseg,noverlap=0,detrend='linear' if q=='phase' else 'constant')
                sums[q][key]=p if sums[q][key] is None else sums[q][key]+p
        print(f'Processed windows {i+1}/{len(starts)}',flush=True)
    for q in sums:
        for key in sums[q]:
            sums[q][key]/=len(starts)
            use=(f>=.02)&(f<=1)
            rms=float(np.sqrt(np.trapezoid(sums[q][key][use],f[use])))
            if original_settings and key!='direct_pilot':
                expected=meta['analysis']['metrics_0p02_1_Hz'][q+'/'+key]
                if not np.isclose(rms,expected,rtol=1e-11,atol=1e-12):
                    raise ValueError(f'Spectrum no longer matches original report: {q}/{key}: {rms} vs {expected}')
    if original_settings:print('All eight spectra match the original band RMS values.',flush=True)
    style={'font.family':'sans-serif','font.sans-serif':['Arial','Helvetica','DejaVu Sans'],
        'font.weight':'normal','font.size':12,'axes.labelweight':'normal','axes.titleweight':'normal',
        'axes.labelsize':13,'axes.titlesize':13,'xtick.labelsize':12,'ytick.labelsize':12,
        'axes.spines.top':True,'axes.spines.right':True,'axes.linewidth':.8,
        'xtick.direction':'in','ytick.direction':'in','legend.fontsize':12}
    with plt.rc_context(style):
        for q in ('phase','frequency'):
            fig,ax=plt.subplots(figsize=(9,6));line_data={}
            for key in ORDER:
                ff,aa=log_average_power(f,sums[q][key])
                is_pm=key in ('PM1_null','PM2_null')
                ax.loglog(ff,aa,label=LABELS[key],color=COLORS[key],lw=1.,
                    alpha=.6 if is_pm else .9,zorder=3 if is_pm else 2)
                line_data[key]=dict(frequency_Hz=ff.tolist(),ASD=aa.tolist())
            ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]' if q=='phase' else 'Frequency ASD [Hz/√Hz]',
                title=f'{(last-first)*dt/3600:.2f} h, {delay:g} s delay',xlim=(f[1],fs/2))
            ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--')
            ax.grid(False,which='minor')
            ax.legend(loc='upper right',frameon=True,fancybox=False)
            fig.tight_layout()
            destination=RUN/f'all_four_nulls_{q}_asd_simple.png'
            fig.savefig(destination,dpi=220,metadata={'Description':json.dumps(dict(
                source=str(archive_path.resolve()),source_signature=signature,quantity=q,
                cosmetic_only=original_settings,original_metrics_verified=original_settings,lines=line_data,
                welch=dict(nperseg=nseg,window_seconds=nseg/fs,windows=len(starts),
                    overlap=nseg-step,resolution_Hz=fs/nseg),
                direct_pilot=dict(role='P2',source_frequency_Hz=fp,equivalent_frequency_Hz=fc,
                    amplitude_scale=fc/fp,combination='(fc/fp) * P2; direct undelayed input'),
                legend_order=list(ORDER),labels=LABELS,colors=COLORS,
                opacity={k:.6 if k in ('PM1_null','PM2_null') else .9 for k in ORDER}))})
            plt.close(fig);print(destination.resolve(),flush=True)
    if signature!=(archive_path.stat().st_size,archive_path.stat().st_mtime_ns):raise ValueError('Original archive changed')


if __name__=='__main__':main()
