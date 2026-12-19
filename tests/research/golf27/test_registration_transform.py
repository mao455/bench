import importlib.util
import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT

spec=importlib.util.spec_from_file_location('sphere_registration',PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1/registration_transform.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class RegistrationTransform(unittest.TestCase):
    def test_rotation_keeps_its_origin_fixed(self):
        origin=np.array([.7,-.2,1.3]);R=Rotation.from_euler('xyz',[.02,-.03,.015]).as_matrix();delta=np.array([.005,-.006,.009])
        reg=dict(rotation=R.tolist(),translation_m=delta.tolist())
        np.testing.assert_allclose(module.transform(origin,reg,origin),origin+delta,atol=1e-12)
    def test_equivalent_to_registered_surface_convention(self):
        origin=np.array([.7,-.2,1.3]);R=Rotation.from_euler('xyz',[.02,-.03,.015]).as_matrix();delta=np.array([.005,-.006,.009]);points=np.random.default_rng(7).normal(size=(20,3))
        reg=dict(rotation=R.tolist(),translation_m=delta.tolist())
        np.testing.assert_allclose(module.transform(points,reg,origin),(points-origin)@R.T+origin+delta,atol=1e-12)
        self.assertGreater(np.max(abs(module.transform(points,reg,origin)-(points@R.T+delta))),.01)

if __name__=='__main__':unittest.main()
