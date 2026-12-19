import unittest,numpy as np
from b2d.lab.golf27.progress_scan import scan_arrays
class PhysicalProgress(unittest.TestCase):
 def test_arm_can_move_while_object_approach_is_stalled(self):
  c=np.zeros((150,2,3));g=np.ones((150,2,2));g[:,1,0]=.09
  out=scan_arrays(c,g,[10,None]);self.assertTrue(out);self.assertEqual(out[0]['object_index'],1);self.assertEqual(out[0]['first_detectable_tick'],50);self.assertTrue(out[0]['proxy_only'])
 def test_not_reached_and_real_progress_are_distinct(self):
  c=np.zeros((150,2,3));g=np.ones((150,2,2));g[:,1,0]=.09
  self.assertFalse(scan_arrays(c,g,[None,None]));c[:,1,0]=np.arange(150)*.002;self.assertFalse(scan_arrays(c,g,[10,None]))
 def test_clear_approach_is_not_a_stall(self):
  c=np.zeros((150,1,3));g=np.ones((150,1,2));g[:,0,0]=.5-np.arange(150)*.003;self.assertFalse(scan_arrays(c,g,[None]))
if __name__=='__main__':unittest.main()
