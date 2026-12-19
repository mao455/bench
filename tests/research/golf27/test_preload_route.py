import sys,unittest,importlib.util
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT
ROOT=PROJECT/'research/work/golf27/B/rep1/mesh_preload_v1';sys.path.insert(0,str(ROOT));spec=importlib.util.spec_from_file_location('golf27_preload_test',ROOT/'preload_route.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class Preload(unittest.TestCase):
    def fixture(self):
        layout=SimpleNamespace(names=['arm','finger'],groups={'right_arm':['arm'],'left_arm':[]});r=dict(waypoints=[dict(name='approach',q=[.1,0]),dict(name='close',q=[.1,.4]),dict(name='trial_lift',q=[.2,.4]),dict(name='release',q=[.2,0])],table_z_m=0,box=[0,0,0],estimated_policy_ticks=40)
        return layout,r
    def test_only_closed_hand_targets_change(self):
        layout,r=self.fixture()
        with patch.object(module,'segment',return_value=(True,{})):
            b,report=module.transform(r,np.zeros(2),None,layout,{'finger':.5},10)
        self.assertTrue(report['accepted']);self.assertEqual([w['q'][0] for w in b['waypoints']],[w['q'][0] for w in r['waypoints']]);self.assertEqual(b['waypoints'][0],r['waypoints'][0]);self.assertEqual(b['waypoints'][-1],r['waypoints'][-1]);self.assertEqual(b['preload_reference_route'],r)
    def test_guard_rejection_preserves_complete_parent(self):
        layout,r=self.fixture()
        with patch.object(module,'segment',return_value=(False,{'reason':'self_intersection'})):
            b,report=module.transform(r,np.zeros(2),None,layout,{'finger':.5},10)
        self.assertIs(b,r);self.assertFalse(report['accepted'])
