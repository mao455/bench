import unittest
from b2d.lab.attempt27.acquisition import AcquisitionRecovery
class AcquisitionTests(unittest.TestCase):
 def test_established_or_fresh_tracks_never_reanchor(self):
  a=AcquisitionRecovery()
  for mode,now in [('descend',100),('close',100),('observe',5)]:
   p,r=a.step(mode,now,1,[0,0,0],1000,{'center':[1,0,0]});self.assertIsNone(p);self.assertFalse(r['eligible'])
 def test_missing_discontinuous_and_conflicting_observations_do_not_accumulate(self):
  a=AcquisitionRecovery()
  for t,c in [(12,[1,0,0]),(13,None),(14,[1,0,0]),(16,[1,0,0]),(17,[2,0,0]),(18,[1,0,0])]:
   p,r=a.step('observe',t,1,[0,0,0],1000,None if c is None else {'center':c});self.assertIsNone(p)
 def test_consistent_current_replacement_and_bounded_cost(self):
  a=AcquisitionRecovery()
  for t in [12,13]:self.assertIsNone(a.step('observe',t,1,[0,0,0],1000,{'center':[1,0,0]})[0])
  p,r=a.step('observe',14,1,[0,0,0],1000,{'center':[1.005,0,0]});self.assertIsNotNone(p);self.assertTrue(r['changed'])
  a.replacements=2;self.assertFalse(a.needed('observe',100,1,[0,0,0],1000));a.replacements=0;self.assertFalse(a.needed('observe',100,1,[0,0,0],359))
 def test_same_old_location_is_not_a_new_reason_to_retry(self):
  a=AcquisitionRecovery()
  for t in [12,13,14]:p,r=a.step('observe',t,1,[0,0,0],1000,{'center':[.001,0,0]})
  self.assertIsNone(p);self.assertEqual(r['decision'],'same_hypothesis_no_replacement')
if __name__=='__main__':unittest.main()
