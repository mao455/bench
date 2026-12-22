import importlib.util,json,sys,unittest
from unittest.mock import patch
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
        steps=[]
        for tick in range(30):
            policy.t=tick+1
            target,report=segment.step(policy,observation)
            steps.append(abs(target[0]-policy.last_target[0]))
            self.assertLessEqual(steps[-1],.015+1e-9)
            policy.last_target=target;observation.q=target.copy()
            if segment.index>=1:break
        self.assertGreaterEqual(segment.index,1)
        moving=[step for step in steps if step>1e-9]
        self.assertEqual(len(moving),module.phase_ticks([0.,0.],[.2,0.],policy.layout,'approach'))
        self.assertLess(moving[-1],.004)
        self.assertLess(moving[-2],moving[-3])
        self.assertGreater(moving[-2],moving[-1])
        stalled,policy,observation=self.fixture()
        stalled.route['waypoints']=[dict(name='approach',q=[.2,0.]),dict(name='close',q=[.2,.2])]
        for tick in range(105):
            policy.t=tick+1;target,report=stalled.step(policy,observation);policy.last_target=target
            if stalled.failed:break
        self.assertTrue(stalled.failed)
        self.assertLessEqual(tick,100)

    def test_transport_ramp_matches_planned_time_and_holds_progress_on_missing_image(self):
        from loaded_visibility import loaded_ticks
        s,p,o=self.fixture()
        s.route.update(loaded_phase_arm_step=.017,waypoints=[dict(name='transport',q=[.3,0.])])
        expected=loaded_ticks(o.q,np.array([.3,0.]),p.layout,.017)
        s.witness.reference_local=np.array([0.,0.,.05])
        moved=[]
        for tick in range(45):
            p.t=tick+1
            detection=None if tick==8 else dict(center=[0,0,.05],tick=tick)
            target,report=s.step(p,o,detection)
            delta=target[0]-p.last_target[0]
            if not report['held_witness']:np.testing.assert_array_equal(target,p.last_target)
            if delta>0:moved.append(delta)
            o.q=target.copy();p.last_target=target
            if s.finished:break
        self.assertTrue(s.finished)
        self.assertEqual(len(moved),expected)
        self.assertEqual(expected,18+7)
        self.assertAlmostEqual(moved[0]*8,max(moved))
        self.assertLessEqual(max(moved),.017)
        np.testing.assert_allclose(moved,moved[::-1])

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


