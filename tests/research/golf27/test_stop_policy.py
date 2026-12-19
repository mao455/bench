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


class RecoveryAfterDeadline(unittest.TestCase):
    def test_stopped_registered_run_is_harvested_without_redispatch(self):
        import tempfile
        from pathlib import Path
        from b2d.lab.golf27 import auto_v3 as m
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'batches').mkdir();(root/'runs'/'r').mkdir(parents=True)
            card=dict(id='G044',run_id='r',batch='G012')
            with patch.object(m,'SP',root),patch.object(m,'LAB',root),patch.object(m,'update'),patch.object(m,'mark'),patch.object(m,'budget',return_value={}),patch.object(m,'constrain',return_value=dict(remaining_wall_s=-1,per_run_seconds=900)),patch.object(m,'worker_free',return_value=True),patch.object(m,'live_pids',return_value=[]),patch.object(m,'lines',side_effect=[[card],[],[card],[dict(card_id='G044')]]),patch('b2d.lab.golf27.auto_review_v2.harvest') as harvest,patch('b2d.lab.golf27.auto_runner_v3.execute') as execute:
                m.resume()
            harvest.assert_called_once_with('G044');execute.assert_not_called()

    def test_wait_for_worker_stops_at_effective_deadline(self):
        import tempfile
        from pathlib import Path
        from b2d.lab.golf27 import auto_v3 as m
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(m,'SP',Path(tmp)),patch.object(m,'update'),patch.object(m,'mark') as mark,patch.object(m,'lines',return_value=[]),patch.object(m,'budget',return_value={}),patch.object(m,'constrain',return_value=dict(remaining_wall_s=-1)),patch.object(m,'worker_free',return_value=False),patch.object(m.time,'sleep') as sleep:
                m.resume()
            sleep.assert_not_called()
            self.assertEqual(mark.call_args.kwargs['reason'],'deadline_waiting_for_worker')
