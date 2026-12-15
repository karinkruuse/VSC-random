"""Unwrap the retained Dec 10/11 run and calculate the four fixed-gain nulls.

Reuse the exact pre-loss cut and pilot timestamp calibration. Decode wraps
on native records BEFORE resampling. Omit complete Welch windows touching
mixed wrap samples or brief recovered tracking failures. Update the one
canonical clean NPZ atomically, retaining native-rate phase-valid masks.
"""
import argparse
import json
from pathlib import Path
import zipfile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.signal import detrend,welch

from analyze_long_clock_transfer import BASE,QUANTITIES,write_array,verify_archive
from sync_two_mokus import resampled_chunks
from phase_counter_unwrap import CounterUnwrapper
from clock_transfer_model import build_stages,pilot_stages
from plot_two_moku_timeseries_asd import log_average_power

DEFAULT=BASE/'plots/cancellation_search/20261210_200842_pre_lock_loss'
KEYS=('carrier_difference','model_null','PM1_null','PM2_null')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir',type=Path,default=DEFAULT)
    args=parser.parse_args();output=args.run_dir.resolve();source=output/'synchronized_clean.npz'
    with np.load(source,allow_pickle=False) as archive:
        meta=json.loads(str(archive['metadata_json']))
    source_signature=(source.stat().st_size,source.stat().st_mtime_ns)
    roles=meta['roles'];records={}
    for label,info in meta['source_records'].items():
        path=Path(info['path'])
        if (path.stat().st_size,path.stat().st_mtime_ns)!=(info['size'],info['mtime_ns']):raise ValueError('Native source changed')
        records[label]=np.load(path,mmap_mode='r',allow_pickle=False)[:info['retained_native_samples']]
    dt=meta['dt_s'];fs=1/dt
    first=int(round(meta['clean_interval_s'][0]/dt));last=int(round(meta['clean_interval_s'][1]/dt));n=last-first+1
    offsets=meta['offsets_s'];cal=meta['timing_fits']['PM2']['calibrations']
    curve=PchipInterpolator([r['center_s'] for r in cal],[r['shift_s'] for r in cal],extrapolate=True)
    def to_reference(label,t):return t+curve(t) if label=='PM2' else t+offsets[label]
    def to_local(label,t):
        if label!='PM2':return t-offsets[label]
        u=t-curve(t)
        for _ in range(3):u=t-curve(u)
        return u
    unwrap={}
    for role,(label,ch) in roles.items():
        d=records[label];rdt=meta['source_records'][label]['dt_s']
        unwrap[role]=CounterUnwrapper(d[f'Input {ch} Phase (cyc)'],d[f'Input {ch} Frequency (Hz)'],
            d[f'Input {ch} Set Frequency (Hz)'],rdt,start_index=int(30/rdt))
        print(role,'verified counter wraps:',len(unwrap[role].events),flush=True)
    def positions(role,t):
        label,_=roles[role];return to_local(label,t)/meta['source_records'][label]['dt_s']
    def sample(role,quantity,t):
        label,ch=roles[role];values=unwrap[role] if quantity=='Phase (cyc)' else records[label][f'Input {ch} {quantity}']
        return np.concatenate(list(resampled_chunks(values,positions(role,t),nearest=quantity=='Set Frequency (Hz)')))
    # Do not let a recovered tracking departure or its delayed occurrence
    # contaminate an otherwise valid Fourier window.
    tracking_bad=[]
    for event in meta['cleaning']['lock_loss']['earlier_brief_departures']:
        lo=float(to_reference('PM1_2',event['start_local_s']))-5
        hi=float(to_reference('PM1_2',event['end_local_s']))+5+7
        tracking_bad.append((lo,hi))
    nseg=int(round(150*fs));step=nseg//2;analysis_first=first+int(np.ceil(14/dt))
    starts=np.arange(analysis_first,last-nseg+2,step,dtype=np.int64)
    selected=[];reasons=dict(counter_wrap_window=0,tracking_departure_window=0)
    required=('C1','C2','LSB1','S2','P1','P2')
    for start in starts:
        lo=start*dt;hi=(start+nseg-1)*dt
        if any(lo<=b and hi>=a for a,b in tracking_bad):
            reasons['tracking_departure_window']+=1;continue
        valid=True
        for role in required:
            p=positions(role,np.array([lo,hi]))
            if not unwrap[role].interval_valid(*p):valid=False;break
        if valid:
            for role in ('C1','C2','P1','P2'):
                p=positions(role,np.array([lo-7,hi-7]))
                if not unwrap[role].interval_valid(*p):valid=False;break
        if not valid:reasons['counter_wrap_window']+=1;continue
        selected.append(int(start))
    if len(selected)<4:raise ValueError('Too few fully valid spectral windows')
    # Union coverage counts overlapping windows only once.
    spans=[]
    for start in selected:
        if spans and start<=spans[-1][1]:spans[-1][1]=max(spans[-1][1],start+nseg)
        else:spans.append([start,start+nseg])
    coverage=sum(b-a for a,b in spans)*dt
    print('Valid spectral windows:',len(selected),'/',len(starts),'coverage hours:',coverage/3600,'excluded:',reasons,flush=True)
    sums={q:{k:None for k in KEYS} for q in ('phase','frequency')};metrics={}
    halves={q:{part:{k:None for k in KEYS} for part in ('first','second')} for q in sums}
    counts=dict(first=0,second=0);middle=.5*(first+last)
    for i,start in enumerate(selected):
        t=(start+np.arange(nseg))*dt;part='first' if start+nseg/2<middle else 'second';counts[part]+=1
        for q,quantity in [('phase','Phase (cyc)'),('frequency','Frequency (Hz)')]:
            raw={k:sample(k,quantity,t) for k in required};raw['S1']=sample('S1',quantity,t)
            delayed={k:sample(k,quantity,t-7) for k in ('C1','C2','P1','P2')}
            model=build_stages(raw,delayed,27e6,89e6,86e6)
            values=dict(carrier_difference=model['carrier_difference'],model_null=model['N'],
                PM1_null=pilot_stages(raw,delayed,1,86e6,11e6)['null'],
                PM2_null=pilot_stages(raw,delayed,2,89e6,11e6)['null'])
            for key,value in values.items():
                f,p=welch(value,fs=fs,nperseg=nseg,noverlap=0,detrend='linear' if q=='phase' else 'constant')
                sums[q][key]=p if sums[q][key] is None else sums[q][key]+p
                halves[q][part][key]=p if halves[q][part][key] is None else halves[q][part][key]+p
        if i%20==0 or i==len(selected)-1:print(f'Analysed valid windows {i+1}/{len(selected)}',flush=True)
    spectra={q:{k:p/len(selected) for k,p in ps.items()} for q,ps in sums.items()}
    for q,ps in spectra.items():
        for key,p in ps.items():
            use=(f>=.02)&(f<=1);metrics[q+'/'+key]=float(np.sqrt(np.trapezoid(p[use],f[use])))
            for part in ('first','second'):
                if counts[part]:
                    pp=halves[q][part][key]/counts[part]
                    metrics[q+'/'+key+'/'+part]=float(np.sqrt(np.trapezoid(pp[use],f[use])))
    report=dict(method='Frequency-checked 2**22-cycle counter unwrapping on native data before synchronization.',
        boundary_handling='Mixed wrap-crossing samples contain both counter values and cannot be recovered exactly. '
            'Linear placeholders support local spline evaluation; guarded regions are invalid and omitted from spectra.',
        counters={k:v.report() for k,v in unwrap.items()},tracking_exclusions_common_s=tracking_bad,
        spectral_windows=dict(nperseg=nseg,overlap=nseg-step,total_candidates=len(starts),retained=len(selected),
            rejected_by_reason=reasons,union_coverage_s=coverage,valid_spans_indices=spans,
            selected_start_indices=selected,frequency_resolution_Hz=float(f[1]),
            rule='Same fully valid Welch windows for all four phase and frequency combinations; no interpolation across spectral gaps.'),
        delay_s=7.,cancellation_gains_fitted=False,metrics_0p02_1_Hz=metrics)
    meta['phase_unwrapping']=report
    meta['phase_processing']=('Native 2**22-cycle counters unwrapped with frequency validation before resampling. '
        'Each phase-valid array flags guarded wrap-crossing samples; no actual tracking/cycle-slip offsets are fitted away.')
    meta['note']=('Original pre-loss cut retained. Phase and frequency ASDs omit entire windows touching '
        'counter-mixing samples or earlier brief tracking departures. Phase placeholders are explicitly invalid.')
    pngmeta={'Description':json.dumps(report)}
    colors=dict(carrier_difference='#566570',model_null='#008C87',PM1_null='#B66C31',PM2_null='#8560A3')
    labels=dict(carrier_difference='Uncorrected carrier difference  C₁ − C₂',model_null='Full-model null  B₁ − B₂',
        PM1_null='PM1 null  C₁ − LSB₁ + (86/11)[P₁ − D(P₂)]',PM2_null='PM2 null  C₂ − LSB₂ − (89/11)[P₂ − D(P₁)]')
    for q in ('phase','frequency'):
        fig,ax=plt.subplots(figsize=(11.5,7.8));fig.subplots_adjust(left=.1,right=.97,top=.81,bottom=.22)
        for key in KEYS:
            ff,aa=log_average_power(f,spectra[q][key]);ax.loglog(ff,aa,label=labels[key],color=colors[key],lw=1.6)
        ax.set(xlabel='Fourier frequency [Hz]',ylabel='Phase ASD [cycles/√Hz]' if q=='phase' else 'Frequency ASD [Hz/√Hz]',xlim=(f[1],fs/2))
        ax.grid(which='major',alpha=.3);ax.grid(which='minor',alpha=.12);ax.legend(loc='upper right',frameon=False,fontsize=10)
        fig.suptitle('Carrier difference and three noise nulls',x=.1,y=.965,ha='left',fontsize=21,weight='semibold')
        fig.text(.1,.91,f'Counter-unwrapped phase · {coverage/3600:.2f} h valid spectral coverage · 7 s physical delay',fontsize=12,color='#566570')
        fig.text(.1,.105,'B₁ = C₁ − D(C₂) − (27/86)(LSB₁ − C₁)\nB₂ = C₂ − D(C₁) + (27/89)(LSB₂ − C₂)\n'
            f'{len(selected)} Welch Hann windows of 150 s; invalid/crossing windows omitted.',fontsize=10,linespacing=1.6)
        if q=='phase':fig.text(.97,.1,'0.02–1 Hz phase RMS\n'
            f'Carrier difference: {metrics["phase/carrier_difference"]:.3g} cycles\n'
            f'Model / PM1 / PM2 nulls: {metrics["phase/model_null"]:.3g} / '
            f'{metrics["phase/PM1_null"]:.3g} / {metrics["phase/PM2_null"]:.3g} cycles',
            ha='right',fontsize=10,color='#566570',linespacing=1.6)
        fig.savefig(output/f'all_four_nulls_unwrapped_{q}_asd.png',dpi=210,metadata=pngmeta);plt.close(fig)
    # Show a native crossing with its frequency-derived expected local slope.
    role='C1';event=unwrap[role].events[0];label,ch=roles[role];d=records[label]
    rdt=meta['source_records'][label]['dt_s'];center=event['apply_offset_from_index']
    lo=max(0,center-int(1/rdt));hi=min(len(d),center+int(1/rdt));indices=np.arange(lo,hi)
    x=(indices-center)*rdt;original=d[f'Input {ch} Phase (cyc)'][lo:hi]
    corrected=unwrap[role][lo:hi];freq=d[f'Input {ch} Frequency (Hz)'][lo:hi]-d[f'Input {ch} Set Frequency (Hz)'][lo:hi]
    integrated=np.r_[0.,np.cumsum(.5*(freq[:-1]+freq[1:])*rdt)]
    fig,axes=plt.subplots(2,1,figsize=(11,7),sharex=True,constrained_layout=True)
    axes[0].plot(x,original-original[0],label='Recorded phase counter',lw=1)
    axes[1].plot(x,corrected-corrected[0],label='Integer-wrap correction',lw=1)
    axes[1].plot(x,integrated,label='Integrated measured frequency',ls='--',lw=1)
    bad=~unwrap[role].valid(indices)
    for ax in axes:
        if np.any(bad):ax.axvspan(x[bad][0],x[bad][-1],color='#999999',alpha=.2,label='Excluded crossing neighbourhood')
        ax.set(ylabel='Phase change [cycles]');ax.grid(alpha=.25);ax.legend(fontsize=9)
    axes[-1].set_xlabel('Seconds relative to first C1 wrap')
    fig.suptitle('Counter-unwrapping check — averaged boundary samples remain invalid')
    fig.savefig(output/'phase_unwrapping_check.png',dpi=180,metadata=pngmeta);plt.close(fig)
    print('Phase metrics:',{k:v for k,v in metrics.items() if k.startswith('phase/')},flush=True)
    partial=output/'synchronized_unwrapped.partial'
    if partial.exists():raise FileExistsError('An unfinished unwrapped archive exists')
    hashes={}
    def grid_chunks():
        for a in range(0,n,200000):yield (first+np.arange(a,min(n,a+200000)))*dt
    try:
        with zipfile.ZipFile(partial,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as archive:
            write_array(archive,'time_s',n,grid_chunks(),hashes)
            for role in roles:
                print('Saving unwrapped/flagged input:',role,flush=True)
                for quantity,suffix in QUANTITIES.items():
                    write_array(archive,f'affine_{role}_{suffix}',n,(sample(role,quantity,t) for t in grid_chunks()),hashes)
                write_array(archive,f'affine_{role}_phase_valid',n,
                    (unwrap[role].valid(positions(role,t)).astype(float) for t in grid_chunks()),hashes)
            meta['retained_array_sha256']=hashes
            for info in meta['source_records'].values():
                p=Path(info['path'])
                if (p.stat().st_size,p.stat().st_mtime_ns)!=(info['size'],info['mtime_ns']):raise ValueError('Native source changed')
            with archive.open('metadata_json.npy','w') as stream:
                np.lib.format.write_array(stream,np.array(json.dumps(meta)),allow_pickle=False)
        print('Verifying the updated clean archive...',flush=True);verify_archive(partial,hashes,n)
        if source_signature!=(source.stat().st_size,source.stat().st_mtime_ns):raise ValueError('Clean source changed')
        partial.replace(source)
    except BaseException:
        partial.unlink(missing_ok=True);raise
    print('Saved verified unwrapped clean data:',source,flush=True)


if __name__=='__main__':main()
