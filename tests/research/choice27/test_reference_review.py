import unittest
import numpy as np
from b2d.lab.choice27.reference_review import summarize_motion
class ReferenceReviewTests(unittest.TestCase):
 def test_inherited_motion_not_new_reference_success(self):
  p=np.zeros((20,3));a=np.zeros((20,2));q=a.copy()
  r=summarize_motion(p,a,q,np.array([-1,-1]),np.array([1,1]),2,[0,0,.03],19)
  self.assertTrue(r['A_stall_prediction_met']);self.assertFalse(r['B_motion_prediction_met'])
 def test_motion_after_handoff_not_attributed(self):
  p=np.zeros((20,3));p[:,2]=np.arange(20)*.001;a=np.zeros((20,2))
  r=summarize_motion(p,a,a,np.array([-1,-1]),np.array([1,1]),2,[0,0,.03],8)
  self.assertGreater(r['palm_progress_mm'],5);self.assertFalse(r['B_motion_prediction_met'])
 def test_joint_anomaly_disqualifies_motion_prediction(self):
  p=np.zeros((20,3));p[:,2]=np.arange(20)*.001;a=np.zeros((20,2));q=a.copy();q[6,0]=2
  r=summarize_motion(p,a,q,np.array([-1,-1]),np.array([1,1]),2,[0,0,.03],19)
  self.assertFalse(r['B_motion_prediction_met']);self.assertEqual(r['joint_max_excess_rad'],1.)
if __name__=='__main__':unittest.main()
