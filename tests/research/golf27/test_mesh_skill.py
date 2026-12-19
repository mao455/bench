import importlib.util,sys
from pathlib import Path
from types import SimpleNamespace
import unittest
import numpy as np
root=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_segment_v1';sys.path.insert(0,str(root));s=importlib.util.spec_from_file_location('mesh_skill_test',root/'mesh_skill.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class TrialLift(unittest.TestCase):
    def test_empty_hand_never_becomes_holding(self):
        w=m.LiftWitness([0,0,0]);P=np.eye(4)
        for t in range(20):P[2,3]=t*.01;held,_=w.update(t,None,P);self.assertFalse(held)
    def test_current_comotion_can_pass_after_real_rise(self):
        w=m.LiftWitness([0,0,0]);P=np.eye(4);held=False
        for t in range(5):
            P[2,3]=t*.01;held,r=w.update(t,dict(center=[0,0,t*.01],tick=t),P)
        self.assertTrue(held);self.assertGreaterEqual(r['rise_m'],.025)
    def test_stationary_object_or_stale_frame_cannot_pass(self):
        for stale in [False,True]:
            w=m.LiftWitness([0,0,0]);P=np.eye(4)
            for t in range(10):
                P[2,3]=t*.01;held,_=w.update(t,dict(center=[0,0,0],tick=t-1 if stale else t),P);self.assertFalse(held)
    def test_trial_stage_cannot_handoff_without_witness(self):
        route=dict(center=[0,0,0],box=[1,1,0],table_z_m=-1,estimated_policy_ticks=100,waypoints=[dict(name='trial_lift',q=[0.,0.]),dict(name='transport',q=[.2,0.])]);segment=m.Segment(route,0,{})
        layout=SimpleNamespace(names=['arm','finger'],groups={'right_arm':['arm'],'left_arm':[],'right_hand':['finger']},lower=np.array([-2.,-2.]),upper=np.array([2.,2.]));geometry=SimpleNamespace(check=lambda q:dict(intersections=[]),poses=lambda q:{},names=[]);p=SimpleNamespace(t=1,layout=layout,last_target=np.zeros(2),routes=SimpleNamespace(geometry=geometry),robot=SimpleNamespace(pose=lambda q:np.eye(4)));obs=SimpleNamespace(q=np.zeros(2))
        for t in range(10):p.t=t+1;_,report=segment.step(p,obs)
        self.assertEqual(segment.index,0);self.assertFalse(segment.held);self.assertEqual(report['stage'],'trial_lift')
if __name__=='__main__':unittest.main()
