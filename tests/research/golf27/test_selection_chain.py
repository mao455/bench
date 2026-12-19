import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from b2d.lab.core import write
from b2d.lab.golf27 import selection_chain as m
class HistoryReachesChoice(unittest.TestCase):
 def test_two_unreached_batches_override_local_discrimination(self):
  with tempfile.TemporaryDirectory() as tmp:
   sp=Path(tmp);e=dict(batch='G001',complete_batch=True,arrivals=0,changed_commands=0,discrimination=dict(value=True,next_method='local_retry'),handoff=dict(value=None))
   write(sp/'auto_history/G001.json',dict(mechanism='same',entry=e))
   with patch.object(m,'SP',sp):d=m.decision(dict(e,batch='G002'),'same')
   self.assertEqual(m.next_action(d,e['discrimination']),'repair_upstream_entry_before_retrial')
 def test_local_negative_does_not_hide_required_mechanism_backtrack(self):
  self.assertEqual(m.next_action(dict(research_action='backtrack_mechanism'),dict(next_method='same_local_family')),'rebuild_common_mechanism')
if __name__=='__main__':unittest.main()
