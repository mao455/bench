import unittest,numpy as np
from b2d.lab.solve27.motion_audit import controlled_windows
class Motion(unittest.TestCase):
 def test_stationary_raised_ball_is_not_transport(self):
  ball=np.zeros((30,3));ball[1:,2]=.1;palm=np.zeros((30,3));palm[:,0]=np.arange(30)*.0015
  self.assertEqual(controlled_windows(ball,palm),[])
 def test_shared_motion_is_only_a_proxy(self):
  palm=np.zeros((30,3));palm[:,0]=np.arange(30)*.002;ball=palm.copy();ball[1:,2]=.1
  self.assertEqual(controlled_windows(ball,palm)[0],1)
 def test_no_lift_no_transport(self):
  x=np.zeros((30,3));x[:,0]=np.arange(30)*.003;self.assertEqual(controlled_windows(x,x),[])