class CurrentClosure(unittest.TestCase):
    def fixture(self):
        segment,policy,observation=CartesianPhase().fixture()
        segment.grasp=dict(closure_mode='current_surface_sync',center_local_m=[0.,0.,0.],radius_m=.021)
        segment.route['entry_q']=[0.,0.]
        segment.route['waypoints']=[dict(name='close',q=[0.,.2],cartesian_nodes=[[0.,.1],[0.,.2]]),dict(name='trial_lift',q=[.1,.2])]
        return segment,policy,observation

    def test_three_current_frames_required_and_endpoint_keeps_original_convergence(self):
        from unittest.mock import patch
        segment,policy,observation=self.fixture()
        nodes=[np.array([0.,value]) for value in (.05,.10,.15,.2)]
        with patch.object(module,'synchronized_closure',return_value=(nodes,{})) as fit:
            for tick in range(3):
                policy.t=tick+1
                target,report=segment.step(policy,observation,dict(tick=tick,center=[.001*tick,0.,0.]))
                if tick<2:
                    np.testing.assert_array_equal(target,policy.last_target)
                    fit.assert_not_called()
                else:
                    fit.assert_called_once()
                    self.assertEqual(report['stage'],'close')
                    self.assertFalse(report['closure']['measured_complete'])
                    self.assertFalse(report['closure']['command_complete'])
                policy.last_target=target;observation.q=target.copy()
        self.assertTrue(segment.current_closure_ready)
        self.assertEqual(segment.current_closure_report['source_ticks'],[0,1,2])
        self.assertEqual(segment.route['waypoints'][0]['q'],[0.,.2])
        self.assertEqual(segment.route['waypoints'][0]['cartesian_nodes'][-1],[0.,.2])
        self.assertEqual(segment.index,0)

    def test_missing_stale_out_of_domain_and_unstable_centers_never_fit(self):
        from unittest.mock import patch
        cases=[None,dict(tick=-1,center=[0.,0.,0.]),dict(tick=0,center=[.006,0.,0.]),dict(tick=0,center=[float('nan'),0.,0.])]
        for detection in cases:
            segment,policy,observation=self.fixture()
            with self.subTest(detection=detection),patch.object(module,'synchronized_closure') as fit:
                target,_=segment.step(policy,observation,detection)
                fit.assert_not_called();np.testing.assert_array_equal(target,policy.last_target)
        segment,policy,observation=self.fixture()
        with patch.object(module,'synchronized_closure') as fit:
            for tick in range(101):
                policy.t=tick+1
                detection=dict(tick=tick,center=[.004*(-1)**tick,0.,0.])
                target,report=segment.step(policy,observation,detection)
                np.testing.assert_array_equal(target,policy.last_target)
                if segment.failed:break
            fit.assert_not_called()
        self.assertTrue(segment.failed)
        self.assertEqual(segment.age,101)

    def test_new_node_collision_or_budget_failure_never_changes_the_route(self):
        from unittest.mock import patch
        for valid,nodes in ((False,[np.array([0.,.1]),np.array([0.,.2])]),
                            (True,[np.array([0.,10.]),np.array([0.,.2])])):
            segment,policy,observation=self.fixture();before=json.dumps(segment.route)
            segment.current_closure_history=[(0,np.zeros(3)),(1,np.zeros(3))];segment.age=3
            with patch.object(module,'synchronized_closure',return_value=(nodes,{})),patch.object(module,'segment',return_value=(valid,{})):
                ready,report=segment.prepare_current_closure(policy,observation.q,policy.last_target,dict(tick=2,center=[0.,0.,0.]),2)
            self.assertIsNone(ready)
            self.assertEqual(json.dumps(segment.route),before)
            self.assertFalse(segment.current_closure_ready)

    def test_chain_final_rate_matches_phase_budget_and_still_requires_motion(self):
        from loaded_visibility import route_ticks
        segment,p,o=self.fixture()
        stage=segment.route['waypoints'][0]
        stage.update(q=[0.,.33],cartesian_nodes=[[0.,.10],[0.,.33]])
        original=route_ticks(segment.route,p.layout)
        stage['chain_timing']=True
        self.assertEqual(route_ticks(segment.route,p.layout),original+3)
        segment.current_closure_ready=True
        segment.grasp['closure_mode']='current_chain_endpoint'
        segment.current_closure_report={}
        steps=[[],[]]
        for tick in range(103):
            p.t=tick+1
            target,report=segment.step(p,o)
            node=report['cartesian_node']
            steps[node].append(float(target[1]-p.last_target[1]))
            p.last_target=target
            if not node:o.q=target.copy()
            if segment.failed:break
        self.assertAlmostEqual(max(steps[0]),.08)
        self.assertAlmostEqual(max(steps[1]),.045)
        self.assertTrue(segment.failed)
        self.assertEqual(segment.index,0)

    def test_endpoint_rejection_is_atomic_and_does_not_reset_clock(self):
        from unittest.mock import patch
        import current_endpoint
        segment,policy,observation=self.fixture()
        segment.grasp['closure_mode']='current_surface_endpoint'
        segment.route['grasp']=segment.grasp
        policy.mesh_grasp=segment.grasp
        before=json.dumps(segment.route)
        segment.current_closure_history=[(0,np.zeros(3)),(1,np.zeros(3))]
        segment.age=3;segment.total_age=17
        with patch.object(current_endpoint,'prepare_endpoint_route',return_value=(None,dict(reason='future_path_rejected'))):
            ready,report=segment.prepare_current_closure(policy,observation.q,policy.last_target,dict(tick=2,center=[0,0,0]),2)
        self.assertIsNone(ready)
        self.assertEqual(report['reason'],'future_path_rejected')
        self.assertEqual(json.dumps(segment.route),before)
        self.assertIs(policy.mesh_grasp,segment.grasp)
        self.assertEqual((segment.age,segment.total_age),(3,17))
        self.assertFalse(segment.current_closure_ready)

    def test_endpoint_commit_changes_lift_hand_and_keeps_measured_convergence(self):
        import copy
        from unittest.mock import patch
        import current_endpoint
        segment,policy,observation=self.fixture()
        segment.grasp['closure_mode']='current_surface_endpoint'
        segment.route['grasp']=segment.grasp
        revised=copy.deepcopy(segment.route)
        revised['grasp']['center_local_m']=[.001,0.,0.]
        revised['waypoints'][0].update(q=[0.,.28],cartesian_nodes=[[0.,.08],[0.,.16],[0.,.24],[0.,.28]])
        revised['waypoints'][1]['q']=[.1,.28]
        allowance=segment.route['estimated_policy_ticks']
        with patch.object(current_endpoint,'prepare_endpoint_route',return_value=(revised,dict(timing={}))) as fit:
            for tick in range(3):
                policy.t=tick+1
                target,report=segment.step(policy,observation,dict(tick=tick,center=[.001,0.,0.]))
                if tick<2:fit.assert_not_called()
                policy.last_target=target;observation.q=target.copy()
        fit.assert_called_once()
        self.assertEqual(segment.index,0)
        self.assertEqual(segment.age,3)
        self.assertEqual(segment.route['estimated_policy_ticks'],allowance)
        self.assertEqual(segment.route['waypoints'][1]['q'],[.1,.28])
        self.assertIs(policy.mesh_grasp,segment.grasp)
        self.assertFalse(report['closure']['measured_complete'])
        self.assertAlmostEqual(report['closure']['measured_hand_error_rad'],.28)
        self.assertTrue(np.isnan(segment.validated_box).all())


