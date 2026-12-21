import importlib.util,json,sys,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np

root=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_cartesian_v2'
sys.path.insert(0,str(root));spec=importlib.util.spec_from_file_location('cartesian_skill_test',root/'cartesian_skill.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class CartesianPhase(unittest.TestCase):
    def fixture(self):
        route=dict(center=[0,0,0],box=[1,1,0],table_z_m=-1,estimated_policy_ticks=300,waypoints=[dict(name='approach',q=[.2,0.],cartesian_nodes=[[.1,0.],[.2,0.]]),dict(name='trial_lift',q=[.3,0.])])
        layout=SimpleNamespace(names=['arm','finger'],groups={'right_arm':['arm'],'left_arm':[],'right_hand':['finger']},lower=np.array([-2.,-2.]),upper=np.array([2.,2.]));geometry=SimpleNamespace(check=lambda q:dict(intersections=[]),poses=lambda q:{},names=[])
        p=SimpleNamespace(t=1,B=np.array(route['box'],float),layout=layout,last_target=np.zeros(2),routes=SimpleNamespace(geometry=geometry),robot=SimpleNamespace(pose=lambda q:np.eye(4)));return module.Segment(route,0,{}),p,SimpleNamespace(q=np.zeros(2))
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

    def test_final_open_descent_uses_smaller_steps_without_extending_deadline(self):
        segment,policy,observation=self.fixture()
        segment.route['waypoints']=[dict(name='approach',q=[.2,0.]),dict(name='close',q=[.2,.2])]
        for tick in range(30):
            policy.t=tick+1
            target,report=segment.step(policy,observation)
            if report['stage']=='approach':self.assertLessEqual(abs(target[0]-policy.last_target[0]),.015+1e-9)
            policy.last_target=target;observation.q=target.copy()
            if segment.index>=1:break
        self.assertGreaterEqual(segment.index,1)
        stalled,policy,observation=self.fixture()
        stalled.route['waypoints']=[dict(name='approach',q=[.2,0.]),dict(name='close',q=[.2,.2])]
        for tick in range(105):
            policy.t=tick+1;target,report=stalled.step(policy,observation);policy.last_target=target
            if stalled.failed:break
        self.assertTrue(stalled.failed)
        self.assertLessEqual(tick,100)

    def test_new_box_position_invalidates_remaining_path(self):
        segment,policy,observation=self.fixture()
        vertices=np.array([[0,0,.1],[.01,0,.1],[0,.01,.12]])
        policy.routes.geometry=SimpleNamespace(names=['right_palm'],meshes=[(vertices,np.array([[0,1,2]]))],
            check=lambda named:dict(intersections=[]),poses=lambda named:{'right_palm':np.eye(4)})
        policy.B=np.array([0.,0.,.2])
        target,report=segment.step(policy,observation)
        self.assertTrue(segment.failed)
        self.assertEqual(report['reason'],'box_route_invalidated')
        np.testing.assert_array_equal(target,policy.last_target)

    def test_precontact_keeps_fingers_open_until_arm_position_and_motion_settle(self):
        segment,policy,observation=self.fixture()
        segment.route['waypoints']=[dict(name='approach',q=[.2,0.]),dict(name='close',q=[.2,.2])]
        policy.last_target=np.array([.2,0.])
        measured=[.194,.1985,.1995,.1985,.201,.2005,.2003,.2001]
        for tick,value in enumerate(measured):
            policy.t=tick+1;observation.q=np.array([value,0.])
            target,report=segment.step(policy,observation);policy.last_target=target
            self.assertEqual(target[1],0.)
            self.assertEqual(segment.index,1 if tick==len(measured)-1 else 0)
        self.assertTrue(report['precontact_settling']['ready'])
        self.assertEqual(report['precontact_settling']['settled_policy_ticks'],3)
        policy.t+=1;observation.q=policy.last_target.copy()
        target,report=segment.step(policy,observation)
        self.assertEqual(report['stage'],'close')
        self.assertGreater(target[1],0.)

    def test_moved_box_cannot_authorize_opening_at_old_drop_point(self):
        for shift,valid in ((.12,False),(.02,True)):
            with self.subTest(shift=shift):
                segment,policy,observation=self.fixture()
                segment.route.update(box=[0,0,0],waypoints=[dict(name='release',q=[0.,0.])])
                segment.grasp=dict(center_local_m=[0,0,0],radius_m=.021)
                policy.B=np.array([shift,0,0]);policy.last_target=np.array([0.,.1]);observation.q=np.array([0.,.2])
                pose=np.eye(4)
                for tick in range(5):
                    pose[2,3]=tick*.01
                    segment.witness.update(tick,dict(center=[0,0,tick*.01],tick=tick),pose)
                policy.robot.pose=lambda named:pose;policy.t=6
                target,report=segment.step(policy,observation,dict(center=[0,0,.04],tick=5))
                self.assertEqual(segment.failed,not valid)
                self.assertEqual(segment.release_authorized,valid)
                if not valid:np.testing.assert_array_equal(target,observation.q)
                self.assertEqual(segment.route['box'],[0,0,0])


class TrialLift(unittest.TestCase):
    def test_loaded_nodes_keep_rate_load_gate_and_single_phase_age(self):
        for name in ('transport_raise','transport'):
            with self.subTest(stage=name):
                segment,policy,observation=CartesianPhase().fixture()
                segment.route.update(loaded_phase_arm_step=.015,waypoints=[dict(name=name,q=[1.7,0.],cartesian_nodes=[[.4,0.],[1.7,0.]])])
                pose=np.eye(4)
                for tick in range(5):
                    pose[2,3]=tick*.01
                    segment.witness.update(tick,dict(center=[0,0,tick*.01],tick=tick),pose)
                policy.robot.pose=lambda named:pose
                saw_second=False
                for tick in range(5,110):
                    policy.t=tick+1
                    target,report=segment.step(policy,observation,dict(center=[0,0,.04],tick=tick))
                    self.assertLessEqual(abs(target[0]-policy.last_target[0]),.015+1e-9)
                    saw_second=saw_second or report['cartesian_node']==1
                    policy.last_target=target;observation.q=target.copy()
                    if segment.failed:break
                self.assertTrue(saw_second)
                self.assertEqual(report['reason'],'bounded_phase_progress_exhausted')
                self.assertLessEqual(tick,105)
                missing,policy,observation=CartesianPhase().fixture()
                missing.route.update(loaded_phase_arm_step=.015,waypoints=[dict(name=name,q=[.4,0.],cartesian_nodes=[[.2,0.],[.4,0.]])])
                target,report=missing.step(policy,observation)
                np.testing.assert_array_equal(target,policy.last_target)
                self.assertFalse(report['held_witness'])
                policy.B=None;policy.t+=1
                target,report=missing.step(policy,observation)
                self.assertTrue(missing.failed)
                self.assertEqual(report['reason'],'box_route_invalidated')

    def test_slower_transport_preserves_current_load_gate_and_phase_deadline(self):
        segment,policy,observation=CartesianPhase().fixture()
        segment.route.update(transport_arm_step=.015,waypoints=[dict(name='transport',q=[1.,0.])])
        pose=np.eye(4)
        for tick in range(5):
            pose[2,3]=tick*.01
            segment.witness.update(tick,dict(center=[0,0,tick*.01],tick=tick),pose)
        policy.robot.pose=lambda named:pose
        policy.t=6
        target,report=segment.step(policy,observation,dict(center=[0,0,.04],tick=5))
        self.assertTrue(report['held_witness'])
        self.assertAlmostEqual(target[0],.015)
        policy.last_target=target;observation.q=target.copy()
        for tick in range(6,17):
            policy.t=tick+1
            target,report=segment.step(policy,observation)
            np.testing.assert_array_equal(target,policy.last_target)
        self.assertTrue(segment.failed)
        self.assertEqual(report['reason'],'load_observation_expired')
        stalled,policy,observation=CartesianPhase().fixture()
        stalled.route.update(transport_arm_step=.015,waypoints=[dict(name='transport',q=[1.,0.])])
        for tick in range(5):
            pose[2,3]=tick*.01
            stalled.witness.update(tick,dict(center=[0,0,tick*.01],tick=tick),pose)
        policy.robot.pose=lambda named:pose
        for tick in range(5,110):
            policy.t=tick+1
            target,report=stalled.step(policy,observation,dict(center=[0,0,.04],tick=tick))
            policy.last_target=target
            if stalled.failed:break
        self.assertTrue(stalled.failed)
        self.assertEqual(report['reason'],'bounded_phase_progress_exhausted')
        self.assertLessEqual(tick,105)

    def test_closure_nodes_cannot_claim_full_closure_at_an_intermediate_goal(self):
        segment,policy,observation=CartesianPhase().fixture()
        segment.route['waypoints']=[dict(name='close',q=[0.,.4],cartesian_nodes=[[0.,.12],[0.,.24],[0.,.4]]),dict(name='trial_lift',q=[.3,.4])]
        seen=set();last_close=None
        for tick in range(60):
            policy.t=tick+1
            target,report=segment.step(policy,observation)
            if report['stage']=='close':
                seen.add(report['cartesian_node']);last_close=report
                if report['cartesian_node']<2:
                    self.assertFalse(report['closure']['command_complete'])
                    self.assertFalse(report['closure']['measured_complete'])
                    self.assertFalse(report['phase_complete'])
                    self.assertGreater(report['closure']['measured_hand_error_rad'],.025)
            policy.last_target=target;observation.q=target.copy()
            if segment.index==1:break
        self.assertEqual(seen,{0,1,2})
        self.assertEqual(segment.index,1)
        self.assertTrue(last_close['closure']['measured_complete'])
        self.assertEqual(last_close['closure']['settled_policy_ticks'],3)
        self.assertFalse(segment.held)

    def test_closure_node_stall_keeps_original_phase_timeout(self):
        segment,policy,observation=CartesianPhase().fixture()
        segment.route['waypoints']=[dict(name='close',q=[0.,.4],cartesian_nodes=[[0.,.12],[0.,.4]]),dict(name='trial_lift',q=[.3,.4])]
        for tick in range(110):
            policy.t=tick+1
            target,report=segment.step(policy,observation);policy.last_target=target
            observation.q=np.minimum(target,[0.,.12])
            if segment.failed:break
        self.assertTrue(segment.failed)
        self.assertEqual(segment.index,0)
        self.assertEqual(segment.node_index,1)
        self.assertLessEqual(tick,100)
        self.assertFalse(report['closure']['measured_complete'])

    def test_release_needs_current_load_and_does_not_recheck_after_opening(self):
        segment,policy,observation=CartesianPhase().fixture()
        segment.route['waypoints']=[dict(name='release',q=[0.,0.]),dict(name='withdraw',q=[.1,0.])]
        segment.route['box']=[0,0,0];segment.validated_box=np.zeros(3);policy.B=np.zeros(3)
        segment.grasp=dict(center_local_m=[0,0,0],radius_m=.021)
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
        for tick in range(1,15):
            policy.t=tick+1
            _,report=segment.step(policy,observation)
        self.assertEqual(segment.index,0)
        self.assertEqual(report['stage'],'close')
        self.assertFalse(segment.held)

    def test_closure_requires_each_declared_finger_response(self):
        segment,policy,observation=CartesianPhase().fixture()
        policy.layout=SimpleNamespace(names=['arm','right_finger1_joint1','right_finger2_joint1','right_finger3_joint1'],
            groups={'right_arm':['arm'],'left_arm':[],'right_hand':['right_finger1_joint1','right_finger2_joint1','right_finger3_joint1']},
            lower=np.full(4,-2.),upper=np.full(4,2.))
        segment.grasp=json.loads((root/'mesh_nominal_grasps.json').read_text())['plans'][0]
        segment.route['waypoints']=[dict(name='close',q=[0.,.2,.2,0.]),dict(name='trial_lift',q=[.3,.2,.2,0.])]
        policy.last_target=np.zeros(4);observation.q=np.zeros(4)
        for tick in range(14):
            policy.t=tick+1
            if tick:observation.q=np.array([0.,.12,0.,0.])
            target,report=segment.step(policy,observation);policy.last_target=target
        self.assertEqual(segment.index,0)
        self.assertEqual(report['closure']['response'],'blocked_or_following_unknown')
        self.assertFalse(segment.held)
        for tick in range(14,18):
            policy.t=tick+1;observation.q=np.array([0.,.16,.12,0.])
            target,report=segment.step(policy,observation);policy.last_target=target
        self.assertEqual(segment.index,0)
        self.assertEqual(report['closure']['response'],'measured_closure')
        self.assertFalse(report['closure']['measured_complete'])
        for tick in range(18,21):
            policy.t=tick+1;observation.q=np.array([0.,.19,.19,0.])
            target,report=segment.step(policy,observation);policy.last_target=target
            self.assertEqual(segment.index,1 if tick==20 else 0)
        self.assertEqual(segment.index,1)
        self.assertFalse(segment.held)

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
        p.B=np.asarray(route['box'],float)
        for t in range(10):p.t=t+1;_,report=segment.step(p,obs)
        self.assertEqual(segment.index,0);self.assertFalse(segment.held);self.assertEqual(report['stage'],'trial_lift')
