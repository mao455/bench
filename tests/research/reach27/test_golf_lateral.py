import unittest,importlib.util
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/golf_lateral_v30/lateral_control.py';s=importlib.util.spec_from_file_location('lateral_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class GolfLateralTests(unittest.TestCase):
 def test_offset_is_bounded_and_missing_observation_decays_continuously(self):
  q=np.zeros(2)
  for _ in range(30):
   prev=q.copy();q=m.slew_offset(q,[1.,1.]);self.assertLessEqual(np.linalg.norm(q-prev),.00300001);self.assertLessEqual(np.linalg.norm(q),.04000001)
  for _ in range(20):
   prev=q.copy();q=m.slew_offset(q,[0.,0.]);self.assertLessEqual(np.linalg.norm(q-prev),.00300001)
  self.assertLess(np.linalg.norm(q),1e-10)
 def test_brake_cannot_silently_change_fingers_or_other_arm(self):
  layout=SimpleNamespace(names=['finger','right','left'],groups={'right_arm':['right']});parent=np.array([.7,.2,.1])
  for checked in (np.array([.8,.22,.1]),np.array([.7,.22,.11]),None):
   got,ok=m.preserve_parent_other_joints(layout,parent,checked);self.assertFalse(ok);np.testing.assert_array_equal(got,parent)
 def test_checked_arm_only_change_is_retained(self):
  layout=SimpleNamespace(names=['finger','right','left'],groups={'right_arm':['right']});parent=np.array([.7,.2,.1]);checked=np.array([.7,.22,.1]);got,ok=m.preserve_parent_other_joints(layout,parent,checked);self.assertTrue(ok);np.testing.assert_array_equal(got,checked)
