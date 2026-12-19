import unittest
import numpy as np
from b2d.lab.golf27.grasp_wrench_probe import support

class GravitySupport(unittest.TestCase):
    def test_horizontal_pair_needs_friction(self):
        normals=[[1,0,0],[-1,0,0]]
        self.assertFalse(support(normals,np.eye(3),.021,0.)['feasible'])
        result=support(normals,np.eye(3),.021,.5)
        self.assertTrue(result['feasible']);self.assertAlmostEqual(result['normal_force_per_unit_weight'],2.,places=6)
    def test_contact_above_sphere_cannot_push_it_up(self):
        self.assertFalse(support([[0,0,1]],np.eye(3),.021,.8)['feasible'])

if __name__=='__main__':unittest.main()
