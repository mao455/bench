import importlib.util,sys,unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/measured_handoff_v22';sys.path.insert(0,str(p));s=importlib.util.spec_from_file_location('measured_handoff_test',p/'handoff_base.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class MeasuredHandoffTest(unittest.TestCase):
 def setup_policy(self):
  p=object.__new__(m.Policy);p.downstream=False;p.handoff_ready=0;p.t=200;p.mode='retain';p.C=np.array([0.,0,0]);p.B=np.array([0.,0,.1]);p.last_visible=200;p.layout=SimpleNamespace(names=['right_finger1_joint1'],groups={'right_hand':['right_finger1_joint1']},initial_target=np.zeros(1));p.event=lambda *a,**kw:None;return p
 def act(self,p,hand=0):
  with patch.object(m.FirstBall,'act',return_value=np.zeros((1,1))):p.act(SimpleNamespace(q=np.array([hand])))
 def test_three_measured_readiness_confirmations_allow_early_bridge(self):
  p=self.setup_policy();self.act(p);self.assertFalse(p.downstream);self.act(p);self.assertFalse(p.downstream);self.act(p);self.assertTrue(p.downstream);self.assertLess(p.t,400)
 def test_closed_hand_blocks_handoff(self):
  p=self.setup_policy()
  for _ in range(4):self.act(p,1.)
  self.assertFalse(p.downstream)
 def test_incomplete_withdrawal_blocks_handoff(self):
  p=self.setup_policy();p.mode='withdraw'
  for _ in range(4):self.act(p)
  self.assertFalse(p.downstream)
 def test_stale_visual_observation_blocks_handoff(self):
  p=self.setup_policy();p.last_visible=100
  for _ in range(4):self.act(p)
  self.assertFalse(p.downstream)
 def test_outside_box_relation_blocks_handoff(self):
  p=self.setup_policy();p.C[0]=.3
  for _ in range(4):self.act(p)
  self.assertFalse(p.downstream)
