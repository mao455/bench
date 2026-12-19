import importlib.util
from pathlib import Path
import unittest
import numpy as np
import trimesh

path=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_capture_v1/mesh_contact.py'
spec=importlib.util.spec_from_file_location('mesh_contact_test',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class Contact(unittest.TestCase):
    def setUp(self):self.mesh=trimesh.creation.box([.02,.04,.06])
    def check_at(self,center):return module.sphere_link(self.mesh.vertices,self.mesh.faces,center,.021)
    def test_penetration_rejected_even_without_signed_distance(self):
        r=self.check_at([.02,0,0]);self.assertTrue(r['inner_collision']);self.assertAlmostEqual(r['surface_gap_m'],-.011)
    def test_separated_contact_has_geometric_normal(self):
        r=self.check_at([.032,0,0]);self.assertFalse(r['inner_collision']);self.assertAlmostEqual(r['surface_gap_m'],.001);np.testing.assert_allclose(r['normal_local'],[-1,0,0],atol=1e-10)
    def test_tolerance_does_not_admit_deep_penetration(self):
        self.assertFalse(self.check_at([.0305,0,0])['inner_collision']);self.assertTrue(self.check_at([.029,0,0])['inner_collision'])
    def test_translation_invariance(self):
        shift=np.array([.3,-.5,.2]);a=self.check_at([.032,0,0]);b=module.sphere_link(self.mesh.vertices+shift,self.mesh.faces,np.array([.032,0,0])+shift,.021);self.assertAlmostEqual(a['surface_gap_m'],b['surface_gap_m']);np.testing.assert_allclose(a['normal_local'],b['normal_local'],atol=1e-10)

if __name__=='__main__':unittest.main()