class TrialLift(unittest.TestCase):
    def test_trial_ramp_consumes_budget_and_vanished_response_vetoes_motion(self):
        s,p,o=CartesianPhase().fixture()
        s.route['waypoints']=[dict(name='trial_lift',q=[.13,0.]),dict(name='transport',q=[.18,0.])]
        ticks=module.phase_ticks(o.q,[.13,0.],p.layout,'trial_lift')
        self.assertEqual(ticks,13)
        p.robot.pose=lambda named:np.array([[1,0,0,0],[0,1,0,0],[0,0,1,named['arm']*.5],[0,0,0,1.]])
        for t in range(ticks):
            p.t=t+1
            target,report=s.step(p,o,dict(center=[0.,0.,o.q[0]*.5],tick=t))
            self.assertLessEqual(target[0]-p.last_target[0],.014+1e-8)
            p.last_target=target;o.q=target.copy()
        self.assertEqual(s.index,1)
        s.grasp['fingers']=[1];p.layout.names[1]='right_finger1_joint1'
        p.layout.groups['right_hand']=[p.layout.names[1]]
        p.t+=1
        target,report=s.step(p,o,dict(center=[0.,0.,.065],tick=p.t-1))
        np.testing.assert_array_equal(target,p.last_target)
        self.assertEqual(report['holding']['reason'],'no_remaining_finger_response')
        self.assertFalse(report['held_witness'])

    def test_loaded_progress_pauses_and_finishes_the_ramp_before_release(self):
        s,p,o=CartesianPhase().fixture()
        s.route.update(loaded_phase_arm_step=.015,waypoints=[
            dict(name='transport',q=[.15,0.],cartesian_nodes=[[.15,0.]]),
            dict(name='release',q=[.15,.2])])
        pose=np.eye(4)
        for t in range(5):
            pose[2,3]=t*.01
            s.witness.update(t,dict(center=[0,0,t*.01],tick=t),pose)
        p.robot.pose=lambda named:pose
        with patch.object(s,'check_box',return_value=(True,{})):
            history=[0.]
            for t in range(5,30):
                p.t=t+1
                detection=None if t==8 else dict(center=[0,0,.04],tick=t)
                target,report=s.step(p,o,detection)
                history.append(target[0])
                p.last_target=target;o.q=target.copy()
                if s.index:break
        self.assertEqual(s.index,1)
        self.assertAlmostEqual(history[-1],.15)
        self.assertEqual(history[3:7],[history[3]]*4)
        v=np.diff(history)
        self.assertLessEqual(v.max(),.015+1e-9)
        self.assertLess(v[0],v[1])
        self.assertLess(v[-1],v[-2])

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

    def test_large_relative_motion_pauses_transport_and_release_without_reanchoring(self):
        for stage in ('transport','release'):
            segment,policy,obs=CartesianPhase().fixture()
            segment.route['waypoints']=[dict(name=stage,q=[.3,.2])]
            segment.route['box']=[0,0,0];segment.validated_box=policy.B=np.zeros(3)
            segment.grasp=dict(center_local_m=[0,0,0],radius_m=.021)
            pose=np.eye(4)
            for tick in range(5):
                pose[2,3]=tick*.01
                segment.witness.update(tick,dict(center=[0,0,tick*.01],tick=tick),pose)
            policy.robot.pose=lambda named:pose
            for tick in range(5,16):
                policy.t=tick+1
                target,report=segment.step(policy,obs,dict(center=[.012,0,.04],tick=tick))
                np.testing.assert_array_equal(target,policy.last_target)
                np.testing.assert_array_equal(segment.witness.reference_local,np.zeros(3))
                self.assertEqual(report['holding']['reason'],'large_palm_relative_motion')
                self.assertFalse(segment.held or segment.release_authorized)
            self.assertEqual(report['reason'],'load_observation_expired')
        witness=module.LiftWitness([0,0,0]);pose=np.eye(4)
        for tick in range(7):
            pose[2,3]=tick*.01
            held,_=witness.update(tick,dict(center=[.012 if tick==5 else 0,0,tick*.01],tick=tick),pose)
            if tick>=4:self.assertEqual(held,tick!=5)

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
    def test_braking_tail_requires_continuous_matched_motion(self):
        for case in ('braking','missing','static','slip','unequal','response_lost'):
            w=module.LiftWitness([0,0,0])
            pose=np.eye(4)
            w.start_trial(0,[0,0,0],pose)
            for t in range(14):
                z=[.048,.054,.057,.059][t-10] if t>=10 else 0.
                pose[2,3]=.059 if case=='static' else z
                x=.0025 if t==10 else .004 if case=='slip' and t==12 else 0.
                height=pose[2,3]-(.003 if case=='unequal' and t==10 else 0.)
                seen=t>=10 and not (case=='missing' and t==11)
                held,report=w.update(t,dict(tick=t,center=[x,0.,height]) if seen else None,
                                     pose,not (case=='response_lost' and t==4))
            self.assertEqual(held,case=='braking',case)

    def test_occluded_start_requires_current_motion_and_continuous_corroboration(self):
        for case in ('valid','no_response','expired','slip','static','missing','no_fit'):
            w=module.LiftWitness([0,0,0])
            pose=np.eye(4)
            if case!='no_fit':w.start_trial(0,[0,0,0],pose)
            end=24 if case=='expired' else 12
            for t in range(end+1):
                pose[2,3]=.05 if case=='static' else t*.0045
                center=[.008 if case=='slip' else 0.,0.,pose[2,3]]
                seen=t>=end-2 and not (case=='missing' and t==end-1)
                held,r=w.update(t,dict(tick=t,center=center) if seen else None,pose,
                                not (case=='no_response' and t==3))
            self.assertEqual(held,case=='valid',case)
            if held:self.assertEqual(r['reason'],'closure_to_trial_comotion')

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
