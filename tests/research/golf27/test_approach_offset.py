import importlib.util,unittest,sys
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT
path=PROJECT/'research/work/golf27/B/rep1/capture_offset_v1/approach_offset.py';spec=importlib.util.spec_from_file_location('tested_offset',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class OffsetContract(unittest.TestCase):
 def fixture(self):
  def pose(q):
   x=np.eye(4);x[2,3]=q['right_arm_z'];return x
  layout=SimpleNamespace(names=['right_arm_z','right_finger1_joint2','left_arm_x'],groups={'right_arm':['right_arm_z']},lower=np.array([-2.,-.1576,-2.]),upper=np.array([2.,.9312,2.]))
  p=SimpleNamespace(layout=layout,last_target=np.array([0.,.1,.4]),robot=SimpleNamespace(pose=pose),routes=SimpleNamespace(geometry=None));return p,SimpleNamespace(q=p.last_target.copy()),p.last_target.copy()
 def test_changes_only_right_arm_with_slew_and_correct_displacement(self):
  p,o,parent=self.fixture()
  with patch.dict(sys.modules,{'tracking_guard':SimpleNamespace(checked=lambda *x:(True,[],3))}):out,r=m.propose(p,o,parent,.012)
  self.assertTrue(r['accepted']);self.assertAlmostEqual(out[0],.012,places=4);np.testing.assert_array_equal(out[1:],parent[1:]);self.assertLessEqual(abs(out[0]-p.last_target[0]),.04)
 def test_rejected_path_returns_exact_checked_parent(self):
  p,o,parent=self.fixture()
  with patch.dict(sys.modules,{'tracking_guard':SimpleNamespace(checked=lambda *x:(False,[['test_collision']],3))}):out,r=m.propose(p,o,parent,.012)
  self.assertFalse(r['accepted']);np.testing.assert_array_equal(out,parent)
 def test_bypass_is_identical(self):
  p,o,parent=self.fixture()
  with patch.dict(sys.modules,{'tracking_guard':SimpleNamespace(checked=lambda *x:(True,[],3))}):out,r=m.propose(p,o,parent,0.)
  np.testing.assert_array_equal(out,parent)
