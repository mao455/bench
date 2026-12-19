import unittest,numpy as np
from b2d.lab.attempt27.container_motion import detect
class ContainerMotionTest(unittest.TestCase):
 def test_pure_vertical_lift_is_not_missed(self):
  e=detect([[0,0,0],[0,0,.03]],np.repeat(np.eye(3)[None],2,axis=0));self.assertEqual(e['first_tick'],1);self.assertEqual(e['peak_horizontal_mm'],0)
 def test_pure_yaw_is_not_missed(self):
  a=.2;R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]);e=detect(np.zeros((2,3)),[np.eye(3),R]);self.assertAlmostEqual(e['peak_tilt_deg'],0);self.assertGreater(e['peak_rotation_deg'],5)
 def test_static_pose_has_no_alarm(self):self.assertIsNone(detect(np.zeros((2,3)),[np.eye(3),np.eye(3)]))
if __name__=='__main__':unittest.main()
