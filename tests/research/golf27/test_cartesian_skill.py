import importlib.util,sys,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np

root=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_cartesian_v2'
sys.path.insert(0,str(root));spec=importlib.util.spec_from_file_location('cartesian_skill_test',root/'cartesian_skill.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class CartesianPhase(unittest.TestCase):
    def fixture(self):
        route=dict(center=[0,0,0],box=[1,1,0],table_z_m=-1,estimated_policy_ticks=300,waypoints=[dict(name='approach',q=[.2,0.],cartesian_nodes=[[.1,0.],[.2,0.]]),dict(name='trial_lift',q=[.3,0.])])
        layout=SimpleNamespace(names=['arm','finger'],groups={'right_arm':['arm'],'left_arm':[],'right_hand':['finger']},lower=np.array([-2.,-2.]),upper=np.array([2.,2.]));geometry=SimpleNamespace(check=lambda q:dict(intersections=[]),poses=lambda q:{},names=[])
        p=SimpleNamespace(t=1,layout=layout,last_target=np.zeros(2),routes=SimpleNamespace(geometry=geometry),robot=SimpleNamespace(pose=lambda q:np.eye(4)));return module.Segment(route,0,{}),p,SimpleNamespace(q=np.zeros(2))
    def test_nodes_share_one_phase_age_and_do_not_fake_holding(self):
        s,p,o=self.fixture();ages=[];nodes=[]
        for t in range(30):
            p.t=t+1;target,r=s.step(p,o);ages.append(r['stage_age']);nodes.append(r['cartesian_node']);p.last_target=target;o.q=target.copy()
        self.assertIn(1,nodes);self.assertEqual(s.index,1);self.assertFalse(s.held)
        self.assertTrue(all(abs(np.diff(np.array(ages[:5])))<=1))
    def test_tracking_stall_cannot_reset_the_original_timeout(self):
        s,p,o=self.fixture()
        for t in range(105):
            p.t=t+1;target,r=s.step(p,o);p.last_target=target
            if s.failed:break
        self.assertTrue(s.failed);self.assertLessEqual(t,100);self.assertEqual(s.index,0)


class TrialLift(unittest.TestCase):
    def test_release_needs_current_load_and_does_not_recheck_after_opening(self):
        segment,policy,observation=CartesianPhase().fixture()
        segment.route['waypoints']=[dict(name='release',q=[0.,0.]),dict(name='withdraw',q=[.1,0.])]
        policy.last_target=np.array([0.,.2]);observation.q=policy.last_target.copy()
        for tick in range(5):
            pose=np.eye(4);pose[2,3]=tick*.01
            segment.witness.update(tick,dict(center=[0,0,tick*.01],tick=tick),pose)
        policy.robot.pose=lambda named:pose
        for tick in range(5,8):
            policy.t=tick+1
            target,report=segment.step(policy,observation)
            np.testing.assert_array_equal(target,policy.last_target)
            self.assertFalse(report['release_authorized'])
        for tick in range(8,11):
            policy.t=tick+1
            target,report=segment.step(policy,observation,dict(center=[0,0,pose[2,3]],tick=tick))
            policy.last_target=target;observation.q=target.copy()
        self.assertTrue(segment.release_authorized)
        self.assertFalse(segment.failed)
        policy.t=12
        _,report=segment.step(policy,observation)
        self.assertFalse(segment.failed)

    def test_transport_revokes_previously_held_qualification_on_loss(self):
        segment,policy,observation=CartesianPhase().fixture()
        segment.route['waypoints']=[dict(name='transport',q=[.3,.2])]
        for tick in range(5):
            pose=np.eye(4);pose[2,3]=tick*.01
            segment.witness.update(tick,dict(center=[0,0,tick*.01],tick=tick),pose)
        segment.held=True
        policy.t=6
        policy.robot.pose=lambda named:pose
        target,report=segment.step(policy,observation,dict(center=[.04,0,.01],tick=5))
        self.assertTrue(segment.failed)
        self.assertFalse(segment.held)
        self.assertEqual(report['reason'],'load_lost')
        np.testing.assert_array_equal(target,policy.last_target)

    def test_expired_load_requires_a_new_motion_witness(self):
        witness=module.LiftWitness([0,0,0]);pose=np.eye(4)
        for tick in range(5):
            pose[2,3]=tick*.01
            witness.update(tick,dict(center=[0,0,tick*.01],tick=tick),pose)
        for tick in range(15,18):
            held,_=witness.update(tick,dict(center=[0,0,.04],tick=tick),pose)
        self.assertFalse(held)
        self.assertIsNone(witness.reference_local)

    def test_held_then_slip_and_occlusion_revoke_transport_qualification(self):
        witness=module.LiftWitness([0,0,0]);pose=np.eye(4)
        for tick in range(5):
            pose[2,3]=tick*.01
            held,_=witness.update(tick,dict(center=[0,0,tick*.01],tick=tick),pose)
        self.assertTrue(held)
        held,report=witness.update(5,None,pose)
        self.assertFalse(held);self.assertEqual(report['state'],'unknown')
        pose[2,3]=.06
        held,report=witness.update(6,dict(center=[.04,0,.03],tick=6),pose)
        self.assertFalse(held);self.assertEqual(report['state'],'lost')
        self.assertIsNone(witness.reference_local)

    def test_completed_closure_command_does_not_claim_measured_response(self):
        segment,policy,observation=CartesianPhase().fixture()
        segment.route['waypoints']=[dict(name='close',q=[0.,.2]),dict(name='trial_lift',q=[.3,.2])]
        policy.last_target=np.array([0.,.2])
        policy.t=1
        _,report=segment.step(policy,observation)
        self.assertEqual(report['closure']['response'],'blocked_or_following_unknown')
        self.assertFalse(report['held_witness'])

    def test_empty_hand_never_becomes_holding(self):
        w=module.LiftWitness([0,0,0]);P=np.eye(4)
        for t in range(20):P[2,3]=t*.01;held,_=w.update(t,None,P);self.assertFalse(held)
    def test_current_comotion_can_pass_after_real_rise(self):
        w=module.LiftWitness([0,0,0]);P=np.eye(4);held=False
        for t in range(5):
            P[2,3]=t*.01;held,r=w.update(t,dict(center=[0,0,t*.01],tick=t),P)
        self.assertTrue(held);self.assertGreaterEqual(r['rise_m'],.025)
    def test_stationary_object_or_stale_frame_cannot_pass(self):
        for stale in [False,True]:
            w=module.LiftWitness([0,0,0]);P=np.eye(4)
            for t in range(10):
                P[2,3]=t*.01;held,_=w.update(t,dict(center=[0,0,0],tick=t-1 if stale else t),P);self.assertFalse(held)
    def test_trial_stage_cannot_handoff_without_witness(self):
        route=dict(center=[0,0,0],box=[1,1,0],table_z_m=-1,estimated_policy_ticks=100,waypoints=[dict(name='trial_lift',q=[0.,0.]),dict(name='transport',q=[.2,0.])]);segment=module.Segment(route,0,{})
        layout=SimpleNamespace(names=['arm','finger'],groups={'right_arm':['arm'],'left_arm':[],'right_hand':['finger']},lower=np.array([-2.,-2.]),upper=np.array([2.,2.]));geometry=SimpleNamespace(check=lambda q:dict(intersections=[]),poses=lambda q:{},names=[]);p=SimpleNamespace(t=1,layout=layout,last_target=np.zeros(2),routes=SimpleNamespace(geometry=geometry),robot=SimpleNamespace(pose=lambda q:np.eye(4)));obs=SimpleNamespace(q=np.zeros(2))
        for t in range(10):p.t=t+1;_,report=segment.step(p,obs)
        self.assertEqual(segment.index,0);self.assertFalse(segment.held);self.assertEqual(report['stage'],'trial_lift')
