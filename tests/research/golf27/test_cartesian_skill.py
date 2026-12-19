import importlib.util,sys,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np

root=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_cartesian_v1'
sys.path.insert(0,str(root));spec=importlib.util.spec_from_file_location('cartesian_skill_test',root/'cartesian_skill.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class CartesianPhase(unittest.TestCase):
    def fixture(self):
        route=dict(center=[0,0,0],box=[1,1,0],table_z_m=-1,estimated_policy_ticks=300,waypoints=[dict(name='approach',q=[.2,0.],cartesian_nodes=[[.1,0.],[.2,0.]]),dict(name='trial_lift',q=[.3,0.])])
        layout=SimpleNamespace(names=['arm','finger'],groups={'right_arm':['arm'],'left_arm':[],'right_hand':['finger']},lower=np.array([-2.,-2.]),upper=np.array([2.,2.]));geometry=SimpleNamespace(check=lambda q:dict(intersections=[]),poses=lambda q:{},names=[])
        p=SimpleNamespace(t=1,layout=layout,last_target=np.zeros(2),routes=SimpleNamespace(geometry=geometry),robot=SimpleNamespace(pose=lambda q:np.eye(4)));return module.Segment(route,0,{}),p,SimpleNamespace(q=np.zeros(2))
    def test_nodes_share_one_phase_age_and_do_not_fake_holding(self):
        s,p,o=self.fixture();ages=[];nodes=[]
        for t in range(30):
            p.t=t+1;target,r=s.step(p,o);ages.append(r['stage_age']);nodes.append(r['cartesian_node']);p.last_target=target;o.q=target.copy()
        self.assertIn(1,nodes);self.assertEqual(s.index,1);self.assertFalse(s.held)
        self.assertTrue(all(abs(np.diff(np.array(ages[:5])))<=1))
    def test_tracking_stall_cannot_reset_the_original_timeout(self):
        s,p,o=self.fixture()
        for t in range(105):
            p.t=t+1;target,r=s.step(p,o);p.last_target=target
            if s.failed:break
        self.assertTrue(s.failed);self.assertLessEqual(t,100);self.assertEqual(s.index,0)
