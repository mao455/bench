import importlib.util
from pathlib import Path
import unittest
import numpy as np
p=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_cartesian_v2/table_domain.py';s=importlib.util.spec_from_file_location('table_domain_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class TableDomain(unittest.TestCase):
    def test_mount_outside_support_is_not_table_contact(self):
        self.assertTrue(np.isinf(m.support_gap([[-2,0,-.2],[-1,0,-.2],[-2,1,-.2]],[[0,1,2]],0.,np.array([[0,0],[1,1]]))))
    def test_large_face_covering_support_cannot_escape_vertex_check(self):
        self.assertAlmostEqual(m.support_gap([[-2,-2,-.1],[3,-2,-.1],[.5,4,-.1]],[[0,1,2]],0.,np.array([[0,0],[1,1]])),-.1)
    def test_clipping_interpolates_height_at_boundary(self):
        self.assertAlmostEqual(m.support_gap([[-1,0,-1],[1,0,1],[1,1,1]],[[0,1,2]],0.,np.array([[0,0],[1,1]])),0.)
if __name__=='__main__':unittest.main()
