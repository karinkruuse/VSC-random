"""PM1 shared-A synchronization; carrier/USB and PT-corrected raw-carrier baselines.

python -X utf8 michelson/analyze_delay_only_baseline.py --prefix 20261214_104
Keeps one verified clean NPZ, original phase ramps, and PNG plots only.
"""
import argparse
from datetime import datetime,timedelta
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile
from zoneinfo import ZoneInfo

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize_scalar
from scipy.signal import detrend,coherence,csd

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'DL Baseline'))
from sync_two_mokus import estimate_shift,resampled_chunks
from phase_counter_unwrap import CounterUnwrapper
from clock_run_utils import STYLE,whole_record_detrend,windowed_psd,reduce_trace

QUANTITIES={'Phase (cyc)':'phase','Frequency (Hz)':'frequency',
    'Set Frequency (Hz)':'set_frequency_Hz','I (V)':'I_V','Q (V)':'Q_V'}

ROLES={'C1':('PM1_2','A'),'P1':('PM1_2','B'),
    'C1_duplicate_USB':('PM1_1','A'),'S1':('PM1_1','B'),
    'C1_duplicate_PD':('PM1_3','A'),'PD1':('PM1_3','B')}


def load_records(root,prefix,pm1_only=True,expected_records=None,sysref=False):
    """Load only the three named PM1 exports, without legacy analysis imports."""
    if not pm1_only:raise ValueError('This script supports PM1 only')
    records={};sources={}
    pattern=f'Baseline*{prefix}*.npy' if sysref else f'PM1_*{prefix}*.npy'
    for path in sorted(root.glob(pattern)):
        if '-temp-' in path.name or path.stat().st_size==0:continue
        slot=re.match(r'(Baseline[123])_' if sysref else r'(PM1_[123])_',path.name)
        if not slot:continue
        name=slot.group(1)
        if name in records:raise ValueError(f'Ambiguous export for {name}; use a more specific --prefix')
        data=np.load(path,mmap_mode='r',allow_pickle=False)
        required=['Time (s)']+[f'Input {ch} {q}' for ch in ('A','B') for q in QUANTITIES]
        if data.dtype.names is None or any(k not in data.dtype.names for k in required):raise ValueError(f'Unsupported PM1 columns: {path}')
        header=path.with_suffix('.txt').read_text(encoding='utf-8-sig')
        match=re.search(r'Acquired\s+([^\r\n]+)',header)
        if match is None:raise ValueError(f'Acquisition timestamp missing: {path.with_suffix(".txt")}')
        acquired=match.group(1).strip()
        start=(datetime.fromisoformat(acquired[:-4]+'+00:00').astimezone(ZoneInfo('Europe/Berlin'))
            if acquired.endswith(' UTC') else datetime.strptime(acquired,'%Y-%m-%d T %H:%M:%S %z'))
        if len(data)<100 or data['Time (s)'][0]!=0:raise ValueError(f'Invalid native time grid: {path}')
        dt=float(data['Time (s)'][-1]/(len(data)-1))
        if not np.allclose(np.diff(data['Time (s)']),dt,rtol=1e-8,atol=1e-10):raise ValueError(f'Nonuniform timestamps: {path}')
        records[name]=dict(data=data,dt=dt,start=start,inputs=('A','B'))
        sources[name]=dict(path=str(path.resolve()),header=header,acquired=acquired,size=path.stat().st_size,
            mtime_ns=path.stat().st_mtime_ns,original_samples=len(data),dt_s=dt)
    expected={'PM1_1','PM1_2','PM1_3'} if expected_records is None else set(expected_records)
    missing=expected-records.keys()
    if missing:raise FileNotFoundError(f'Missing PM1 exports for {prefix} in {root}: {", ".join(sorted(missing))}')
    if set(records)!=expected:raise ValueError(f'Unexpected PM1 exports for {prefix}: {sorted(set(records)-expected)}')
    return records,sources


def write_array(archive,key,n,chunks,hashes):
    digest=hashlib.sha256();count=0
    with archive.open(key+'.npy','w',force_zip64=True) as member:
        np.lib.format.write_array_header_2_0(member,dict(descr='<f8',fortran_order=False,shape=(n,)))
        for value in chunks:
            value=np.asarray(value,dtype='<f8')
            if not np.all(np.isfinite(value)):raise ValueError(f'Non-finite retained data: {key}')
            encoded=value.tobytes();member.write(encoded);digest.update(encoded);count+=len(value)
    if count!=n:raise ValueError(f'Wrong retained length: {key}')
    hashes[key]=digest.hexdigest()


def verify_archive(path,hashes,n):
    with zipfile.ZipFile(path) as archive:
        if set(archive.namelist())!={k+'.npy' for k in hashes}|{'metadata_json.npy'}:raise ValueError('Archive channel set differs')
        for key,expected in hashes.items():
            with archive.open(key+'.npy') as stream:
                version=np.lib.format.read_magic(stream)
                shape,order,dtype=np.lib.format._read_array_header(stream,version)
                if shape!=(n,) or order or dtype!=np.dtype('<f8'):raise ValueError(f'Incorrect array header: {key}')
                digest=hashlib.sha256()
                for block in iter(lambda:stream.read(8*1024*1024),b''):digest.update(block)
                if digest.hexdigest()!=expected:raise ValueError(f'Archive verification failed: {key}')


def log_average_power(frequency,power,n_bins=700):
    """Average PSD on logarithmic frequency bins, then take its square root."""
    frequency=np.asarray(frequency,dtype=float);power=np.asarray(power,dtype=float)
    keep=(frequency>0)&np.isfinite(frequency)&np.isfinite(power)&(power>=0)
    frequency=frequency[keep];power=power[keep]
    if not len(frequency):raise ValueError('No valid positive spectral frequencies')
    if len(frequency)<=n_bins:return frequency,np.sqrt(power)
    edges=np.geomspace(frequency[0],np.nextafter(frequency[-1],np.inf),n_bins+1)
    bins=np.clip(np.searchsorted(edges,frequency,side='right')-1,0,n_bins-1)
    count=np.bincount(bins,minlength=n_bins);used=count>0
    centers=np.exp(np.bincount(bins,weights=np.log(frequency),minlength=n_bins)[used]/count[used])
    average=np.bincount(bins,weights=power,minlength=n_bins)[used]/count[used]
    return centers,np.sqrt(average)


def delay_only_baseline_stages(raw,delayed,fc,fr,fs,fp):
    """Pure-delay model: P=fp*(board clock phase - PM clock phase)."""
    pd=raw['carrier_pd']-delayed['pd'];sb=raw['carrier_sb']-raw['sb']
    pd_pt=(fc*raw['pilot']-fr*delayed['pilot'])/fp
    sb_pt=(fc-fs)/fp*(raw['pilot']-delayed['pilot'])
    return dict(pd_uncorrected=pd,pd_pilot_correction=pd_pt,pd_null=pd-pd_pt,
        sb_uncorrected=sb,sb_pilot_correction=sb_pt,sb_null=sb-sb_pt)


def reference_corrected_null(carrier,delayed_raw,reference,delayed_reference,fc,fr,fref):
    """Use a board-derived reference in cycles, with its own RF frequency."""
    return carrier-delayed_raw-(fc/fref)*reference+(fr/fref)*delayed_reference


def baseline_interruption(records,headers,delay):
    """Find sustained loss/runaway independently of the cancellation residual.

    Baseline inputs are fixed tones: require a full second of large frequency
    departure or amplitude loss, then stop before the transition. Isolated
    spikes do not trigger this record-wide crop.
    """
    events=[]
    for name,r in records.items():
        d=r['data'];dt=r['dt'];duration=(len(d)-1)*dt
        lo=int(min(10.,duration/10)/dt);hi=min(len(d),max(lo+32,int(min(600.,duration/3)/dt)))
        for ch in r['inputs']:
            frequency=np.asarray(d[f'Input {ch} Frequency (Hz)'])
            amplitude=np.hypot(d[f'Input {ch} I (V)'],d[f'Input {ch} Q (V)'])
            center=float(np.median(frequency[lo:hi]));sigma=float(1.4826*np.median(abs(frequency[lo:hi]-center)))
            threshold=max(1.,20*sigma);amp_ref=float(np.median(amplitude[lo:hi]))
            checks={'sustained_frequency_departure':abs(frequency-center)>threshold,
                'sustained_amplitude_loss':amplitude<.3*amp_ref}
            for reason,bad in checks.items():
                bad[:int(min(10.,duration/10)/dt)]=False
                edges=np.diff(np.r_[False,bad,False].astype(np.int8))
                starts=np.flatnonzero(edges==1);ends=np.flatnonzero(edges==-1)
                use=np.flatnonzero((ends-starts)*dt>=1.)
                if len(use):
                    i=int(use[0]);local=float(starts[i]*dt)
                    events.append(dict(record=name,input=ch,reason=reason,local_time_s=local,
                        reference_time_s=local+headers[name],run_duration_s=float((ends[i]-starts[i])*dt),
                        frequency_reference_Hz=center,frequency_threshold_Hz=threshold,amplitude_reference_V=amp_ref))
    first=min(events,key=lambda e:e['reference_time_s']) if events else None
    return dict(first_interruption=first,events=events,guard_before_interruption_s=max(2.,delay+2.),
        cutoff_reference_s=None if first is None else first['reference_time_s']-max(2.,delay+2.),
        method='Fixed-tone baseline: >=1 s frequency departure >max(1 Hz,20 robust sigma), or amplitude below 30%; earliest event across channels.')


