import sys,unittest,importlib.util
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from b2d.lab.core import PROJECT
from b2d.lab.reach27.geometry import URDF

ROOT=PROJECT/'research/work/golf27/B/rep1/mesh_short_route_v1'
sys.path.insert(0,str(ROOT))
from joint_equivalents import equivalent_targets,minimum_ticks
spec=importlib.util.spec_from_file_location('golf27_short_route_test',ROOT/'mesh_arm_route.py');route=importlib.util.module_from_spec(spec);spec.loader.exec_module(route)

class ShortRoute(unittest.TestCase):
    def layout(self):
        names=['shoulder_pan_joint','shoulder_lift_joint','elbow_joint','wrist_1_joint','wrist_2_joint','wrist_3_joint']
        return SimpleNamespace(names=names,groups={'right_arm':names,'left_arm':[]},lower=np.full(6,-2*np.pi),upper=np.full(6,2*np.pi))
    def test_equivalent_pose_keeps_real_fk_and_limits(self):
        from robot import Robot
        robot=Robot(URDF);layout=self.layout();q=np.array([.2,-1.1,1.3,-1.2,.2,-6.]);reference=q.copy();reference[-1]=.3;expected=robot.pose(dict(zip(layout.names,q)));values=equivalent_targets(q,reference,layout)
        self.assertLess(abs(values[0][0][-1]-.3),.02)
        for target,offset in values:
            self.assertTrue(np.all(target>=layout.lower+.08));self.assertTrue(np.all(target<=layout.upper-.08));np.testing.assert_allclose(robot.pose(dict(zip(layout.names,target))),expected,atol=1e-10)
    def test_valid_original_route_is_not_perturbed(self):
        import route_original
        primary={'waypoints':[dict(name='stage',q=[.4]*6)]}
        with patch.object(route_original,'plan',return_value=(primary,dict(reason='nominal_complete_segment'))),patch.object(route,'alternate_plan') as alternative:
            out,report=route.plan(None,None,self.layout(),np.zeros(6),None,None,None,1000)
            self.assertIs(out,primary);self.assertTrue(report['original_route_unchanged']);alternative.assert_not_called()
    def test_unfinishable_phase_is_replanned_without_extending_guard(self):
        import route_original
        primary={'waypoints':[dict(name='stage',q=[4.36]*6)]};replacement={'waypoints':[dict(name='stage',q=[.36]*6)]}
        self.assertEqual(minimum_ticks(np.zeros(6),np.full(6,4.36),self.layout()),109)
        with patch.object(route_original,'plan',return_value=(primary,dict(reason='nominal_complete_segment'))),patch.object(route,'alternate_plan',return_value=(replacement,dict(reason='nominal_complete_segment'))) as alternative:
            out,report=route.plan(None,None,self.layout(),np.zeros(6),None,None,None,1000)
            self.assertIs(out,replacement);self.assertEqual(report['phase_time_failures'][0]['phase_limit_ticks'],100);self.assertLessEqual(alternative.call_args.kwargs['seconds'],25)
