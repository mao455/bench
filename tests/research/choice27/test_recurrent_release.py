import importlib.util,sys,unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from b2d.lab.choice27.state import CANDIDATES

class RecurrentReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory=CANDIDATES/'recurrent_preshape_v13';sys.path.insert(0,str(directory))
        spec=importlib.util.spec_from_file_location('tested_recurrent_shape',directory/'recurrent_shape.py');cls.module=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.module);sys.path.pop(0)
    def fixture(self):
        names=[f'right_finger{k}_joint{j}' for k in range(2,6) for j in [1,3,4]];raw=np.full(len(names),.04)
        for k in range(2,6):raw[names.index(f'right_finger{k}_joint1')]=1.27
        recorded=[];P=np.eye(4);P[2,3]=.5
        p=SimpleNamespace(t=501,layout=SimpleNamespace(names=names),routes=SimpleNamespace(geometry=object()),last_target=raw.copy(),robot=SimpleNamespace(pose=lambda q:P),preshape=SimpleNamespace(finished=True,releasing=True),event=lambda name,**kw:recorded.append((name,kw)))
        helper=self.module.RecurrentShape();helper.ready=True;helper.mode='released';helper.low=1.09;helper.peak_z=.5;helper.history=[(498,.5),(499,.5)]
        return helper,p,raw,recorded
    def test_rearm_uses_opening_minimum_so_release_remains_reachable(self):
        helper,p,raw,recorded=self.fixture()
        with patch.object(self.module,'checked',return_value=(True,[],3)),patch.object(self.module,'shape_forecast',return_value={'zone':'unknown'}):
            p.last_target=helper.step(p,SimpleNamespace(q=raw),raw.copy(),raw)
            self.assertAlmostEqual(helper.initial,1.09);self.assertTrue(helper.closed)
            p.t+=1
            for k in range(2,6):raw[p.layout.names.index(f'right_finger{k}_joint1')]=1.05
            helper.step(p,SimpleNamespace(q=raw),raw.copy(),raw)
        self.assertIn(helper.mode,('releasing','released'))
        self.assertTrue(any(name=='choice27_recurrent_release_intent' for name,_ in recorded))
    def test_release_completion_still_requires_checked_path(self):
        helper,p,raw,recorded=self.fixture();helper.mode='releasing';helper.release_low=1.05
        with patch.object(self.module,'checked',return_value=(False,[],3)):
            target=helper.step(p,SimpleNamespace(q=raw),raw.copy(),raw)
        self.assertEqual(helper.mode,'releasing');np.testing.assert_array_equal(target,raw)
        self.assertFalse(any(name=='choice27_recurrent_release_finished' for name,_ in recorded))
    def test_disabled_shadow_keeps_actual_parent_action(self):
        helper,p,raw,_=self.fixture()
        with patch.object(self.module,'checked',return_value=(True,[],3)),patch.object(self.module,'shape_forecast',return_value={'zone':'unknown'}),patch.object(self.module,'ENABLED',False):
            target=helper.step(p,SimpleNamespace(q=raw),raw.copy(),raw)
        np.testing.assert_array_equal(target,raw)

if __name__=='__main__':unittest.main()
