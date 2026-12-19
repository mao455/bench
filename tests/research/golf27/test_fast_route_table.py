import importlib.util
from pathlib import Path
import unittest
import numpy as np
p=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_capture_v1/table_domain.py';s=importlib.util.spec_from_file_location('table_domain_fast_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class PlaneShortcut(unittest.TestCase):
    def test_global_z_lower_bound_preserves_rejection_boolean(self):
        random=np.random.default_rng(3921);bounds=np.array([[-1,-1],[1,1]])
        for _ in range(300):
            vertices=random.uniform(-2,2,(3,3));height=float(random.uniform(-1,1));exact=m.support_gap(vertices,[[0,1,2]],height,bounds);lower=float(vertices[:,2].min()-height);fast=lower if lower>=.003 else exact;self.assertEqual(exact<.003,fast<.003)
if __name__=='__main__':unittest.main()
