import unittest
import numpy as np
from b2d.lab.choice27.reference_watch import ReferenceWatch
class WatchTests(unittest.TestCase):
 def test_stall_can_change_action(self):
  w=ReferenceWatch()
  for t in range(6):r=w.update(t,[0,0,0],[0,0,-.005],[0,0,-.025],'align')
  self.assertTrue(r['eligible']);self.assertEqual(r['input_cutoff_tick'],5)
 def test_moving_hand_not_stall(self):
  w=ReferenceWatch()
  for t in range(6):r=w.update(t,[0,0,-t*.003],[0,0,-t*.003-.005],[0,0,-.05],'descend')
  self.assertFalse(r['eligible'])
 def test_no_lookahead_and_phase_history_reset(self):
  a=ReferenceWatch();b=ReferenceWatch();prefix=[]
  for t in range(6):prefix.append(a.update(t,[0,0,0],[0,0,-.005],[0,0,-.025],'align'))
  for t in range(6):self.assertEqual(prefix[t],b.update(t,[0,0,0],[0,0,-.005],[0,0,-.025],'align'))
  # Future data is appended only after frozen predictions; it cannot alter them.
  saved=[r.copy() for r in prefix]
  a.update(6,[99,99,99],[1,1,1],[2,2,2],'descend');self.assertEqual(prefix,saved)
  self.assertFalse(b.update(6,[0,0,0],[0,0,-.005],[0,0,-.025],'close')['eligible'])
if __name__=='__main__':unittest.main()
