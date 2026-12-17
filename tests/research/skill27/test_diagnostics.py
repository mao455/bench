import unittest,numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.skill27.diagnostics import sphere_centers,R,T
class Centers(unittest.TestCase):
 def test_rotated_offset_before_full_base_conversion(self):
  rot=Rotation.from_euler('xyz',[.2,-.3,1.1]);origin=np.array([.2,-.1,.8]);offset=np.array([0,.0466254,0]);pose=np.r_[origin,rot.as_quat()][None,:]
  expected=R.T@(origin+rot.apply(offset)-T)
  np.testing.assert_allclose(sphere_centers(pose,offset)[0],expected,atol=1e-12)
  self.assertGreater(np.linalg.norm(sphere_centers(pose,offset)[0]-R.T@(origin-T)),.04)
class CaptureWindow(unittest.TestCase):
 def test_retry_before_closure_is_not_capture_failure(self):
  from b2d.lab.skill27.diagnostics import capture_window
  tr=[{'tick':50,'next_mode':'retry_open'},{'tick':90,'next_mode':'close'},{'tick':150,'next_mode':'retry_open'}]
  self.assertEqual(capture_window(tr,400),(90,150))
 def test_no_closure_is_unreached(self):
  from b2d.lab.skill27.diagnostics import capture_window
  self.assertEqual(capture_window([{'tick':50,'next_mode':'retry_open'}],400),(None,None))
if __name__=='__main__':unittest.main()
