import importlib.util,sys,unittest
from unittest.mock import patch
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/tennis_identity_v18';sys.path.insert(0,str(p));spec=importlib.util.spec_from_file_location('identity_controller',p/'controller.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class TennisIdentityTest(unittest.TestCase):
 def policy(self):
  p=object.__new__(m.Policy);p.owned=False;p.tennis_C=np.array([1.,0,0]);p.robot=None;p.calibration={};p.events=[];p.event=lambda event,**kw:p.events.append((event,kw));return p
 def test_distant_memory_does_not_veto_current_approach(self):
  p=self.policy();anchor=np.array([0.,0,0]);d={'center':np.array([.02,0,0])}
  with patch.object(m,'multiview',return_value=d) as detect:r=p.locate(None,{},anchor)
  np.testing.assert_array_equal(detect.call_args.args[-1],anchor);np.testing.assert_array_equal(r['center'],d['center']);np.testing.assert_array_equal(p.tennis_C,d['center'])
 def test_no_current_action_region_no_early_identity(self):
  p=self.policy()
  with patch.object(m,'multiview') as detect:self.assertIsNone(p.locate(None,{}));detect.assert_not_called()
 def test_held_history_is_retained(self):
  p=self.policy();p.owned=True;previous=p.tennis_C.copy();d={'center':previous.copy()}
  with patch.object(m,'multiview',return_value=d) as detect:p.locate(None,{},np.zeros(3))
  np.testing.assert_array_equal(detect.call_args.args[-1],previous)
 def test_far_new_proposal_is_unknown(self):
  p=self.policy()
  with patch.object(m,'multiview',return_value={'center':np.ones(3)}):self.assertIsNone(p.locate(None,{},np.zeros(3)))
  self.assertEqual(p.events[-1][1]['condition'],'boundary_uncertain')
