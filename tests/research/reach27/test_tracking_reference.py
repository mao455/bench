import importlib.util,unittest
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/measured_reference_v27/tracking_guard.py';s=importlib.util.spec_from_file_location('tracking_reference_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Geometry:
 def __init__(self,fn):self.fn=fn
 def check(self,q):return {'intersections':[['x','y']] if self.fn(q) else []}
class TrackingReferenceTests(unittest.TestCase):
 def setUp(self):self.layout=SimpleNamespace(names=['r','finger','l'],groups={'right_arm':['r'],'left_arm':['l']})
 def test_far_target_brakes_continuously_and_preserves_grasp(self):
  q=np.array([0.,.1,0.]);last=np.array([.5,.7,-.5]);nominal=last+np.array([.04,.08,-.04]);target,ids=m.arm_reference(self.layout,q,last,nominal);np.testing.assert_allclose(target,[.46,.78,-.46]);self.assertLessEqual(np.max(abs(target[ids]-last[ids])),.0400001)
 def test_tracking_band_keeps_matched_original(self):
  q=np.zeros(3);last=np.array([.02,.4,-.02]);a=np.array([.06,.48,-.06]);b,r=m.select(self.layout,Geometry(lambda q:False),q,last,a);np.testing.assert_array_equal(a,b);self.assertFalse(r['proposal_changed'])
 def test_interior_collision_is_rejected_despite_clear_half_and_endpoint(self):
  q=np.array([0.,0.,0.]);target=np.array([.08,0.,0.]);valid,pairs,n=m.checked(Geometry(lambda q:.051<q['r']<.071),self.layout.names,q,target);self.assertFalse(valid);self.assertGreaterEqual(n,5)
 def test_checked_brake_replaces_rejected_reference(self):
  q=np.zeros(3);last=np.array([.01,.6,0.]);nominal=np.array([.05,.68,0.]);a,r=m.select(self.layout,Geometry(lambda q:q['r']>.03),q,last,nominal);self.assertEqual(r['selected'],'checked_arm_brake');np.testing.assert_allclose(a,[0.,.6,0.])
 def test_no_path_does_not_claim_valid_stop(self):
  q=np.zeros(3);a,r=m.select(self.layout,Geometry(lambda q:True),q,q,q);self.assertIsNone(a);self.assertIsNone(r['selected'])
