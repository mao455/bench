import unittest
from b2d.lab.golf27.preload_audit import observed_outcome

class DirectPreloadOutcome(unittest.TestCase):
    def row(self):
        return dict(joint_second=False,direct_preload=True,trial=dict(object_max_rise_m=0),trial_compliant_from_initial=True,first_formal_step=None,first_command_tick=100,early_extra_motion=True,physical_signature='palm_lift_without_object_lift')
    def test_common_takeover_without_preload_cannot_refute_closure(self):
        r=self.row();r['direct_preload']=False;self.assertIsNone(observed_outcome([r]))
    def test_earlier_fault_does_not_become_preload_failure(self):
        r=self.row();r.update(first_formal_step=250,early_extra_motion=None,physical_signature='trial_lift_motion_insufficient_or_unknown');self.assertIsNone(observed_outcome([r]))
    def test_later_fault_does_not_erase_compliant_local_lift(self):
        r=self.row();r.update(first_formal_step=900,trial=dict(object_max_rise_m=.04),joint60='fail');self.assertEqual(observed_outcome([r]),'compliant_ball_lift')
    def test_verified_early_extra_motion_and_empty_lift_change_choice(self):
        r=self.row();self.assertEqual(observed_outcome([r]),'early_extra_motion_empty_lift');r['early_extra_motion']=None;self.assertIsNone(observed_outcome([r]))
