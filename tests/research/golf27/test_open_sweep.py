import unittest
import fcl
import numpy as np
import trimesh
from b2d.lab.golf27.open_sweep_probe import pair_gap


class SweepCollision(unittest.TestCase):
    def test_bvh_overlap_requires_collision_query(self):
        mesh=trimesh.creation.box([.02,.04,.06]);model=fcl.BVHModel()
        model.beginModel(len(mesh.vertices),len(mesh.faces));model.addSubModel(mesh.vertices,mesh.faces);model.endModel()
        obj=fcl.CollisionObject(model)
        overlapping=fcl.CollisionObject(fcl.Sphere(.021),fcl.Transform(np.eye(3),[.020,0.,0.]))
        separate=fcl.CollisionObject(fcl.Sphere(.021),fcl.Transform(np.eye(3),[.040,0.,0.]))
        self.assertLess(pair_gap(obj,overlapping),0.)
        self.assertAlmostEqual(pair_gap(obj,separate),.009,places=6)
