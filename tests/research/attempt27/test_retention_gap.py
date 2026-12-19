import unittest
from b2d.lab.attempt27.retention_scan import stage_events
class RetentionGapTest(unittest.TestCase):
 def test_stability_failure_is_not_spatial_loss(self):
  e=stage_events([dict(first_stable_start=5,last_10_good=False,exits=[])],100,'fail')[0];self.assertTrue(e['terminal_nonspatial_condition_failed_without_exit']);self.assertIs(e['physical_ball_lost_at_end'],False);self.assertEqual(e['failure_tick_interval'],[90,99])
 def test_exit_does_not_establish_final_outside(self):
  e=stage_events([dict(first_stable_start=5,last_10_good=False,exits=[30])],100,'fail')[0];self.assertEqual(e['physical_ball_lost_at_end'],'unknown')
 def test_never_delivered_not_a_retention_gap(self):self.assertEqual(stage_events([dict(first_stable_start=None,last_10_good=False,exits=[])],100,'fail'),[])
 def test_recovered_or_unknown_not_counted_as_failed_end(self):
  self.assertEqual(stage_events([dict(first_stable_start=5,last_10_good=True,exits=[30]),dict(first_stable_start=5,last_10_good=None,exits=[])],100,'unknown'),[])
 def test_censored_confirmation_not_known_delivery_failure(self):
  e=stage_events([dict(first_stable_start=5,last_10_good=False,exits=[])],100,'unknown')[0];self.assertFalse(e['lost_delivery'])
if __name__=='__main__':unittest.main()
