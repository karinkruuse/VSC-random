"""Synchronize new four-export runs and inspect their carrier cancellation.

Run with --prefix 20261211_0857. Identify PM1 slots by their sideband/pilot
frequencies, use duplicate carriers within PM1, and ONLY the shared pilots
between machines. Save one verified clean archive and PNGs, no sidecars.
"""
import argparse
from datetime import timedelta
import json
from pathlib import Path
import re
import zipfile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator,CubicSpline
from scipy.signal import detrend,welch

from analyze_long_clock_transfer import BASE,QUANTITIES,parse_acquired,write_array,verify_archive
from sync_two_mokus import resampled_chunks,estimate_shift
from phase_counter_unwrap import CounterUnwrapper
from plot_two_moku_timeseries_asd import log_average_power
from plot_good_clock_timeseries import main as plot_timeseries
from plot_carrier_pilot_nulls import main as plot_pilot_nulls
from clock_run_utils import STYLE,windowed_psd,whole_record_detrend,reduce_trace,null_welch_samples
from clock_transfer_model import direct_modulation_stages

ROLES={'C1':('PM1_3','A'),'P1':('PM1_3','B'),
    'C1_duplicate_USB':('PM1_1','A'),'S1':('PM1_1','B'),
    'C1_duplicate_LSB':('PM1_2','A'),'LSB1':('PM1_2','B'),
    'C2_duplicate':('PM2','1'),'C2':('PM2','2'),'S2':('PM2','3'),'P2':('PM2','4')}
LABELS={'C1':'PM1 carrier','C2':'PM2 carrier','C2_duplicate':'PM2 wrong carrier',
    'PM2_difference':'PM2 carrier − wrong carrier','carrier_difference':'PM1 carrier − PM2 carrier',
    'same_signal_difference':'PM1 carrier − PM2 wrong carrier'}
COLORS={'C1':'#2d13b4','C2':'#d71b2f','C2_duplicate':'#295f24',
    'PM2_difference':'black','carrier_difference':'#821770','same_signal_difference':'#2d13b4'}


def load_records(root,prefix,pm1_only=False):
    records={};sources={}
    for path in root.glob(f'*{prefix}*.npy'):
        if '-temp-' in path.name or path.stat().st_size==0:continue
        d=np.load(path,mmap_mode='r',allow_pickle=False)
        if d.dtype.names is None or 'Time (s)' not in d.dtype.names:continue
        if 'Input 4 Phase (cyc)' in d.dtype.names:label='PM2';inputs=('1','2','3','4')
        elif 'Input B Phase (cyc)' in d.dtype.names:
            f=float(np.median(d['Input B Frequency (Hz)'][1000:5000]))
            slot=re.match(r'(PM1_[123])_',path.name)
            label=slot.group(1) if slot else min({'PM1_1':30e6,'PM1_2':24e6,'PM1_3':11e6},key=lambda k:abs(f-{'PM1_1':30e6,'PM1_2':24e6,'PM1_3':11e6}[k]))
            inputs=('A','B')
        else:continue
        if label in records:raise ValueError(f'Ambiguous export for {label}')
        header=path.with_suffix('.txt').read_text(encoding='utf-8-sig')
        acquired=re.search(r'Acquired\s+([^\r\n]+)',header).group(1).strip()
        dt=float((d['Time (s)'][-1]-d['Time (s)'][0])/(len(d)-1))
        if d['Time (s)'][0]!=0:raise ValueError('Nonzero native time origin requires explicit support')
        records[label]=dict(data=d,dt=dt,start=parse_acquired(acquired),inputs=inputs)
        sources[label]=dict(path=str(path.resolve()),header=header,acquired=acquired,size=path.stat().st_size,
            mtime_ns=path.stat().st_mtime_ns,original_samples=len(d),dt_s=dt)
    expected={'PM1_1','PM1_2','PM1_3'} if pm1_only else {'PM1_1','PM1_2','PM1_3','PM2'}
    if set(records)!=expected:raise ValueError(f'Expected records: {sorted(expected)}')
    return records,sources


def compare_pm1_carriers(records,sources,output):
    """Two digital copies of one input versus another physical board output.

    The common Moku clock and acquisition headers set the sample times.
    Only the digital-copy pair is used to validate timing. No alignment is
    fitted between distinct board outputs, preserving their physical delay.
    """
    reference='PM1_3';dt=records[reference]['dt'];fs=1/dt
    offsets={k:(r['start']-records[reference]['start']).total_seconds() for k,r in records.items()}
    validation=[];duration=min(len(records[k]['data'])*records[k]['dt'] for k in ('PM1_1','PM1_2'))
    width=min(600.,.4*duration)
    for start in np.linspace(40,duration-width-20,5):
        a=int(start/dt);b=a+int(width/dt)
        fit=estimate_shift(detrend(records['PM1_1']['data']['Input A Phase (cyc)'][a:b]),
            detrend(records['PM1_2']['data']['Input A Phase (cyc)'][a:b]),dt,6,.5,15,guard_s=min(30,width/10))
        fit.update(center_s=float((a+b)*dt/2),header_error_s=float(fit['shift_s']-(offsets['PM1_2']-offsets['PM1_1'])))
        if fit['correlation']<.99 or abs(fit['header_error_s'])>dt/10:
            raise ValueError('Digital-copy pair does not validate header timing')
        validation.append(fit)
    first=int(np.ceil(30/dt))
    end=min((len(r['data'])-1)*r['dt']+offsets[k] for k,r in records.items())-2.
    time=np.arange(first,int(np.floor(end/dt))+1)*dt;n=len(time)
    if (time[-1]-time[0])<180:raise ValueError('Too little common PM1 data')
    roles={k:v for k,v in ROLES.items() if v[0] in records};unwrapped={};status={}
    for role,(record,ch) in roles.items():
        r=records[record];d=r['data'];rdt=r['dt']
        unwrapped[role]=CounterUnwrapper(d[f'Input {ch} Phase (cyc)'],d[f'Input {ch} Frequency (Hz)'],
            d[f'Input {ch} Set Frequency (Hz)'],rdt,start_index=int(30/rdt))
        if unwrapped[role].events:raise ValueError('Counter crossings require explicit spectral masks')
        lo=max(0,int((time[0]-offsets[record])/rdt));hi=min(len(d),int((time[-1]-offsets[record])/rdt)+1)
        amp=np.hypot(d[f'Input {ch} I (V)'][lo:hi],d[f'Input {ch} Q (V)'][lo:hi])
        if np.any(amp<.3*np.median(amp)):raise ValueError(f'Inspect an amplitude dropout in {role} before retaining this interval')
        status[role]=dict(counter_wraps=0,amplitude_median_V=float(np.median(amp)))
    def sample(role,quantity):
        record,ch=roles[role];r=records[record]
        values=unwrapped[role] if quantity=='Phase (cyc)' else r['data'][f'Input {ch} {quantity}']
        return np.concatenate(list(resampled_chunks(values,(time-offsets[record])/r['dt'],nearest=quantity=='Set Frequency (Hz)')))
    order=('C1_duplicate_USB','C1_duplicate_LSB','C1')
    labels={'C1_duplicate_USB':'Shared input (PM1_1)','C1_duplicate_LSB':'Shared input (PM1_2)',
        'C1':'Other board output (PM1_3)'}
    colors={'C1_duplicate_USB':'#d71b2f','C1_duplicate_LSB':'#295f24','C1':'#2d13b4'}
    pairs={'digital_copies':('C1_duplicate_USB','C1_duplicate_LSB'),
        'other_minus_copy1':('C1','C1_duplicate_USB'),'other_minus_copy2':('C1','C1_duplicate_LSB')}
    pair_labels={'digital_copies':'Digital copies: PM1_1 − PM1_2',
        'other_minus_copy1':'PM1_3 − PM1_1','other_minus_copy2':'PM1_3 − PM1_2'}
    pair_colors={'digital_copies':'black','other_minus_copy1':'#821770','other_minus_copy2':'#d71b2f'}
    nseg=int(round(min(300.,(time[-1]-time[0])/4)*fs));spectra={};series={};metrics={};trends={}
    for q,quantity in [('phase','Phase (cyc)'),('frequency','Frequency (Hz)')]:
        series[q]={};spectra[q]={};trends[q]={}
        for role in order:
            series[q][role],trends[q][role]=whole_record_detrend(time,sample(role,quantity))
        for key,(a,b) in pairs.items():series[q][key]=series[q][a]-series[q][b]
        for key,value in series[q].items():
            f,p,settings=windowed_psd(value,fs,nseg,detrend='linear' if q=='phase' else 'constant')
            spectra[q][key]=p;band=(f>=.02)&(f<=1.)
            metrics[q+'/'+key]=float(np.sqrt(np.trapezoid(p[band],f[band])))
    meta=dict(schema_version=3,roles=roles,source_records=sources,dt_s=dt,
        reference_record=reference,clean_interval_s=[float(time[0]),float(time[-1])],offsets_s=offsets,
        retained_start_CET=(records[reference]['start']+timedelta(seconds=float(time[0]))).isoformat(),
        retained_end_CET=(records[reference]['start']+timedelta(seconds=float(time[-1]))).isoformat(),
        synchronization='Same-Moku acquisition-header offsets only; digital-copy pair independently validates timestamps. '
            'No science-signal alignment fitted between different physical board outputs. One pilot trace cannot align three PM instances.',
        routing='User-confirmed: PM1_1 and PM1_2 are digital copies of one carrier input. PM1_3 receives another physical output from the same delay board.',
        timing_validation=dict(pair=['PM1_1','PM1_2'],windows=validation,
            maximum_header_error_s=max(abs(v['header_error_s']) for v in validation)),
        cleaning=dict(startup_margin_s=30.,end_interpolation_margin_s=2.,status=status),
        delay_s=7.,phase_processing='No counter wraps detected; original phase counters retained in saved data.',
        analysis=dict(native_samples_per_input=n,physical_delay_s=7.,welch=settings,
            metrics_0p02_1_Hz=metrics,global_detrending=trends,
            window_detrending='Linear phase; mean frequency.'))
    destination=output/'synchronized_clean.npz';partial=output/'synchronized_clean.partial';hashes={}
    if partial.exists():raise FileExistsError('An unfinished archive exists')
    try:
        with zipfile.ZipFile(partial,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as archive:
            write_array(archive,'time_s',n,[time],hashes)
            for role in roles:
                for quantity,suffix in QUANTITIES.items():write_array(archive,f'affine_{role}_{suffix}',n,[sample(role,quantity)],hashes)
            meta['retained_array_sha256']=hashes
            with archive.open('metadata_json.npy','w') as stream:np.lib.format.write_array(stream,np.array(json.dumps(meta)),allow_pickle=False)
        verify_archive(partial,hashes,n);partial.replace(destination)
    except BaseException:
        partial.unlink(missing_ok=True);raise
    signature=[destination.stat().st_size,destination.stat().st_mtime_ns]
    report=dict(source=str(destination.resolve()),source_signature=signature,report=meta)
    duration=(time[-1]-time[0])/60;title=f'{duration:.2f} min, 7 s delay'
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(3,2,figsize=(14,10),sharex=True,constrained_layout=True)
        groups=(order,('digital_copies',),('other_minus_copy1','other_minus_copy2'))
        for row,group in enumerate(groups):
            for col,q in enumerate(('phase','frequency')):
                ax=axes[row,col]
                for key in group:
                    x,mean,low,high=reduce_trace(series[q][key],dt,0,time[-1]-time[0]+dt,bins=5000)
                    ax.plot(x/60,mean,label=labels.get(key,pair_labels.get(key)),color=colors.get(key,pair_colors.get(key)),lw=.8)
                    if q=='phase':ax.fill_between(x/60,low,high,color=colors.get(key,pair_colors.get(key)),alpha=.1,lw=0)
                ax.set(ylabel='Detrended phase [cycles]' if q=='phase' else 'Detrended frequency [Hz]',xlim=(0,duration))
                ax.grid(alpha=.25);ax.legend(loc='upper right',fancybox=False,fontsize=9)
        for ax in axes[-1]:ax.set_xlabel('Elapsed time [min]')
        fig.suptitle(title);dest=output/'pm1_carriers_timeseries.png'
        fig.savefig(dest,dpi=200,bbox_inches='tight',metadata={'Description':json.dumps(report)});plt.close(fig);print(dest.resolve(),flush=True)
        from PIL import Image
        previous=BASE/'plots/cancellation_search/20261211_1857_carriers'
        for q,powers in spectra.items():
            for name,keys in [('pm1_carriers',order),('pm1_carrier_comparison',tuple(pairs))]:
                fig,ax=plt.subplots(figsize=(9,6));lines={}
                for key in keys:
                    ff,aa=log_average_power(f,powers[key]);lines[key]=dict(frequency_Hz=ff.tolist(),ASD=aa.tolist())
                    ax.loglog(ff,aa,label=labels.get(key,pair_labels.get(key)),color=colors.get(key,pair_colors.get(key)),lw=1.)
                if name=='pm1_carrier_comparison':
                    old=previous/f'pm2_input_difference_{q}_asd.png'
                    if old.exists():
                        with Image.open(old) as im:info=json.loads(im.info['Description'])
                        if abs(info['report']['spectral_windows']['window_seconds']-settings['window_seconds'])<dt:
                            ff=np.array(info['spectra']['frequency_Hz']);aa=np.array(info['spectra']['measured_ASD'])
                            xx,yy=log_average_power(ff,aa**2)
                            ax.loglog(xx,yy,label='Earlier PM2 carrier difference',color='#2d13b4',alpha=.6,ls='--',lw=1.)
                            lines['earlier_PM2']=dict(frequency_Hz=xx.tolist(),ASD=yy.tolist(),source=str(old.resolve()))
                ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]' if q=='phase' else 'Frequency ASD [Hz/√Hz]',title=title,xlim=(f[1],15.))
                ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--');ax.legend(loc='upper right',fancybox=False,fontsize=9)
                fig.tight_layout();dest=output/f'{name}_{q}_asd.png'
                fig.savefig(dest,dpi=220,metadata={'Description':json.dumps(dict(report,lines=lines))});plt.close(fig);print(dest.resolve(),flush=True)
    for info in sources.values():
        p=Path(info['path'])
        if (p.stat().st_size,p.stat().st_mtime_ns)!=(info['size'],info['mtime_ns']):raise ValueError('Native source changed')
    print('Header offsets_s:',offsets,flush=True)
    print('Digital-copy timing validation:',json.dumps(meta['timing_validation']),flush=True)
    print('RMS:',json.dumps(metrics,indent=2),flush=True)
    print('Verified clean data:',destination.resolve(),flush=True)


