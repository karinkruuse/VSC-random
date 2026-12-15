"""Frequency-checked unwrapping of averaged Moku 2**22-cycle counters.

A crossing can be split across adjacent increments because one recorded
sample averages both sides of the wrap. Restore the integer offset after
the crossing. Mixed samples are placeholders and remain explicitly invalid;
spectral windows touching them or their interpolation guard must be omitted.
"""
import numpy as np


class CounterUnwrapper:
    def __init__(self,phase,frequency,set_frequency,dt,start_index=0,
                 period=2.**22,threshold=100.,closure_tolerance=2.,guard=24):
        self.phase=phase;self.period=float(period);self.guard=int(guard)
        self.events=[];indices=[]
        for a in range(start_index,len(phase)-1,200000):
            b=min(a+200000,len(phase)-1)
            error=np.diff(phase[a:b+1])-dt*(.5*(frequency[a:b]+frequency[a+1:b+1])-set_frequency[a:b])
            indices.extend((np.flatnonzero(abs(error)>threshold)+a).tolist())
        groups=np.split(np.array(indices,dtype=int),np.flatnonzero(np.diff(indices)>1)+1) if indices else []
        winding=0;replacement_indices=[];replacement_values=[]
        for group in groups:
            first,last=int(group[0]),int(group[-1])
            a=max(0,first-1);b=min(len(phase)-1,last+2)
            error=np.diff(phase[a:b+1])-dt*(.5*(frequency[a:b]+frequency[a+1:b+1])-set_frequency[a:b])
            turns=int(np.rint(error.sum()/period));closure=float(error.sum()-turns*period)
            if turns==0 or abs(closure)>closure_tolerance:
                raise ValueError(f'Unverified phase discontinuity at {first*dt:.6f} s: '
                                 f'{turns} periods plus {closure:.6g} cycles')
            # The samples inside the crossing cannot be reconstructed exactly.
            # Interpolate solely to make local spline evaluation possible;
            # their guarded neighbourhood is invalid for spectral analysis.
            left=float(phase[first])-winding*period
            right=float(phase[last+1])-(winding+turns)*period
            for index in range(first+1,last+1):
                replacement_indices.append(index)
                replacement_values.append(left+(right-left)*(index-first)/(last+1-first))
            winding+=turns
            self.events.append(dict(first_error_index=first,last_error_index=last,
                apply_offset_from_index=last+1,turns=turns,cumulative_turns=winding,
                closure_error_cycles=closure,mixed_sample_indices=list(range(first+1,last+1)),
                original_mixed_phases=[float(phase[i]) for i in range(first+1,last+1)],
                invalid_start_index=max(0,first-1-self.guard),
                invalid_end_index=min(len(phase)-1,last+2+self.guard)))
        self.starts=np.array([e['apply_offset_from_index'] for e in self.events],dtype=int)
        self.offsets=np.r_[0.,[e['cumulative_turns']*period for e in self.events]]
        self.replacement_indices=np.array(replacement_indices,dtype=int)
        self.replacement_values=np.array(replacement_values,dtype=float)
        self.invalid_starts=np.array([e['invalid_start_index'] for e in self.events],dtype=int)
        self.invalid_ends=np.array([e['invalid_end_index'] for e in self.events],dtype=int)

    def __len__(self):return len(self.phase)

    def __getitem__(self,key):
        index=np.arange(*key.indices(len(self))) if isinstance(key,slice) else np.asarray(key)
        scalar=np.ndim(index)==0;index=np.atleast_1d(index).astype(int)
        value=np.asarray(self.phase[index],dtype=float)-self.offsets[np.searchsorted(self.starts,index,side='right')]
        if len(self.replacement_indices):
            pos=np.searchsorted(self.replacement_indices,index)
            clipped=np.minimum(pos,len(self.replacement_indices)-1)
            use=(pos<len(self.replacement_indices))&(self.replacement_indices[clipped]==index)
            value[use]=self.replacement_values[clipped[use]]
        return float(value[0]) if scalar else value

    def valid(self,positions):
        positions=np.asarray(positions)
        if not len(self.invalid_starts):return np.ones(positions.shape,dtype=bool)
        index=np.searchsorted(self.invalid_starts,positions,side='right')-1
        return (index<0)|(positions>self.invalid_ends[np.maximum(index,0)])

    def interval_valid(self,first,last):
        if not len(self.invalid_starts):return True
        return not np.any((self.invalid_starts<=last)&(self.invalid_ends>=first))

    def report(self):
        return dict(period_cycles=self.period,wrap_crossings=len(self.events),
            total_mixed_samples=len(self.replacement_indices),interpolation_guard_samples=self.guard,
            max_frequency_closure_error_cycles=max((abs(e['closure_error_cycles']) for e in self.events),default=0.),
            events=self.events)
