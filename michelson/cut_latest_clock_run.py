"""Locate sustained loss of the sideband branch and retain the prefix only.

Distinguish common frequency excursions from loss of the 3 MHz sideband
separation. Write one verified native-rate synchronized archive, PNGs only,
and preserve measured phase counters without inventing phase repairs.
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

from analyze_long_clock_transfer import BASE,QUANTITIES,parse_acquired,inspect,fit_timestamps,write_array,verify_archive
from sync_two_mokus import resampled_chunks
from clock_run_utils import reduce_trace

ROLES={'C1':('PM1_3','A'),'P1':('PM1_3','B'),
       'C1_duplicate_LSB':('PM1_2','A'),'LSB1':('PM1_2','B'),
       'C1_duplicate_USB':('PM1_1','A'),'S1':('PM1_1','B'),
       'C2_duplicate':('PM2','1'),'C2':('PM2','2'),'S2':('PM2','3'),'P2':('PM2','4')}


def sustained_branch_loss(record,carrier='A',sideband='B',expected=-3e6,
                          threshold=10000.,minimum_duration=60.):
    """Find a persistent branch departure; brief common bursts cannot trigger it."""
    d=record['data'];dt=record['dt'];width=int(round(1/dt));count=len(d)//width
    seconds=np.arange(count)*width*dt
    medians=np.empty(count)
    for a in range(0,count,1000):
        b=min(count,a+1000);lo=a*width;hi=b*width
        separation=d[f'Input {sideband} Frequency (Hz)'][lo:hi]-d[f'Input {carrier} Frequency (Hz)'][lo:hi]-expected
        medians[a:b]=np.median(separation.reshape(b-a,width),axis=1)
    baseline=float(np.median(medians[(seconds>=30)&(seconds<=60)]))
    bad=np.flatnonzero((abs(medians-baseline)>threshold)&(seconds>=60))
    groups=np.split(bad,np.flatnonzero(np.diff(bad)>1)+1) if len(bad) else []
    persistent=[g for g in groups if len(g)*width*dt>=minimum_duration]
    if not persistent:raise ValueError('No sustained sideband branch loss found')
    group=persistent[0];coarse=float(seconds[group[0]])
    lo=max(0,int((coarse-2)/dt));hi=min(len(d),int((coarse+2)/dt))
    deviation=d[f'Input {sideband} Frequency (Hz)'][lo:hi]-d[f'Input {carrier} Frequency (Hz)'][lo:hi]-expected-baseline
    indices=np.flatnonzero(abs(deviation)>threshold/10)
    onset=float((lo+int(indices[0]))*dt) if len(indices) else coarse
    return dict(onset_local_s=onset,coarse_onset_local_s=coarse,
        confirmed_duration_s=float(len(group)*width*dt),separation_reference_Hz=expected+baseline,
        threshold_Hz=threshold,persistence_s=minimum_duration,
        earlier_brief_departures=[dict(start_local_s=float(seconds[g[0]]),
            end_local_s=float(seconds[g[-1]]+width*dt)) for g in groups if g[0]<group[0]]),seconds,medians


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir',type=Path,default=Path('C:/Users/kakruu/Desktop/stuff/QPR'))
    parser.add_argument('--prefix',default='20261210_2008')
    args=parser.parse_args()
    output=BASE/'plots/cancellation_search/20261210_200842_pre_lock_loss';output.mkdir(exist_ok=True)
    records={};sources={}
    for label in ('PM1_1','PM1_2','PM1_3','PM2'):
        found=list(args.data_dir.glob(f'{label}_{args.prefix}*.npy'))
        if len(found)!=1:raise ValueError(f'Expected one {label} recording')
        p=found[0].resolve();d=np.load(p,mmap_mode='r',allow_pickle=False)
        header=p.with_suffix('.txt').read_text(encoding='utf-8-sig')
        acquired=re.search(r'Acquired\s+([^\r\n]+)',header).group(1).strip()
        dt=float((d['Time (s)'][-1]-d['Time (s)'][0])/(len(d)-1))
        records[label]=dict(data=d,dt=dt,start=parse_acquired(acquired),inputs=('1','2','3','4') if label=='PM2' else ('A','B'))
        sources[label]=dict(path=str(p),header=header,acquired=acquired,size=p.stat().st_size,
            mtime_ns=p.stat().st_mtime_ns,original_samples=len(d),dt_s=dt)
    loss,seconds,separation=sustained_branch_loss(records['PM1_2'])
    onset=records['PM1_2']['start']+timedelta(seconds=loss['onset_local_s'])
    cutoff=onset-timedelta(seconds=30.)
    print('Sustained PM1 LSB loss:',onset.isoformat(),flush=True)
    print('Requested cutoff:',cutoff.isoformat(),flush=True)
    inspect(records,output,roles=ROLES)
    # Show the separation itself: the earlier ±100 kHz carrier excursions
    # must not be interpreted as a persistent optical/sideband lock loss.
    fig,axes=plt.subplots(2,2,figsize=(14,8),constrained_layout=True)
    r=records['PM1_2'];d=r['data'];dt=r['dt'];event=loss['onset_local_s'];cut=event-30
    for column,(lo,hi) in enumerate(((0.,(len(d)-1)*dt),(event-300,event+600))):
        use=(seconds>=lo)&(seconds<=hi)
        axes[0,column].plot(seconds[use]/3600,separation[use]/1e6,lw=.9)
        axes[0,column].set(ylabel='LSB − carrier + 3 MHz [MHz]',title='Full recording' if column==0 else 'Loss-of-lock onset zoom')
        for ch,label,color in [('A','Carrier','#0072B2'),('B','LSB','#D55E00')]:
            x,mean,low,high=reduce_trace(d[f'Input {ch} Frequency (Hz)'],dt,lo,hi,scale=1e-6)
            axes[1,column].plot(x/3600,mean,label=label,color=color,lw=.8)
            axes[1,column].fill_between(x/3600,low,high,color=color,alpha=.15,lw=0)
        axes[1,column].set(ylabel='Measured frequency [MHz]',xlabel='Hours since PM1 LSB acquisition start')
        for ax in axes[:,column]:
            ax.axvline(event/3600,color='#D55E00',ls='--',label='Sustained loss')
            ax.axvline(cut/3600,color='#009E73',ls=':',label='Cutoff (30 s margin)')
            ax.grid(alpha=.25);ax.legend(fontsize=8);ax.set_xlim(lo/3600,hi/3600)
    fig.suptitle(f'PM1 lower-sideband loss: {onset:%Y-%m-%d %H:%M:%S} CET\n'
        f'Retain data before {cutoff:%H:%M:%S} CET; brief earlier departures distinguished from sustained loss',fontsize=13)
    fig.savefig(output/'lock_loss_and_cutoff.png',dpi=180,metadata={'Description':json.dumps(loss)});plt.close(fig)
    # First truncate by the precise header clock so all timing fits use only
    # pre-loss data. After fitting, enforce the exact cut on the reference PM.
    for label,r in records.items():
        end=int(np.floor((cutoff-r['start']).total_seconds()/r['dt']))
        if end*r['dt']<1000:raise ValueError('Insufficient pre-loss data')
        r['data']=r['data'][:end];sources[label]['retained_native_samples']=len(r['data'])
    offsets,curve,fits=fit_timestamps(records)
    def to_reference(label,t):return t+curve(t) if label=='PM2' else t+offsets[label]
    def to_local(label,t):
        if label!='PM2':return t-offsets[label]
        u=t-curve(t)
        for _ in range(3):u=t-curve(u)
        return u
    dt=records['PM1_3']['dt']
    end=min(float(to_reference(k,(len(r['data'])-1)*r['dt'])) for k,r in records.items())-2
    first=int(np.ceil(30/dt));last=int(np.floor(end/dt));n=last-first+1
    first_date=records['PM1_3']['start']+timedelta(seconds=first*dt)
    last_date=records['PM1_3']['start']+timedelta(seconds=last*dt)
    print('Retained common interval:',first_date.isoformat(),last_date.isoformat(),flush=True)
    phase_status={}
    for role,(record,ch) in ROLES.items():
        r=records[record];d=r['data'];rdt=r['dt'];count=0;earliest=None
        for a in range(int(30/rdt),len(d)-1,200000):
            b=min(a+200000,len(d)-1);freq=d[f'Input {ch} Frequency (Hz)'][a:b+1]
            error=np.diff(d[f'Input {ch} Phase (cyc)'][a:b+1])-rdt*(.5*(freq[:-1]+freq[1:])-d[f'Input {ch} Set Frequency (Hz)'][a:b])
            hits=np.flatnonzero(abs(error)>100)
            count+=len(hits)
            if len(hits) and earliest is None:earliest=float((a+int(hits[0]))*rdt)
        phase_status[role]=dict(large_phase_counter_steps=count,first_local_s=earliest)
    metadata=dict(schema_version=3,roles=ROLES,sources={k:v['path'] for k,v in sources.items()},source_records=sources,
        dt_s=dt,reference_record='PM1_3',clean_interval_s=[first*dt,last*dt],offsets_s=offsets,timing_fits=fits,
        retained_start_CET=first_date.isoformat(),retained_end_CET=last_date.isoformat(),
        cleaning=dict(method='First sustained departure of the PM1 LSB from its 3 MHz carrier separation.',
            lock_loss=loss,loss_time_CET=onset.isoformat(),requested_cutoff_CET=cutoff.isoformat(),
            pre_interruption_margin_s=30.,startup_margin_s=30.,end_interpolation_margin_s=2.,keep_later_segments=False),
        synchronization='Same-Moku duplicate carriers set instance offsets; shared undelayed pilot ONLY sets between-Moku timestamp drift.',
        phase_processing='Recorded phase counters preserved; no phase unwrapping or cycle-slip repair. '
                         'Earlier counter-wrap artefacts are flagged, not treated as optical lock loss.',
        phase_counter_status=phase_status,
        note='Common frequency bursts and earlier brief recovered sideband departures are retained. '
             'This archive is a pre-sustained-loss crop, not a certification that every phase sample is free of tracking artefacts.')
    def sample(role,quantity,t):
        record,ch=ROLES[role];r=records[record]
        return np.concatenate(list(resampled_chunks(r['data'][f'Input {ch} {quantity}'],
            to_local(record,t)/r['dt'],nearest=quantity=='Set Frequency (Hz)')))
    view=np.linspace(first*dt,last*dt,14000)
    fig,axes=plt.subplots(3,2,figsize=(15,10),sharex=True,constrained_layout=True)
    for row,keys in enumerate((('C1','C2'),('S1','LSB1','S2'),('P1','P2'))):
        for col,quantity in enumerate(('Phase (cyc)','Frequency (Hz)')):
            for role in keys:
                value=sample(role,quantity,view)
                if col==0:
                    slope,offset=np.polyfit(view,value,1);value=value-(slope*view+offset)
                else:value=value-np.median(value)
                axes[row,col].plot((view-view[0])/3600,value,label=role,lw=.7)
            axes[row,col].set(ylabel='Recorded phase minus linear trend [cycles]' if col==0 else 'Frequency deviation [Hz]')
            axes[row,col].grid(alpha=.25);axes[row,col].legend(fontsize=9)
    for ax in axes[-1]:ax.set_xlabel('Hours within retained common interval')
    fig.suptitle(f'Retained pre-loss data: {first_date:%Y-%m-%d %H:%M:%S} to {last_date:%Y-%m-%d %H:%M:%S} CET\n'
        'Pilot-synchronized; original phase counters retained, including earlier wrap artefacts; display decimated only',fontsize=12)
    fig.savefig(output/'retained_timeseries.png',dpi=180,metadata={'Description':json.dumps(metadata)});plt.close(fig)
    destination=output/'synchronized_clean.npz';partial=output/'synchronized_clean.partial'
    if partial.exists():raise FileExistsError('An unfinished archive exists')
    hashes={}
    def grid_chunks():
        for a in range(0,n,200000):yield (first+np.arange(a,min(n,a+200000)))*dt
    try:
        with zipfile.ZipFile(partial,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as archive:
            write_array(archive,'time_s',n,grid_chunks(),hashes)
            for role in ROLES:
                print('Saving retained input:',role,flush=True)
                for quantity,suffix in QUANTITIES.items():
                    write_array(archive,f'affine_{role}_{suffix}',n,(sample(role,quantity,t) for t in grid_chunks()),hashes)
            metadata['retained_array_sha256']=hashes
            for item in sources.values():
                p=Path(item['path'])
                if (p.stat().st_size,p.stat().st_mtime_ns)!=(item['size'],item['mtime_ns']):raise ValueError('Source changed')
            with archive.open('metadata_json.npy','w') as stream:
                np.lib.format.write_array(stream,np.array(json.dumps(metadata)),allow_pickle=False)
        print('Verifying retained data...',flush=True);verify_archive(partial,hashes,n);partial.replace(destination)
    except BaseException:
        partial.unlink(missing_ok=True);raise
    print('Saved:',destination,flush=True)


if __name__=='__main__':main()
