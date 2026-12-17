import unittest
from b2d.lab.reach27.review import retained_ordered_count,predicate
class RetentionTests(unittest.TestCase):
    def test_temporary_entry_is_not_retained_delivery(self):
        events=[dict(first_stable_start=20,last_10_good=True),dict(first_stable_start=100,last_10_good=False),dict(first_stable_start=None,last_10_good=False)]
        self.assertEqual(retained_ordered_count(events),1)
    def test_order_unknown_and_complete(self):
        self.assertEqual(retained_ordered_count([dict(first_stable_start=100,last_10_good=True),dict(first_stable_start=20,last_10_good=True)]),0)
        self.assertEqual(retained_ordered_count([dict(first_stable_start=20,last_10_good=None)]),0)
        self.assertEqual(retained_ordered_count([dict(first_stable_start=t,last_10_good=True) for t in [20,100,200,300]]),4)

    def test_missing_native_evidence_cannot_refute_delivery(self):
        j=predicate(dict(metric='max_retained_ordered_stages',op='>=',value=2),dict(max_retained_ordered_stages=0,native_evidence_missing_count=1))
        self.assertEqual(j['verdict'],'unknown')

    def test_exec_owner_creation_binding_survives_old_process_start(self):
        import os,time,tempfile,psutil
        from pathlib import Path
        from b2d.lab.reach27.state import SP,live_pids,write
        with tempfile.TemporaryDirectory(dir=SP) as directory:
            p=Path(directory);created=psutil.Process(os.getpid()).create_time()
            write(p/'status.json',dict(owner_pid=os.getpid(),owner_created_at=created,started=created+600))
            self.assertIn(os.getpid(),live_pids(p))
            write(p/'status.json',dict(owner_pid=os.getpid(),owner_created_at=created-100,started=created+600))
            self.assertNotIn(os.getpid(),live_pids(p))
