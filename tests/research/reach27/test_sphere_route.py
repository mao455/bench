import unittest,importlib.util
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/sphere_transport_v29/sphere_route.py';s=importlib.util.spec_from_file_location('sphere_route_tests',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class SphereRouteTests(unittest.TestCase):
 def gate(self,**changes):
  args=dict(center=np.array([0.,0.,.1]),goal=np.array([0.,0.,.1]),box=np.zeros(3),radius=.035,hand_clear=True,still_ticks=3,drop_is_clear=True,arrived=True,transport_active=True);args.update(changes);return m.release_allowed(**args)
 def test_measured_sphere_at_clear_goal_can_release(self):self.assertTrue(self.gate())
 def test_solver_arrival_without_actual_sphere_cannot_release(self):self.assertFalse(self.gate(center=np.array([.08,0.,.1])))
 def test_missing_sphere_or_drop_blocked_cannot_release(self):self.assertFalse(self.gate(center=None));self.assertFalse(self.gate(drop_is_clear=False))
 def test_stillness_height_and_clearance_are_required(self):
  self.assertFalse(self.gate(still_ticks=2));self.assertFalse(self.gate(hand_clear=False));self.assertFalse(self.gate(center=np.array([0,0,.04]),goal=np.array([0,0,.04])))
 def test_blocked_transport_or_midwaypoint_cannot_release(self):self.assertFalse(self.gate(transport_active=False));self.assertFalse(self.gate(arrived=False))
