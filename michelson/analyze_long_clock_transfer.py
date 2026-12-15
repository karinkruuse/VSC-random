"""Inspect, synchronize and analyse the 2026-12-09 long clock-transfer run.

Bounded-memory processing of all 10 inputs. Shared undelayed pilot ONLY
sets between-Moku timestamps. Common duplicate inputs align PM1 instances.
Keep one clean synced NPZ, with all five quantities and complete headers.
No JSON files, spectra caches, gain fits, sign searches or PDF exports.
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
from scipy.interpolate import PchipInterpolator
from scipy.signal import detrend,welch

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'DL Baseline'))
from sync_two_mokus import estimate_shift,resampled_chunks
from clock_run_utils import first_interruption,reduce_trace
from plot_two_moku_timeseries_asd import log_average_power
from clock_transfer_model import build_stages,pilot_stages

# Legacy archive key C2_duplicate is PM2 input 1, labelled "wrong carrier".
# It receives the same board signal as PM1 C1, measured on PM2's clock;
# PM2 input 2 receives the other board output. Preserve existing array names.
ROLES={'C1':('PM1_3','A'),'P1':('PM1_3','B'),
       'C1_duplicate':('PM1_2','A'),'LSB1':('PM1_2','B'),
       'P1_duplicate':('PM1_1','A'),'S1':('PM1_1','B'),
       'C2_duplicate':('PM2','1'),'C2':('PM2','2'),'S2':('PM2','3'),'P2':('PM2','4')}
QUANTITIES={'Phase (cyc)':'phase','Frequency (Hz)':'frequency',
            'Set Frequency (Hz)':'set_frequency_Hz','I (V)':'I_V','Q (V)':'Q_V'}
SPECTRAL_ROLES=('C1','C2','LSB1','S1','S2','P1','P2')
CURVES=('carrier_difference','model_null','PM1_null','PM2_null')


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
    """Check every decompressed data byte against its hash while using little RAM."""
    with zipfile.ZipFile(path) as archive:
        if set(archive.namelist())!={k+'.npy' for k in hashes}|{'metadata_json.npy'}:
            raise ValueError('Retained archive channel set differs')
        for key,expected in hashes.items():
            with archive.open(key+'.npy') as stream:
                version=np.lib.format.read_magic(stream)
                shape,order,dtype=np.lib.format._read_array_header(stream,version)
                if shape!=(n,) or order or dtype!=np.dtype('<f8'):raise ValueError('Incorrect archive array header')
                digest=hashlib.sha256()
                for block in iter(lambda:stream.read(8*1024*1024),b''):digest.update(block)
                if digest.hexdigest()!=expected:raise ValueError(f'Archive verification failed: {key}')


def parse_acquired(value):
    """Accept the old local header and the new high-resolution UTC export."""
    if value.endswith(' UTC'):
        return datetime.fromisoformat(value[:-4]+'+00:00').astimezone(ZoneInfo('Europe/Berlin'))
    return datetime.strptime(value,'%Y-%m-%d T %H:%M:%S %z')


def inspect(records,output,roles=None):
    roles=ROLES if roles is None else roles
    origin=min(r['start'] for r in records.values())
    total=max((r['start']-origin).total_seconds()+(len(r['data'])-1)*r['dt'] for r in records.values())
    fig,axes=plt.subplots(3,3,figsize=(17,10),sharex=True,constrained_layout=True)
    groups=[('Carriers',[('C1','PM1 carrier','#0072B2'),('C2','PM2 carrier','#D55E00')]),
            ('Sidebands',[('S1','PM1 USB','#0072B2'),('LSB1','PM1 LSB','#009E73'),('S2','PM2 LSB','#D55E00')]),
            ('Pilots',[('P1','PM1 pilot','#0072B2'),('P2','PM2 pilot','#D55E00')])]
    for row,(title,channels) in enumerate(groups):
        for role,label,color in channels:
            record,ch=roles[role];r=records[record];d=r['data'];dt=r['dt']
            shift=(r['start']-origin).total_seconds();end=(len(d)-1)*dt
            sample=np.arange(int(30/dt),len(d),100)
            slope,offset=np.polyfit(sample*dt,d[f'Input {ch} Phase (cyc)'][sample],1)
            baseline=float(np.median(d[f'Input {ch} Frequency (Hz)'][sample]))
            for col,quantity in enumerate(('Phase (cyc)','Frequency (Hz)','amplitude')):
                if col==2:
                    amp=np.hypot(d[f'Input {ch} I (V)'],d[f'Input {ch} Q (V)'])
                    centers,mean,low,high=reduce_trace(amp,dt,0,end)
                    del amp
                else:
                    centers,mean,low,high=reduce_trace(d[f'Input {ch} {quantity}'],dt,0,end,
                        slope=float(slope) if col==0 else 0.,offset=float(offset) if col==0 else baseline)
                x=(centers+shift)/3600;ax=axes[row,col]
                ax.plot(x,mean,label=label,color=color,lw=.8);ax.fill_between(x,low,high,color=color,alpha=.14,lw=0)
        for col in range(3):
            axes[row,col].set(title=title+' — '+('phase','frequency','amplitude')[col],
                ylabel=('Linearly detrended phase [cycles]','Frequency minus channel median [Hz]','I/Q magnitude [V]')[col])
    for ax in axes.flat:ax.grid(alpha=.22);ax.legend(fontsize=8);ax.set_xlim(0,total/3600)
    for ax in axes[-1]:ax.set_xlabel(f'Hours since {origin:%Y-%m-%d %H:%M:%S} CET')
    fig.suptitle('Full native recordings — inspect before synchronization or cuts\n'
        'Header-time alignment only; phase linear trends removed for display; native extrema shaded; startup included',fontsize=13)
    fig.savefig(output/'full_measurement_timeseries.png',dpi=180);plt.close(fig)


def fit_timestamps(records):
    reference=records['PM1_3'];dt=reference['dt'];fits={};offsets={'PM1_3':0.}
    first_a=records['PM1_1']['data']['Input A Frequency (Hz)'][int(30/dt):int(60/dt)]
    first_reference='A' if np.median(first_a)>20e6 else 'B'
    for moving,rc,mc in [('PM1_1',first_reference,'A'),('PM1_2','A','A')]:
        end=min(len(reference['data']),len(records[moving]['data']))*dt
        rows=[]
        for start in np.linspace(40,end-620,5):
            a=int(start/dt);b=a+int(600/dt)
            fit=estimate_shift(detrend(reference['data'][f'Input {rc} Phase (cyc)'][a:b]),
                detrend(records[moving]['data'][f'Input {mc} Phase (cyc)'][a:b]),dt,6,.5,15,guard_s=30)
            if fit['correlation']<.99:raise ValueError('Unreliable same-Moku duplicate alignment')
            rows.append(dict(center_s=float((a+b)*dt/2),**fit))
        shifts=np.array([r['shift_s'] for r in rows])
        if np.ptp(shifts)>dt/10:raise ValueError('Same-Moku start offset is unstable')
        offsets[moving]=float(np.median(shifts));fits[moving]=rows
    end=min(len(reference['data']),len(records['PM2']['data']))*dt
    centers=np.linspace(340,end-340,21)
    def pilot_fit(center):
        a=int((center-300)/dt);b=a+int(600/dt)
        fit=estimate_shift(detrend(reference['data']['Input B Phase (cyc)'][a:b]),
            detrend(records['PM2']['data']['Input 4 Phase (cyc)'][a:b]),dt,6,10,60,guard_s=30)
        if fit['correlation']<.55:raise ValueError('Shared pilot correlation is too weak')
        return dict(center_s=float((a+b)*dt/2),**fit)
    calibrations=[pilot_fit(t) for t in centers]
    centers=np.array([r['center_s'] for r in calibrations]);shifts=np.array([r['shift_s'] for r in calibrations])
    curve=PchipInterpolator(centers,shifts,extrapolate=True)
    validation=[pilot_fit(t) for t in .5*(centers[:-1]+centers[1:])]
    for row in validation:row['error_s']=float(row['shift_s']-curve(row['center_s']))
    max_error=max(abs(r['error_s']) for r in validation)
    if max_error>dt/10:raise ValueError('Pilot timing fails independent midpoint windows')
    if np.max(abs(curve.derivative()(np.linspace(0,end,1000))))>1e-4:
        raise ValueError('Pilot timing map is not monotonic near unit rate')
    fits['PM2']=dict(method='Shape-preserving interpolation of pilot-only timing anchors; independent midpoint validation.',
        calibrations=calibrations,validation=validation,max_validation_error_s=max_error,
        shift_change_s=float(shifts[-1]-shifts[0]))
    return offsets,curve,fits


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir',type=Path,default=Path('C:/Users/kakruu/Desktop/stuff/QPR'))
    parser.add_argument('--output-dir',type=Path,default=BASE/'plots/cancellation_search/20261209_100223_27MHz_long')
    parser.add_argument('--no-data',action='store_true',help='Only inspect and analyse; do not save a new clean archive')
    args=parser.parse_args();output=args.output_dir.resolve();output.mkdir(parents=True,exist_ok=True)
    if not output.is_relative_to(BASE.parent.resolve()):raise ValueError('Output must remain inside this workspace')
    records={};source_info={};interruptions={}
    for label in ('PM1_1','PM1_2','PM1_3','PM2'):
        matches=list(args.data_dir.glob(f'{label}_20261209_1002*.npy'))
        if len(matches)!=1:raise ValueError(f'Expected one {label} recording')
        p=matches[0].resolve();d=np.load(p,mmap_mode='r',allow_pickle=False)
        header=p.with_suffix('.txt').read_text(encoding='utf-8-sig')
        acquired=re.search(r'Acquired\s+([^\r\n]+)',header).group(1).strip()
        dt=float((d['Time (s)'][-1]-d['Time (s)'][0])/(len(d)-1))
        records[label]=dict(data=d,dt=dt,start=datetime.strptime(acquired,'%Y-%m-%d T %H:%M:%S %z'),
            inputs=('1','2','3','4') if label=='PM2' else ('A','B'))
        source_info[label]=dict(path=str(p),header=header,acquired=acquired,size=p.stat().st_size,
            mtime_ns=p.stat().st_mtime_ns,original_samples=len(d),dt_s=dt)
        interruptions[label]=first_interruption(records[label])
        print(label,'hours:',(len(d)-1)*dt/3600,'first interruption:',interruptions[label],flush=True)
    inspect(records,output);print('Full time-series figure saved.',flush=True)
    for label,r in records.items():
        if interruptions[label] is not None:
            stop=int(np.floor((interruptions[label]['time_s']-30)/r['dt']))
            if stop*r['dt']<1000:raise ValueError('Insufficient first clean interval')
            r['data']=r['data'][:stop]
    dt=records['PM1_3']['dt'];fs=1/dt
    for role,(record,ch) in ROLES.items():
        expected=11e6 if role.startswith('P') else 30e6 if role=='S1' else 24e6 if role in ('LSB1','S2') else 27e6
        value=records[record]['data'][f'Input {ch} Frequency (Hz)'][int(30/dt):int(600/dt)]
        if abs(np.median(value)-expected)>1e4:raise ValueError(f'Unexpected frequency mapping for {role}')
    offsets,curve,fits=fit_timestamps(records)
    print('Timing checked. Pilot validation error (us):',fits['PM2']['max_validation_error_s']*1e6,flush=True)
    def to_reference(record,local):
        return local+curve(local) if record=='PM2' else local+offsets[record]
    def to_local(record,t):
        if record!='PM2':return t-offsets[record]
        u=t-curve(t)
        for _ in range(3):u=t-curve(u)
        return u
    stop=min(float(to_reference(k,(len(r['data'])-1)*r['dt'])) for k,r in records.items())-2.
    first=int(np.ceil(30/dt));last=int(np.floor(stop/dt));n=last-first+1
    def sample(role,quantity,t):
        record,ch=ROLES[role];r=records[record]
        positions=to_local(record,t)/r['dt']
        return np.concatenate(list(resampled_chunks(r['data'][f'Input {ch} {quantity}'],positions,
            nearest=quantity=='Set Frequency (Hz)')))
    metadata=dict(schema_version=3,roles=ROLES,sources={k:v['path'] for k,v in source_info.items()},
        source_records=source_info,dt_s=dt,reference_record='PM1_3',clean_interval_s=[first*dt,last*dt],
        synchronization='Constant same-Moku duplicate offsets; shared undelayed pilot ONLY across machines. '
                        'Pilot-only nonlinear timestamp drift calibrated in 21 windows and checked in 20 separate midpoint windows.',
        offsets_s=offsets,timing_fits=fits,delay_s=7.,frequencies_Hz=dict(carrier=27e6,mod1=89e6,mod2=86e6,pilot=11e6),
        cleaning=dict(first_interruptions=interruptions,startup_margin_s=30.,pre_interruption_margin_s=30.,keep_later_segments=False),
        header_correction='PM1_1/A is the 11 MHz duplicate PILOT despite its stale carrier label.',
        data_processing='All native-rate quantities retained after bounded-memory cubic interpolation; set frequencies nearest-neighbour. '
                        'Raw phase zeros/ramps preserved. No gain, sign, physical-delay or science-channel sync fit.',
        raw_exports_deleted=False)
    reference_date=records['PM1_3']['start']
    first_date=reference_date+timedelta(seconds=first*dt);last_date=reference_date+timedelta(seconds=last*dt)
    print('Clean common interval:',first_date.isoformat(),last_date.isoformat(),flush=True)
    # Analyse independent overlapping Welch windows directly from native
    # sources. This avoids decompressing or retaining multi-GB arrays in RAM.
    nseg=int(round(2000*fs));step=nseg//2;analysis_first=first+int(np.ceil(14/dt))
    starts=np.arange(analysis_first,last-nseg+2,step,dtype=np.int64)
    if len(starts)<4:raise ValueError('Insufficient data for long-run ASD settings')
    sums={q:{k:None for k in CURVES} for q in ('phase','frequency')}
    halves={q:{part:{k:None for k in CURVES} for part in ('first','second')} for q in sums}
    counts=dict(first=0,second=0)
    timeseries={q:{k:[] for k in SPECTRAL_ROLES} for q in sums};view_time=[]
    # A lightweight synchronized display grid is used only for the figure.
    view=np.linspace(first*dt,last*dt,12000)
    for q,quantity in [('phase','Phase (cyc)'),('frequency','Frequency (Hz)')]:
        for role in SPECTRAL_ROLES:timeseries[q][role]=sample(role,quantity,view)
    for i,start in enumerate(starts):
        t=(start+np.arange(nseg))*dt;part='first' if i<len(starts)//2 else 'second';counts[part]+=1
        for q,quantity in [('phase','Phase (cyc)'),('frequency','Frequency (Hz)')]:
            raw={k:sample(k,quantity,t) for k in SPECTRAL_ROLES}
            delayed={k:sample(k,quantity,t-7.) for k in ('C1','C2','P1','P2')}
            model=build_stages(raw,delayed,27e6,89e6,86e6)
            values=dict(carrier_difference=model['carrier_difference'],model_null=model['N'],
                PM1_null=pilot_stages(raw,delayed,1,86e6,11e6)['null'],
                PM2_null=pilot_stages(raw,delayed,2,89e6,11e6)['null'])
            for key,value in values.items():
                f,p=welch(value,fs=fs,nperseg=nseg,noverlap=0,detrend='linear' if q=='phase' else 'constant')
                sums[q][key]=p if sums[q][key] is None else sums[q][key]+p
                halves[q][part][key]=p if halves[q][part][key] is None else halves[q][part][key]+p
        if i%10==0 or i==len(starts)-1:print(f'Analysed Welch windows {i+1}/{len(starts)}',flush=True)
    spectra={q:{k:p/len(starts) for k,p in ps.items()} for q,ps in sums.items()}
    metrics={}
    for q,ps in spectra.items():
        for key,p in ps.items():
            use=(f>=.02)&(f<=1);metrics[q+'/'+key]=float(np.sqrt(np.trapezoid(p[use],f[use])))
            for part in ('first','second'):
                pp=halves[q][part][key]/counts[part]
                metrics[q+'/'+key+'/'+part]=float(np.sqrt(np.trapezoid(pp[use],f[use])))
    metadata['analysis']=dict(physical_delay_s=7.,cancellation_gains_fitted=False,metrics_0p02_1_Hz=metrics,
        welch=dict(nperseg=nseg,overlap=nseg-step,window='Hann',windows=len(starts),resolution_Hz=float(f[1])),
        formulas=dict(model='[C1-D(C2)-(27/86)(LSB1-C1)]-[C2-D(C1)+(27/89)(LSB2-C2)]',
            PM1='C1-LSB1+(86/11)[P1-D(P2)]',PM2='C2-LSB2-(89/11)[P2-D(P1)]'))
    metadata['analysis']['native_samples_per_input']=n
    colors=dict(carrier_difference='#566570',model_null='#008C87',PM1_null='#B66C31',PM2_null='#8560A3')
    labels=dict(carrier_difference='Uncorrected carrier difference  C₁ − C₂',model_null='Full-model null  B₁ − B₂',
        PM1_null='PM1 null  C₁ − LSB₁ + (86/11)[P₁ − D(P₂)]',
        PM2_null='PM2 null  C₂ − LSB₂ − (89/11)[P₂ − D(P₁)]')
    pngmeta={'Description':json.dumps(metadata)}
    for q in ('phase','frequency'):
        fig,ax=plt.subplots(figsize=(11.5,7.8));fig.subplots_adjust(left=.1,right=.97,top=.81,bottom=.22)
        for key in CURVES:
            ff,aa=log_average_power(f,spectra[q][key]);ax.loglog(ff,aa,label=labels[key],color=colors[key],lw=1.6)
        ax.set(xlabel='Fourier frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]' if q=='phase' else 'Frequency ASD [Hz/√Hz]',xlim=(f[1],fs/2))
        ax.grid(which='major',alpha=.3);ax.grid(which='minor',alpha=.12);ax.legend(loc='upper right',frameon=False,fontsize=10)
        fig.suptitle('Carrier difference and three noise nulls',x=.1,y=.965,ha='left',fontsize=21,weight='semibold')
        fig.text(.1,.91,f'{(last-first)*dt/3600:.2f} h clean data · 7 s physical delay · pilot-only timing drift correction',fontsize=12,color='#566570')
        fig.text(.1,.105,'B₁ = C₁ − D(C₂) − (27/86)(LSB₁ − C₁)\nB₂ = C₂ − D(C₁) + (27/89)(LSB₂ − C₂)\n'
            f'D x(t) = x(t − 7 s); fixed gains; {len(starts)} Hann windows of 2000 s.',fontsize=10,linespacing=1.6)
        if q=='phase':fig.text(.97,.1,'0.02–1 Hz phase RMS\n'
            f'Carrier difference: {metrics["phase/carrier_difference"]:.3g} cycles\n'
            f'Model / PM1 / PM2 nulls: {1e6*metrics["phase/model_null"]:.1f} / '
            f'{1e6*metrics["phase/PM1_null"]:.1f} / {1e6*metrics["phase/PM2_null"]:.1f} µcycles',
            ha='right',fontsize=10,color='#566570',linespacing=1.6)
        fig.savefig(output/f'all_four_nulls_{q}_asd.png',dpi=210,metadata=pngmeta);plt.close(fig)
    fig,axes=plt.subplots(3,2,figsize=(15,10),sharex=True,constrained_layout=True)
    for row,keys in enumerate((('C1','C2'),('S1','LSB1','S2'),('P1','P2'))):
        for col,q in enumerate(('phase','frequency')):
            for j,k in enumerate(keys):
                value=timeseries[q][k];value=detrend(value) if q=='phase' else value-np.median(value)
                axes[row,col].plot((view-view[0])/3600,value,label=k,lw=.8)
            axes[row,col].set(ylabel='Detrended phase [cycles]' if q=='phase' else 'Frequency deviation [Hz]')
            axes[row,col].grid(alpha=.25);axes[row,col].legend()
    for ax in axes[-1]:ax.set_xlabel('Hours within clean common interval')
    fig.suptitle(f'Clean synchronized time series — {first_date:%Y-%m-%d %H:%M:%S} to {last_date:%Y-%m-%d %H:%M:%S} CET\n'
        'Full-interval linear phase trends removed; display decimated only; analyses use every retained native-rate sample',fontsize=12)
    fig.savefig(output/'clean_synchronized_timeseries.png',dpi=180,metadata=pngmeta);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(13,5),constrained_layout=True)
    calibration=fits['PM2']['calibrations'];validation=fits['PM2']['validation']
    axes[0].plot([r['center_s']/3600 for r in calibration],[r['shift_s'] for r in calibration],'o-',label='Pilot-only timing anchors')
    axes[0].set(xlabel='Local PM2 time [h]',ylabel='PM2 start/time offset [s]')
    axes[1].plot([r['center_s']/3600 for r in validation],[r['error_s']*1e6 for r in validation],'o')
    axes[1].set(xlabel='Independent midpoint window time [h]',ylabel='Timing prediction error [µs]')
    for ax in axes:ax.grid(alpha=.25)
    fig.suptitle('Timestamp drift follows the shared undelayed pilot; no science channels used')
    fig.savefig(output/'pilot_timing_validation.png',dpi=170,metadata=pngmeta);plt.close(fig)
    print('Phase metrics:',{k:v for k,v in metrics.items() if k.startswith('phase/')},flush=True)
    if not args.no_data:
        destination=output/'synchronized_clean.npz';partial=output/'synchronized_clean.partial'
        if partial.exists():raise FileExistsError('An unfinished archive exists; inspect it before rerunning')
        hashes={}
        def grid_chunks():
            for a in range(0,n,200000):yield (first+np.arange(a,min(n,a+200000)))*dt
        try:
            with zipfile.ZipFile(partial,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as archive:
                write_array(archive,'time_s',n,grid_chunks(),hashes)
                for role in ROLES:
                    print('Saving all five clean quantities:',role,flush=True)
                    for quantity,suffix in QUANTITIES.items():
                        write_array(archive,f'affine_{role}_{suffix}',n,(sample(role,quantity,t) for t in grid_chunks()),hashes)
                metadata['retained_array_sha256']=hashes
                for label,item in source_info.items():
                    p=Path(item['path'])
                    if (p.stat().st_size,p.stat().st_mtime_ns)!=(item['size'],item['mtime_ns']):raise ValueError('Source changed')
                with archive.open('metadata_json.npy','w') as stream:
                    np.lib.format.write_array(stream,np.array(json.dumps(metadata)),allow_pickle=False)
            print('Verifying every retained array...',flush=True)
            verify_archive(partial,hashes,n)
            partial.replace(destination)
        except BaseException:
            partial.unlink(missing_ok=True);raise
        print('Saved verified clean data:',destination,flush=True)
    print('Completed:',output,flush=True)


if __name__=='__main__':main()
