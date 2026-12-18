import unittest,importlib.util
import numpy as np
from b2d.lab.core import PROJECT
p=PROJECT/'research/work/reach27/B/rep1/partner_activity_v32/partner_activity.py';s=importlib.util.spec_from_file_location('partner_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class PartnerActivityTests(unittest.TestCase):
 def sequence(self,motion=.001,handstep=.001,tracking=.005,command=.003):
  g=m.PartnerActivity()
  for t in range(6):r=g.update(t,[motion*t,0,0],[handstep*t],tracking,command)
  return g,r
 def test_active_transport_defers(self):self.assertFalse(self.sequence(motion=.008)[1]['eligible'])
 def test_openish_hand_does_not_override_arm_following_error(self):self.assertFalse(self.sequence(tracking=.08)[1]['eligible'])
 def test_still_palm_does_not_override_finger_motion(self):self.assertFalse(self.sequence(handstep=.02)[1]['eligible'])
 def test_current_plan_can_defer_even_before_measured_motion(self):self.assertFalse(self.sequence(command=.03)[1]['eligible'])
 def test_slow_partner_is_eligible_without_claiming_task_success(self):
  _,r=self.sequence();self.assertTrue(r['eligible']);self.assertFalse(r['empty_hand_certified']);self.assertFalse(r['earlier_stages_certified'])
 def test_missing_frames_break_confirmation(self):
  g,_=self.sequence();self.assertFalse(g.update(10,[0,0,0],[0],0,0)['eligible'])
