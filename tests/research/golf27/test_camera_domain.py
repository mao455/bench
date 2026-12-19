import importlib.util
import unittest
import numpy as np
from b2d.lab.core import PROJECT

spec=importlib.util.spec_from_file_location('camera_domain',PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1/camera_domain.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class CameraDomain(unittest.TestCase):
    def map(self,shift=0.):
        F=640*15/20.955;depth=1.;image=np.array([[0.,-F,320+F*(.5+shift)],[-F,0.,240+F*.43],[0,0,1.]])
        return np.linalg.inv(image),F
    def test_nominal_projection_recovers_camera(self):
        H,F=self.map();report=module.assess(H,.05,F,[.43,.5,1.05]);self.assertTrue(report['available']);np.testing.assert_allclose(report['estimated_origin_m'],[.43,.5,1.05],atol=1e-9)
    def test_metric_fit_does_not_certify_wrong_origin(self):
        H,F=self.map(.4);report=module.assess(H,.05,F,[.43,.5,1.05]);self.assertFalse(report['available']);self.assertIn('camera_origin_outside_declared_domain',report['reasons'])
    def test_singular_unknown(self):
        self.assertFalse(module.assess(np.zeros((3,3)),.05,458,[.43,.5,1.05])['available'])

if __name__=='__main__':unittest.main()