def synchronize(root,prefix,output,delay,two_pm=False,sysref=False):
    expected=('Baseline1','Baseline2','Baseline3') if sysref else ('PM1_1','PM1_2') if two_pm else None
    records,sources=load_records(root,prefix,pm1_only=True,expected_records=expected,sysref=sysref)
    roles=({'C1':('Baseline2','A'),'PD1':('Baseline2','B'),'P1':('Baseline1','B'),
        'SYSREF':('Baseline3','B'),'C1_duplicate_sync':('Baseline1','A'),
        'C1_duplicate_SYSREF':('Baseline3','A')} if sysref else
        {'C1':('PM1_2','A'),'PD1':('PM1_2','B'),'P1':('PM1_1','B'),
        'C1_duplicate_sync':('PM1_1','A')} if two_pm else ROLES)
    sync_low,sync_high=(.1,2.) if two_pm or sysref else (.1,10.)
    reference='Baseline2' if sysref else 'PM1_2';dt=records[reference]['dt'];fs=1/dt
    for record in records.values():
        if abs(record['dt']/dt-1)>1e-10:raise ValueError('Different same-Moku sample rates')
    headers={k:(r['start']-records[reference]['start']).total_seconds() for k,r in records.items()}
    cleaning=baseline_interruption(records,headers,delay)
    duration=min((len(r['data'])-1)*r['dt'] for r in records.values())
    if cleaning['cutoff_reference_s'] is not None:
        duration=min(duration,cleaning['cutoff_reference_s']-max(headers.values()))
        print('Cropping before baseline interruption:',json.dumps(cleaning['first_interruption']),flush=True)
    width=min(180.,(duration-50)/3)
    if width<45:raise ValueError('Too little data for independent shared-A timing checks')
    fits={};offsets={reference:0.}
    for record in records:
        if record==reference:continue
        windows=[]
        for start in np.linspace(20,duration-width-20,5):
            a=int(round(start/dt));b=a+int(round(width/dt))
            fit=estimate_shift(detrend(records[reference]['data']['Input A Phase (cyc)'][a:b]),
                detrend(records[record]['data']['Input A Phase (cyc)'][a:b]),dt,
                max_shift_s=max(8.,abs(headers[record])+2),low_hz=sync_low,high_hz=sync_high,guard_s=10.)
            fit.update(center_s=float((a+b)*dt/2),header_error_s=float(fit['shift_s']-headers[record]))
            if fit['correlation']<.99:raise ValueError(f'Shared input A does not validate {record}')
            if abs(fit['header_error_s'])>dt/4:raise ValueError('Shared-A timing differs substantially from acquisition header')
            windows.append(fit)
        offsets[record]=float(np.median([w['shift_s'] for w in windows]))
        fits[record]=dict(offset_s=offsets[record],header_offset_s=headers[record],windows=windows,
            spread_s=float(np.ptp([w['shift_s'] for w in windows])))
    first=int(np.ceil((max(offsets.values())+2.)/dt))
    end=min((len(r['data'])-1)*r['dt']+offsets[k] for k,r in records.items())-2.
    if cleaning['cutoff_reference_s'] is not None:end=min(end,cleaning['cutoff_reference_s'])
    time=np.arange(first,int(np.floor(end/dt))+1)*dt;n=len(time)
    if time[-1]-time[0]<60:raise ValueError('Too little common support')
    unwrapped={};status={}
    for role,(name,ch) in roles.items():
        r=records[name];d=r['data'];rdt=r['dt']
        lo=max(0,int(np.floor((time[0]-offsets[name])/rdt)))
        hi=min(len(d),int(np.ceil((time[-1]-offsets[name])/rdt))+1)
        # Do not let an already rejected tail prevent analysis of good data.
        # Include enough native samples for cubic resampling at the clean end.
        native_stop=min(len(d),hi+32)
        phase=CounterUnwrapper(d[f'Input {ch} Phase (cyc)'][:native_stop],d[f'Input {ch} Frequency (Hz)'][:native_stop],
            d[f'Input {ch} Set Frequency (Hz)'][:native_stop],rdt)
        amp=np.hypot(d[f'Input {ch} I (V)'][lo:hi],d[f'Input {ch} Q (V)'][lo:hi])
        frequency=d[f'Input {ch} Frequency (Hz)'][lo:hi]
        if np.max(abs(frequency-np.median(frequency)))>1000:raise ValueError(f'Inspect large frequency excursion in {role}')
        status[role]=dict(amplitude_median_V=float(np.median(amp)),amplitude_minimum_V=float(amp.min()),
            frequency_median_Hz=float(np.median(frequency)),counter_unwrapping=phase.report())
        unwrapped[role]=phase
    def sample(role,quantity):
        name,ch=roles[role];r=records[name]
        values=unwrapped[role] if quantity=='Phase (cyc)' else r['data'][f'Input {ch} {quantity}']
        return np.concatenate(list(resampled_chunks(values,(time-offsets[name])/r['dt'],nearest=quantity=='Set Frequency (Hz)')))
    def phase_valid(role):
        name,ch=roles[role];r=records[name];positions=(time-offsets[name])/r['dt']
        # Guard averaged counter crossings and short dropouts. The source
        # samples remain on the common grid, with an explicit validity mask.
        good=unwrapped[role].valid(positions)
        amplitude=np.hypot(r['data'][f'Input {ch} I (V)'],r['data'][f'Input {ch} Q (V)'])
        healthy=amplitude>=.3*np.median(amplitude)
        good&=np.interp(positions,np.arange(len(healthy)),healthy.astype(float))>.999
        return good.astype(float)
    meta=dict(schema_version=3,roles=roles,source_records=sources,dt_s=dt,delay_s=delay,
        reference_record=reference,clean_interval_s=[float(time[0]),float(time[-1])],offsets_s=offsets,
        retained_start_CET=(records[reference]['start']+timedelta(seconds=float(time[0]))).isoformat(),
        retained_end_CET=(records[reference]['start']+timedelta(seconds=float(time[-1]))).isoformat(),
        routing=('Three same-Moku PM instances: shared delayed carrier on all A inputs; Baseline1 B pilot, Baseline2 B raw carrier, Baseline3 B SYSREF.' if sysref else
            'Two same-Moku PM instances: both A inputs share the delayed carrier; PM1_1 B is pilot, PM1_2 B undelayed raw carrier.'
            if two_pm else 'User-confirmed pure delay without mixing; all input A traces share the same delayed carrier; '
            'PM1_1 B is USB, PM1_2 B board-reference pilot, PM1_3 B undelayed raw carrier. '
            '11 MHz modulation generated by PM1_1.'),
        synchronization=f'Constant start offsets fitted ONLY to common input A, median of five {sync_low:g}-{sync_high:g} Hz phase-correlation windows. '
            'Shared same-Moku sample rate; no clock-rate fitting; no raw-carrier or sideband physical delay fitted out.',
        synchronization_band_Hz=[sync_low,sync_high],
        timing_fits=fits,cleaning=dict(common_overlap_edge_margin_s=2.,status=status,automatic_cut=cleaning),
        phase_processing='Frequency-verified counter unwrapping; crossing/dropout guards saved as phase_valid masks. Phase offsets and ramps otherwise preserved.')
    destination=output/'synchronized_clean.npz';partial=output/'synchronized_clean.partial';hashes={}
    if partial.exists():raise FileExistsError(partial)
    try:
        with zipfile.ZipFile(partial,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as archive:
            write_array(archive,'time_s',n,[time],hashes)
            for role in roles:
                for quantity,suffix in QUANTITIES.items():write_array(archive,f'affine_{role}_{suffix}',n,[sample(role,quantity)],hashes)
                write_array(archive,f'affine_{role}_phase_valid',n,[phase_valid(role)],hashes)
            meta['retained_array_sha256']=hashes
            with archive.open('metadata_json.npy','w') as stream:np.lib.format.write_array(stream,np.array(json.dumps(meta)),allow_pickle=False)
        verify_archive(partial,hashes,n);partial.replace(destination)
    except BaseException:
        partial.unlink(missing_ok=True);raise
    print('Synchronized:',json.dumps(dict(interval=[meta['retained_start_CET'],meta['retained_end_CET']],timing=fits),indent=2),flush=True)
    return destination


def prepare_comparison(path,output,delay):
    """Retain simultaneous three-channel data; never align away physical delay."""
    path=Path(path).resolve();data=np.load(path,mmap_mode='r',allow_pickle=False)
    header=path.with_suffix('.txt').read_text(encoding='utf-8-sig')
    if not re.search(r'#\s*%\s*raw\s*,\s*delayed carrier\s*,\s*PT',header,re.I):
        raise ValueError('Comparison header must identify inputs 1, 2, 3 as raw, delayed carrier, PT')
    roles={'PD1':('comparison','1'),'C1':('comparison','2'),'P1':('comparison','3')}
    required=['Time (s)']+[f'Input {ch} {q}' for _,ch in roles.values() for q in QUANTITIES]
    if data.dtype.names is None or any(k not in data.dtype.names for k in required):raise ValueError('Comparison export is missing input columns')
    native_time=data['Time (s)'];dt=float((native_time[-1]-native_time[0])/(len(data)-1))
    if not np.allclose(np.diff(native_time),dt,rtol=1e-8,atol=1e-10):raise ValueError('Nonuniform comparison timestamps')
    first=int(np.ceil(2/dt));last=len(data)-int(np.ceil(2/dt));time=np.array(native_time[first:last]);n=len(time)
    if n<64 or time[-1]-time[0]<2*delay+10:raise ValueError('Comparison needs more data to cover delayed history')
    status={};unwrapped={}
    for role,(_,ch) in roles.items():
        amp=np.hypot(data[f'Input {ch} I (V)'][first:last],data[f'Input {ch} Q (V)'][first:last])
        freq=data[f'Input {ch} Frequency (Hz)'][first:last]
        if not np.all(np.isfinite(freq)) or np.any(amp<.3*np.median(amp)):raise ValueError(f'Inspect a lost signal in {role}')
        if np.max(abs(freq-np.median(freq)))>1000:raise ValueError(f'Inspect frequency excursion in {role}')
        unwrapped[role]=CounterUnwrapper(data[f'Input {ch} Phase (cyc)'],data[f'Input {ch} Frequency (Hz)'],data[f'Input {ch} Set Frequency (Hz)'],dt)
        if unwrapped[role].events:raise ValueError(f'Inspect phase-counter crossings in {role}')
        status[role]=dict(amplitude_median_V=float(np.median(amp)),amplitude_minimum_V=float(amp.min()),frequency_mean_Hz=float(freq.mean()),
            counter_unwrapping=unwrapped[role].report())
    acquired=re.search(r'Acquired\s+([^\r\n]+)',header).group(1).strip()
    start=(datetime.fromisoformat(acquired[:-4]+'+00:00').astimezone(ZoneInfo('Europe/Berlin'))
        if acquired.endswith(' UTC') else datetime.strptime(acquired,'%Y-%m-%d T %H:%M:%S %z'))
    meta=dict(schema_version=3,roles=roles,dt_s=dt,delay_s=delay,reference_record='comparison',
        clean_interval_s=[float(time[0]),float(time[-1])],
        retained_start_CET=(start+timedelta(seconds=float(time[0]))).isoformat(),
        retained_end_CET=(start+timedelta(seconds=float(time[-1]))).isoformat(),
        source_records=dict(comparison=dict(path=str(path),header=header,acquired=acquired,size=path.stat().st_size,
            mtime_ns=path.stat().st_mtime_ns,original_samples=len(data),dt_s=dt)),
        synchronization='All three channels simultaneous in one phasemeter export. No synchronization shift fitted or applied.',
        routing='Input 1 raw carrier, input 2 delayed carrier, input 3 board-reference pilot, as recorded in header.',
        cleaning=dict(edge_margin_s=2.,status=status),phase_processing='Frequency-checked phase counters retained, including original ramps.')
    destination=output/'synchronized_clean.npz';partial=output/'synchronized_clean.partial';hashes={}
    if partial.exists():raise FileExistsError(partial)
    try:
        with zipfile.ZipFile(partial,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as archive:
            write_array(archive,'time_s',n,[time],hashes)
            for role,(_,ch) in roles.items():
                for quantity,suffix in QUANTITIES.items():
                    value=unwrapped[role][first:last] if quantity=='Phase (cyc)' else data[f'Input {ch} {quantity}'][first:last]
                    write_array(archive,f'affine_{role}_{suffix}',n,[value],hashes)
            meta['retained_array_sha256']=hashes
            with archive.open('metadata_json.npy','w') as stream:np.lib.format.write_array(stream,np.array(json.dumps(meta)),allow_pickle=False)
        verify_archive(partial,hashes,n);partial.replace(destination)
    except BaseException:
        partial.unlink(missing_ok=True);raise
    print('Single-phasemeter comparison:',json.dumps(dict(interval=[meta['retained_start_CET'],meta['retained_end_CET']],status=status),indent=2),flush=True)
    return destination


def plot_comparison_timeseries(source):
    with np.load(source,allow_pickle=False) as archive:
        t=archive['time_s'];meta=json.loads(str(archive['metadata_json']));dt=meta['dt_s'];delay=meta['delay_s']
        fc=float(np.mean(archive['affine_C1_frequency']));fr=float(np.mean(archive['affine_PD1_frequency']));fp=float(np.mean(archive['affine_P1_frequency']))
        has_sysref='affine_SYSREF_phase' in archive.files
        fref=float(np.mean(archive['affine_SYSREF_frequency'])) if has_sysref else None
        series={'amplitude':{role:np.hypot(archive[f'affine_{role}_I_V'],archive[f'affine_{role}_Q_V'])
            for role in ('C1','PD1','P1')+(('SYSREF',) if has_sysref else ())}};trends={}
        for quantity in ('phase','frequency'):
            data={};trends[quantity]={}
            for role in ('C1','PD1','P1')+(('SYSREF',) if has_sysref else ()):
                key=f'affine_{role}_phase_valid'
                good=archive[key]>.5 if key in archive.files else np.ones(len(t),dtype=bool)
                data[role],trends[quantity][role]=whole_record_detrend(t,archive[f'affine_{role}_{quantity}'],valid=good)
            raw=CubicSpline(t,data['PD1'],extrapolate=False)(t-delay)
            pilot=CubicSpline(t,data['P1'],extrapolate=False)(t-delay)
            data['uncorrected']=data['C1']-raw
            data['corrected']=data['uncorrected']-(fc/fp)*data['P1']+(fr/fp)*pilot
            if has_sysref:
                delayed_ref=CubicSpline(t,data['SYSREF'],extrapolate=False)(t-delay)
                data['SYSREF_corrected']=reference_corrected_null(data['C1'],raw,data['SYSREF'],delayed_ref,fc,fr,fref)
            # Independently detrending shifted finite records leaves an
            # arbitrary affine remainder. Remove it for residual display;
            # the ASD already removes affine trends within each window.
            for role in ('uncorrected','corrected')+(('SYSREF_corrected',) if has_sysref else ()):
                data[role],trends[quantity][role+'_display']=whole_record_detrend(t,data[role],valid=t>=t[0]+delay)
            series[quantity]=data
    start=int(np.searchsorted(t,t[0]+delay));duration=(t[-1]-t[0])/60
    names=dict(PD1='Raw carrier',C1='Delayed carrier',P1='Pilot',SYSREF='SYSREF',uncorrected='Carrier − delayed raw',
        corrected='Carrier − delayed raw (PT corrected)',SYSREF_corrected='Carrier − delayed raw (SYSREF corrected)')
    colors=dict(PD1='black',C1='#295f24',P1='#821770',SYSREF='#d71b2f',uncorrected='black',corrected='#2d13b4',SYSREF_corrected='#295f24')
    groups=(('PD1','C1'),('P1',),('SYSREF',),('uncorrected','corrected','SYSREF_corrected')) if has_sysref else (
        ('PD1','C1'),('P1',),('uncorrected','corrected'))
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(len(groups),3,figsize=(20,3*len(groups)+1),sharex=True,constrained_layout=True)
        for row,group in enumerate(groups):
            for col,quantity in enumerate(('phase','frequency','amplitude')):
                ax=axes[row,col]
                if quantity=='amplitude' and row==len(groups)-1:
                    # Phase nulls have no corresponding RF amplitude.
                    ax.set_axis_off()
                    continue
                for role in group:
                    a=start if row==len(groups)-1 else 0;value=series[quantity][role][a:]
                    x,mean,low,high=reduce_trace(value,dt,0,len(value)*dt,bins=2500)
                    ax.plot((x+t[a]-t[0])/60,mean,label=names[role],color=colors[role],lw=.8,alpha=.7 if role=='uncorrected' else 1.)
                ax.set(ylabel={'phase':'Detrended phase [cycles]','frequency':'Detrended frequency [Hz]',
                    'amplitude':'Amplitude [V]'}[quantity],xlim=(0,duration))
                ax.grid(alpha=.25);ax.legend(fontsize=9,fancybox=False)
        for col in range(3):
            bottom=axes[-2,col] if col==2 else axes[-1,col]
            bottom.set_xlabel('Elapsed time [min]');bottom.tick_params(labelbottom=True)
        fig.suptitle(f'{duration:.2f} min, {delay:g} s delay')
        destination=source.parent/'comparison_timeseries.png'
        fig.savefig(destination,dpi=220,metadata={'Description':json.dumps(dict(source=str(source.resolve()),
            source_signature=[source.stat().st_size,source.stat().st_mtime_ns],whole_record_detrending=trends,
            amplitude='sqrt(I_V**2 + Q_V**2) from synchronized samples, without detrending; no amplitude defined for phase nulls.',
            residual_display_detrending='One additional linear trend per derived residual over its valid interval, for display only. ASD unchanged.',
            pilot_gains=dict(local=fc/fp,delayed=fr/fp),
            SYSREF_gains=dict(local=fc/fref,delayed=fr/fref) if has_sysref else None,synchronization=meta['synchronization']))})
        plt.close(fig);print(destination.resolve(),flush=True)


def analyze(source,baseline_path,window_seconds=None,reference_run=None,include_carriers=False):
    signature=[source.stat().st_size,source.stat().st_mtime_ns];output=source.parent
    with np.load(source,allow_pickle=False) as archive:
        meta=json.loads(str(archive['metadata_json']));time=archive['time_s'];dt=meta['dt_s'];fs=1/dt;delay=meta['delay_s']
        has_sysref='affine_SYSREF_phase' in archive.files
        include_carriers=include_carriers or ('C1_duplicate_sync' in meta['roles'] and not has_sysref)
        has_usb='affine_S1_phase' in archive.files
        carrier_role='C1_duplicate_USB' if has_usb else 'C1'
        raw_carrier_role='C1_duplicate_PD' if has_usb else 'C1'
        masks={}
        def phase(role):
            key=f'affine_{role}_phase_valid'
            masks[role]=archive[key]>.5 if key in archive.files else np.ones(len(time),dtype=bool)
            return whole_record_detrend(time,archive[f'affine_{role}_phase'],valid=masks[role])
        carrier,carrier_trend=phase(carrier_role)
        usb,usb_trend=phase('S1') if has_usb else (None,None)
        pd_carrier,pd_carrier_trend=phase(raw_carrier_role)
        raw,raw_trend=phase('PD1')
        pilot,pilot_trend=phase('P1')
        sysref,sysref_trend=phase('SYSREF') if has_sysref else (None,None)
        delayed_raw=CubicSpline(time,raw,extrapolate=False)(time-delay)
        delayed_pilot=CubicSpline(time,pilot,extrapolate=False)(time-delay)
        fc=float(np.mean(archive[f'affine_{raw_carrier_role}_frequency']))
        fr=float(np.mean(archive['affine_PD1_frequency']))
        fp=float(np.mean(archive['affine_P1_frequency']))
        pd_null=reference_corrected_null(pd_carrier,delayed_raw,pilot,delayed_pilot,fc,fr,fp)
        sysref_null=None;fref=None
        if has_sysref:
            fref=float(np.mean(archive['affine_SYSREF_frequency']))
            delayed_sysref=CubicSpline(time,sysref,extrapolate=False)(time-delay)
            sysref_null=reference_corrected_null(pd_carrier,delayed_raw,sysref,delayed_sysref,fc,fr,fref)
        difference=carrier-usb if has_usb else pd_carrier-delayed_raw
        valid=time>=time[0]+delay
        for good in masks.values():valid&=good
        for role in ('PD1','P1')+(('SYSREF',) if has_sysref else ()):
            valid&=np.interp(time-delay,time,masks[role].astype(float),left=0,right=0)>.999
        support=int(valid.sum())
        edges=np.diff(np.r_[False,valid,False].astype(np.int8))
        lengths=np.flatnonzero(edges==-1)-np.flatnonzero(edges==1)
        longest=int(lengths.max(initial=0))
        # A fixed 300 s cap hid the benefit of longer recordings at low f.
        # Half-record windows reach about 2/T with three 50%-overlap windows.
        # An even length guarantees three half-record windows also when the
        # valid sample count is even and its exact half would be odd.
        nseg=max(8,2*(longest//4)) if window_seconds is None else min(longest,int(round(window_seconds*fs)))
        if nseg<8:raise ValueError('Spectral window must contain at least eight samples')
        f,p,settings=windowed_psd(difference,fs,nseg,valid=valid,detrend='linear')
        pd_f,pd_power,pd_settings=windowed_psd(pd_null,fs,nseg,valid=valid,detrend='linear')
        np.testing.assert_array_equal(f,pd_f)
        if settings!=pd_settings:raise ValueError('Comparison curves use different spectral windows')
        sysref_power=None
        if has_sysref:
            sf,sysref_power,ss=windowed_psd(sysref_null,fs,nseg,valid=valid,detrend='linear')
            np.testing.assert_array_equal(sf,f)
            if ss!=settings or not np.all(np.isfinite(sysref_power)):raise ValueError('SYSREF comparison windows differ')
        carrier_spectra={}
        if include_carriers:
            for name,value in [('raw_carrier',raw),('delayed_carrier',pd_carrier)]:
                cf,cp,cs=windowed_psd(value,fs,nseg,valid=valid,detrend='linear')
                np.testing.assert_array_equal(cf,f)
                if cs!=settings or not np.all(np.isfinite(cp)):raise ValueError('Carrier spectrum uses different support')
                carrier_spectra[name]=cp
        settings.update(nperseg=nseg,noverlap=nseg//2,frequency_resolution_Hz=float(f[1]),
            valid_samples=support,excluded_samples=int(len(valid)-support),longest_valid_seconds=longest/fs,
            requested_window_seconds=window_seconds,
            window_selection='Half the longest continuous valid interval, rounded down to an even sample count, without a duration cap.' if window_seconds is None
                else 'Requested window duration, limited to available samples.')
    if not np.all(np.isfinite(p)) or not np.all(np.isfinite(pd_power)):raise ValueError('Non-finite comparison spectrum')
    baseline=np.loadtxt(baseline_path,delimiter=',',skiprows=1)
    keep=np.all(np.isfinite(baseline),axis=1)&(baseline[:,0]>0)&(baseline[:,1]>0)
    baseline=baseline[keep]
    if not len(baseline) or np.any(np.diff(baseline[:,0])<=0):raise ValueError('Invalid baseline frequency grid')
    current_f,current_asd=log_average_power(f,p)
    pd_display_f,pd_asd=log_average_power(f,pd_power)
    baseline_f,baseline_asd=log_average_power(baseline[:,0],baseline[:,1]**2)
    selected=(f>=.02)&(f<=1.)
    report=dict(source=str(source.resolve()),source_signature=signature,
        combination='Carrier minus USB, without PT correction.' if has_usb else 'Delayed output carrier minus raw input carrier delayed in software, without PT correction.',
        input_mapping=meta['roles'],raw_carrier_combination='C(t)-R(t-tau)-(fC/fP)*P(t)+(fR/fP)*P(t-tau)',
        cleaning=meta.get('cleaning'),
        raw_carrier_pilot_gains=dict(local=fc/fp,delayed=fr/fp),
        phase_units='cycles',delay_s=delay,delay_applied_in_processing=True,
        delay_processing='Raw carrier and its PT term delayed; carrier-minus-USB, when present, is simultaneous.',
        shared_support_interval_s=[float(time[valid][0]),float(time[valid][-1])],
        whole_record_detrending=dict(carrier=carrier_trend,USB=usb_trend,pd_carrier=pd_carrier_trend,raw=raw_trend,pilot=pilot_trend),
        window_detrending='Linear phase.',spectral_windows=settings,
        phase_RMS_cycles_0p02_1_Hz=float(np.sqrt(np.trapezoid(p[selected],f[selected]))),
        raw_carrier_PT_corrected_phase_RMS_cycles_0p02_1_Hz=float(np.sqrt(np.trapezoid(pd_power[selected],f[selected]))),
        baseline=str(baseline_path.resolve()),baseline_frequency_rescaling=False,
        baseline_provenance_note='Same measured noises/baseline.csv used in the earlier carrier comparison. '
            'Stored units cycles/sqrt(Hz). Likely from the April 23 2026 11 MHz run, based on the archived plot/header; '
            'the CSV itself does not record its original RF frequency or Welch settings.',
        display_averaging='Logarithmic averaging of PSD before square root, separately on each original frequency grid.')
    uncorrected_key='carrier_minus_USB' if has_usb else 'carrier_minus_delayed_raw'
    uncorrected_label='Carrier − USB' if has_usb else 'Carrier − delayed raw'
    lines={uncorrected_key:dict(frequency_Hz=current_f.tolist(),ASD=current_asd.tolist())}
    lines.update(dict(
        carrier_minus_delayed_raw_PT_corrected=dict(frequency_Hz=pd_display_f.tolist(),ASD=pd_asd.tolist()),
        old_baseline=dict(frequency_Hz=baseline_f.tolist(),ASD=baseline_asd.tolist())))
    if has_sysref:
        sf,sa=log_average_power(f,sysref_power)
        lines['carrier_minus_delayed_raw_SYSREF_corrected']=dict(frequency_Hz=sf.tolist(),ASD=sa.tolist())
        report['SYSREF_correction']=dict(frequency_Hz=fref,local_gain=fc/fref,delayed_gain=fr/fref,
            formula='C-D(R)-(fC/fSYSREF)*SYSREF+(fR/fSYSREF)*D(SYSREF)',
            phase_RMS_cycles_0p02_1_Hz=float(np.sqrt(np.trapezoid(sysref_power[selected],f[selected]))),
            global_detrending=sysref_trend,assumption='SYSREF and PT both witness board-clock phase relative to the PM clock.')
    for name,power in carrier_spectra.items():
        cf,ca=log_average_power(f,power)
        lines[name]=dict(frequency_Hz=cf.tolist(),ASD=ca.tolist())
    if carrier_spectra:
        report['carrier_phase_RMS_cycles_0p02_1_Hz']={name:float(np.sqrt(np.trapezoid(power[selected],f[selected])))
            for name,power in carrier_spectra.items()}
    if reference_run is not None:
        from PIL import Image
        reference_run=Path(reference_run)
        with Image.open(reference_run/'delay_only_nulls_phase_asd.png') as im:reference=json.loads(im.info['Description'])
        previous_source=reference_run/'synchronized_clean.npz'
        if reference['report']['source_signature']!=[previous_source.stat().st_size,previous_source.stat().st_mtime_ns]:
            raise ValueError('Previous run spectrum is stale; regenerate it before overlaying')
        lines['previous_PT_corrected']=reference['lines']['carrier_minus_delayed_raw_PT_corrected']
        report['reference_run']=dict(path=str(reference_run.resolve()),source_signature=reference['report']['source_signature'],
            note='Earlier PT-corrected carrier-minus-delayed-raw spectrum, using its own frequency grid/window duration; not a matched-window ratio.')
    duration=(time[-1]-time[0])/60
    with plt.rc_context(STYLE):
        fig,ax=plt.subplots(figsize=(9,6),constrained_layout=True)
        ax.loglog(current_f,current_asd,label=uncorrected_label,color='black',lw=1.)
        ax.loglog(pd_display_f,pd_asd,label='Carrier − delayed raw (PT corrected)',color='#2d13b4',lw=1.,alpha=.6)
        if has_sysref:
            line=lines['carrier_minus_delayed_raw_SYSREF_corrected']
            ax.loglog(line['frequency_Hz'],line['ASD'],label='Carrier − delayed raw (SYSREF corrected)',color='#295f24',lw=1.,alpha=.6)
        ax.loglog(baseline_f,baseline_asd,label='Old baseline',color='#d71b2f',lw=1.,alpha=.8)
        if carrier_spectra:
            for name,label,color in [('raw_carrier','Raw carrier','#821770'),('delayed_carrier','Delayed carrier','#295f24')]:
                line=lines[name]
                ax.loglog(line['frequency_Hz'],line['ASD'],label=label,color=color,lw=1.,alpha=.75)
        if reference_run is not None:
            previous=lines['previous_PT_corrected']
            ax.loglog(previous['frequency_Hz'],previous['ASD'],label='Earlier three-instance run (PT corrected)',color='#295f24',lw=1.,alpha=.65)
        ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]',
            xlim=(min(f[1],baseline_f[0]),min(30.,f[-1],baseline[-1,0])),
            title=f'{duration:.2f} min, {delay:g} s delay')
        ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--');ax.legend(fancybox=False)
        # Keep the original phase-ASD filename current, too: users may have
        # that figure open from before the baseline overlay was added.
        metadata={'Description':json.dumps(dict(report=report,lines=lines))}
        descriptive_name=('pt_vs_sysref_phase_asd.png' if has_sysref else 'carrier_and_null_phase_asd.png' if carrier_spectra else
            'carrier_minus_usb_vs_baseline_phase_asd.png' if has_usb else 'comparison_carrier_vs_baseline_phase_asd.png')
        for filename in ('delay_only_nulls_phase_asd.png',descriptive_name):
            destination=output/filename
            fig.savefig(destination,dpi=220,metadata=metadata)
            print(f'Carrier − USB / PT-corrected raw / old baseline: {destination.resolve()}',flush=True)
        plt.close(fig)
    if signature!=[source.stat().st_size,source.stat().st_mtime_ns]:raise ValueError('Archive changed during analysis')
    print(f'Current recording: {(time[-1]-time[0])/3600:.3f} h; Welch window: {nseg/fs:.1f} s; '
        f'lowest spectral bin: {f[1]:.6g} Hz; averaged windows: {settings["accepted_windows"]}',flush=True)
    print('Baseline comparison:',json.dumps(report,indent=2),flush=True)


def check_phase_frequency(source):
    """Audit exported frequency against numerical differentiation of phase.

    Does not resynchronize, integrate noisy frequency, or replace any data.
    Both paths use identical samples, masks, and Welch detrending/windows.
    """
    signature=[source.stat().st_size,source.stat().st_mtime_ns]
    with np.load(source,allow_pickle=False) as archive:
        meta=json.loads(str(archive['metadata_json']));t=archive['time_s'];dt=meta['dt_s'];fs=1/dt;delay=meta['delay_s']
        means={r:float(np.mean(archive[f'affine_{r}_frequency'])) for r in ROLES}
        series={};trends={}
        for quantity in ('phase','frequency'):
            data={};trends[quantity]={}
            for role in ROLES:
                data[role],trends[quantity][role]=whole_record_detrend(t,archive[f'affine_{role}_{quantity}'])
            delayed={r:CubicSpline(t,data[r],extrapolate=False)(t-delay) for r in ('PD1','P1')}
            stages=delay_only_baseline_stages(dict(carrier_pd=data['C1_duplicate_PD'],carrier_sb=data['C1_duplicate_USB'],
                pd=data['PD1'],sb=data['S1'],pilot=data['P1']),dict(pd=delayed['PD1'],pilot=delayed['P1']),
                means['C1_duplicate_PD'],means['PD1'],means['S1'],means['P1'])
            stages['sb_null']=stages['sb_uncorrected']-(means['C1_duplicate_USB']-means['S1'])/means['P1']*(data['P1']-delayed['P1'])
            stages.update(shared_A=data['C1_duplicate_USB']-data['C1'],carrier=data['C1'])
            series[quantity]=stages
    valid=t>=t[0]+delay+1.
    nseg=int(round(min(120.,(t[-1]-t[0]-delay-1.)/4)*fs))
    numbers={};metrics={}
    for key in ('carrier','shared_A','pd_null','sb_null'):
        phase=series['phase'][key];rate=np.gradient(phase,dt);exported=series['frequency'][key]
        f,pp,settings=windowed_psd(phase,fs,nseg,valid=valid,detrend='linear')
        _,pr,_=windowed_psd(rate,fs,nseg,valid=valid,detrend='linear')
        _,pe,_=windowed_psd(exported,fs,nseg,valid=valid,detrend='linear')
        _,c=coherence(rate[valid],exported[valid],fs=fs,nperseg=nseg,noverlap=nseg//2,detrend='linear')
        band=(f>=.02)&(f<=1.)
        rms=lambda p:float(np.sqrt(np.trapezoid(p[band],f[band])))
        metrics[key]=dict(phase_RMS_cycles=rms(pp),exported_frequency_RMS_Hz=rms(pe),
            phase_derivative_frequency_RMS_Hz=rms(pr),
            median_derivative_ASD_over_2pi_f_phase_ASD=float(np.median(np.sqrt(pr[band]/((2*np.pi*f[band])**2*pp[band])))),
            median_exported_frequency_over_phase_derivative_ASD=float(np.median(np.sqrt(pe[band]/pr[band]))),
            median_coherence_exported_frequency_with_phase_derivative=float(np.median(c[band])))
        numbers[key]=dict(frequency_Hz=f.tolist(),phase_ASD=np.sqrt(pp).tolist(),
            exported_frequency_ASD=np.sqrt(pe).tolist(),phase_derivative_frequency_ASD=np.sqrt(pr).tolist(),
            phase_spectrum_frequency_ASD=(2*np.pi*f*np.sqrt(pp)).tolist(),coherence=c.tolist())
    report=dict(source=str(source.resolve()),source_signature=signature,metrics_band_Hz=[.02,1.],metrics=metrics,
        dt_s=dt,delay_s=delay,spectral_windows=settings,whole_record_detrending=trends,
        derivative='np.gradient of globally detrended phase in cycles, divided by native sample spacing in seconds.',
        spectral_relationship='ASD_frequency=2*pi*f*ASD_phase, phase in cycles; low-frequency numerical derivative approximation.',
        compared_observables='Same physical PT-corrected pure-delay nulls and shared-A copies, with identical masks/windows.',
        data_changed=False,synchronization_refitted=False,
        interpretation='The exported frequency columns need not resolve the extremely small differential phase residual. '
            'No attribution to a specific instrument estimator, aliasing mechanism, or interpolation error is established by this check.')
    labels=dict(carrier='Carrier',shared_A='Shared A − shared A',pd_null='Carrier − delayed raw carrier − PT correction',
        sb_null='Carrier − USB − PT correction')
    colors=dict(carrier='#d71b2f',shared_A='black',pd_null='#2d13b4',sb_null='#295f24')
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(1,2,figsize=(14,6),sharey=True,constrained_layout=True)
        for ax,field,title in zip(axes,('exported_frequency_ASD','phase_derivative_frequency_ASD'),('Exported frequency','Frequency from phase')):
            for key,line in numbers.items():
                ff,aa=log_average_power(f,np.asarray(line[field])**2)
                shown=(ff>=max(.008,f[1]))&(ff<=10.)
                ax.loglog(ff[shown],aa[shown],label=labels[key],color=colors[key],lw=1.)
            ax.set(xlabel='Frequency [Hz]',ylabel='Frequency ASD [Hz/√Hz]',xlim=(max(.008,f[1]),10.))
            ax.legend(title=title,title_fontsize=11,fontsize=9,fancybox=False)
            ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--')
        fig.suptitle(f'{(t[-1]-t[0])/60:.2f} min, {delay:g} s delay')
        destination=source.parent/'phase_frequency_consistency.png'
        fig.savefig(destination,dpi=220,metadata={'Description':json.dumps(dict(report=report,spectra=numbers))})
        plt.close(fig);print(destination.resolve(),flush=True)
    if signature!=[source.stat().st_size,source.stat().st_mtime_ns]:raise ValueError('Clean archive changed')
    print('Phase/frequency audit:',json.dumps(metrics,indent=2),flush=True)


class PureDelayFit:
    """One physical delay, fixed measured RF/PT ratios, no empirical gains."""
    def __init__(self,source,window_seconds=300.,bounds=(6.5,7.5)):
        self.source=Path(source);self.signature=[self.source.stat().st_size,self.source.stat().st_mtime_ns]
        self.bounds=bounds;self.trends={};self.phase={};self.masks={};self.amplitude_medians={}
        with np.load(self.source,allow_pickle=False) as archive:
            self.meta=json.loads(str(archive['metadata_json']));self.time=archive['time_s'];self.fs=1/self.meta['dt_s']
            c='C1_duplicate_PD' if 'affine_C1_duplicate_PD_phase' in archive.files else 'C1'
            means={}
            for role,key in [('C',c),('R','PD1'),('P','P1')]:
                mask=f'affine_{key}_phase_valid'
                good=archive[mask]>.5 if mask in archive.files else np.ones(len(self.time),dtype=bool)
                self.masks[role]=good
                self.phase[role],self.trends[role]=whole_record_detrend(self.time,archive[f'affine_{key}_phase'],valid=good)
                means[role]=float(np.mean(archive[f'affine_{key}_frequency']))
                self.amplitude_medians[role]=float(np.median(np.hypot(archive[f'affine_{key}_I_V'],archive[f'affine_{key}_Q_V'])))
            self.means=means
        self.kc=means['C']/means['P'];self.kr=means['R']/means['P']
        self.carrier=self.phase['C']-self.kc*self.phase['P']
        self.raw=self.phase['R']-self.kr*self.phase['P']
        self.spline=CubicSpline(self.time,self.raw,extrapolate=False)
        # Exclude every bad delayed history sample for the entire search
        # interval, so changing delay never changes the objective's windows.
        from scipy.ndimage import maximum_filter1d
        nominal=.5*sum(bounds);radius=int(np.ceil(.5*(bounds[1]-bounds[0])*self.fs))+2
        history=self.masks['R']&self.masks['P']
        guarded=maximum_filter1d((~history).astype(np.int8),size=2*radius+1,mode='constant',cval=1)==0
        valid=self.masks['C']&self.masks['P']
        valid&=np.interp(self.time-nominal,self.time,guarded.astype(float),left=0,right=0)>.999
        valid&=(self.time>=self.time[0]+bounds[1]+1.)&(self.time<=self.time[-1]-.1)
        middle=.5*(self.time[0]+self.time[-1])
        self.valid=dict(full=valid,train=valid&(self.time<middle),
            validation=valid&(self.time>=middle+bounds[1]+1.))
        self.window_seconds=window_seconds;self.nseg=int(round(window_seconds*self.fs));self.cache={}

    def spectrum(self,delay,block='full',observable='null'):
        if observable=='null':value=self.carrier-self.spline(self.time-delay)
        elif observable=='uncorrected':
            value=self.phase['C']-CubicSpline(self.time,self.phase['R'],extrapolate=False)(self.time-delay)
        elif observable=='pilot':value=self.kc*self.phase['P']
        elif observable in ('C','R'):value=self.phase[observable]
        else:raise ValueError(observable)
        return windowed_psd(value,self.fs,self.nseg,valid=self.valid[block],detrend='linear')

    def power(self,delay,block):
        key=(block,float(delay))
        if key not in self.cache:
            f,p,_=self.spectrum(delay,block);band=(f>=.02)&(f<=1.)
            self.cache[key]=float(np.trapezoid(p[band],f[band]))
        return self.cache[key]

    def fit(self,block):
        grid=np.linspace(*self.bounds,101);powers=np.array([self.power(x,block) for x in grid]);i=int(np.argmin(powers))
        boundary=i in (0,len(grid)-1)
        if boundary:delay=float(grid[i])
        else:
            fit=minimize_scalar(lambda x:self.power(x,block),bounds=(grid[i-1],grid[i+1]),method='bounded',options={'xatol':1e-9})
            if not fit.success:raise ValueError('Physical delay minimization did not converge')
            delay=float(fit.x)
        return dict(delay_s=delay,boundary_minimum=boundary,RMS_cycles=float(np.sqrt(self.power(delay,block))),
            nominal_RMS_cycles=float(np.sqrt(self.power(self.meta['delay_s'],block))),
            grid_delay_s=grid.tolist(),grid_RMS_cycles=np.sqrt(powers).tolist())


def pilot_transfer_comparison(problems,output,title):
    """Compare the actual fixed PT correction with the measured carrier null.

    Spectral covariance is diagnostic only: no fitted transfer or projected
    noise is subtracted. The PT contains clock signal and readout noise.
    """
    reports=[];lines={}
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(1,2,figsize=(14,6),sharey=True,constrained_layout=True)
        for index,(problem,ax) in enumerate(zip(problems,axes)):
            t=problem.time;tau=problem.meta['delay_s'];valid=problem.valid['full'];n=problem.nseg
            delayed_raw=CubicSpline(t,problem.phase['R'],extrapolate=False)(t-tau)
            delayed_pilot=CubicSpline(t,problem.phase['P'],extrapolate=False)(t-tau)
            u=problem.phase['C']-delayed_raw
            q=problem.kc*problem.phase['P']-problem.kr*delayed_pilot
            powers={};numbers={}
            for name,value in [('uncorrected',u),('PT_correction',q),('corrected',u-q)]:
                f,p,settings=windowed_psd(value,problem.fs,n,valid=valid,detrend='linear')
                powers[name]=p;ff,aa=log_average_power(f,p);numbers[name]=dict(frequency_Hz=ff.tolist(),ASD=aa.tolist())
            origin=int(np.flatnonzero(valid)[0]);starts=np.arange(origin,len(t)-n+1,n-n//2)
            starts=[s for s in starts if np.all(valid[s:s+n])]
            cross=sum(csd(u[s:s+n],q[s:s+n],fs=problem.fs,nperseg=n,noverlap=0,detrend='linear')[1] for s in starts)/len(starts)
            pu=powers['uncorrected'];pq=powers['PT_correction'];pn=powers['corrected']
            np.testing.assert_allclose(pn,pu+pq-2*cross.real,rtol=1e-8,atol=1e-24)
            band=(f>=.02)&(f<=1.);integrate=lambda v:float(np.trapezoid(v[band],f[band]))
            metrics={k:float(np.sqrt(integrate(p))) for k,p in powers.items()}
            reports.append(dict(source=str(problem.source.resolve()),source_signature=problem.signature,
                RMS_cycles_0p02_1_Hz=metrics,suppression_RMS=metrics['uncorrected']/metrics['corrected'],
                band_correlation=integrate(cross.real)/np.sqrt(integrate(pu)*integrate(pq)),
                median_coherence=float(np.median((abs(cross)**2/(pu*pq))[band])),spectral_windows=settings,
                interpretation='Correlation between uncorrected carrier residual and fixed PT correction. '
                    'Does not identify PT readout noise separately from physical clock fluctuations. No empirical subtraction fitted.'))
            lines[str(index)]=numbers
            for key,label,color,style in [('uncorrected','Carrier − delayed raw','black','-'),
                ('PT_correction','PT correction term','#d71b2f','--'),('corrected','PT-corrected null','#2d13b4','-')]:
                line=numbers[key];ax.loglog(line['frequency_Hz'],line['ASD'],label=label,color=color,ls=style,lw=1.)
            ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]',xlim=(1/problem.window_seconds,10.))
            ax.legend(title='Current run' if index==0 else 'Comparison run',title_fontsize=11,fontsize=9,fancybox=False)
            ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--')
        fig.suptitle(title);dest=Path(output)/'pilot_transfer_comparison_phase_asd.png'
        fig.savefig(dest,dpi=220,metadata={'Description':json.dumps(dict(report=reports,lines=lines))})
        plt.close(fig);print(dest,flush=True)
    return reports


def fit_and_compare_delays(run,other,window_seconds=None):
    """Compare saved runs on matched Welch windows with held-out ranging."""
    paths=[Path(run).resolve()/'synchronized_clean.npz',Path(other).resolve()/'synchronized_clean.npz']
    if paths[0]==paths[1]:raise ValueError('Choose two different measurements')
    fs=[];duration=[]
    for path in paths:
        with np.load(path,allow_pickle=False) as archive:
            m=json.loads(str(archive['metadata_json']));t=archive['time_s']
            fs.append(1/m['dt_s']);duration.append(float(t[-1]-t[0]))
    requested=300. if window_seconds is None else window_seconds
    seconds=min(requested,(min(duration)/2-20.)/2)
    if seconds<20:raise ValueError('More data needed for independent ranging and validation')
    # Use an even slow-grid length and its exact multiple on the faster grid.
    slow=min(fs);seconds=(2*int(seconds*slow/2))/slow
    problems=[PureDelayFit(path,seconds) for path in paths];results=[];lines={};sources={}
    for index,problem in enumerate(problems):
        train=problem.fit('train');validation=problem.fit('validation')
        tau=train['delay_s'];nominal=problem.meta['delay_s']
        metrics={};numbers={}
        for block in ('full','validation'):
            for label,delay in [('nominal',nominal),('fitted',tau)]:
                f,p,settings=problem.spectrum(delay,block);band=(f>=.02)&(f<=1.)
                metrics[block+'/'+label]=dict(RMS_cycles=float(np.sqrt(np.trapezoid(p[band],f[band]))),welch=settings)
                ff,aa=log_average_power(f,p);numbers[block+'/'+label]=dict(frequency_Hz=ff.tolist(),ASD=aa.tolist())
        for observable in ('C','R','pilot','uncorrected'):
            f,p,settings=problem.spectrum(nominal,'full',observable);band=(f>=.02)&(f<=1.)
            ff,aa=log_average_power(f,p);sources[f'{index}/{observable}']=dict(frequency_Hz=ff.tolist(),ASD=aa.tolist())
            metrics['full/'+observable]=dict(RMS_cycles=float(np.sqrt(np.trapezoid(p[band],f[band]))),welch=settings)
        lines[str(index)]=numbers
        results.append(dict(source=str(problem.source),source_signature=problem.signature,
            duration_s=duration[index],dt_s=1/problem.fs,nominal_delay_s=nominal,frequencies_Hz=problem.means,
            input_IQ_amplitude_medians_V=problem.amplitude_medians,
            pilot_gains=dict(carrier=problem.kc,raw=problem.kr),training_fit=train,independent_validation_fit=validation,
            frozen_training_delay_validation_RMS_cycles=metrics['validation/fitted']['RMS_cycles'],
            metrics=metrics,global_detrending=problem.trends,
            synchronization=problem.meta.get('synchronization'),timing_fits=problem.meta.get('timing_fits'),
            acquisition_headers={k:v['header'] for k,v in problem.meta.get('source_records',{}).items()}))
        print('Delay fit:',json.dumps(dict(run=problem.source.parent.name,training=train['delay_s'],
            validation=validation['delay_s'],held_out_nominal_RMS=metrics['validation/nominal']['RMS_cycles'],
            held_out_frozen_fit_RMS=metrics['validation/fitted']['RMS_cycles'])),flush=True)
    report=dict(results=results,window_seconds=seconds,fit_band_Hz=[.02,1.],search_bounds_s=problems[0].bounds,
        objective='Integrated phase PSD of C-D_tau(R)-(fC/fP)*P+(fR/fP)*D_tau(P), with fixed measured physical ratios.',
        validation='Fit first half. Freeze its delay for second-half validation; delayed validation histories also stay in the validation half. '
            'The independent second-half fit is a stability diagnostic only.',
        fit_scope='One constant effective physical delay. No pilot gain, sign, clock rate, or acquisition-start alignment is refitted.',
        full_record_plot='Frozen first-half fits applied to full data; held-out results shown separately.',
        limitations='A shallow minimum does not precisely locate a hardware delay. Estimated delay includes relative channel response. '
            'Different measurement durations imply different averaging counts, despite matched Welch lengths/frequency grids.',
        data_changed=False)
    output=paths[0].parent
    title=f'{duration[0]/60:.2f} min / {duration[1]/60:.2f} min, {problems[0].meta["delay_s"]:g} s delay'
    def save(fig,name,extra):
        dest=output/name
        fig.savefig(dest,dpi=220,metadata={'Description':json.dumps(dict(report=report,**extra))})
        plt.close(fig);print(dest,flush=True)
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(1,2,figsize=(14,6),sharey=True,constrained_layout=True)
        for ax,block,heading in zip(axes,('full','validation'),('Full recordings','Held-out validation')):
            for index,label,nominal_color,fit_color in [(0,'Current run','black','#2d13b4'),(1,'Comparison run','#d71b2f','#295f24')]:
                for kind,color,style in [('nominal',nominal_color,'-'),('fitted',fit_color,'--')]:
                    line=lines[str(index)][block+'/'+kind]
                    ax.loglog(line['frequency_Hz'],line['ASD'],color=color,ls=style,lw=1.,label=label+(' — nominal delay' if kind=='nominal' else ' — fitted delay'))
            ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]',xlim=(1/seconds,10.))
            ax.legend(title=heading,title_fontsize=11,fontsize=9,fancybox=False)
            ax.grid(True,which='major',color='#e0e0e0',lw=.6,ls='--')
        fig.suptitle(title);save(fig,'delay_ranging_comparison_phase_asd.png',dict(lines=lines))
        fig,axes=plt.subplots(1,2,figsize=(13,5.5),constrained_layout=True);profiles={}
        for index,(ax,problem,result) in enumerate(zip(axes,problems,results)):
            nominal=problem.meta['delay_s'];fit1=result['training_fit']['delay_s'];fit2=result['independent_validation_fit']['delay_s']
            span=max(5e-5,6*abs(fit1-nominal),6*abs(fit2-nominal))
            grid=np.linspace(max(problem.bounds[0],nominal-span),min(problem.bounds[1],nominal+span),81)
            for block,label,color in [('train','First half','#2d13b4'),('validation','Second half','#d71b2f')]:
                values=np.sqrt([problem.power(x,block)/problem.power(nominal,block) for x in grid])
                profiles[f'{index}/{block}']=dict(delay_s=grid.tolist(),RMS_over_nominal=values.tolist())
                ax.plot((grid-nominal)*1e3,values,label=label,color=color,lw=1.)
            ax.axvline(0,color='black',ls=':',lw=.8,alpha=.5)
            ax.set(xlabel=f'Delay − {nominal:g} s [ms]',ylabel=f'Phase RMS / RMS at {nominal:g} s')
            ax.legend(title='Current run' if index==0 else 'Comparison run',title_fontsize=11,fancybox=False)
            ax.grid(alpha=.25)
        fig.suptitle(title);save(fig,'delay_ranging_profiles.png',dict(profiles=profiles))
        fig,axes=plt.subplots(1,2,figsize=(13,5.5),constrained_layout=True)
        for ax,observable,heading in zip(axes,('R','pilot'),('Raw carrier readout','PT scaled to carrier frequency')):
            for index,label,color in [(0,'Current run','black'),(1,'Comparison run','#d71b2f')]:
                line=sources[f'{index}/{observable}']
                ax.loglog(line['frequency_Hz'],line['ASD'],label=label,color=color,lw=1.)
            ax.set(xlabel='Frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]',xlim=(1/seconds,10.))
            ax.legend(title=heading,title_fontsize=11,fancybox=False);ax.grid(alpha=.25)
        fig.suptitle(title);save(fig,'delay_ranging_inputs_phase_asd.png',dict(lines=sources))
    report['pilot_transfer']=pilot_transfer_comparison(problems,output,title)
    for problem in problems:
        if problem.signature!=[problem.source.stat().st_size,problem.source.stat().st_mtime_ns]:raise ValueError('Source archive changed during ranging')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix')
    parser.add_argument('--sysref-baseline',metavar='PREFIX',help='Baseline1 carrier/PT, Baseline2 carrier/raw, Baseline3 carrier/SYSREF; synchronize shared A.')
    parser.add_argument('--fit-delay',type=Path,metavar='RUN_DIR',help='Fit the physical delay on saved clean data and compare with --compare-run.')
    parser.add_argument('--compare-run',type=Path,metavar='RUN_DIR',help='Saved comparison run for --fit-delay.')
    parser.add_argument('--two-pm',metavar='PREFIX',help='Two PM1 instances with shared A=carrier, PM1_1 B=PT, PM1_2 B=raw carrier.')
    parser.add_argument('--carriers',action='store_true',help='Include raw and delayed carrier ASDs; automatic for the two-PM layout.')
    parser.add_argument('--clean',type=Path,metavar='RUN_DIR',help='Plot an existing clean archive without requiring original exports.')
    parser.add_argument('--comparison',type=Path,metavar='FILE.npy',help='Single-phasemeter inputs 1=raw, 2=delayed carrier, 3=PT.')
    parser.add_argument('--reference-run',type=Path,metavar='RUN_DIR',help='Overlay the saved PT-corrected raw-carrier spectrum from an earlier run.')
    parser.add_argument('--check-phase-frequency',type=Path,metavar='RUN_DIR',help='Audit an existing clean archive without changing the usual plot mode.')
    parser.add_argument('--root',type=Path,default=BASE.parent.parent/'QPR')
    parser.add_argument('--delay',type=float,default=7.)
    parser.add_argument('--baseline',type=Path,default=BASE.parent/'measured noises/baseline.csv')
    parser.add_argument('--window-seconds',type=float,help='Welch window duration; default is half the available recording, with no 300 s cap.')
    args=parser.parse_args()
    if sum(bool(v) for v in (args.prefix,args.two_pm,args.sysref_baseline,args.clean,args.comparison,args.check_phase_frequency,args.fit_delay))!=1:
        parser.error('Choose one input mode: --prefix, --two-pm, --sysref-baseline, --clean, --comparison, --check-phase-frequency, or --fit-delay')
    if args.window_seconds is not None and (not np.isfinite(args.window_seconds) or args.window_seconds<=0):
        parser.error('--window-seconds must be a finite positive duration')
    if args.fit_delay:
        if args.compare_run is None:parser.error('--fit-delay needs --compare-run RUN_DIR')
        fit_and_compare_delays(args.fit_delay,args.compare_run,args.window_seconds);return
    if args.compare_run:parser.error('--compare-run is used with --fit-delay')
    if args.check_phase_frequency:
        source=args.check_phase_frequency.resolve()/'synchronized_clean.npz'
        if not args.baseline.is_file():parser.error(f'Baseline CSV missing: {args.baseline}; specify --baseline PATH')
        analyze(source,args.baseline.resolve(),args.window_seconds,args.reference_run,args.carriers)
        check_phase_frequency(source);return
    if args.delay<=0:parser.error('Delay must be positive')
    if not args.baseline.is_file():parser.error(f'Baseline CSV missing: {args.baseline}; specify --baseline PATH')
    if args.sysref_baseline:
        output=BASE/'plots/cancellation_search'/f'{args.sysref_baseline}_sysref_baseline';output.mkdir(parents=True,exist_ok=True)
        source=synchronize(args.root.resolve(),args.sysref_baseline,output,args.delay,sysref=True)
        analyze(source,args.baseline.resolve(),args.window_seconds,args.reference_run,args.carriers)
        plot_comparison_timeseries(source);return
    if args.two_pm:
        output=BASE/'plots/cancellation_search'/f'{args.two_pm}_two_pm_baseline';output.mkdir(parents=True,exist_ok=True)
        source=synchronize(args.root.resolve(),args.two_pm,output,args.delay,two_pm=True)
        analyze(source,args.baseline.resolve(),args.window_seconds,args.reference_run,include_carriers=True)
        plot_comparison_timeseries(source);return
    if args.comparison:
        path=args.comparison.resolve()
        if not path.is_file():parser.error(f'Comparison export missing: {path}')
        output=BASE/'plots/cancellation_search'/f'{path.stem}_delay_only_baseline';output.mkdir(parents=True,exist_ok=True)
        source=prepare_comparison(path,output,args.delay)
        analyze(source,args.baseline.resolve(),args.window_seconds,args.reference_run,args.carriers)
        plot_comparison_timeseries(source);return
    if args.clean:
        source=args.clean.resolve()
        if source.is_dir():source=source/'synchronized_clean.npz'
        if not source.is_file():parser.error(f'Clean archive missing: {source}')
        analyze(source,args.baseline.resolve(),args.window_seconds,args.reference_run,args.carriers);return
    output=BASE/'plots/cancellation_search'/f'{args.prefix}_delay_only_baseline';output.mkdir(parents=True,exist_ok=True)
    native={m.group(1) for p in args.root.glob(f'PM1_*{args.prefix}*.npy')
        if '-temp-' not in p.name and p.stat().st_size>0 and (m:=re.match(r'(PM1_[123])_',p.name))}
    source=output/'synchronized_clean.npz'
    if native!={'PM1_1','PM1_2','PM1_3'} and source.is_file():
        with np.load(source,allow_pickle=False) as archive:
            meta=json.loads(str(archive['metadata_json']));n=len(archive['time_s'])
        verify_archive(source,meta['retained_array_sha256'],n)
        print(f'Original exports incomplete or removed; reusing verified clean data: {source}',flush=True)
    else:
        source=synchronize(args.root.resolve(),args.prefix,output,args.delay)
    analyze(source,args.baseline.resolve(),args.window_seconds,args.reference_run,args.carriers)


if __name__=='__main__':main()
