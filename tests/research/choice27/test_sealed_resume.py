import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab.choice27 import state
from b2d.lab.core import write
class SealedResumeTests(unittest.TestCase):
 def test_closed_round_never_proposes_a_new_allocation(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);write(p/'FINAL_RECEIPT.json',{'reason':'original budget cannot cover a new Full run'})
   with patch.object(state,'SP',p),patch.object(state,'unfinished',return_value=[]),patch.object(state,'budget',return_value={'remaining_wall_s':100}):
    r=state.next_action();self.assertEqual(r['action'],'stop');self.assertFalse(r['clock_reset']);self.assertEqual(r['budget']['remaining_wall_s'],100)
