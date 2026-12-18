import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab.reach27 import state as s
from b2d.lab.reach27.disposition import cancel_reserved
class DispositionTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.sp=self.root/'study';self.sp.mkdir();(self.sp/'cards').mkdir();self.lab=self.root/'lab';(self.lab/'runs').mkdir(parents=True);self.c=dict(id='T1',run_id='test_run',episodes=[1800],steps=1190,allocated_episodes=1,allocated_steps=1190);s.write(self.sp/'cards/T1.json',self.c);s.append(self.sp/'experiments.jsonl',self.c);self.patches=[patch.object(s,'SP',self.sp),patch.object(s,'LAB',self.lab),patch.object(s,'verify_tools',return_value={}),patch.object(s,'register'),patch.object(s,'render'),patch.object(s,'reserve',side_effect=AssertionError('cancel must not reserve/refund'))]
  for p in self.patches:p.start()
 def tearDown(self):
  for p in reversed(self.patches):p.stop()
  self.temp.cleanup()
 def test_cancel_keeps_allocation_and_cannot_be_resumed(self):
  before=(self.sp/'experiments.jsonl').read_bytes();r=cancel_reserved('T1','confirmed measured collision in child, returning upstream');self.assertTrue(r['allocation_retained']);self.assertEqual((self.sp/'experiments.jsonl').read_bytes(),before);self.assertEqual(s.unfinished(),[])
 def test_repeated_cancellation_is_idempotent(self):
  cancel_reserved('T1','counterexample');r=cancel_reserved('T1','counterexample');self.assertTrue(r['already_recorded']);self.assertEqual(len(s.lines(self.sp/'dispositions.jsonl')),1)
 def test_started_card_cannot_be_canceled(self):
  (self.lab/'runs/test_run').mkdir()
  with self.assertRaises(s.LabError):cancel_reserved('T1','counterexample')
 def test_completed_card_cannot_be_canceled(self):
  s.append(self.sp/'results.jsonl',dict(card_id='T1'))
  with self.assertRaises(s.LabError):cancel_reserved('T1','counterexample')

 def test_explicit_run_cannot_execute_canceled_card(self):
  from b2d.lab.reach27 import runner
  cancel_reserved("T1","counterexample")
  with patch.object(runner,"SP",self.sp),patch.object(runner,"card",return_value=self.c):
   with self.assertRaises(s.LabError):runner.execute("T1")
