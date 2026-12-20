import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import LabError
from b2d.lab.golf27.stop_policy import constrain, admit_batch
from b2d.lab.golf27 import auto, current, review
from b2d.lab.core import append, write


class Stops(unittest.TestCase):
    def test_registration_and_dispatch_share_earliest_deadline(self):
        original=dict(authorization_id='fixture',deadline=6000,clock_started_at=100,per_run_seconds=1800)
        stop=dict(authorization_id='fixture',simulation_dispatch_deadline_epoch=4000)
        with patch('b2d.lab.golf27.stop_policy.time.time',return_value=1000):
            result=admit_batch(original,2,stop)
            self.assertEqual(result['deadline'],4000);self.assertEqual(result['per_run_seconds'],900)
            self.assertEqual(result['clock_started_at'],100)
            with self.assertRaises(LabError):admit_batch(original,4,stop)
        with self.assertRaises(LabError):constrain(original,dict(stop,authorization_id='foreign'))

    def test_expired_never_dispatches(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            card=dict(id='G001',run_id='never_started')
            with patch.object(auto,'authorization'),patch.object(auto,'SP',root),patch.object(review,'SP',root),patch.object(auto,'LAB',root),patch.object(auto,'mark'),patch.object(auto,'budget',return_value={}),patch.object(auto,'constrain',return_value=dict(remaining_wall_s=0,per_run_seconds=900)),patch.object(auto,'worker_free',return_value=True),patch.object(auto,'live_pids',return_value=[]),patch.object(auto,'lines',side_effect=[[card],[]]),patch('b2d.lab.golf27.runner.execute') as execute:
                auto.resume()
            execute.assert_not_called()

    def test_current_needs_no_authorization_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            with patch.object(current,'PROJECT',root):result=current.update(root=root/'empty')
            self.assertEqual(result['allocated'],0);self.assertEqual(list(root.iterdir()),[])

    def test_settled_unknown_terminal_keeps_its_unknown_denominator(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for identifier,status in (('complete','complete'),('unknown','truncated'),('native_unknown','complete')):
                append(root/'study/experiments.jsonl',dict(id=identifier,run_id=identifier))
                known=False if identifier!='native_unknown' else None
                append(root/'study/results.jsonl',dict(card_id=identifier,native=known,strict=known,Jfull='pass'))
                write(root/'study/records'/f'golf27_{identifier}.json',dict(status=status,joint_event_success=known,joint60='pass' if identifier=='complete' else 'unknown'))
            with patch.object(current,'PROJECT',root),patch.object(current,'LAB',root/'lab'):
                result=current.update(root=root/'study')
            metric=next(row for row in result['metrics'] if row['metric']=='native')
            self.assertEqual((result['settled'],result['physical_complete']),(3,2))
            self.assertEqual((metric['failed'],metric['unknown'],metric['known']),(1,2,1))
            second=next(row for row in result['metrics'] if row['metric']=='compliant_second')
            self.assertEqual((second['failed'],second['unknown']),(1,2))
            self.assertEqual(result['settlement_categories'],dict(task_failure=1,interrupted_without_terminal=1,native_score_unknown=1))
