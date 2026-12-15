"""Shared interruption checks, display reduction, paths and plot styling."""
from pathlib import Path

import numpy as np
from scipy.signal import welch

BASE=Path(__file__).resolve().parent
STYLE={'font.family':'sans-serif','font.sans-serif':['Arial','Helvetica','DejaVu Sans'],
    'font.weight':'normal','font.size':12,'axes.labelweight':'normal','axes.titleweight':'normal',
    'axes.labelsize':13,'axes.titlesize':13,'xtick.direction':'in','ytick.direction':'in','legend.fontsize':11}


def whole_record_detrend(time,value,valid=None):
    """Remove one full-interval affine trend, excluding invalid fit samples.

    Keep the sample grid and gaps unchanged. Fit once before making delayed
    copies or combining channels; invalid samples remain masked separately.
    """
    time=np.asarray(time,dtype=float);value=np.asarray(value,dtype=float)
    good=np.isfinite(time)&np.isfinite(value)
    if valid is not None:good&=np.asarray(valid,dtype=bool)
    if good.sum()<2:raise ValueError('Too few valid samples for full-record detrending')
    reference=float(np.mean(time[good]));centered=time-reference
    offset=float(np.mean(value[good]));denominator=float(np.dot(centered[good],centered[good]))
    if denominator<=0:raise ValueError('Detrending needs distinct sample times')
    slope=float(np.dot(centered[good],value[good]-offset)/denominator)
    residual=(value-offset)-slope*centered
    report=dict(method='One full-record linear least-squares trend per channel before delays and combinations.',
        reference_time_s=reference,offset_at_reference_time=offset,slope_per_s=slope,
        fit_samples=int(good.sum()),fit_interval_s=[float(time[good][0]),float(time[good][-1])])
    return residual,report


def windowed_psd(value,fs,nperseg,noverlap=None,detrend='linear',valid=None):
    """Welch power on whole valid windows, never joining samples across gaps."""
    if noverlap is None:noverlap=nperseg//2
    indices=np.flatnonzero(valid) if valid is not None else np.array([0])
    if not len(indices):raise ValueError('No valid samples')
    origin=int(indices[0])
    starts=np.arange(origin,len(value)-nperseg+1,nperseg-noverlap)
    accepted=starts if valid is None else np.array([s for s in starts if np.all(valid[s:s+nperseg])],dtype=int)
    if not len(accepted):raise ValueError('No complete valid spectral windows')
    if len(accepted)==len(starts):
        f,p=welch(value[origin:],fs=fs,nperseg=nperseg,noverlap=noverlap,detrend=detrend)
    else:
        total=None
        for start in accepted:
            f,p=welch(value[start:start+nperseg],fs=fs,nperseg=nperseg,noverlap=0,detrend=detrend)
            total=p if total is None else total+p
        p=total/len(accepted)
    return f,p,dict(accepted_windows=len(accepted),candidate_windows=len(starts),window_seconds=nperseg/fs)


def null_welch_samples(time,valid,fs,maximum_seconds=300.):
    """Keep usable averaging on short runs after the physical delay history."""
    duration=float(time[-1]-time[0])
    support=np.flatnonzero(valid)
    if len(support)<16:raise ValueError('Too little valid null-combination support')
    seconds=(time[support[-1]]-time[support[0]])/2 if duration<180 else duration/4
    return max(8,int(round(min(maximum_seconds,seconds)*fs)))


def first_interruption(record, start_s=60.):
    """Find the first lost tone, amplitude dropout, or counter jump after startup."""
    d=record['data'];dt=record['dt'];earliest=None;details=[]
    for ch in record['inputs']:
        lo,hi=int(30/dt),min(len(d),int(600/dt))
        frequency=d[f'Input {ch} Frequency (Hz)']
        reference=float(np.median(frequency[lo:hi]))
        amplitude_reference=float(np.median(np.hypot(d[f'Input {ch} I (V)'][lo:hi],d[f'Input {ch} Q (V)'][lo:hi])))
        for a in range(int(start_s/dt),min(len(d)-1,earliest+1 if earliest is not None else len(d)-1),100000):
            b=min(a+100000,len(d)-1)
            amplitude=np.hypot(d[f'Input {ch} I (V)'][a:b],d[f'Input {ch} Q (V)'][a:b])
            error=np.diff(d[f'Input {ch} Phase (cyc)'][a:b+1])-dt*(
                .5*(frequency[a:b]+frequency[a+1:b+1])-d[f'Input {ch} Set Frequency (Hz)'][a:b])
            checks={'frequency_departure_over_1kHz':abs(frequency[a:b]-reference)>1000,
                    'amplitude_below_30_percent':amplitude<.3*amplitude_reference,
                    'phase_counter_jump_over_100_cycles':abs(error)>100}
            hits=[]
            for kind,bad in checks.items():
                indices=np.flatnonzero(bad)
                if len(indices):hits.append((a+int(indices[0]),kind))
            if hits:
                index,kind=min(hits)
                earliest=index if earliest is None else min(earliest,index)
                details.append(dict(input=ch,time_s=float(index*dt),reason=kind))
                break
    return None if earliest is None else dict(time_s=float(earliest*dt),detections=details)


def reduce_trace(values, dt, start, stop, bins=3500, slope=0., offset=0., scale=1.):
    lo = max(0,int(np.floor(start/dt))); hi = min(len(values),int(np.ceil(stop/dt)))
    edges = np.linspace(lo,hi,min(bins,hi-lo)+1,dtype=int)
    means = []; minima = []; maxima = []; centers = []
    for a,b in zip(edges[:-1],edges[1:]):
        t = np.arange(a,b)*dt
        v = (values[a:b]-(slope*t+offset))*scale
        means.append(float(np.mean(v)));minima.append(float(np.min(v)));maxima.append(float(np.max(v)))
        centers.append(.5*(a+b-1)*dt)
    return np.array(centers),np.array(means),np.array(minima),np.array(maxima)
