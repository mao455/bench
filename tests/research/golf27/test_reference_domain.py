import importlib.util,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1/reference_domain.py';s=importlib.util.spec_from_file_location('tested_reference',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class ReferenceDomain(unittest.TestCase):
 def test_actual_entry_not_fixed_clock_and_other_joints_unchanged(self):
  l=SimpleNamespace(names=['arm','right_finger1_joint2'],lower=np.array([-2.,-.1576]),upper=np.array([2.,.9312]));q=np.array([.3,-.15]);last=q.copy();nom=np.array([.32,-.15759])
  a,r=m.proposal(l,q,last,nom,q,False);np.testing.assert_array_equal(a,nom)
  b,r=m.proposal(l,q,last,nom,q,True);self.assertGreater(b[1],nom[1]+.03);self.assertEqual(b[0],nom[0]);self.assertLessEqual(max(abs(b-last)),.08)
 def test_missing_history_abstains_and_velocity_increases_reserve(self):
  l=SimpleNamespace(names=['right_finger1_joint2'],lower=np.array([0.]),upper=np.array([1.]));a,r=m.proposal(l,[.02],[.01],np.array([.00001]),None,True);self.assertEqual(r['domain'],'unknown');self.assertFalse(r['changed'])
  _,slow=m.proposal(l,[.02],[.01],np.array([.00001]),np.array([.02]),True);_,fast=m.proposal(l,[.02],[.01],np.array([.00001]),np.array([.04]),True);self.assertGreater(fast['reference_reserve_rad'],slow['reference_reserve_rad'])
