import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import write,append
from b2d.lab.golf27 import current_v3 as m
class CurrentView(unittest.TestCase):
 def test_score_does_not_hide_pending_audit_or_live_driver(self):
  with tempfile.TemporaryDirectory() as tmp:
   sp=Path(tmp)/'study';sp.mkdir();(sp/'batches').mkdir();(sp/'batch_reviews').mkdir()
   append(sp/'experiments.jsonl',dict(id='G001',run_id='r1'))
   append(sp/'results.jsonl',dict(card_id='G001'))
   append(sp/'timeline.jsonl',dict(event='serial_driver_started',pid=123,time=1.))
   with patch.object(m,'SP',sp),patch.object(m,'budget',return_value={}),patch.object(m,'live_driver',return_value=True):
    s=m.snapshot();self.assertEqual(s['audit_pending'],['G001']);self.assertEqual(s['scored'],1);self.assertEqual(s['audited'],0);self.assertEqual(s['live_serial_drivers'][0]['pid'],123)
 def test_reference_failure_and_current_candidate_are_derived(self):
  with tempfile.TemporaryDirectory() as tmp:
   sp=Path(tmp);(sp/'batches').mkdir();(sp/'batch_reviews').mkdir();(sp/'records').mkdir()
   append(sp/'experiments.jsonl',dict(id='G014',run_id='r1'))
   append(sp/'results.jsonl',dict(card_id='G014'))
   write(sp/'records/golf27_G014.json',dict(status='complete',joint_event_success=False,confirmations=[200,None,None,None],joint60_data=dict(first_formal=None)))
   write(sp/'batches/G004.json',dict(plan=dict(method='capture_offset_v1',design='BAAB',candidates={'A':{'path':'frozen'}})))
   with patch.object(m,'SP',sp),patch.object(m,'budget',return_value={}):
    s=m.snapshot();self.assertEqual(s['joint_second'],0);self.assertEqual(s['current_method'],'capture_offset_v1');self.assertIn('not a task success',s['counterexamples'][0])
 def test_one_command_uses_effective_deadline_and_authorized_step_cap(self):
  with tempfile.TemporaryDirectory() as tmp:
   sp=Path(tmp);(sp/'records').mkdir()
   write(sp/'authorization.json',dict(max_policy_steps=28560))
   write(sp/'stop_before_midnight.json',dict(authorization_id='test',simulation_dispatch_deadline_epoch=4000))
   b=dict(authorization_id='test',deadline=6000,per_run_seconds=1800,max_runs=24,reserved_steps=1190)
   state=dict(budget=b,allocated=1,scored=0,audited=0,joint_second=0,activity=[],live_serial_drivers=[],audit_pending=[],recent_reviews=[],counterexamples=[],current_method='test',current_design='fixture')
   with patch.object(m,'SP',sp),patch.object(m,'snapshot',return_value=state),patch('b2d.lab.golf27.stop_policy.time.time',return_value=5000):
    result=m.update();page=(sp/'CURRENT.md').read_text()
   self.assertEqual(result['effective_budget']['deadline'],4000)
   self.assertEqual(result['stage_counts']['physical_unknown'],1)
   self.assertIn('1190/28560',page);self.assertNotIn('114240',page)
   self.assertEqual(page.count('当前可执行命令'),1);self.assertNotIn('auto_v2 resume',page)
   self.assertIn('current_v3 --publish',result['command'])
 def test_truncated_false_and_missing_records_remain_unknown(self):
  with tempfile.TemporaryDirectory() as tmp:
   sp=Path(tmp);(sp/'records').mkdir()
   for card in ('complete','truncated','missing'):
    append(sp/'experiments.jsonl',dict(id=card,run_id=card))
    append(sp/'results.jsonl',dict(card_id=card))
   write(sp/'records/golf27_complete.json',dict(status='complete',joint_event_success=True))
   write(sp/'records/golf27_truncated.json',dict(status='truncated',joint_event_success=False))
   with patch.object(m,'SP',sp),patch.object(m,'budget',return_value={}):s=m.snapshot()
   self.assertEqual(s['joint_second'],1);self.assertEqual(s['joint_second_unknown'],2)
 def test_exhausted_quota_allows_reserved_work_but_no_new_dispatch(self):
  with tempfile.TemporaryDirectory() as tmp:
   sp=Path(tmp);(sp/'records').mkdir()
   write(sp/'authorization.json',dict(max_policy_steps=28560))
   write(sp/'stop_before_midnight.json',dict(authorization_id='test',simulation_dispatch_deadline_epoch=12000))
   b=dict(authorization_id='test',deadline=12000,per_run_seconds=900,max_runs=24,reserved_steps=28560)
   state=dict(budget=b,allocated=24,scored=24,audited=24,joint_second=0,activity=[],live_serial_drivers=[],audit_pending=[],recent_reviews=[],counterexamples=[],current_method='test',current_design='fixture')
   with patch.object(m,'SP',sp),patch.object(m,'snapshot',return_value=state),patch('b2d.lab.golf27.stop_policy.time.time',return_value=1000):
    result=m.update();self.assertIn('current_v3 --publish',result['command'])
    self.assertIn('分配额度已耗尽',(sp/'CURRENT.md').read_text())
    state['activity']=[dict(card='G024',state='reserved')]
    result=m.update();self.assertIn('auto resume',result['command'])
if __name__=='__main__':unittest.main()