def same_moku_timing(records):
    reference=records['PM1_3'];dt=reference['dt'];offsets={'PM1_3':0.};fits={}
    for label in ('PM1_1','PM1_2'):
        end=min(len(reference['data']),len(records[label]['data']))*dt
        window=min(600.,.4*end);rows=[]
        for start in np.linspace(40,end-window-20,5):
            a=int(start/dt);b=a+int(window/dt)
            fit=estimate_shift(detrend(reference['data']['Input A Phase (cyc)'][a:b]),
                detrend(records[label]['data']['Input A Phase (cyc)'][a:b]),dt,6,.5,15,guard_s=min(30,window/10))
            if fit['correlation']<.99:raise ValueError('Same-Moku duplicate alignment is weak')
            rows.append(dict(center_s=float((a+b)*dt/2),**fit))
        shifts=np.array([v['shift_s'] for v in rows])
        if np.ptp(shifts)>dt/10:raise ValueError('Same-Moku offsets are unstable')
        offsets[label]=float(np.median(shifts));fits[label]=rows
    return offsets,fits


def analyze_dual_pilot_pd_run(records,sources,output,modulation):
    """Carrier/USB, carrier/PT, raw-PD/PT layout; PD is time-series only."""
    roles={'C1':('PM1_2','A'),'P1':('PM1_2','B'),
        'C1_duplicate_USB':('PM1_1','A'),'S1':('PM1_1','B'),
        'PD1':('PM1_3','A'),'P1_duplicate':('PM1_3','B'),
        'C2_duplicate':('PM2','1'),'C2':('PM2','2'),'S2':('PM2','3'),'P2':('PM2','4')}
    reference='PM1_2';dt=records[reference]['dt'];fs=1/dt
    offsets={k:(r['start']-records[reference]['start']).total_seconds() for k,r in records.items() if k!='PM2'}
    ga,aa=pilot_dropouts(records[reference],'B');gb,ab=pilot_dropouts(records['PM2'],'4')
    if not ga or not gb:raise ValueError('This short layout needs the shared-pilot off/on marker')
    # Reuse the pilot-only timing fitter with its historical reference alias.
    timing=pilot_marker_timing({'PM1_3':records[reference],'PM2':records['PM2']},ga,aa,gb,ab)
    timing['pilot_dropouts_local_s'][reference]=timing['pilot_dropouts_local_s'].pop('PM1_3')
    validation=[];end_validation=min(len(records[k]['data'])*records[k]['dt'] for k in ('PM1_1',reference))
    width=min(300.,.35*end_validation)
    for start in np.linspace(15,end_validation-width-8,3):
        a=int(start/dt);b=a+int(width/dt)
        fit=estimate_shift(detrend(records[reference]['data']['Input A Phase (cyc)'][a:b]),
            detrend(records['PM1_1']['data']['Input A Phase (cyc)'][a:b]),dt,6,.5,15,guard_s=min(10,width/10))
        fit['header_error_s']=float(fit['shift_s']-offsets['PM1_1'])
        if fit['correlation']<.99 or abs(fit['header_error_s'])>dt/10:raise ValueError('Carrier-copy timing validation failed')
        validation.append(fit)
    gc,ac=pilot_dropouts(records['PM1_3'],'B')
    pdup_validation={}
    if gc:
        e1=pilot_marker_edges(ga[0],aa,dt);e3=pilot_marker_edges(gc[0],ac,records['PM1_3']['dt'])
        pdup_validation=dict(edge_offsets_s=[x-y for x,y in zip(e1,e3)],header_offset_s=offsets['PM1_3'])
    def to_reference(label,t):
        return t+timing['shift_at_pivot_s']+timing['rate_offset']*(t-timing['pivot_local_s']) if label=='PM2' else t+offsets[label]
    def to_local(label,t):
        return (t-timing['shift_at_pivot_s']+timing['rate_offset']*timing['pivot_local_s'])/(1+timing['rate_offset']) if label=='PM2' else t-offsets[label]
    # Reacquisition plus a 7 s guard, rather than discarding 30 s of a 90 s run.
    startup=max(10.,max(to_reference(k,hi) for k,g in timing['pilot_dropouts_local_s'].items() for lo,hi in g)+7.)
    end=min(float(to_reference(k,(len(r['data'])-1)*r['dt'])) for k,r in records.items())-2.
    time=np.arange(int(np.ceil(startup/dt)),int(np.floor(end/dt))+1)*dt;n=len(time)
    if time[-1]-time[0]<35:raise ValueError('Need at least 35 s of stable synchronized data for these plots')
    status={};unwrapped={}
    for role,(label,ch) in roles.items():
        r=records[label];d=r['data'];lo=max(0,int(to_local(label,time[0])/r['dt']));hi=min(len(d),int(to_local(label,time[-1])/r['dt'])+2)
        unwrapped[role]=CounterUnwrapper(d[f'Input {ch} Phase (cyc)'],d[f'Input {ch} Frequency (Hz)'],d[f'Input {ch} Set Frequency (Hz)'],r['dt'],start_index=lo)
        if unwrapped[role].events:raise ValueError('Counter crossings require explicit spectral masks')
        amp=np.hypot(d[f'Input {ch} I (V)'][lo:hi],d[f'Input {ch} Q (V)'][lo:hi])
        if role!='PD1' and np.any(amp<.3*np.median(amp)):raise ValueError(f'Inspect tracking dropout in {role}')
        status[role]=dict(counter_wraps=0,amplitude_median_V=float(np.median(amp)))
    def sample(role,quantity):
        label,ch=roles[role];r=records[label]
        value=unwrapped[role] if quantity=='Phase (cyc)' else r['data'][f'Input {ch} {quantity}']
        return np.concatenate(list(resampled_chunks(value,to_local(label,time)/r['dt'],nearest=quantity=='Set Frequency (Hz)')))
    valid=time>=time[0]+14.;nseg=null_welch_samples(time,valid,fs)
    spectra={};metrics={};trends={}
    for q,quantity in [('phase','Phase (cyc)'),('frequency','Frequency (Hz)')]:
        values={};trends[q]={}
        for role in ('C1','C2','C2_duplicate','P1','P2'):
            values[role],trends[q][role]=whole_record_detrend(time,sample(role,quantity))
        values.update(PM2_difference=values['C2']-values['C2_duplicate'],carrier_difference=values['C1']-values['C2'],same_signal_difference=values['C1']-values['C2_duplicate'])
        spectra[q]={}
        for key in LABELS:
            f,p,settings=windowed_psd(values[key],fs,nseg,valid=valid,detrend='linear' if q=='phase' else 'constant')
            spectra[q][key]=p;band=(f>=.02)&(f<=1.)
            metrics[q+'/'+key]=float(np.sqrt(np.trapezoid(p[band],f[band])))
    meta=dict(schema_version=3,roles=roles,source_records=sources,dt_s=dt,reference_record=reference,
        offsets_s=offsets,timing_fits={'PM2':timing},clean_interval_s=[float(time[0]),float(time[-1])],
        retained_start_CET=(records[reference]['start']+timedelta(seconds=float(time[0]))).isoformat(),
        retained_end_CET=(records[reference]['start']+timedelta(seconds=float(time[-1]))).isoformat(),
        synchronization='Shared undelayed pilot off/on edges and pilot RF ratio between machines; same-Moku header timestamps, validated by the carrier copies and duplicated pilot.',
        same_moku_carrier_validation=validation,duplicated_pilot_validation=pdup_validation,
        timeseries_only_roles=['PD1'],spectrally_excluded_roles=['PD1'],
        layout='PM1_1: board carrier/USB; PM1_2: board carrier/pilot; PM1_3: raw PD/pilot. No PM1 LSB.',
        phase_processing='No counter wraps detected; original phase counters retained; one whole-record linear trend per channel for analysis.',
        frequencies_Hz=dict(carrier=27e6,pilot=11e6,mod1=modulation[0],mod2=modulation[1],reference_modulation=0.),delay_s=7.,
        cleaning=dict(startup_margin_s=startup,end_interpolation_margin_s=2.,status=status,pilot_marker_excluded=True),
        analysis=dict(native_samples_per_input=n,physical_delay_s=7.,global_detrending=trends,metrics_0p02_1_Hz=metrics,
            welch=dict(nperseg=nseg,overlap=nseg//2,windows=settings['accepted_windows'],window_seconds=nseg/fs,resolution_Hz=fs/nseg),
            spectral_limitation='Short run: coarse frequency resolution and few independent averages; no delay fit or low-frequency interpretation.'))
    destination=output/'synchronized_clean.npz';partial=output/'synchronized_clean.partial';hashes={}
    if partial.exists():raise FileExistsError('An unfinished archive exists')
    try:
        with zipfile.ZipFile(partial,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as archive:
            write_array(archive,'time_s',n,[time],hashes)
            for role in roles:
                for quantity,suffix in QUANTITIES.items():write_array(archive,f'affine_{role}_{suffix}',n,[sample(role,quantity)],hashes)
            meta['retained_array_sha256']=hashes
            with archive.open('metadata_json.npy','w') as stream:np.lib.format.write_array(stream,np.array(json.dumps(meta)),allow_pickle=False)
        verify_archive(partial,hashes,n);partial.replace(destination)
    except BaseException:
        partial.unlink(missing_ok=True);raise
    title=f'{(time[-1]-time[0])/60:.2f} min, 7 s delay'
    with plt.rc_context(STYLE):
        for q,powers in spectra.items():
            for name,keys in [('carriers',('C1','C2','C2_duplicate')),('carrier_differences',('carrier_difference','same_signal_difference','PM2_difference')),
                ('pm2_carrier_minus_wrong_carrier',('C2','C2_duplicate','PM2_difference'))]:
                fig,ax=plt.subplots(figsize=(9,6));lines={}
                for key in keys:
                    ff,aa=log_average_power(f,powers[key]);lines[key]=dict(frequency_Hz=ff.tolist(),ASD=aa.tolist())
                    ax.loglog(ff,aa,label=LABELS[key],color=COLORS[key],lw=1.)
                ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]' if q=='phase' else 'Frequency ASD [Hz/√Hz]',title=title,xlim=(f[1],fs/2))
                ax.grid(alpha=.25);ax.legend(loc='upper right',fancybox=False);fig.tight_layout()
                fig.savefig(output/f'{name}_{q}_asd.png',dpi=220,metadata={'Description':json.dumps(dict(report=meta,lines=lines))});plt.close(fig)
        fig,ax=plt.subplots(figsize=(9,5))
        for rows,label,color in [(timing['calibrations'],'PT off/on edges','#295f24'),(timing['validation'],'PT waveform validation','#821770')]:
            ax.plot([v['center_s']/60 for v in rows],[v['shift_s'] for v in rows],'o',label=label,color=color)
        u=np.linspace(0,records['PM2']['data']['Time (s)'][-1],100)
        ax.plot(u/60,to_reference('PM2',u)-u,color='black',label='Pilot-only timing model')
        ax.set(xlabel='PM2 local time [min]',ylabel='PM2 time offset [s]',title=title);ax.grid(alpha=.25);ax.legend(fancybox=False)
        fig.tight_layout();fig.savefig(output/'pilot_timing_validation.png',dpi=180,metadata={'Description':json.dumps(meta)});plt.close(fig)
    plot_timeseries(['--run-dir',str(output)])
    plot_pilot_nulls(['--run-dir',str(output)])
    carrier_sideband_analysis(output,meta)
    direct_modulation_analysis(output,meta)
    for info in sources.values():
        p=Path(info['path'])
        if (p.stat().st_size,p.stat().st_mtime_ns)!=(info['size'],info['mtime_ns']):raise ValueError('Native source changed')
    print('Short layout complete:',json.dumps(dict(retained_start=meta['retained_start_CET'],retained_end=meta['retained_end_CET'],timing=timing,metrics=metrics,raw_PD_ASD=False),indent=2),flush=True)


def pilot_dropouts(record,ch):
    d=record['data'];dt=record['dt'];amp=np.hypot(d[f'Input {ch} I (V)'],d[f'Input {ch} Q (V)'])
    hits=np.flatnonzero(amp<.3*np.median(amp))
    groups=np.split(hits,np.flatnonzero(np.diff(hits)>1)+1) if len(hits) else []
    return [(int(g[0]),int(g[-1])) for g in groups if len(g)*dt>.05],amp


def pilot_rate(records,initial,gaps):
    a=records['PM1_3'];b=records['PM2'];dt=a['dt'];end=min(len(a['data']),len(b['data']))*dt
    guard=min(40.,.2*end)
    reference=np.arange(int(guard/dt),int((end-guard)/dt))*dt
    moving=reference-initial;valid=np.ones(len(reference),dtype=bool)
    for label,times in [('PM1_3',reference),('PM2',moving)]:
        for lo,hi in gaps.get(label,[]):valid&=(times<lo-5)|(times>hi+5)
    reference=reference[valid];moving=moving[valid]
    p2=np.interp(moving/b['dt'],np.arange(len(b['data'])),b['data']['Input 4 Frequency (Hz)'])
    p1=a['data']['Input B Frequency (Hz)'][np.rint(reference/dt).astype(int)]
    slope=float(np.mean(p2)/np.mean(p1)-1.)
    halves=[float(np.mean(x)/np.mean(y)-1.) for x,y in zip(np.array_split(p2,2),np.array_split(p1,2))]
    return slope,halves


def pilot_marker_edges(group,amp,rdt):
    first,last=group
    off=float(np.median(amp[first+3:last-2]))
    on_fall=float(np.median(amp[max(0,first-int(.2/rdt)):first-3]))
    on_rise=float(np.median(amp[last+4:last+int(.2/rdt)]))
    result=[]
    for falling,index,on in [(True,first,on_fall),(False,last+1,on_rise)]:
        indices=np.arange(index-3,index+4);fraction=(amp[indices]-off)/(on-off)
        candidates=np.flatnonzero((fraction>.02)&(fraction<.98))
        if len(candidates)!=1:raise ValueError('Pilot edge is not a single resolved averaging-bin transition')
        pos=int(candidates[0]);f=float(fraction[pos]);i=int(indices[pos])
        result.append(float((i+f-.5 if falling else i+.5-f)*rdt))
    return result


def pilot_marker_timing(records,ga,aa,gb,ab):
    a=records['PM1_3'];b=records['PM2'];dt=a['dt'];end=min(len(a['data']),len(b['data']))*dt
    xa=pilot_marker_edges(ga[0],aa,a['dt']);yb=pilot_marker_edges(gb[0],ab,b['dt'])
    gaps={label:[[float(lo*records[label]['dt']),float(hi*records[label]['dt'])] for lo,hi in groups]
        for label,groups in [('PM1_3',ga),('PM2',gb)]}
    shifts=np.array(xa)-np.array(yb);pivot=float(np.mean(yb));slope,halves=pilot_rate(records,float(np.mean(shifts)),gaps)
    intercept=float(np.mean(shifts-slope*(np.array(yb)-pivot)))
    cal=[dict(center_s=u,shift_s=float(s),edge=edge) for u,s,edge in zip(yb,shifts,('falling','rising'))]
    validation=[]
    bounds=[(30.,min(gaps['PM1_3'][0][0],gaps['PM2'][0][0])-15),
        (max(gaps['PM1_3'][-1][1],gaps['PM2'][-1][1])+15,end-20)]
    for lo,hi in bounds:
        if hi-lo<25:continue
        window=min(180.,hi-lo)
        starts=[lo] if hi-lo<=window+1 else [lo,hi-window]
        for start in starts:
            i=int(start/dt);j=i+int(window/dt)
            fit=estimate_shift(detrend(a['data']['Input B Phase (cyc)'][i:j]),detrend(b['data']['Input 4 Phase (cyc)'][i:j]),
                dt,6,5,30,guard_s=min(10,window/10))
            center=(i+j)*dt/2;fit.update(center_s=float(center),error_s=float(fit['shift_s']-intercept-slope*(center-pivot)))
            validation.append(fit)
    maximum=max([abs(v['error_s']) for v in validation]+[abs(shifts[1]-shifts[0])])
    if maximum>dt/10:raise ValueError('Pilot marker fails timing validation')
    return dict(method='Shared-pilot off/on averaging-bin edges set offset; pilot RF ratio outside dropout sets rate. Stable pilot phase windows validate timing.',
        pivot_local_s=pivot,shift_at_pivot_s=intercept,rate_offset=slope,rate_offset_halves=halves,
        calibrations=cal,validation=validation,max_validation_error_s=maximum,
        edge_offset_spread_s=float(np.ptp(shifts)),pilot_dropouts_local_s=gaps,
        shift_change_s=slope*end,header_offset_s=(b['start']-a['start']).total_seconds())


def pilot_timing(records,offsets):
    a=records['PM1_3'];b=records['PM2'];dt=a['dt'];end=min(len(a['data']),len(b['data']))*dt
    ga,aa=pilot_dropouts(a,'B');gb,ab=pilot_dropouts(b,'4')
    if ga and gb:
        if abs((ga[0][1]-ga[0][0])*a['dt']-(gb[0][1]-gb[0][0])*b['dt'])>2*dt:raise ValueError('Pilot off intervals do not match')
        return pilot_marker_timing(records,ga,aa,gb,ab)
    window=min(600.,.35*end)
    def fit(center):
        lo=int((center-window/2)/dt);hi=lo+int(window/dt)
        result=estimate_shift(detrend(a['data']['Input B Phase (cyc)'][lo:hi]),
            detrend(b['data']['Input 4 Phase (cyc)'][lo:hi]),dt,6,5,30,guard_s=min(30,window/10))
        if result['correlation']<.9:raise ValueError('Shared pilot correlation insufficient for this timing band')
        return dict(center_s=float((lo+hi)*dt/2),**result)
    centers=np.linspace(window/2+40,end-window/2-40,7);cal=[fit(c) for c in centers]
    pivot=float(np.mean([v['center_s'] for v in cal]));initial=float(np.median([v['shift_s'] for v in cal]))
    # Same undelayed RF pilot: the ratio of measured frequencies gives the
    # relative clock rate, independently of unknown pilot phase zeros.
    slope,rate_halves=pilot_rate(records,initial,{})
    intercept=float(np.median([v['shift_s']-slope*(v['center_s']-pivot) for v in cal]))
    val=[fit(c) for c in .5*(centers[:-1]+centers[1:])]
    for row in cal+val:row['error_s']=float(row['shift_s']-(intercept+slope*(row['center_s']-pivot)))
    max_error=max(abs(v['error_s']) for v in val)
    if max_error>dt/10 or abs(slope)>1e-4:raise ValueError('Pilot timing fails validation')
    report=dict(method='Affine pilot-only timing: 5–30 Hz pilot waveform sets start offset; shared-pilot RF frequency ratio sets clock rate.',
        pivot_local_s=pivot,shift_at_pivot_s=intercept,rate_offset=slope,rate_offset_halves=rate_halves,
        calibrations=cal,validation=val,max_validation_error_s=max_error,
        shift_change_s=slope*end,header_offset_s=(b['start']-a['start']).total_seconds())
    return report


def old_pm2_spectrum(old_run,nseg):
    with np.load(old_run/'synchronized_clean.npz',allow_pickle=False) as archive:meta=json.loads(str(archive['metadata_json']))
    info=meta['source_records']['PM2'];path=Path(info['path'])
    if (path.stat().st_size,path.stat().st_mtime_ns)!=(info['size'],info['mtime_ns']):raise ValueError('Historical native source changed')
    record=np.load(path,mmap_mode='r',allow_pickle=False);dt=info['dt_s']
    cal=meta['timing_fits']['PM2']['calibrations']
    curve=PchipInterpolator([v['center_s'] for v in cal],[v['shift_s'] for v in cal],extrapolate=True)
    bounds=np.array(meta['clean_interval_s']);local=bounds-curve(bounds)
    for _ in range(3):local=bounds-curve(local)
    first=int(np.ceil(local[0]/dt));last=int(np.floor(local[1]/dt));sums={};trends={}
    starts=np.arange(first,last-nseg+2,nseg//2)
    for q,quantity in [('phase','Phase (cyc)'),('frequency','Frequency (Hz)')]:
        # A global line fit to the simultaneous-channel difference equals
        # subtracting independently fitted channel lines on identical support.
        count=last-first+1;pivot=(first+last)/2;reference=float(record[f'Input 2 {quantity}'][first]-record[f'Input 1 {quantity}'][first])
        sy=sxy=0.
        for a in range(first,last+1,200000):
            b=min(last+1,a+200000);x=(np.arange(a,b)-pivot)*dt
            y=record[f'Input 2 {quantity}'][a:b]-record[f'Input 1 {quantity}'][a:b]-reference
            sy+=float(np.sum(y));sxy+=float(np.dot(x,y))
        offset=reference+sy/count;slope=sxy/(dt*dt*count*(count*count-1)/12)
        trends[q]=dict(offset_at_reference_time=offset,slope_per_s=slope,reference_time_s=pivot*dt,fit_samples=count)
        total=None
        for start in starts:
            value=record[f'Input 2 {quantity}'][start:start+nseg]-record[f'Input 1 {quantity}'][start:start+nseg]
            value=(value-offset)-slope*((start+np.arange(nseg)-pivot)*dt)
            f,p=welch(value,fs=1/dt,nperseg=nseg,noverlap=0,detrend='linear' if q=='phase' else 'constant')
            total=p if total is None else total+p
        sums[q]=total/len(starts)
    return f,sums,dict(source=str(old_run/'synchronized_clean.npz'),windows=len(starts),
        global_detrending=trends,
        method='Same Welch settings and whole-record linear detrending as new run; native PM2 simultaneous-channel subtraction.')


def direct_modulation_analysis(output,meta,display_window_seconds=300.,output_suffix=''):
    source=output/'synchronized_clean.npz';fs=1/meta['dt_s'];delay=meta['delay_s']
    fc=meta['frequencies_Hz']['carrier'];nu1=meta['frequencies_Hz']['mod1'];nu2=meta['frequencies_Hz']['mod2']
    quantities={};validity={};global_trends={}
    with np.load(source,allow_pickle=False) as archive:
        time=archive['time_s'];valid=time>=time[0]+2*delay
        for role in ('P1','P2'):
            key=f'affine_{role}_phase_valid'
            good=archive[key]>.5 if key in archive.files else np.ones(len(time),dtype=bool)
            validity[role]=good
            valid&=good&(np.interp(time-delay,time,good.astype(float),left=0,right=0)>.999)
        fp=float(np.mean(archive['affine_P1_frequency'][valid&(time<np.mean(time[[0,-1]]))]))
        for q in ('phase','frequency'):
            raw={};global_trends[q]={}
            for role in ('C1','C2','C2_duplicate','S1','LSB1','S2','P1','P2'):
                if role not in meta['roles']:continue
                raw[role],global_trends[q][role]=whole_record_detrend(time,archive[f'affine_{role}_{q}'],validity.get(role))
            delayed={k:CubicSpline(time,raw[k],extrapolate=False)(time-delay) for k in ('C1','C2','P1','P2')}
            quantities[q]=(raw,delayed)
    nseg=int(round(min(90.,(time[-1]-time[0])/5)*fs));middle=float(np.mean(time[[0,-1]]))
    display_nseg=null_welch_samples(time,valid,fs,display_window_seconds)
    halves=dict(training=(time<middle),validation=(time>=middle))
    def rms(value,mask):
        f,p,info=windowed_psd(value,fs,nseg,valid=mask)
        band=(f>=.02)&(f<=1.)
        return float(np.sqrt(np.trapezoid(p[band],f[band]))),info
    raw,delayed=quantities['phase'];signs={}
    for sign1,sign2 in ((1,1),(1,-1),(-1,1),(-1,-1)):
        stages=direct_modulation_stages(raw,delayed,fc,nu1,nu2,fp,sign1,sign2)
        row={}
        for half,mask in halves.items():
            row[half]={}
            for key in ('model_null','PM1_null','PM2_null'):
                value,settings=rms(stages[key],valid&mask)
                row[half][key]=value
            row[half]['spectral_windows']=settings['accepted_windows']
        signs[f'{sign1:+d},{sign2:+d}']=row
    winner=min(signs,key=lambda k:signs[k]['training']['model_null'])
    report=dict(source=str(source.resolve()),reference_modulation_Hz=0.,fc_Hz=fc,nu1_Hz=nu1,nu2_Hz=nu2,pilot_Hz=fp,
        delay_s=delay,physical_signs=[1,1],sign_scan=signs,training_best_signs=winner,
        gains_fitted=False,delay_fitted=False,synchronization_refitted=False,
        global_detrending=global_trends,window_detrending='Linear phase; mean frequency.',
        method='Literal file model with nu_ref=0, nu1=11 MHz, nu2=14 MHz. Physical +,+ orientation remains the main plot. '
            'Four discrete clock-observable sign variants are tested on blocked first/second halves; no phase coefficient fitting.',
        formulas=dict(X1='USB1-C1',X2='LSB2-C2',B1='C1-D(C2)-(fc/nu2)*X1',B2='C2-D(C1)-(fc/nu1)*X2',
            N='B1-B2',PM1='C1-USB1+(nu2/fp)*(P1-D(P2))',PM2='C2-LSB2+(nu1/fp)*(P2-D(P1))',
            PM2_difference='C2-C2_duplicate (PM2 carrier minus wrong carrier)'),
        pilot_caveat='Individual pilot-assisted nulls additionally assume the shared pilot phase follows the board reference clock. '
            'The full-model round-trip null does not use a pilot subtraction.',
        exclusions='All plotted curves share windows excluding the pilot dropout, settling and delayed dropout; gaps never concatenated.',
        metrics_0p02_1_Hz={})
    report['sign_scan_window_seconds']=nseg/fs
    report['requested_display_window_seconds']=display_window_seconds
    order=('carrier_difference','PM1_null','PM2_null','model_null','PM2_difference')
    labels=dict(carrier_difference='carrier-carrier',PM1_null='PM1null',PM2_null='PM2 null',model_null='round-trip null',PM2_difference='PM2 carrier − wrong carrier')
    colors=dict(carrier_difference='black',PM1_null='#d71b2f',PM2_null='#295f24',model_null='#821770',PM2_difference='#2d13b4')
    title=f'{(time[-1]-time[0])/60:.2f} min, {delay:g} s delay'
    with plt.rc_context(STYLE):
        for q,(raw,delayed) in quantities.items():
            stages=direct_modulation_stages(raw,delayed,fc,nu1,nu2,fp)
            stages['PM2_difference']=raw['C2']-raw['C2_duplicate']
            fig,ax=plt.subplots(figsize=(9,6));lines={}
            for key in order:
                f,p,settings=windowed_psd(stages[key],fs,display_nseg,detrend='linear' if q=='phase' else 'constant',valid=valid)
                band=(f>=.02)&(f<=1.)
                report['metrics_0p02_1_Hz'][q+'/'+key]=float(np.sqrt(np.trapezoid(p[band],f[band])))
                ff,aa=log_average_power(f,p);lines[key]=dict(frequency_Hz=ff.tolist(),ASD=aa.tolist())
                ax.loglog(ff,aa,label=labels[key],color=colors[key],lw=1.,alpha=.6 if key in ('PM1_null','PM2_null') else .9)
            report['spectral_windows']=settings
            ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]' if q=='phase' else 'Frequency ASD [Hz/√Hz]',
                title=title,xlim=(f[1],fs/2))
            ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--');ax.legend(loc='upper right',fancybox=False)
            fig.tight_layout();dest=output/f'direct_modulation_nulls{output_suffix}_{q}_asd.png'
            fig.savefig(dest,dpi=220,metadata={'Description':json.dumps(dict(report=report,lines=lines))})
            plt.close(fig);print(dest.resolve(),flush=True)
        fig,ax=plt.subplots(figsize=(9,6));lines={}
        raw,delayed=quantities['phase'];mask=valid&halves['validation']
        for (key,row),color in zip(signs.items(),('black','#d71b2f','#295f24','#821770')):
            sign1,sign2=(int(v) for v in key.split(','));stages=direct_modulation_stages(raw,delayed,fc,nu1,nu2,fp,sign1,sign2)
            f,p,_=windowed_psd(stages['model_null'],fs,nseg,valid=mask)
            ff,aa=log_average_power(f,p);lines[key]=dict(frequency_Hz=ff.tolist(),ASD=aa.tolist())
            ax.loglog(ff,aa,label=f'Signs ({key})'+(' — file model' if key=='+1,+1' else ''),color=color,lw=1.)
        ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]',title=title,xlim=(f[1],fs/2))
        ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--');ax.legend(loc='upper right',fancybox=False)
        fig.tight_layout();fig.savefig(output/f'direct_modulation_signs_validation{output_suffix}_phase_asd.png',dpi=220,
            metadata={'Description':json.dumps(dict(report=report,lines=lines,displayed_data='Second half only; first half ranks signs.'))});plt.close(fig)
    print('Direct modulation model:',json.dumps(report,indent=2),flush=True)


