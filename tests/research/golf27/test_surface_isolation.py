import importlib.util
import unittest
import numpy as np
from b2d.lab.core import PROJECT

spec=importlib.util.spec_from_file_location('surface_isolation',PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1/surface_isolation.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class SurfaceIsolation(unittest.TestCase):
    def test_isolated_sphere_and_neighbor(self):
        yy,xx=np.indices((80,80));height=np.zeros((80,80));height[np.hypot(xx-40,yy-40)<10]=.03;valid=np.ones_like(height,dtype=bool)
        self.assertTrue(module.assess(height,valid,[40,40,10])['available'])
        height[xx<40]=.035
        self.assertFalse(module.assess(height,valid,[40,40,10])['available'])
    def test_missing_depth_abstains(self):
        self.assertFalse(module.assess(np.zeros((80,80)),np.zeros((80,80),bool),[40,40,10])['available'])

if __name__=='__main__':unittest.main()
