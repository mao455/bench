import unittest,numpy as np
from b2d.lab.reach27.review import release_eligible,engineering_verdict,choose_action,predicate
class WorkflowTests(unittest.TestCase):
    def test_solver_flag_does_not_release(self):
        self.assertFalse(release_eligible(.02019,True,solver_success=True))
        self.assertFalse(release_eligible(None,True,solver_success=True))
        self.assertTrue(release_eligible(.01434,True,solver_success=False))
    def test_q1_retained_when_geometry_fails(self):
        r=engineering_verdict('pass',1,True,True)
        self.assertEqual(r,dict(Q1='pass',M='fail',Q1_and_M=False))
    def test_visibility_without_closure_backtracks(self):
        r=choose_action([dict(closed_episodes=0,visible_decisions=23),dict(closed_episodes=0,visible_decisions=328)])
        self.assertEqual(r[0],'回溯');self.assertIn('接近',r[1])
    def test_missing_evidence_not_supported(self):
        self.assertEqual(predicate(dict(metric='Q1',op='>=',value=1),{})['verdict'],'unknown')
class GeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from b2d.lab.reach27.geometry import Geometry
        cls.g=Geometry()
    def test_known_separated_and_intersecting_meshes(self):
        import trimesh,fcl
        mesh=trimesh.creation.box(extents=[1,1,1]);v=np.asarray(mesh.vertices);faces=np.asarray(mesh.faces)
        model=fcl.BVHModel();model.beginModel();model.addSubModel(v,faces);model.endModel()
        a=fcl.CollisionObject(model)
        for x,expected in [(2.,False),(.25,True)]:
            b=fcl.CollisionObject(model,fcl.Transform(np.eye(3),np.array([x,0,0])));r=fcl.CollisionResult();fcl.collide(a,b,fcl.CollisionRequest(),r);self.assertEqual(r.is_collision,expected)
    def test_mapping_rejected(self):
        names=self.g.required.copy();q=np.zeros((3,len(names)));self.g.validate(names,q)
        names[1]=names[0]
        with self.assertRaises(ValueError):self.g.validate(names,q)
    def test_q_shape_rejected(self):
        with self.assertRaises(ValueError):self.g.validate(self.g.required,np.zeros((3,len(self.g.required)-1)))
    def test_all_requested_groups_covered(self):
        from b2d.lab.reach27.geometry import group
        groups={tuple(sorted((group(self.g.names[a]),group(self.g.names[b])))) for a,b in self.g.pairs}
        for p in [('left_hand','right_hand'),('left_arm','right_arm'),('right_arm','right_hand'),('left_arm','left_hand')]:self.assertIn(tuple(sorted(p)),groups)
if __name__=='__main__':unittest.main()

class MissingFrameTests(unittest.TestCase):
    def test_recorded_count_mismatch_is_not_a_pass(self):
        import tempfile,h5py
        from pathlib import Path
        from b2d.lab.core import LAB,write
        from b2d.lab.reach27.geometry import Geometry,audit_episode
        (LAB/'tmp').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=LAB/'tmp') as tmp:
            run=Path(tmp);(run/'recordings').mkdir();g=Geometry()
            write(run/'audit/layout_episode_000001.json',dict(active_joint_names=g.required))
            with h5py.File(run/'recordings/episode_000001.hdf5','w') as f:
                f['meta/frame_count']=400;f['robot/qpos']=np.zeros((399,len(g.required)));f['action/commanded']=np.zeros((400,len(g.required)));f['objects/obj_144_table_tennis_5/pose_world']=np.zeros((399,7))
            with self.assertRaisesRegex(ValueError,'Missing/censored'):audit_episode(run,1,g)
    def test_unknown_geometry_prediction_stays_unknown(self):
        self.assertEqual(predicate(dict(metric='intersection_episodes',op='==',value=0),dict(intersection_episodes=0,geometry_unknown_count=1))['verdict'],'unknown')
