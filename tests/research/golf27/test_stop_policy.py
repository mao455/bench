import unittest
from unittest.mock import patch
from b2d.lab.core import LabError
from b2d.lab.golf27.stop_policy import constrain,admit_batch


class TighterStop(unittest.TestCase):
    def test_does_not_restart_or_extend_original_clock(self):
        old=dict(authorization_id='test',deadline=6000,clock_started_at=100,per_run_seconds=1800)
        record=dict(authorization_id='test',simulation_dispatch_deadline_epoch=4000)
        with patch('b2d.lab.golf27.stop_policy.time.time',return_value=1000):
            new=admit_batch(old,2,record)
            self.assertEqual(new['clock_started_at'],100);self.assertEqual(new['deadline'],4000);self.assertEqual(new['per_run_seconds'],900);self.assertEqual(old['deadline'],6000)
            with self.assertRaises(LabError):admit_batch(old,4,record)
    def test_expired_or_wrong_authorization_cannot_dispatch(self):
        old=dict(authorization_id='test',deadline=6000,per_run_seconds=1800)
        with self.assertRaises(LabError):constrain(old,dict(authorization_id='other',simulation_dispatch_deadline_epoch=9000))
        with patch('b2d.lab.golf27.stop_policy.time.time',return_value=7000):
            with self.assertRaises(LabError):admit_batch(old,1,dict(authorization_id='test',simulation_dispatch_deadline_epoch=9000))
