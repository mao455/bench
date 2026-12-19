import importlib.util,sys
from pathlib import Path
import unittest
import numpy as np
from scipy.spatial.transform import Rotation
root=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1';sys.path.insert(0,str(root/'mesh_capture_v1'));p=root/'mesh_support_envelope_v1/upper_arm_support.py';s=importlib.util.spec_from_file_location('upper_support_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class CylinderBound(unittest.TestCase):
    def test_bound_encloses_samples_under_arbitrary_rotation(self):
        random=np.random.default_rng(2026)
        for _ in range(100):
            R=Rotation.random(random_state=random).as_matrix();axis=R[:,2];radius=.061;low=.10;high=.16;z=.089159;angles=np.linspace(0,2*np.pi,100);points=np.array([[radius*np.cos(t),radius*np.sin(t),a] for a in [low,high] for t in angles])@R.T;lower=m.cylinder_lower_z(z,axis[2],low,high,radius);self.assertLessEqual(lower,float((points[:,2]+z).min())+1e-12)
    def test_invariance_guard_rejects_a_moving_housing_origin(self):
        import trimesh
        model=m.UpperArmSupport.__new__(m.UpperArmSupport);model.link='upper_arm_link';model.axis=np.array([0.,0.,1.]);model.origin_z=.1;model.axis_z=0.;model.radius=.02;model.axial_min=0.;model.axial_max=.1;model.remaining=trimesh.creation.box([.01,.01,.01]);P=np.eye(4);P[:3,:3]=Rotation.from_euler('y',np.pi/2).as_matrix();P[2,3]=.1
        self.assertTrue(model.evaluate({'upper_arm_link':P},-1)['nominal_housing_clear']);P[2,3]=.12
        self.assertFalse(model.evaluate({'upper_arm_link':P},-1)['nominal_housing_clear'])
if __name__=='__main__':unittest.main()
