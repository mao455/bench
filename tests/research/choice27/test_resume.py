"""Real recovery dispatch on isolated ledgers; no duplicate simulation or reservation."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import append,write,sha
from b2d.lab.choice27 import state,runner,review
class ResumeTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.sp=self.root/'study';self.lab=self.root/'lab';self.sp.mkdir();self.lab.mkdir();self.patches=[patch.object(x,'SP',self.sp) for x in [state,runner,review]]+[patch.object(x,'LAB',self.lab) for x in [state,runner,review]]
  for p in self.patches:p.start()
  write(self.sp/'selections/batch.json',{'order':['first','second']})
  self.cards=[]
  for cid in ['first','second']:
   c=dict(id=cid,selection='batch',run_id=cid,selection_sha256=sha(self.sp/'selections/batch.json'),prediction_sources={});self.cards.append(c);write(self.sp/'cards'/f'{cid}.json',c);append(self.sp/'experiments.jsonl',c)
 def tearDown(self):
  for p in reversed(self.patches):p.stop()
  self.tmp.cleanup()
 def test_half_batch_keeps_counterpart(self):
  append(self.sp/'results.jsonl',dict(card_id='first',run_id='first'))
  with patch.object(state,'live_pids',return_value=[]):self.assertEqual(state.next_action(),dict(action='run',card='second'))
 def test_interrupted_run_routes_to_harvest_and_never_relaunches(self):
  run=self.lab/'runs/first';run.mkdir(parents=True);write(run/'status.json',{'state':'failed'})
  with patch.object(runner,'live_pids',return_value=[]),patch.object(review,'harvest',return_value={'missing_trajectory':'unknown'}) as collect,patch.object(runner,'reserve') as reserve,patch.object(runner.subprocess,'Popen') as popen:
   self.assertEqual(runner.execute('first'),{'missing_trajectory':'unknown'});collect.assert_called_once_with('first');reserve.assert_not_called();popen.assert_not_called()
 def test_completed_run_idempotent(self):
  append(self.sp/'results.jsonl',dict(card_id='first',run_id='first'))
  with patch.object(runner.subprocess,'Popen') as popen,patch.object(runner,'reserve') as reserve:
   for _ in range(2):self.assertEqual(runner.execute('first'),dict(already_finished='first'))
   popen.assert_not_called();reserve.assert_not_called()
 def test_new_evidence_changes_concrete_next_action(self):
  for c in self.cards:append(self.sp/'results.jsonl',dict(card_id=c['id'],run_id=c['id']))
  append(self.sp/'choices_after_evidence.jsonl',dict(selected_next='test_reference_origin',batch='old'))
  self.assertEqual(state.next_action()['recommendation'],'test_reference_origin')
  append(self.sp/'choices_after_evidence.jsonl',dict(selected_next='inspect_observation_before_contact',batch='new'))
  self.assertEqual(state.next_action()['recommendation'],'inspect_observation_before_contact')
if __name__=='__main__':unittest.main()
