import unittest
from b2d.lab.golf27.command_path_scan import inspect_window

class CommandPath(unittest.TestCase):
    def rows(self):
        return [dict(tick=i,names=['arm','finger'],q=[0,.5],last_command=[0,.5],issued=[0,.5],layers=[dict(layer='proposal',command=[0,.42]),dict(layer='shape',command=[0,.5])]) for i in range(40)]
    def test_overridden_proposal_is_not_motion_or_tracking_failure(self):
        r=inspect_window(self.rows(),[0]);self.assertEqual(r['postprocessing_overrides'][0]['joint'],'finger');self.assertTrue(r['stationary_issued_arm_reference']);self.assertFalse(r['tracking_failure_signature'])
    def test_following_failure_is_distinct(self):
        rows=self.rows()
        for e in rows:e['issued'][0]=.2
        r=inspect_window(rows,[0]);self.assertTrue(r['tracking_failure_signature']);self.assertFalse(r['stationary_issued_arm_reference'])
    def test_moving_reference_is_not_stationary(self):
        rows=self.rows()
        for i,e in enumerate(rows):e['q'][0]=e['issued'][0]=i*.005
        self.assertFalse(inspect_window(rows,[0])['stationary_issued_arm_reference'])
