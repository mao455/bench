import unittest,importlib.util
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/finger_feedback_v34/finger_feedback.py';s=importlib.util.spec_from_file_location('feedback_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class FingerFeedbackTests(unittest.TestCase):
 def sequence(self,tip_step=0.,palm_step=-.002,error=.2):
  g=m.FingerFeedback()
  for t in range(6):r=g.update(t,.2+palm_step*t,.01+tip_step*t,.195+palm_step*t,error)
  return g,r
 def test_stalled_fingers_under_downward_palm_trigger_unloading(self):
  g,r=self.sequence();self.assertTrue(r['triggered']);self.assertAlmostEqual(r['goal_z_m'],.2);self.assertFalse(r['contact_certified'])
 def test_free_descent_does_not_trigger(self):self.assertFalse(self.sequence(tip_step=-.002)[1]['triggered'])
 def test_static_hold_does_not_trigger(self):self.assertFalse(self.sequence(palm_step=0)[1]['triggered'])
 def test_good_tracking_does_not_trigger(self):self.assertFalse(self.sequence(error=.04)[1]['triggered'])
 def test_missing_frame_breaks_witness(self):
  g=m.FingerFeedback()
  for t in range(5):g.update(t,.2-.002*t,.01,.19-.002*t,.2)
  self.assertFalse(g.update(6,.188,.01,.18,.2)['triggered'])
 def test_floor_persists_until_both_actual_and_reference_lift(self):
  g,r=self.sequence();self.assertTrue(g.update(6,.19,.01,.18,.01)['active']);self.assertTrue(g.update(7,.23,.05,.20,.01)['active']);self.assertFalse(g.update(8,.24,.06,.24,.01)['active'])
