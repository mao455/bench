import importlib.util,unittest
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/approach_feasible_v21/approach_feasibility.py';s=importlib.util.spec_from_file_location('approach_plan_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Robot:
 def pose(self,q,link):
  T=np.eye(4);T[:3,3]=[q[n] for n in ('x','y','z')];return T
class Geometry:
 def __init__(self,blocked=False):self.blocked=blocked
 def check(self,q):return {'intersections':[['a','b']] if self.blocked and q['x']>.03 else []}
class ApproachPlanTest(unittest.TestCase):
 def run_plan(self,time=200,blocked=False,center=(.15,0,0)):
  l=SimpleNamespace(names=['x','y','z'],groups={'left_arm':['x','y','z']},lower=np.full(3,-2.),upper=np.full(3,2.));return m.plan(Robot(),Geometry(blocked),l,np.zeros(3),center,np.eye(3),np.zeros(3),{},time)
 def test_solver_success_with_path_collision_is_rejected(self):self.assertFalse(self.run_plan(blocked=True)['viable'])
 def test_insufficient_remaining_phase_budget_is_rejected(self):self.assertFalse(self.run_plan(time=140)['viable'])
 def test_reachable_approach_remains_transport_uncertain(self):
  r=self.run_plan();self.assertTrue(r['viable']);self.assertIn('unknown',r['transport_feasibility'])
 def test_endpoint_outside_limits_is_not_solver_success(self):self.assertFalse(self.run_plan(center=(3,0,0))['viable'])
