import unittest,importlib.util,sys
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/split_ownership_v37/split_control.py';sys.path.insert(0,str(p.parent));s=importlib.util.spec_from_file_location('split_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);sys.path.pop(0)
class Geo:
 def __init__(self,always=False):self.always=always
 def check(self,q):return {'intersections':['combined'] if self.always or q['la']+q['ra']>.12 else []}
class SplitControlTests(unittest.TestCase):
 def setUp(self):self.l=SimpleNamespace(names=['lf','ra','rf','la'],groups={'right_arm':['ra'],'right_hand':['rf'],'left_arm':['la'],'left_hand':['lf']})
 def test_named_right_ACT_and_left_skill_are_kept(self):
  np.testing.assert_array_equal(m.merge(self.l,np.array([.1,9,9,.2]),np.array([9,.3,.4,9])),[.1,.3,.4,.2])
 def test_combined_collision_is_not_hidden_by_separate_valid_proposals(self):
  last=np.zeros(4);actor=np.array([0,.08,.05,0]);skill=np.array([.05,0,0,.08]);target,r=m.combine(self.l,Geo(),last,last,skill,actor);self.assertEqual(r['selected'],'left_choice_revoked_right_ACT_continues');np.testing.assert_array_equal(target,actor)
 def test_no_checked_fallback_is_explicitly_uncertified(self):
  q=np.zeros(4);target,r=m.combine(self.l,Geo(True),q,q,q,q);self.assertTrue(r['halt']);self.assertFalse(r['retained_command_certified'])
