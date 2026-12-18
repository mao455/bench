import unittest
import numpy as np
from b2d.lab.attempt27.joint_margin import interior_proposal
class MarginTests(unittest.TestCase):
 def test_named_only_and_slew(self):
  names=['left_finger1_joint2','right_arm_joint','right_finger1_joint2'];groups={'right_hand':[names[2]],'left_hand':[names[0]]}
  lo=np.array([-1.,-3.,-.2]);hi=np.array([1.,3.,.8]);last=np.array([0.,1.,0.]);nominal=np.array([-.99,1.03,-.2]);q=last.copy()
  target,report=interior_proposal(names,groups,lo,hi,q,last,nominal)
  self.assertEqual(target[1],nominal[1]);self.assertTrue(report['changed']);self.assertLessEqual(abs(target[0]-last[0]),.08+1e-12);self.assertLessEqual(abs(target[2]-last[2]),.08+1e-12)
 def test_no_change_away_from_limits(self):
  names=['r','l'];groups={'right_hand':['r'],'left_hand':['l']};nominal=np.array([.4,.6])
  target,report=interior_proposal(names,groups,[0,0],[1,1],nominal,nominal,nominal)
  np.testing.assert_array_equal(target,nominal);self.assertFalse(report['changed'])
 def test_outside_measurement_is_not_relabelled_safe(self):
  names=['r','l'];groups={'right_hand':['r'],'left_hand':['l']};q=np.array([-.1,.5]);nominal=np.array([0.,.5])
  target,report=interior_proposal(names,groups,[0,0],[1,1],q,nominal,nominal)
  self.assertEqual(report['physical_feasibility'],'unknown_under_external_contact');self.assertLess(report['joints'][0]['lower_margin_rad'],0);self.assertGreater(target[0],nominal[0])
if __name__=='__main__':unittest.main()
