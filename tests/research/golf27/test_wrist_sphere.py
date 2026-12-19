import importlib.util
from pathlib import Path
import unittest
import cv2,numpy as np
p=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_capture_v1/wrist_sphere.py';s=importlib.util.spec_from_file_location('wrist_sphere_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class WristProjection(unittest.TestCase):
    def test_recover_off_axis_sphere_from_tangent_rays(self):
        K=np.array([[169.7056,0,320],[0,169.7056,240],[0,0,1.]]);D=np.array([-.0416667,.0005208,-.0000031,.0000000108]);C=np.array([.03,.08,.24]);r=.021;n=C/np.linalg.norm(C);u=np.cross(n,[1.,0,0]);u/=np.linalg.norm(u);v=np.cross(n,u);a=np.arcsin(r/np.linalg.norm(C));angles=np.linspace(0,2*np.pi,80,endpoint=False);rays=np.cos(a)*n+np.sin(a)*(np.cos(angles)[:,None]*u+np.sin(angles)[:,None]*v);normalized=(rays[:,:2]/rays[:,2,None]).reshape(-1,1,2);pixels=cv2.fisheye.distortPoints(normalized,K,D);fit=m.sphere_from_contour(pixels,K,D,r);np.testing.assert_allclose(fit['center_camera_m'],C,atol=1e-8);self.assertLess(fit['angular_residual_rad'],1e-9)
    def test_short_contour_is_unknown(self):
        self.assertIsNone(m.sphere_from_contour(np.zeros((4,2)),np.eye(3),np.zeros(4),.021))
if __name__=='__main__':unittest.main()