def carrier_sideband_analysis(output,meta):
    """Carrier-minus-sideband traces and matched-window PT-corrected ASDs."""
    source=output/'synchronized_clean.npz';signature=(source.stat().st_size,source.stat().st_mtime_ns)
    choose=lambda candidates:next(k for k in candidates if k in meta['roles'])
    pairs={'PM1_USB':(choose(('C1_duplicate_USB','C1')),'S1'),
        'PM2_LSB':('C2','S2')}
    if 'LSB1' in meta['roles']:pairs['PM1_LSB']=(choose(('C1_duplicate_LSB','C1_duplicate','C1')),'LSB1')
    labels={'PM1_USB':'PM1 carrier − USB','PM1_LSB':'PM1 carrier − LSB','PM2_LSB':'PM2 carrier − LSB'}
    colors={'PM1_USB':'#d71b2f','PM1_LSB':'#295f24','PM2_LSB':'#821770'}
    delay=meta['delay_s'];frequencies=meta['frequencies_Hz']
    nu1=frequencies.get('mod1');nu2=frequencies.get('mod2')
    correct_pilots=bool(nu1 and nu2)
    scales={'PM1_USB':nu2,'PM1_LSB':nu2,'PM2_LSB':nu1}
    # Keep the same physical orientation as the main model/null plots.
    signs={'PM1_USB':1,'PM1_LSB':-1,'PM2_LSB':1} if frequencies.get('reference_modulation')==0 else {
        'PM1_USB':-1,'PM1_LSB':1,'PM2_LSB':-1}
    series={};spectra={};trends={};metrics={};correction_report={}
    with np.load(source,allow_pickle=False) as archive:
        time=archive['time_s'];dt=meta['dt_s'];fs=1/dt;valid=np.ones(len(time),dtype=bool)
        roles={k for pair in pairs.values() for k in pair}
        for role in roles:
            key=f'affine_{role}_phase_valid'
            if key in archive.files:valid&=archive[key]>.5
        spectral_valid=valid.copy()
        if correct_pilots:
            roles.update(('P1','P2'));spectral_valid&=time>=time[0]+delay
            for role in ('P1','P2'):
                key=f'affine_{role}_phase_valid'
                good=archive[key]>.5 if key in archive.files else np.ones(len(time),dtype=bool)
                spectral_valid&=good&(np.interp(time-delay,time,good.astype(float),left=0,right=0)>.999)
            fp=float(np.mean(archive['affine_P1_frequency'][spectral_valid]))
            correction_report=dict(pilot_frequency_Hz=fp,delay_s=delay,signs=signs,
                gains={k:float(scales[k]/fp) for k in pairs},
                formula='C-SB + sign*(modulation/fp)*(local PT - delayed remote PT)',
                gains_fitted=False,signs_fitted=False,synchronization_refitted=False)
        for quantity in ('phase','frequency'):
            data={};trends[quantity]={}
            for role in roles:
                key=f'affine_{role}_phase_valid';good=archive[key]>.5 if key in archive.files else None
                data[role],trends[quantity][role]=whole_record_detrend(time,archive[f'affine_{role}_{quantity}'],good)
            series[quantity]={k:data[c]-data[s] for k,(c,s) in pairs.items()}
            spectral_series=dict(series[quantity])
            if correct_pilots:
                delayed={k:CubicSpline(time,data[k],extrapolate=False)(time-delay) for k in ('P1','P2')}
                for key in pairs:
                    local,remote=('P1','P2') if key.startswith('PM1') else ('P2','P1')
                    spectral_series[key+'_PT']=series[quantity][key]+signs[key]*(scales[key]/fp)*(data[local]-delayed[remote])
            spectra[quantity]={}
            settings=meta['analysis']['welch']
            for key,value in spectral_series.items():
                f,p,windows=windowed_psd(value,fs,settings['nperseg'],settings['overlap'],
                    detrend='linear' if quantity=='phase' else 'constant',valid=spectral_valid)
                spectra[quantity][key]=p;band=(f>=.02)&(f<=1.)
                metrics[quantity+'/'+key]=float(np.sqrt(np.trapezoid(p[band],f[band])))
    duration=(time[-1]-time[0])/60
    predicted=np.arange(1,8)/delay
    dip_report=[]
    if nu1 and nu2:
        clock_power=np.mean([spectra['phase'][k]/scales[k]**2 for k in pairs],axis=0)
        for harmonic,expected in enumerate(predicted,1):
            window=np.flatnonzero(abs(f-expected)<.025)
            if len(window):
                i=int(window[np.argmin(clock_power[window])])
                dip_report.append(dict(harmonic=harmonic,expected_Hz=float(expected),measured_minimum_Hz=float(f[i])))
    correlations={}
    for key in ('PM1_LSB','PM2_LSB'):
        if key not in series['phase']:continue
        correlations[key]=float(np.corrcoef(series['phase']['PM1_USB'][valid],series['phase'][key][valid])[0,1])
    report=dict(source=str(source.resolve()),source_signature=signature,channel_pairs=pairs,labels=labels,
        global_detrending=trends,window_detrending='Linear phase; mean frequency.',spectral_windows=windows,
        metrics_0p02_1_Hz=metrics,delay_s=delay,predicted_dips_Hz=predicted.tolist(),measured_dips=dip_report,
        phase_correlations_with_PM1_USB=correlations,
        operations='Raw carrier-minus-sideband time series. ASDs also show fixed-gain delayed-PT corrections on identical valid windows.',
        pilot_correction=correction_report,
        model='For shared PM/modulation clock q, USB1-C1=nu2*(D-1)*(q-epsilon), LSB2-C2=nu1*(D-1)*(q-epsilon). '
            'Clock transfer magnitude is 2*abs(sin(pi*f*tau)). PM1 LSB has opposite clock-phase polarity. '
            'If the board clock epsilon is also identical to q, this entire clock contribution vanishes.',
        pilot_dropout_excluded=correct_pilots,
        pilot_note='ASDs exclude pilot dropout/settling and delayed dropout on all curves when corrected lines are present. Optical time series retain the marker interval.')
    title=f'{duration:.2f} min, {delay:g} s delay'
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(2,1,figsize=(11,8),sharex=True,constrained_layout=True)
        for ax,quantity in zip(axes,('phase','frequency')):
            for key,value in series[quantity].items():
                shown=np.where(valid,value,np.nan)
                if np.all(valid):
                    t,mean,low,high=reduce_trace(shown,dt,0.,time[-1]-time[0]+dt,bins=5000)
                    ax.plot(t/60,mean,label=labels[key],color=colors[key],lw=.9,alpha=.85)
                    if quantity=='phase':ax.fill_between(t/60,low,high,color=colors[key],alpha=.08,lw=0)
                else:
                    index=np.rint(np.linspace(0,len(time)-1,15000)).astype(int)
                    ax.plot((time[index]-time[0])/60,shown[index],label=labels[key],color=colors[key],lw=.8,alpha=.85)
            ax.set(ylabel='Detrended phase [cycles]' if quantity=='phase' else 'Detrended frequency [Hz]',xlim=(0,duration))
            ax.grid(alpha=.25);ax.legend(loc='upper right',fancybox=False)
        axes[-1].set_xlabel('Elapsed time [min]');fig.suptitle(title)
        dest=output/'carrier_minus_sideband_timeseries.png'
        fig.savefig(dest,dpi=210,metadata={'Description':json.dumps(dict(report=report))});plt.close(fig)
        print(dest.resolve(),flush=True)
        for quantity,powers in spectra.items():
            fig,axes=plt.subplots(1,2,figsize=(13,5.5),constrained_layout=True);lines={}
            for key,p in powers.items():
                corrected=key.endswith('_PT');parent=key[:-3] if corrected else key
                label=labels[parent]+(' (PT corrected)' if corrected else '')
                style=dict(color=colors[parent],lw=1.,ls='--' if corrected else '-',alpha=.6 if corrected else .85)
                ff,aa=log_average_power(f,p);lines[key]=dict(frequency_Hz=ff.tolist(),ASD=aa.tolist())
                axes[0].loglog(ff,aa,label=label,**style)
                zoom=(f>=.03)&(f<=1.05)
                axes[1].semilogy(f[zoom],np.sqrt(p[zoom]),**style)
            axes[0].set_xlim(f[1],fs/2);axes[1].set_xlim(.03,1.05)
            for frequency in predicted:axes[1].axvline(frequency,color='#888888',ls=':',lw=.8,alpha=.65)
            for ax in axes:
                ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]' if quantity=='phase' else 'Frequency ASD [Hz/√Hz]')
                ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--')
            axes[0].legend(loc='upper right',fancybox=False,fontsize=9);fig.suptitle(title)
            dest=output/f'carrier_minus_sideband_{quantity}_asd.png'
            fig.savefig(dest,dpi=220,metadata={'Description':json.dumps(dict(report=report,lines=lines))});plt.close(fig)
            print(dest.resolve(),flush=True)
    if signature!=(source.stat().st_size,source.stat().st_mtime_ns):raise ValueError('Clean archive changed')
    print('Carrier-sideband diagnostics:',json.dumps(report,indent=2),flush=True)


