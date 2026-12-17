import unittest,numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.skill27.diagnostics import sphere_centers,R,T
class Centers(unittest.TestCase):
 def test_rotated_offset_before_full_base_conversion(self):
  rot=Rotation.from_euler('xyz',[.2,-.3,1.1]);origin=np.array([.2,-.1,.8]);offset=np.array([0,.0466254,0]);pose=np.r_[origin,rot.as_quat()][None,:]
  expected=R.T@(origin+rot.apply(offset)-T)
  np.testing.assert_allclose(sphere_centers(pose,offset)[0],expected,atol=1e-12)
  self.assertGreater(np.linalg.norm(sphere_centers(pose,offset)[0]-R.T@(origin-T)),.04)
if __name__=='__main__':unittest.main()
