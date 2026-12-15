"""Physical-delay recovery and frozen-parameter validation for the baseline."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from analyze_delay_only_baseline import PureDelayFit,reference_corrected_null


class DelayRangingTests(unittest.TestCase):
    def test_pilot_and_sysref_use_their_own_frequency_ratios(self):
        rng=np.random.default_rng(1512);dphi=rng.normal(size=1000)
        e,de,q,dq=rng.normal(0,1e-8,size=(4,1000));fc=27e6
        carrier=dphi+fc*(e-de)-fc*q;delayed_raw=dphi-fc*dq
        for fref in (11999130.25,10e6):
            ref=fref*(e-q);dref=fref*(de-dq)
            null=reference_corrected_null(carrier,delayed_raw,ref,dref,fc,fc,fref)
            np.testing.assert_allclose(null,0,atol=2e-14)
            noise,dnoise=rng.normal(0,1e-5,size=(2,1000))
            noisy=reference_corrected_null(carrier,delayed_raw,ref+noise,dref+dnoise,fc,fc,fref)
            np.testing.assert_allclose(noisy,-fc/fref*(noise-dnoise),atol=2e-14)

    def create_run(self,folder,second_delay=7.013,mask_glitch=False):
        time=np.arange(0.,600.,.05);first_delay=7.013
        delay=np.where(time<300.,first_delay,second_delay)
        fc,fp=27e6,12e6
        def phi(t):return .1*np.sin(2*np.pi*.173*t)+.06*np.cos(2*np.pi*.41*t)+.03*np.sin(2*np.pi*.73*t)
        def board(t):return 1e-8*np.cos(2*np.pi*.113*t)
        def clock(t):return 1e-8*np.sin(2*np.pi*.211*t)
        phases=dict(PD1=phi(time)-fc*clock(time),
            C1=phi(time-delay)+fc*(board(time)-board(time-delay))-fc*clock(time),
            P1=fp*(board(time)-clock(time)))
        values=dict(time_s=time,metadata_json=np.array(json.dumps(dict(dt_s=.05,delay_s=7.,roles={r:['test',str(i)] for i,r in enumerate(phases)}))))
        for i,(role,phase) in enumerate(phases.items()):
            phase=phase.copy()+(i+1)*time
            good=np.ones(len(time),dtype=float)
            if mask_glitch and role=='C1':
                bad=(time>=120.)&(time<121.);phase[bad]+=1000.;good[bad]=0.
            values[f'affine_{role}_phase']=phase
            values[f'affine_{role}_phase_valid']=good
            values[f'affine_{role}_frequency']=np.full(len(time),fp if role=='P1' else fc)
            values[f'affine_{role}_I_V']=np.full(len(time),.1)
            values[f'affine_{role}_Q_V']=np.zeros(len(time))
        path=Path(folder)/'synchronized_clean.npz';np.savez(path,**values)
        return path

    def test_recovers_physical_delay_and_rejects_masked_glitch(self):
        with tempfile.TemporaryDirectory() as folder:
            problem=PureDelayFit(self.create_run(folder,mask_glitch=True),window_seconds=60.)
            first=problem.fit('train');second=problem.fit('validation')
            self.assertFalse(first['boundary_minimum'])
            self.assertAlmostEqual(first['delay_s'],7.013,places=5)
            self.assertAlmostEqual(second['delay_s'],7.013,places=5)
            self.assertLess(problem.power(first['delay_s'],'validation'),1e-6*problem.power(7.,'validation'))
            bad=(problem.time>=120)&(problem.time<121)
            self.assertFalse(problem.valid['full'][bad].any())
            self.assertGreater(problem.valid['validation'].sum(),0)

    def test_validation_does_not_refit_training_delay(self):
        with tempfile.TemporaryDirectory() as folder:
            problem=PureDelayFit(self.create_run(folder,second_delay=7.035),window_seconds=60.)
            first=problem.fit('train');second=problem.fit('validation')
            self.assertAlmostEqual(first['delay_s'],7.013,places=5)
            self.assertAlmostEqual(second['delay_s'],7.035,places=5)
            frozen=problem.power(first['delay_s'],'validation')
            refitted=problem.power(second['delay_s'],'validation')
            self.assertGreater(frozen,1000*refitted)
            # Delayed histories in the held-out block remain held out, too.
            self.assertGreater(problem.time[problem.valid['validation']][0]-problem.bounds[1],300.)


if __name__=='__main__':unittest.main()
