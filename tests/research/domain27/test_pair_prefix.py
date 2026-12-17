import unittest
import numpy as np
from b2d.lab.solve27.motion_audit import controlled_windows
class PhysicalEvidence(unittest.TestCase):
 def test_static_ball_near_moving_palm_not_carry(self):
  b=np.zeros((30,3));b[10:,2]=.1;p=np.zeros((30,3));p[:,0]=np.linspace(0,.1,30)
  self.assertEqual(controlled_windows(b,p),[])
 def test_measured_motion_can_support_proxy(self):
  b=np.zeros((30,3));b[:,0]=np.linspace(0,.1,30);b[1:,2]=.1;p=b+np.array([.05,0,.03]);self.assertTrue(controlled_windows(b,p))
 def test_uncertain_boundary_not_invent_probability(self):
  from b2d.lab.service import classify
  self.assertEqual(classify(0,.02),'unknown');self.assertEqual(classify(None,.02),'unknown')