def carrier_raw_pd_analysis(output,carrier_role='C1',local_pd_sign=1):
    """C(t)+PD(t)-PD(t-7s); optionally reproduce the earlier minus/minus plot."""
    if local_pd_sign not in (-1,1):raise ValueError('The undelayed PD sign must be +1 or -1')
    source=output/'synchronized_clean.npz';signature=[source.stat().st_size,source.stat().st_mtime_ns]
    series={};spectra={};trends={};metrics={}
    with np.load(source,allow_pickle=False) as archive:
        meta=json.loads(str(archive['metadata_json']));time=archive['time_s'];fs=1/meta['dt_s'];delay=meta['delay_s']
        if 'PD1' not in meta['roles'] or carrier_role not in meta['roles']:raise ValueError('Requested carrier and raw PD must exist in the clean archive')
        valid=time>=time[0]+delay
        for role in (carrier_role,'PD1'):
            key=f'affine_{role}_phase_valid'
            if key in archive.files:
                good=archive[key]>.5;valid&=good
                if role=='PD1':valid&=np.interp(time-delay,time,good.astype(float),left=0,right=0)>.999
        nseg=meta['analysis']['welch']['nperseg']
        for quantity in ('phase','frequency'):
            values={};trends[quantity]={}
            for role in (carrier_role,'PD1'):
                key=f'affine_{role}_phase_valid';good=archive[key]>.5 if key in archive.files else None
                values[role],trends[quantity][role]=whole_record_detrend(time,archive[f'affine_{role}_{quantity}'],good)
            delayed=CubicSpline(time,values['PD1'],extrapolate=False)(time-delay)
            residual=values[carrier_role]+local_pd_sign*values['PD1']-delayed
            series[quantity]=dict(carrier=values[carrier_role],residual=residual)
            spectra[quantity]={}
            for key,value in series[quantity].items():
                f,p,settings=windowed_psd(value,fs,nseg,valid=valid,
                    detrend='linear' if quantity=='phase' else 'constant')
                spectra[quantity][key]=p;band=(f>=.02)&(f<=1.)
                metrics[quantity+'/'+key]=float(np.sqrt(np.trapezoid(p[band],f[band])))
    report=dict(source=str(source.resolve()),source_signature=signature,carrier_role=carrier_role,
        carrier_record_and_input=meta['roles'][carrier_role],raw_PD_record_and_input=meta['roles']['PD1'],
        formula=f"carrier(t) {'+' if local_pd_sign==1 else '-'} raw_PD(t) - raw_PD(t-delay)",delay_s=delay,
        undelayed_PD_sign=local_pd_sign,delayed_PD_sign=-1,
        explicit_requested_PD_combination_ASD=True,standalone_raw_PD_ASD=False,
        global_detrending=trends,window_detrending='Linear phase; mean frequency.',spectral_windows=settings,
        metrics_0p02_1_Hz=metrics,gains_fitted=False,signs_fitted=False,delay_fitted=False,synchronization_refitted=False,
        exclusions='First 7 s of saved data lack delayed PD history; both curves use identical valid samples and Welch windows.')
    selected=np.flatnonzero(valid);start=float(time[selected[0]]);duration=(time[selected[-1]]-start)/60
    title=f'{duration:.2f} min, {delay:g} s delay'
    carrier_label='PM1 carrier BN' if carrier_role=='C1' else 'PM2 carrier BN'
    label=carrier_label+(' + raw PD − delayed raw PD' if local_pd_sign==1 else ' − raw PD − delayed raw PD')
    styles=dict(carrier=dict(label=carrier_label,color='black',alpha=.5,lw=.9),
        residual=dict(label=label,color='#d71b2f',alpha=.95,lw=.9))
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(2,1,figsize=(11,8),sharex=True,constrained_layout=True)
        for ax,quantity in zip(axes,('phase','frequency')):
            for key,value in series[quantity].items():
                ax.plot((time-start)/60,np.where(valid,value,np.nan),**styles[key])
            ax.set(ylabel='Detrended phase [cycles]' if quantity=='phase' else 'Detrended frequency [Hz]',xlim=(0,duration))
            ax.grid(alpha=.25);ax.legend(loc='upper right',fancybox=False,fontsize=10)
        axes[-1].set_xlabel('Elapsed time [min]');fig.suptitle(title)
        stem=f'{carrier_role.lower()}_'+('plus_raw_pd_minus_delayed_pd' if local_pd_sign==1 else 'minus_raw_pd_and_delayed_pd')
        dest=output/f'{stem}_timeseries.png'
        fig.savefig(dest,dpi=200,bbox_inches='tight',metadata={'Description':json.dumps(dict(report=report))})
        plt.close(fig);print(dest.resolve(),flush=True)
        for quantity,powers in spectra.items():
            fig,ax=plt.subplots(figsize=(9,6));lines={}
            for key,p in powers.items():
                ff,aa=log_average_power(f,p);lines[key]=dict(frequency_Hz=ff.tolist(),ASD=aa.tolist())
                ax.loglog(ff,aa,**styles[key])
            ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]' if quantity=='phase' else 'Frequency ASD [Hz/√Hz]',
                title=title,xlim=(f[1],fs/2))
            ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--');ax.legend(loc='upper right',fancybox=False,fontsize=10)
            fig.tight_layout();dest=output/f'{stem}_{quantity}_asd.png'
            fig.savefig(dest,dpi=220,metadata={'Description':json.dumps(dict(report=report,lines=lines))})
            plt.close(fig);print(dest.resolve(),flush=True)
    if signature!=[source.stat().st_size,source.stat().st_mtime_ns]:raise ValueError('Clean archive changed')
    print('Raw-PD subtraction:',json.dumps(report,indent=2),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir',type=Path,default=Path('C:/Users/kakruu/Desktop/stuff/QPR'))
    parser.add_argument('--prefix',default='20261211_0857')
    parser.add_argument('--pm1-carriers-only',action='store_true',help='Compare three PM1 carrier streams: two digital copies and another physical board output, using same-Moku header timestamps.')
    parser.add_argument('--excursions-intentional',action='store_true',help='Record that frequency excursions are intentional; retain them.')
    parser.add_argument('--direct-modulation',type=float,nargs=2,metavar=('NU1_HZ','NU2_HZ'),
        help='Unmodulated reference and direct EOM frequencies, e.g. 11000000 14000000.')
    parser.add_argument('--low-frequency',action='store_true',help='Also plot direct-modulation nulls with up to 20000 s Welch windows.')
    parser.add_argument('--carrier-sideband-only',type=Path,metavar='RUN_DIR',help='Plot carrier minus sidebands from an existing clean synchronized run.')
    parser.add_argument('--subtract-raw-pd',type=Path,metavar='RUN_DIR',help='Plot carrier(t) + raw PD(t) - raw PD(t-7s) from existing clean data.')
    parser.add_argument('--carrier-role',choices=('C1','C2'),default='C1',help='Carrier used by --subtract-raw-pd; C1 is the PM1 carrier BN.')
    parser.add_argument('--pd-local-sign',type=int,choices=(-1,1),default=1,help='Sign of the undelayed raw PD; default +1, delayed raw PD is always subtracted.')
    args=parser.parse_args()
    if args.subtract_raw_pd:
        carrier_raw_pd_analysis(args.subtract_raw_pd.resolve(),args.carrier_role,args.pd_local_sign)
        return
    if args.carrier_sideband_only:
        output=args.carrier_sideband_only.resolve()
        with np.load(output/'synchronized_clean.npz',allow_pickle=False) as archive:meta=json.loads(str(archive['metadata_json']))
        carrier_sideband_analysis(output,meta)
        return
    records,sources=load_records(args.data_dir,args.prefix,pm1_only=args.pm1_carriers_only)
    output=BASE/'plots/cancellation_search'/f'{args.prefix}_carriers';output.mkdir(exist_ok=True)
    if args.pm1_carriers_only:
        compare_pm1_carriers(records,sources,output)
        return
    if 'PD carrier' in sources['PM1_3']['header']:
        if not args.direct_modulation:raise ValueError('Specify the direct modulation frequencies for this layout')
        analyze_dual_pilot_pd_run(records,sources,output,args.direct_modulation)
        return
    offsets,fits=same_moku_timing(records);timing=pilot_timing(records,offsets);fits['PM2']=timing
    print('Within-Moku offsets:',offsets,flush=True);print('Pilot timing:',json.dumps(timing),flush=True)
    def to_reference(label,u):return u+timing['shift_at_pivot_s']+timing['rate_offset']*(u-timing['pivot_local_s']) if label=='PM2' else u+offsets[label]
    def to_local(label,t):return (t-timing['shift_at_pivot_s']+timing['rate_offset']*timing['pivot_local_s'])/(1+timing['rate_offset']) if label=='PM2' else t-offsets[label]
    dt=records['PM1_3']['dt'];fs=1/dt;first=int(np.ceil(30/dt))
    end=min(float(to_reference(k,(len(v['data'])-1)*v['dt'])) for k,v in records.items())-2.
    status={};unwrapped={};cuts=[]
    for role,(label,ch) in ROLES.items():
        r=records[label];d=r['data'];rdt=r['dt']
        unwrapped[role]=CounterUnwrapper(d[f'Input {ch} Phase (cyc)'],d[f'Input {ch} Frequency (Hz)'],
            d[f'Input {ch} Set Frequency (Hz)'],rdt,start_index=int(30/rdt))
        if unwrapped[role].events:raise ValueError('Mixed counter-wrap samples require explicit window masks; inspect before proceeding')
        amp=np.hypot(d[f'Input {ch} I (V)'],d[f'Input {ch} Q (V)']);base=float(np.median(amp[int(30/rdt):]))
        hits=np.flatnonzero((amp<.3*base)&(np.arange(len(amp))*rdt>=30))
        groups=np.split(hits,np.flatnonzero(np.diff(hits)>1)+1) if len(hits) else []
        sustained=[v for v in groups if len(v)*rdt>=.5]
        if sustained and role not in ('P1','P2'):cuts.append(float(to_reference(label,sustained[0][0]*rdt))-30.)
        status[role]=dict(counter_wraps=0,amplitude_median_V=base,sustained_amplitude_loss=bool(sustained))
    if cuts:end=min(end,*cuts)
    last=int(np.floor(end/dt));n=last-first+1
    if n*dt<180:raise ValueError('Too little clean common data')
    time=(first+np.arange(n))*dt
    pilot_valid={}
    for role in ('P1','P2'):
        label,_=ROLES[role];u=to_local(label,time);valid=np.ones(n,dtype=bool)
        for lo,hi in timing.get('pilot_dropouts_local_s',{}).get(label,[]):valid&=(u<lo-2)|(u>hi+5)
        if not np.all(valid):pilot_valid[role]=valid
    def sample(role,quantity,t):
        label,ch=ROLES[role];r=records[label]
        values=unwrapped[role] if quantity=='Phase (cyc)' else r['data'][f'Input {ch} {quantity}']
        return np.concatenate(list(resampled_chunks(values,to_local(label,t)/r['dt'],nearest=quantity=='Set Frequency (Hz)')))
    start_date=records['PM1_3']['start']+timedelta(seconds=float(time[0]));end_date=records['PM1_3']['start']+timedelta(seconds=float(time[-1]))
    seconds=min(900.,(n-1)*dt/3.05);nseg=int(round(seconds*fs));step=nseg//2
    windows=len(np.arange(0,n-nseg+1,step));spectra={};series={};metrics={};global_trends={}
    for q,quantity in [('phase','Phase (cyc)'),('frequency','Frequency (Hz)')]:
        values={};global_trends[q]={}
        for role in ('C1','C2','C2_duplicate','P1','P2'):
            values[role],global_trends[q][role]=whole_record_detrend(time,sample(role,quantity,time),pilot_valid.get(role))
        values.update(PM2_difference=values['C2']-values['C2_duplicate'],carrier_difference=values['C1']-values['C2'],
            same_signal_difference=values['C1']-values['C2_duplicate'])
        series[q]=values;spectra[q]={}
        for key in LABELS:
            f,p=welch(values[key],fs=fs,nperseg=nseg,noverlap=nseg-step,detrend='linear' if q=='phase' else 'constant')
            spectra[q][key]=p;use=(f>=.02)&(f<=1)
            metrics[q+'/'+key]=float(np.sqrt(np.trapezoid(p[use],f[use])))
    old_run=BASE/'plots/cancellation_search/20261209_100223_27MHz_long'
    old_f,old_spectra,old_info=old_pm2_spectrum(old_run,nseg)
    for q in spectra:
        use=(old_f>=.02)&(old_f<=1)
        metrics['old_'+q+'/PM2_difference']=float(np.sqrt(np.trapezoid(old_spectra[q][use],old_f[use])))
    # Quiet spectra are a diagnostic alongside the full retained measurement.
    # Never concatenate separated sections or remove intentional excursions.
    center_frequency=.5*(series['frequency']['C2']+series['frequency']['C2_duplicate'])
    bad=np.flatnonzero(abs(center_frequency-np.median(center_frequency))>1000.)
    groups=np.split(bad,np.flatnonzero(np.diff(bad)>fs)+1) if len(bad) else []
    events=[(float(time[g[0]]),float(time[g[-1]])) for g in groups if len(g)]
    quiet_nseg=int(round(300*fs));quiet_step=quiet_nseg//2
    all_starts=np.arange(0,n-quiet_nseg+1,quiet_step)
    quiet_starts=[s for s in all_starts if not any(time[s]<=hi+30 and time[s+quiet_nseg-1]>=lo-30 for lo,hi in events)]
    quiet_spectra={};quiet_metrics={}
    for q in spectra:
        rows=[]
        for start in quiet_starts:
            quiet_f,p=welch(series[q]['PM2_difference'][start:start+quiet_nseg],fs=fs,nperseg=quiet_nseg,
                noverlap=0,detrend='linear' if q=='phase' else 'constant');rows.append(p)
        if rows:
            quiet_spectra[q]=np.mean(rows,axis=0);use=(quiet_f>=.02)&(quiet_f<=1.)
            quiet_metrics[q]=float(np.sqrt(np.trapezoid(quiet_spectra[q][use],quiet_f[use])))
    metadata=dict(schema_version=3,roles=ROLES,sources={k:v['path'] for k,v in sources.items()},source_records=sources,
        dt_s=dt,reference_record='PM1_3',clean_interval_s=[float(time[0]),float(time[-1])],offsets_s=offsets,timing_fits=fits,
        retained_start_CET=start_date.isoformat(),retained_end_CET=end_date.isoformat(),
        synchronization='Constant PM1 duplicate offsets; shared undelayed pilots ONLY determine between-Moku offset and affine rate.',
        cleaning=dict(startup_margin_s=30.,end_interpolation_margin_s=2.,sustained_amplitude_loss_cut=bool(cuts),
            status=status,frequency_excursions_intentional=args.excursions_intentional,
            note='Common carrier frequency excursions retained: no amplitude collapse or unverified phase discontinuity.'),
        phase_processing='No counter wraps detected; native phase counters preserved. No gain, sign, or physical-delay fitting.',
        delay_s=7.,delay_assumed_from_session=True,frequencies_Hz=dict(carrier=27e6,pilot=11e6),
        analysis=dict(physical_delay_s=7.,native_samples_per_input=n,welch=dict(nperseg=nseg,overlap=nseg-step,
            windows=windows,resolution_Hz=float(f[1]),window_seconds=nseg/fs),metrics_0p02_1_Hz=metrics,
            global_detrending=global_trends,window_detrending='Linear phase; mean frequency.',
            quiet_diagnostic=dict(excursion_intervals_s=events,guard_s=30.,window_seconds=quiet_nseg/fs,
                accepted_windows=len(quiet_starts),candidate_windows=len(all_starts),metrics_0p02_1_Hz=quiet_metrics,
                archive_data_removed=False)),
        wrong_carrier_mapping='PM2 input 1 receives same board signal as PM1 carrier; input 2 receives other board output.',
        raw_exports_deleted=False)
    metadata['pilot_invalid_masks']=list(pilot_valid)
    metadata['pilot_exclusion']='Off/on interval plus 2 s before and 5 s after; no optical channels removed.'
    if args.direct_modulation:
        metadata['frequencies_Hz'].update(mod1=args.direct_modulation[0],mod2=args.direct_modulation[1],reference_modulation=0.)
        metadata['sideband_model']='Direct EOM drives, unmodulated reference; PM1 USB and PM2 LSB use the literal model branches.'
    # Record same-input timing agreement as validation only. It never sets
    # or adjusts a timestamp parameter, preserving the programmed delay.
    validation=[]
    validation_end=min(len(records['PM1_3']['data']),len(records['PM2']['data']))*dt
    validation_window=min(600.,.3*validation_end)
    for center in np.linspace(validation_window/2+30,validation_end-validation_window/2-30,3):
        lo=int((center-validation_window/2)/dt);hi=lo+int(validation_window/dt)
        result=estimate_shift(detrend(records['PM1_3']['data']['Input A Phase (cyc)'][lo:hi]),
            detrend(records['PM2']['data']['Input 1 Phase (cyc)'][lo:hi]),dt,6,.5,15,guard_s=min(30,validation_window/10))
        predicted=float(to_reference('PM2',center)-center)
        validation.append(dict(center_s=float(center),pilot_prediction_s=predicted,validation_error_s=result['shift_s']-predicted,**result))
    metadata['same_input_timing_validation_only']=validation
    archive_path=output/'synchronized_clean.npz';partial=output/'synchronized_clean.partial'
    if partial.exists():raise FileExistsError('An unfinished archive exists')
    hashes={}
    try:
        with zipfile.ZipFile(partial,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as archive:
            write_array(archive,'time_s',n,[time],hashes)
            for role in ROLES:
                for quantity,suffix in QUANTITIES.items():
                    write_array(archive,f'affine_{role}_{suffix}',n,[sample(role,quantity,time)],hashes)
            for role,valid in pilot_valid.items():write_array(archive,f'affine_{role}_phase_valid',n,[valid.astype(float)],hashes)
            metadata['retained_array_sha256']=hashes
            with archive.open('metadata_json.npy','w') as stream:np.lib.format.write_array(stream,np.array(json.dumps(metadata)),allow_pickle=False)
        verify_archive(partial,hashes,n);partial.replace(archive_path)
    except BaseException:
        partial.unlink(missing_ok=True);raise
    print('Saved verified clean data:',archive_path,flush=True)
    title=f'{(time[-1]-time[0])/60:.2f} min, 7 s delay'
    with plt.rc_context(STYLE):
        if events and quiet_spectra:
            oqf,oqs,oqmeta=old_pm2_spectrum(old_run,quiet_nseg)
            for q in quiet_spectra:
                fig,ax=plt.subplots(figsize=(9,6));line_data={}
                for key,ff,pp,label,color in [('quiet',quiet_f,quiet_spectra[q],'New run: quiet sections','black'),
                    ('old',oqf,oqs[q],'Previous good run','#821770')]:
                    xx,yy=log_average_power(ff,pp);line_data[key]=dict(frequency_Hz=xx.tolist(),ASD=yy.tolist())
                    ax.loglog(xx,yy,label=label,color=color,lw=1.)
                if q=='phase':
                    baseline=np.loadtxt(BASE.parent/'measured noises/baseline.csv',delimiter=',',skiprows=1)
                    ax.loglog(baseline[:,0],baseline[:,1],label='Baseline',color='#d71b2f',lw=.7,alpha=.6)
                ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]' if q=='phase' else 'Frequency ASD [Hz/√Hz]',
                    title=title,xlim=(quiet_f[1],15.))
                ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--');ax.legend(loc='upper right',fancybox=False)
                fig.tight_layout();fig.savefig(output/f'pm2_difference_quiet_{q}_asd.png',dpi=220,
                    metadata={'Description':json.dumps(dict(report=metadata,lines=line_data,old_comparison=oqmeta))});plt.close(fig)
        for q in ('phase','frequency'):
            ylabel='Phase ASD [cycles/√Hz]' if q=='phase' else 'Frequency ASD [Hz/√Hz]'
            for name,keys in [('carriers',('C1','C2','C2_duplicate')),('pm2_carrier_minus_wrong_carrier',('C2','C2_duplicate','PM2_difference')),
                ('carrier_differences',('carrier_difference','same_signal_difference','PM2_difference'))]:
                fig,ax=plt.subplots(figsize=(9,6));line_data={}
                for key in keys:
                    ff,aa=log_average_power(f,spectra[q][key]);line_data[key]=dict(frequency_Hz=ff.tolist(),ASD=aa.tolist())
                    ax.loglog(ff,aa,label=LABELS[key],color=COLORS[key],lw=1.,alpha=.65 if key in ('C1','C2','C2_duplicate') else .9)
                ax.set(xlabel='Frequency [Hz]',ylabel=ylabel,title=title,xlim=(f[1],fs/2))
                ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--');ax.legend(loc='upper right',fancybox=False)
                fig.tight_layout();dest=output/f'{name}_{q}_asd.png'
                fig.savefig(dest,dpi=220,metadata={'Description':json.dumps(dict(source=str(archive_path),quantity=q,lines=line_data,report=metadata))})
                plt.close(fig)
            fig,ax=plt.subplots(figsize=(9,6));line_data={}
            for key,ff,pp,label,color in [('new',f,spectra[q]['PM2_difference'],'New run','black'),
                ('old',old_f,old_spectra[q],'Previous good run','#821770')]:
                xx,yy=log_average_power(ff,pp);line_data[key]=dict(frequency_Hz=xx.tolist(),ASD=yy.tolist())
                ax.loglog(xx,yy,label=label,color=color,lw=1.)
            if q=='phase':
                baseline=np.loadtxt(BASE.parent/'measured noises/baseline.csv',delimiter=',',skiprows=1)
                ax.loglog(baseline[:,0],baseline[:,1],label='Baseline',color='#d71b2f',lw=.7,alpha=.6)
            ax.set(xlabel='Frequency [Hz]',ylabel=ylabel,title=title,xlim=(f[1],min(15.,fs/2)))
            ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--');ax.legend(loc='upper right',fancybox=False)
            fig.tight_layout();dest=output/f'pm2_difference_old_new_{q}_asd.png'
            fig.savefig(dest,dpi=220,metadata={'Description':json.dumps(dict(report=metadata,old_comparison=old_info,lines=line_data,
                baseline_frequency_rescaling=False))});plt.close(fig)
        fig,ax=plt.subplots(figsize=(9,5))
        for rows,label,color in [(timing['calibrations'],'Pilot calibration','#295f24'),(timing['validation'],'Pilot validation','#821770')]:
            ax.plot([v['center_s']/60 for v in rows],[v['shift_s'] for v in rows],'o',label=label,color=color)
        u=np.linspace(0,end,200);ax.plot(u/60,to_reference('PM2',u)-u,color='black',label='Pilot-only timing model')
        ax.set(xlabel='PM2 local time [min]',ylabel='PM2 time offset [s]',title=title);ax.grid(alpha=.25);ax.legend()
        fig.tight_layout();fig.savefig(output/'pilot_timing_validation.png',dpi=180,metadata={'Description':json.dumps(metadata)});plt.close(fig)
        # Native simultaneous-channel subtraction provides an independent
        # display and amplitude diagnostic, without between-Moku interpolation.
        r=records['PM2'];positions=to_local('PM2',time[[0,-1]])/r['dt'];indices=np.arange(int(np.ceil(positions[0])),int(np.floor(positions[1]))+1,20)
        native_t=indices*r['dt'];h=(to_reference('PM2',native_t)-time[0])/3600
        d=r['data'];phase=np.interp(to_reference('PM2',native_t),time,series['phase']['PM2_difference'])
        amps={ch:np.hypot(d[f'Input {ch} I (V)'][indices],d[f'Input {ch} Q (V)'][indices]) for ch in ('1','2')}
        width=max(1,int(round(60/(20*r['dt']))));count=len(h)//width*width
        avg=lambda x:x[:count].reshape(-1,width).mean(1)
        hh=avg(h);pp=avg(phase)
        corrs={ch:float(np.corrcoef(pp,avg(v))[0,1]) for ch,v in amps.items()}
        fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,constrained_layout=True)
        axes[0].plot(hh,pp,color='black',label='PM2 carrier − wrong carrier');axes[0].set_ylabel('Detrended phase [cycles]')
        for ch,label,color in [('1','PM2 wrong carrier','#295f24'),('2','PM2 carrier','#d71b2f')]:
            axes[1].plot(hh,100*(avg(amps[ch])/np.median(amps[ch])-1),label=label,color=color)
        axes[1].set(xlabel='Elapsed time [h]',ylabel='I/Q amplitude change [%]')
        for ax in axes:ax.grid(alpha=.25);ax.legend()
        fig.suptitle(title);fig.savefig(output/'pm2_carrier_difference_and_amplitude.png',dpi=200,
            metadata={'Description':json.dumps(dict(report=metadata,one_minute_correlations=corrs))});plt.close(fig)
    for info in sources.values():
        p=Path(info['path'])
        if (p.stat().st_size,p.stat().st_mtime_ns)!=(info['size'],info['mtime_ns']):raise ValueError('Native source changed')
    print('Retained:',start_date.isoformat(),end_date.isoformat(),flush=True)
    print('RMS:',json.dumps(metrics,indent=2),flush=True)
    print('Quiet diagnostic:',json.dumps(metadata['analysis']['quiet_diagnostic']),flush=True)
    print('Same-input alignment validation:',json.dumps(validation),flush=True)
    print('One-minute phase/amplitude correlations:',corrs,flush=True)
    print('Output:',output.resolve(),flush=True)
    plot_timeseries(['--run-dir',str(output)])
    plot_pilot_nulls(['--run-dir',str(output)])
    carrier_sideband_analysis(output,metadata)
    if args.direct_modulation:
        direct_modulation_analysis(output,metadata)
        if args.low_frequency:
            direct_modulation_analysis(output,metadata,display_window_seconds=20000.,output_suffix='_low_frequency')


if __name__=='__main__':main()
