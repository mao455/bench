import unittest,importlib.util
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/bilateral_feedback_v35/bilateral_selection.py';s=importlib.util.spec_from_file_location('bilateral_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class BilateralSelectionTests(unittest.TestCase):
 def test_named_both_arm_changes_allowed_without_touching_fingers(self):
  l=SimpleNamespace(names=['lf','ra','rf','la'],groups={'right_arm':['ra'],'left_arm':['la']});self.assertTrue(m.arm_only(l,np.zeros(4),np.array([0,.04,0,-.04])))
 def test_brake_that_changes_either_grasp_is_rejected(self):
  l=SimpleNamespace(names=['lf','ra','rf','la'],groups={'right_arm':['ra'],'left_arm':['la']});n=np.array([.6,0,.7,0]);self.assertFalse(m.arm_only(l,n,np.zeros(4)));self.assertFalse(m.arm_only(l,n,None))
