import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import write,append
from b2d.lab.golf27 import current_v2 as m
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
if __name__=='__main__':unittest.main()
