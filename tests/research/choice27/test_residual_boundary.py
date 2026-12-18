import unittest
from b2d.lab.choice27.residual_boundary import ResidualWatch
class ResidualTests(unittest.TestCase):
 def test_uncommanded_error_and_pending_descent_warn(self):
  w=ResidualWatch();w.update(0,['right_finger2_joint4'],[.04],[.04],[0,0,.14],[0,0,.14]);r=w.update(1,['right_finger2_joint4'],[0.],[.04],[0,0,.14],[0,0,.135]);self.assertTrue(r['eligible']);self.assertEqual(r['input_cutoff_tick'],1)
 def test_command_step_does_not_count_as_unexpected(self):
  w=ResidualWatch();w.update(0,['right_finger2_joint4'],[0.],[0.],[0,0,.14],[0,0,.14]);self.assertFalse(w.update(1,['right_finger2_joint4'],[0.],[.1],[0,0,.14],[0,0,.135])['eligible'])
 def test_no_descent_or_missing_history_remains_unknown(self):
  w=ResidualWatch();self.assertFalse(w.update(0,['right_finger2_joint4'],[0.],[.1],[0,0,.14],[0,0,.14])['eligible']);self.assertFalse(w.update(2,['right_finger2_joint4'],[-.1],[.1],[0,0,.14],[0,0,.135])['eligible'])
if __name__=='__main__':unittest.main()
