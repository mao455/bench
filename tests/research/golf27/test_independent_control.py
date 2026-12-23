"""ACT-free production control: synthetic branch isolation plus legal RGB replay."""
import contextlib,importlib,io,json,os,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
CANDIDATE=ROOT/'research/work/golf27/B/rep1/mesh_cartesian_v2'
from b2d.control import JointLayout,Obs
from b2d.lab.golf27.service import GolfSession

class NoActor:
    def __init__(self,block):self.all_actions=block;self.calls=0
    def get_action(self,*args):self.calls+=1;raise AssertionError('ACT was queried')

class IndependentControl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global controller
        cls.module_names={p.stem for p in CANDIDATE.glob('*.py')}
        cls.previous_modules={n:sys.modules.pop(n) for n in cls.module_names if n in sys.modules}
        cls.previous_path=sys.path.copy();sys.path.insert(0,str(CANDIDATE))
        controller=importlib.import_module('controller')
        cls.cwd=Path.cwd()
        groups={side+'_arm':tuple(f'{side}_arm_joint_{index}' for index in range(6)) for side in ('left','right')}
        groups.update({side+'_hand':tuple(f'{side}_finger{finger}_joint{joint}' for finger in range(1,6) for joint in range(1,5)) for side in ('left','right')})
        names=tuple(name for joints in groups.values() for name in joints)
        lower=np.full(len(names),-3.,np.float32);upper=-lower
        lower[names.index('right_finger1_joint1')]=-.1
        initial=np.zeros(len(names),np.float32)
        cls.layout=JointLayout(names,groups,lower,upper,initial)

        cls.rgb={k:np.zeros((480,640,3),np.uint8) for k in ('cam_overhead','cam_wrist_left','cam_wrist_right','cam_stereo_left','cam_stereo_right')}
    def setUp(self):
        import first_ball
        def pose(named,link=None):
            transform=np.eye(4)
            transform[:3,3]=[named.get(joint,0.) for joint in self.layout.groups['right_arm'][:3]]
            return transform
        geometry=SimpleNamespace(check=lambda named:dict(intersections=[]),poses=lambda named:{},names=[])
        with patch.object(first_ball,'Robot',return_value=SimpleNamespace(pose=pose)),patch.object(first_ball,'Routes',return_value=SimpleNamespace(geometry=geometry)),patch.object(first_ball,'hand_bounds',return_value=[]):
            self.policy=controller.Policy(self.layout)
        self.environment_patch=patch.object(self.policy,'environment_current',return_value=True)
        self.environment_patch.start();self.addCleanup(self.environment_patch.stop)

    def test_descent_budget_and_braking(self):
        from first_ball import descent_choice, descent_limit
        geometry=(.29,.20,.26)
        self.assertFalse(descent_choice(1170,*geometry)['expedite'])
        self.assertTrue(descent_choice(1080,*geometry)['expedite'])
        self.assertFalse(descent_choice(1080,.06,.20,.26)['expedite'])
        for distance in np.linspace(.12,.32,15):
            d=distance
            v=0.
            for tick in range(80):
                v+=np.clip(descent_limit(d)-v,-.001,.001)
                if d<=.060:self.assertLessEqual(v,.005001)
                d-=v
                if d<.010:break
            self.assertLess(d,.010)
            self.assertLess(tick+1,distance/.005)

    def recorded_policy(self):
        model=ROOT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf'
        fixture=ROOT/'runs/lab/runs/20261219_225549_0bc53569/audit/layout_episode_001967.json'
        if not model.exists() or not fixture.exists():self.skipTest('recorded geometry integration assets unavailable')
        self.layout=JointLayout.from_dict(json.loads(fixture.read_text()))
        self.policy=controller.Policy(self.layout)
    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.cwd);sys.path[:]=cls.previous_path
        for name in cls.module_names:sys.modules.pop(name,None)
        sys.modules.update(cls.previous_modules)
    def replay(self,block,branch='unknown',real=False):
        p=self.policy;p.reset();p.actor=NoActor(block);p.event=lambda *a,**k:None
        q=self.layout.initial_target.copy()
        with tempfile.TemporaryDirectory() as directory,patch.object(p.routes.geometry,'check',return_value={'intersections':[]}):
            session=GolfSession(p,run=directory);session.dispatch({'command':'reset'});p.actor=NoActor(block)
            if not real:
                p.initial_q=q.copy();p.last_target=q.copy();p.t=398;p.second_started=390;p.B=np.array([.3,.2,.1]);p.mode='second_observe'
                p.entry_observation=lambda *a:(None,{}) if branch=='unknown' else ({'center':[.3,0,.021]}, {})
                if branch=='finished':p.second_finished=True
                if branch=='failed':p.second_failed=True
                if branch=='timeout':p.second_started=100
                if branch=='first_failed':p.second_started=None;p.mode='first_failed'
            result=[]
            frames=sorted((ROOT/'runs/lab/runs/20261219_225549_0bc53569/audit/observations').glob('*.npz')) if real else [None]*6
            if real and not frames:self.skipTest('recorded legal RGB/q unavailable')
            with patch.object(controller,'plan',return_value=(None,{'reason':'finite_search_no_admitted_route'})):
                for frame in frames:
                    if frame is None:rgb=self.rgb
                    else:
                        f=np.load(frame);q=f['q'];rgb={k:f[k] for k in self.rgb}
                    packet={'joint_action':{'qpos':q},'language':'Move the balls into the box in the instructed order.','observation':{k:{'rgb':v} for k,v in rgb.items()}}
                    with contextlib.redirect_stdout(io.StringIO()):action=session.dispatch({'command':'get_action_chunk','observation':packet})
                    result.append(dict(action=action.tolist(),stage=p.mode,t=p.t,started=p.second_started,failed=p.second_failed,finished=p.second_finished,attempts=p.second_attempts,report=p.control_report,last=p.last_target.tolist()))
            self.assertGreater(len(result),0)
            if not real:
                self.assertEqual(len(result),6)
                if branch in ('failed','finished','first_failed'):
                    self.assertEqual(p.second_attempts,0)
                    self.assertIsNone(p.mesh)
                self.assertIsNone(session.dispatch({'command':'close'}))
                self.assertFalse(session.ready)
            self.assertEqual(p.actor.calls,0)
        return json.dumps(result,sort_keys=True)
    def test_complete_blocks_all_fallbacks_and_future_RPC_state(self):
        rng=np.random.default_rng(41);base=np.tile(self.layout.initial_target,(20,1));fingers=[i for i,n in enumerate(self.layout.names) if 'finger' in n]
        blocks=[base.copy() for _ in range(4)];blocks[1][:,fingers]=0;blocks[2][:,fingers]=blocks[2][:,fingers[::-1]];blocks[3][:,fingers]=rng.uniform(-2,2,(20,len(fingers)))
        for branch in ('unknown','no_route','failed','finished','timeout','first_failed'):
            with self.subTest(branch=branch):
                expected=self.replay(blocks[0],branch)
                for block in blocks[1:]:self.assertEqual(expected,self.replay(block,branch),branch)
    def test_legal_recorded_RGB_prefix_is_independent(self):
        self.recorded_policy()
        a=np.zeros((20,len(self.layout.names)));b=a.copy();b[:,[i for i,n in enumerate(self.layout.names) if 'finger' in n]]=1.3
        self.assertEqual(self.replay(a,real=True),self.replay(b,real=True))
    def test_measured_hand_feedback_controls_handoff(self):
        p=self.policy;flags=[]
        for offset in (0.,.2):
            p.reset();p.t=399;p.mode='retain';p.first_retained_count=2;p.last_visible=399;p.C=np.array([.3,.2,.1]);p.B=p.C.copy();p.last_target=self.layout.initial_target.copy()
            q=p.last_target.copy();q[self.layout.names.index('right_finger2_joint1')]+=offset
            with patch.object(controller.FirstBall,'act',return_value=p.last_target[None,:]),contextlib.redirect_stdout(io.StringIO()):p.act(Obs(q,self.rgb,''))
            flags.append(p.second_started is not None)
        self.assertEqual(flags,[True,False])
    def test_coarse_approach_cannot_descend_without_current_refinement(self):
        p=self.policy;p.reset();p.t=350;p.second_started=320;p.coarse_route=True;p.last_target=self.layout.initial_target.copy()
        p.B=np.array([1.,1.,0.])
        p.mesh=SimpleNamespace(active=True,index=0,route={'center':[.4,.3,.02],'box':p.B.tolist(),'table_z_m':-1,'waypoints':[{'name':'approach'}]})
        q=p.last_target.copy();issued=[]
        with patch.object(controller,'held_observe',return_value=([],{'reason':'occluded'})),patch.object(p.routes.geometry,'check',return_value={'intersections':[]}),contextlib.redirect_stdout(io.StringIO()):
            for tick in range(350,383):
                p.t=tick;issued.append(p.act(Obs(q,self.rgb,''))[0])
        self.assertEqual(p.recovery_count,1)
        self.assertFalse(p.second_failed)
        self.assertIsNone(p.mesh)
        self.assertTrue(all(np.array_equal(x,q) for x in issued))

    def test_two_consistent_current_frames_keep_view_for_third_confirmation(self):
        p=self.policy;p.reset();p.t=372;p.second_started=320;p.coarse_route=True;p.last_target=self.layout.initial_target.copy()
        p.B=np.array([1.,1.,0.]);p.refinement_started=360
        p.refinement_history=[None,np.array([.401,.300,.021])]
        p.mesh=SimpleNamespace(active=True,index=0,route={'center':[.4,.3,.02],'box':p.B.tolist(),'table_z_m':-1,'waypoints':[{'name':'approach'}]})
        detection=[{'center':[.401,.300,.021]}]
        with patch.object(controller,'held_observe',return_value=(detection,{})),patch.object(controller,'plan',return_value=(None,{'reason':'finite_route_search_failed'})) as planner,patch.object(controller,'view_plan') as viewer,patch.object(p.routes.geometry,'check',return_value={'intersections':[]}),contextlib.redirect_stdout(io.StringIO()):
            issued=p.act(Obs(p.last_target.copy(),self.rgb,''))[0]
            np.testing.assert_array_equal(issued,p.last_target)
            self.assertFalse(p.refinement_view_attempted);self.assertEqual(planner.call_count,0)
            p.t+=1;p.act(Obs(p.last_target.copy(),self.rgb,''))
        self.assertEqual(planner.call_count,1);self.assertEqual(viewer.call_count,0)

    def test_fractional_stereo_circle_centers_follow_current_image_edges(self):
        import cv2
        from stereo_pair_silhouette import refined_circles,triangulate
        centers=[];pixels=[];scale=8
        for center in ((348.7,177.6),(318.3,177.8)):
            image=np.empty((480*scale,640*scale,3),np.uint8);image[:]=[30,130,160]
            integer_center=tuple(round(value*scale) for value in center)
            cv2.circle(image,integer_center,round(5.5*scale),(185,185,185),-1,lineType=cv2.LINE_AA)
            image=cv2.resize(image,(640,480),interpolation=cv2.INTER_AREA)
            expected=(np.array(integer_center)+.5)/scale-.5
            found=refined_circles(image)
            matches=[item for item in found if np.linalg.norm(np.asarray(item['pixel'][:2])-expected)<.35]
            self.assertEqual(len(matches),1)
            centers.append(expected);pixels.append(matches[0]['pixel'])
        position,_=triangulate(*pixels)
        self.assertLess(abs((pixels[0][0]-pixels[1][0])/(centers[0][0]-centers[1][0])-1),.01)
        self.assertTrue(np.isfinite(position).all())
        self.assertEqual(refined_circles(np.full((480,640,3),180,np.uint8)),[])

    def test_three_current_refinements_are_serializable_before_replanning(self):
        p=self.policy;p.reset();p.t=372;p.second_started=320;p.coarse_route=True;p.last_target=self.layout.initial_target.copy()
        p.B=np.array([1.,1.,0.])
        p.mesh=SimpleNamespace(active=True,index=0,route={'center':[.4,.3,.02],'box':p.B.tolist(),'table_z_m':-1,'waypoints':[{'name':'approach'}]})
        detection=[{'center':[.401,.300,.021]}];output=io.StringIO()
        with patch.object(p,'event',controller.FirstBall.event.__get__(p)),patch.object(controller,'held_observe',return_value=(detection,{})),patch.object(controller,'plan',return_value=(None,{'reason':'finite_route_search_failed'})) as planner,patch.object(p.routes.geometry,'check',return_value={'intersections':[]}),contextlib.redirect_stdout(output):
            for tick in range(372,375):
                p.t=tick;p.act(Obs(p.last_target.copy(),self.rgb,''))
        events=[json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual([e['ready'] for e in events if e.get('skill_event')=='independent_target_refinement'],[False,False,True])
        self.assertEqual(planner.call_count,1)
        self.assertEqual(p.recovery_count,1)
        self.assertFalse(p.second_failed)

    def test_centered_view_precedes_checked_stationary_wrist_refinement(self):
        p=self.policy
        center=[.4,.3,.021]
        observation=Obs(self.layout.initial_target.copy(),self.rgb,'')
        detection=dict(center=center,coarse_only=True)
        route=dict(center=center,box=[1.,1.,0.],table_z_m=-1.,estimated_policy_ticks=51,waypoints=[
            dict(name=name,q=observation.q.tolist()) for name in ('open_over_target','approach')])
        for proposed,first in [(route,'open_over_target'),(None,'approach')]:
            p.reset()
            p.t=372
            p.second_started=320
            p.last_target=observation.q.copy()
            p.B=np.array(route['box'])
            p.mesh_memory.calibration={'plane_corrected':[0,0,-.25]}
            p.mesh_memory.acquired_tick=371
            with patch.object(p,'entry_observation',return_value=(detection,{})), \
                 patch.object(controller,'held_observe',return_value=([dict(center=center)],{})), \
                 patch.object(controller,'view_plan',return_value=(proposed,{})) as view, \
                 patch.object(p,'event'):
                action=p.act(observation)[0]
            view.assert_called_once()
            self.assertEqual(view.call_args.kwargs['center'],center)
            self.assertTrue(p.coarse_route)
            self.assertEqual(p.mesh.route['waypoints'][0]['name'],first)
            np.testing.assert_allclose(action,observation.q,atol=1e-7)
            self.assertEqual(p.control_report['owner'],'independent_view')

    def test_missing_refinement_gets_one_checked_view_then_bounded_failure(self):
        p=self.policy;p.reset();p.second_started=300;p.coarse_route=True;p.last_target=self.layout.initial_target.copy();p.B=np.array([.5,.2,.1])
        route=dict(center=[.4,.3,.02],box=p.B.tolist(),table_z_m=-1,waypoints=[dict(name='approach',q=p.last_target.tolist())])
        p.mesh=SimpleNamespace(active=True,index=0,route=route)
        with patch.object(controller,'held_observe',return_value=([],{})),patch.object(controller,'view_plan',return_value=(route,{})) as planner,patch.object(p.routes.geometry,'check',return_value={'intersections':[]}),contextlib.redirect_stdout(io.StringIO()):
            for tick in range(350,394):p.t=tick;p.act(Obs(p.last_target.copy(),self.rgb,''))
        self.assertEqual(planner.call_count,1)
        self.assertTrue(planner.call_args.kwargs['lateral'])
        self.assertEqual(p.recovery_count,1)
        self.assertFalse(p.second_failed)

    def test_cross_view_refinement_uses_current_stereo_and_preserves_disagreement_gate(self):
        policy=self.policy;policy.reset();policy.configure({'refinement_mode':'cross_view'})
        policy.second_started=320;policy.coarse_route=True;policy.B=np.array([1.,1.,0.])
        policy.last_target=self.layout.initial_target.copy()
        policy.mesh_memory.calibration={'plane_corrected':[0,0,.75]};policy.mesh_memory.acquired_tick=371
        policy.mesh=SimpleNamespace(active=True,index=0,route=dict(center=[.4,.3,-.02],box=policy.B.tolist(),
            table_z_m=-1,waypoints=[dict(name='approach')]))
        current=[dict(center=[.4,.3,.021])]
        def wrist(*args,**kwargs):
            np.testing.assert_allclose(args[5],current[0]['center'])
            return [dict(center=[.43,.3,.021])],{}
        with patch.object(policy.mesh_stereo,'observe',return_value=(current,{})),patch.object(controller,'held_observe',side_effect=wrist),patch.object(controller,'plan') as planner,patch.object(policy,'event'):
            for tick in range(372,375):
                policy.t=tick
                policy.act(Obs(policy.last_target.copy(),self.rgb,''))
        planner.assert_not_called()
        self.assertEqual(policy.refinement_history,[None,None,None])
        self.assertTrue(policy.coarse_route)

    def test_measured_view_recovery_keeps_object_and_phase_guards(self):
        self.recorded_policy()
        from mesh_arm_route import segment,minimum_ticks
        path=ROOT/'runs/lab/studies/golf27/sessions/independent-20261220/G064_reachable_view.json'
        if not path.exists():self.skipTest('requires retained G064 legal-observation route fixture')
        evidence=json.loads(path.read_text());route=evidence['new_route'];p=self.policy
        run=ROOT/'runs/lab/runs/20261220_051806_24f03dbf'
        row=next(json.loads(line) for line in (run/'audit/decisions.jsonl').read_text().splitlines() if json.loads(line)['query']==341)
        q=np.asarray(row['q']);goal=np.asarray(route['waypoints'][0]['q']);center=np.asarray(route['center'])
        accepted,report=segment(p.routes.geometry,p.layout,q,goal,route['table_z_m'],np.asarray(route['box']),avoid_center=center,avoid_radius=.061)
        self.assertTrue(accepted,report)
        self.assertLessEqual(minimum_ticks(q,goal,p.layout)+10,100)
        before=p.robot.pose(dict(zip(p.layout.names,q)))[:3,3]
        after=p.robot.pose(dict(zip(p.layout.names,goal)))[:3,3]
        self.assertLess(np.linalg.norm(after-center),np.linalg.norm(before-center))
        from cartesian_route import view_plan
        from mesh_arm_route import box_visibility
        fresh,report=view_plan(p.robot,p.routes.geometry,p.layout,q,np.asarray(route['box']),
            route['table_z_m'],p.mesh_wrist_prior,600,center=center,lateral=True)
        self.assertIsNotNone(fresh,report)
        endpoint=np.asarray(fresh['waypoints'][0]['q'])
        after=p.robot.pose(dict(zip(p.layout.names,endpoint)))[:3,3]
        expected_height=max(route['table_z_m']+.28,route['box'][2]+.12)
        self.assertGreaterEqual(after[2],expected_height-.004)
        self.assertLess(np.linalg.norm(after-center),np.linalg.norm(before-center))
        prediction=fresh['observation_prediction']
        actual_visibility=box_visibility(p.routes.geometry,p.layout,endpoint,np.asarray(route['box']))
        self.assertEqual(prediction['endpoint_visible'],actual_visibility)
        self.assertGreaterEqual(prediction['endpoint_visible'][0],2)
        self.assertGreaterEqual(prediction['endpoint_visible'][1],4)
        self.assertGreaterEqual(prediction['minimum_visible'][1],4)
        accepted,check=segment(p.routes.geometry,p.layout,q,endpoint,route['table_z_m'],
            np.asarray(route['box']),avoid_center=center,avoid_radius=.061)
        self.assertTrue(accepted,check)
        self.assertLessEqual(minimum_ticks(q,endpoint,p.layout)+10,100)

    def test_contact_first_route_keeps_phase_and_full_path_guards(self):
        self.recorded_policy()
        from mesh_arm_route import segment,minimum_ticks,plan
        path=ROOT/'runs/lab/studies/golf27/sessions/independent-20261220/contact_finer_validation.json'
        if not path.exists():self.skipTest('requires retained G050 legal-observation planning fixture')
        row=json.loads(path.read_text())[-1];route=row['route'];self.assertIsNotNone(route)
        previous=np.asarray(route['entry_q']);layout=self.layout;geometry=self.policy.routes.geometry
        for stage in route['waypoints']:
            q=np.asarray(stage['q']);self.assertLessEqual(minimum_ticks(previous,q,layout)+8,100,stage['name'])
            good,report=segment(geometry,layout,previous,q,route['table_z_m'],np.asarray(route['box']))
            self.assertTrue(good,(stage['name'],report));previous=q
        self.assertEqual([v['name'] for v in route['waypoints'][:3]],['preshape','open_over_target','approach'])
        with patch('mesh_arm_route.minimum_ticks',return_value=109):
            rejected,reason=plan(self.policy.robot,geometry,layout,np.asarray(route['entry_q']),route['center'],route['box'],self.policy.grasps[0],800)
        self.assertIsNone(rejected);self.assertEqual(reason['path']['phase_limit_ticks'],100)

    def test_support_objective_changes_selected_contact_and_keeps_fallback_bounded(self):
        self.recorded_policy()
        import mesh_arm_route
        policy=self.policy;policy.configure(dict(grasp_index=0,grasp_objective='support'))
        candidates=mesh_arm_route.support_shapes(policy.robot,policy.routes.geometry,self.layout,policy.mesh_grasp)
        self.assertGreater(len(candidates),1)
        selected=candidates[0];quality=selected['grasp_quality']
        self.assertTrue(quality['uncertainty']['independent_finger_errors'])
        self.assertEqual(quality['uncertainty']['thumb_lag_rad'],.06)
        self.assertGreater(quality['uncertainty']['samples'],27)
        self.assertLess(quality['worst_horizontal_opposition'],-.5)
        self.assertFalse(quality['force_certificate'])
        self.assertGreater(quality['worst_positive_gap_m'],.005) # Uncertainty remains explicit.
        lowest=min(candidates,key=lambda item:item['grasp_quality']['worst_support_height_m'])
        self.assertLess(quality['depth_m'],lowest['grasp_quality']['depth_m'])
        self.assertLess(quality['worst_positive_gap_m'],lowest['grasp_quality']['worst_positive_gap_m'])
        self.assertNotEqual(selected['closed_hand'],policy.grasps[0]['closed_hand'])
        choices=[]
        def route(*args):
            choices.append(args[6])
            return (None,dict(reason='hard_path_constraint')) if len(choices)==1 else ({},dict(reason='nominal_complete_segment'))
        with patch.object(mesh_arm_route,'_plan_route',side_effect=route):
            result,report=mesh_arm_route.plan(policy.robot,policy.routes.geometry,self.layout,self.layout.initial_target,
                [.4,.3,.021],[1,1,0],policy.mesh_grasp,600)
        self.assertEqual(len(choices),2)
        self.assertEqual(result['grasp']['center_local_m'],candidates[1]['center_local_m'])
        self.assertEqual(report['shape_attempts'][0]['reason'],'hard_path_constraint')
        for parameters in ({'grasp_objective':'unknown'},{'grasp_index':len(policy.grasps)},{'unknown':1}):
            with self.assertRaises(ValueError):policy.configure(parameters)

    def test_three_finger_seed_requires_fit_and_reaches_lower_surface(self):
        self.recorded_policy()
        import mesh_arm_route, trimesh
        p=self.policy
        with self.assertRaisesRegex(ValueError,'support fitting'):
            p.configure(dict(grasp_index=2))
        p.configure(dict(grasp_index=2,grasp_objective='support',support_depth_fraction=.2,
                         support_preload_m=.0016,closure_mode='current_chain_endpoint',transport_route='box_visible'))
        geometry=p.routes.geometry
        grasp,=mesh_arm_route.support_shapes(p.robot,geometry,self.layout,p.mesh_grasp)
        self.assertNotEqual(grasp['center_local_m'],p.grasps[2]['center_local_m'])
        self.assertFalse(grasp['grasp_quality']['force_certificate'])
        q=dict(zip(self.layout.names,self.layout.initial_target))
        q.update(grasp['closed_hand'])
        wrist=p.robot.pose(q)
        center=wrist[:3,:3]@grasp['center_local_m']+wrist[:3,3]
        vertical=np.asarray(grasp['orientation'])[2]@wrist[:3,:3].T
        for finger in (1,2,3):
            nearest=[]
            for j,name in enumerate(geometry.names):
                if not name.startswith(f'right_finger{finger}_'):continue
                T=p.robot.pose(q,name)
                v=T[:3,:3].T@(center-T[:3,3])
                mesh=trimesh.Trimesh(*geometry.meshes[j],process=False)
                point,distance,_=trimesh.proximity.closest_point(mesh,v[None])
                nearest.append((distance[0],vertical@T[:3,:3]@(point[0]-v)))
            distance,height=min(nearest)
            self.assertLess(height,-.003)
            self.assertAlmostEqual(distance,grasp['radius_m']-.0014,delta=.0005)

    def test_partial_rim_measures_current_pixels_and_abstains_without_edges(self):
        import cv2,held_sphere
        anchor=np.array([289.,244.])
        centers=[]
        for x in (282,288):
            image=np.full((480,640,3),190,np.uint8)
            cv2.circle(image,(x,244),25,(90,95,90),-1)
            cv2.rectangle(image,(x+10,212),(x+33,275),(155,155,155),-1)
            found=held_sphere.partial_rims(image,anchor,25.)
            self.assertTrue(found)
            best=min(found,key=lambda row:(-row['coverage'],row['residual_px']))
            self.assertGreaterEqual(best['coverage'],.5)
            self.assertGreaterEqual(sum(count>=8 for count in best['quadrants']),3)
            self.assertLess(abs(best['pixel'][0]-x),2.)
            self.assertLess(abs(best['pixel'][2]-25),2.)
            centers.append(best['pixel'][0])
        self.assertGreater(centers[1]-centers[0],4.)
        blank=np.full((480,640,3),190,np.uint8)
        self.assertEqual(held_sphere.partial_rims(blank,anchor,25.),[])
        cv2.line(blank,(280,180),(280,300),(70,70,70),4)
        self.assertEqual(held_sphere.partial_rims(blank,anchor,25.),[])

    def test_corroborated_continuation_needs_current_arcs_and_recent_loaded_fingers(self):
        import cv2,held_sphere
        prior=held_sphere.continuation_prior
        layout=self.layout
        hand=dict(fingers=[1,2,3])
        q=layout.initial_target.copy()
        last=q.copy()
        last[layout.names.index('right_finger1_joint1')]+=.005
        w=SimpleNamespace(reference_local=np.array([0.,0.,.11]),last_observed_tick=5,history=[])
        args=(np.eye(4),layout,hand,q,last)
        self.assertIsNone(prior(w,6,*args))
        last[layout.names.index('right_finger2_joint1')]+=.006
        self.assertIsNotNone(prior(w,6,*args))
        w.history=[(5,None,None,np.array([.005,0.,.11]))]
        tracked=prior(w,6,*args)
        np.testing.assert_allclose(tracked['search'],w.history[0][3])
        np.testing.assert_allclose(tracked['center'],w.reference_local)
        np.testing.assert_allclose(prior(w,7,*args)['search'],w.reference_local)
        self.assertIsNone(prior(w,16,*args))
        w.reference_local=None
        self.assertIsNone(prior(w,6,*args))
        image=np.full((480,640,3),210,np.uint8)
        estimate=held_sphere.continuation_rim
        center=np.array([320.,240.])
        for scale,warm in ((.7,False),(1.1,False),(.45,False),(.7,True),(1.1,True),(.45,True)):
            image.fill(210)
            self.assertIsNone(estimate(image,center,25.,scale,warm))
            cv2.line(image,(295,165),(295,315),(70,70,70),4)
            self.assertIsNone(estimate(image,center,25.,scale,warm))
            for dx in (-2,2):
                image.fill(210)
                cv2.circle(image,(320+dx,240),25,(105,110,105),-1)
                cv2.rectangle(image,(318,205),(325,275),(165,165,165),-1)
                rim=estimate(image,center,25.,scale,warm)
                self.assertIsNotNone(rim)
                self.assertAlmostEqual(rim['pixel'][0],320+dx,delta=.8)
            self.assertIsNone(estimate(image,center+[40,0],25.,scale,warm))

    def test_contrast_arc_needs_distributed_current_edges_within_fixed_search(self):
        import cv2,held_sphere
        xy=np.array([60.,60.])
        for dx,edge in ((-6,60),(6,66),(17,66),(None,60)):
            image=np.full((120,120,3),200,np.uint8)
            if dx is not None:
                cv2.circle(image,(60+dx,60),25,(106,115,121),-1,cv2.LINE_AA)
            cv2.rectangle(image,(edge,16),(edge+27,104),(155,155,155),-1)
            cv2.line(image,(14,52),(43,74),(155,155,155),9)
            rim=held_sphere.contrast_arc(image,xy,25.)
            if dx in (-6,6):
                self.assertIsNotNone(rim)
                np.testing.assert_allclose(rim['pixel'],[60+dx,60,25],atol=.7)
                self.assertGreaterEqual(rim['coverage'],1/3)
                self.assertGreaterEqual(rim['direction_variance'],.095)
            else:
                self.assertIsNone(rim)
        self.assertIsNone(held_sphere.contrast_arc(image,xy-[40,0],25.))
        self.assertIsNone(held_sphere.contrast_arc(image,xy,np.nan))

    def test_synchronized_closure_keeps_endpoints_and_reduces_midpoint_gap_imbalance(self):
        self.recorded_policy()
        import mesh_arm_route,trimesh
        policy=self.policy;layout=self.layout
        policy.configure(dict(grasp_index=1,grasp_objective='support',support_depth_fraction=.3,closure_mode='surface_sync'))
        grasp=mesh_arm_route.support_shapes(policy.robot,policy.routes.geometry,layout,policy.mesh_grasp)[0]
        opening=layout.initial_target.astype(float).copy();closed=opening.copy()
        for name,value in grasp['open_hand'].items():opening[layout.names.index(name)]=value
        for name,value in grasp['closed_hand'].items():closed[layout.names.index(name)]=value
        nodes,report=mesh_arm_route.synchronized_closure(policy.robot,policy.routes.geometry,layout,opening,closed,grasp)
        self.assertEqual(len(nodes),4);np.testing.assert_array_equal(nodes[-1],closed)
        self.assertTrue(report['endpoint_identical'])
        unchanged=[index for index in range(len(layout.names)) if not any(layout.names[index].startswith(f'right_finger{finger}_joint') for finger in grasp['fingers'])]
        for node in nodes:
            np.testing.assert_array_equal(node[unchanged],opening[unchanged])
            self.assertTrue(np.all(node>=np.minimum(opening,closed)-1e-12))
            self.assertTrue(np.all(node<=np.maximum(opening,closed)+1e-12))
        palm=policy.robot.pose(dict(zip(layout.names,opening)));center=palm[:3,:3]@grasp['center_local_m']+palm[:3,3]
        def gaps(q):
            values=[]
            for finger in grasp['fingers']:
                link=f'right_finger{finger}_tip_link';index=policy.routes.geometry.names.index(link)
                mesh=trimesh.Trimesh(*policy.routes.geometry.meshes[index],process=False)
                pose=policy.robot.pose(dict(zip(layout.names,q)),link)
                _,distance,_=trimesh.proximity.closest_point(mesh,(pose[:3,:3].T@(center-pose[:3,3]))[None,:]);values.append(float(distance[0]-grasp['radius_m']))
            return np.asarray(values)
        self.assertLess(np.ptp(gaps(nodes[1])),np.ptp(gaps((opening+closed)/2)))
        for mode in ('unknown',None,True):
            with self.assertRaises(ValueError):policy.configure(dict(closure_mode=mode))

    def test_chain_timing_tracks_the_closest_link_before_the_unchanged_endpoint(self):
        self.recorded_policy()
        import mesh_arm_route,trimesh
        p=self.policy
        with self.assertRaises(ValueError):
            p.configure(dict(closure_mode='current_chain_endpoint'))
        p.configure(dict(grasp_index=1,grasp_objective='support',support_depth_fraction=.35,
                         support_preload_m=.00175,closure_mode='current_chain_endpoint'))
        g=p.routes.geometry
        grasp=mesh_arm_route.support_shapes(p.robot,g,self.layout,p.mesh_grasp)[0]
        opening=self.layout.initial_target.astype(float).copy()
        closed=opening.copy()
        for v,key in ((opening,'open_hand'),(closed,'closed_hand')):
            for n,a in grasp[key].items():v[self.layout.names.index(n)]=a
        pose=p.robot.pose(dict(zip(self.layout.names,opening)))
        center=pose[:3,:3]@grasp['center_local_m']+pose[:3,3]
        def nearest(q):
            named=dict(zip(self.layout.names,q))
            def gap(name):
                mesh=trimesh.Trimesh(*g.meshes[g.names.index(name)],process=False)
                T=p.robot.pose(named,name)
                point=T[:3,:3].T@(center-T[:3,3])
                return trimesh.proximity.closest_point(mesh,point[None])[1][0]-grasp['radius_m']
            return [min(gap(n) for n in g.names if n.startswith(f'right_finger{f}_')) for f in grasp['fingers']]
        args=(p.robot,g,self.layout,opening,closed)
        old,_=mesh_arm_route.synchronized_closure(*args,dict(grasp,closure_mode='current_surface_endpoint'),absolute_gaps=True)
        self.assertLess(nearest(old[1])[2],0.)
        nodes,report=mesh_arm_route.synchronized_closure(*args,grasp,absolute_gaps=True)
        self.assertEqual(report['surface'],'whole_finger')
        for node,gap in zip(nodes[:-1],(.006,.003,.0016)):
            np.testing.assert_allclose(nearest(node),gap,atol=.0001)
        np.testing.assert_array_equal(nodes[-1],closed)

    def test_transport_rate_is_bounded_and_included_in_route_time(self):
        self.recorded_policy()
        import mesh_arm_route
        policy=self.policy;layout=self.layout
        policy.configure(dict(transport_arm_step=.015))
        self.assertEqual(policy.mesh_grasp['transport_arm_step'],.015)
        start=layout.initial_target.astype(float).copy();goal=start.copy()
        goal[layout.names.index(layout.groups['right_arm'][0])]+=.9
        self.assertEqual(mesh_arm_route.phase_ticks(start,goal,layout,'transport',.015),60)
        # Trial uses its own 0.014 rad step and three extra ramp ticks.
        self.assertEqual(mesh_arm_route.phase_ticks(start,goal,layout,'trial_lift',.015),68)
        for invalid in (0.,.009,.041,float('inf'),float('nan'),True,None):
            with self.assertRaises(ValueError):policy.configure(dict(transport_arm_step=invalid))
        policy.configure(dict(transport_route='box_visible'))
        self.assertEqual(policy.mesh_grasp['transport_route'],'box_visible')
        for invalid in ('unknown',True,None):
            with self.assertRaises(ValueError):policy.configure(dict(transport_route=invalid))

    def test_support_preload_closes_both_nominal_surfaces_with_bounded_joints(self):
        self.recorded_policy()
        import mesh_arm_route
        policy=self.policy
        policy.configure(dict(grasp_index=0,grasp_objective='support',support_preload_m=.004))
        candidates=mesh_arm_route.support_shapes(policy.robot,policy.routes.geometry,self.layout,policy.mesh_grasp)
        self.assertTrue(candidates)
        for candidate in candidates:
            quality=candidate['grasp_quality']
            self.assertFalse(quality['force_certificate'])
            self.assertEqual({row['finger'] for row in quality['nominal_surfaces']},{1,2})
            self.assertTrue(all(row['gap_m']<-.002 for row in quality['nominal_surfaces']))
            for name,value in candidate['closed_hand'].items():
                index=self.layout.names.index(name)
                self.assertGreaterEqual(value,self.layout.lower[index]+.08-1e-6)
                self.assertLessEqual(value,self.layout.upper[index]-.08+1e-6)
            self.assertTrue(all(row['nominal_gap_m']>=.008 for row in quality['opposing_preposition']['fingers'].values()))
        for value in (-.001,.0061,float('nan'),True):
            with self.assertRaises(ValueError):policy.configure(dict(grasp_objective='support',support_preload_m=value))
        with self.assertRaises(ValueError):policy.configure(dict(grasp_objective='travel',support_preload_m=.004))

    def test_three_finger_preshape_also_positions_original_nearest_finger(self):
        self.recorded_policy()
        import mesh_arm_route
        policy=self.policy;policy.configure(dict(grasp_index=1,grasp_objective='support',support_preload_m=0.))
        candidates=mesh_arm_route.support_shapes(policy.robot,policy.routes.geometry,self.layout,policy.mesh_grasp)
        selected=next(item for item in candidates if abs(item['grasp_quality']['depth_m']-.0063)<1e-8)
        report=selected['grasp_quality']['opposing_preposition']
        self.assertEqual(set(report['fingers']),{'1','2','3'})
        nearest=report['fingers'][str(report['original_nearest_finger'])]
        self.assertGreater(nearest['fraction'],0.)
        self.assertGreaterEqual(nearest['nominal_gap_m'],.008)
        self.assertLess(nearest['nominal_gap_m'],.010)

    def test_fine_stereo_requires_measured_contours_even_when_hough_is_plausible(self):
        import stereo_pair_silhouette as stereo
        proposal=dict(pixel=[349.5,175.5,4.6])
        rim=dict(pixel=[348.46,178.21,5.17],source='closed_edge_ellipse')
        with patch.object(stereo,'circles',return_value=[proposal]),patch.object(stereo,'edge_circles',return_value=[]):
            self.assertEqual(stereo.refined_circles(self.rgb['cam_stereo_left']),[])
        with patch.object(stereo,'circles',return_value=[proposal]),patch.object(stereo,'edge_circles',return_value=[rim]):
            found=stereo.refined_circles(self.rgb['cam_stereo_left'])
        self.assertEqual(found[0]['pixel'],rim['pixel'])
        self.assertEqual(found[0]['source'],'current_closed_edge_refinement')
        self.assertEqual(rim['source'],'closed_edge_ellipse')

    def test_fixed_support_depth_preserves_shape_and_cannot_fall_back_to_other_depth(self):
        self.recorded_policy()
        import mesh_arm_route
        policy=self.policy
        policy.configure(dict(grasp_index=1,grasp_objective='support',support_preload_m=.0015))
        full=mesh_arm_route.support_shapes(policy.robot,policy.routes.geometry,self.layout,policy.mesh_grasp)
        original=next(item for item in full if abs(item['grasp_quality']['depth_m']-.0063)<1e-8)
        policy.configure(dict(grasp_index=1,grasp_objective='support',support_preload_m=.0015,support_depth_fraction=.3))
        fixed=mesh_arm_route.support_shapes(policy.robot,policy.routes.geometry,self.layout,policy.mesh_grasp)
        self.assertEqual(len(fixed),1)
        for key in ('closed_hand','open_hand','center_local_m','grasp_quality'):
            self.assertEqual(fixed[0][key],original[key])
        with patch.object(mesh_arm_route,'_plan_route',return_value=(None,dict(reason='original_path_rejected'))) as planner:
            route,report=mesh_arm_route.plan(policy.robot,policy.routes.geometry,self.layout,self.layout.initial_target,
                [.4,.3,.021],[1,1,0],policy.mesh_grasp,600)
        self.assertIsNone(route)
        self.assertEqual(planner.call_count,1)
        policy.configure(dict(grasp_index=1,grasp_objective='support',support_preload_m=.0015,support_depth_fraction=.35))
        intermediate=mesh_arm_route.support_shapes(policy.robot,policy.routes.geometry,self.layout,policy.mesh_grasp)
        self.assertEqual(len(intermediate),1)
        self.assertAlmostEqual(intermediate[0]['grasp_quality']['depth_m'],.00735)
        self.assertEqual(policy.parameters['support_depth_fraction'],.35)
        for value in (-.1,.1,.36,.5,float('nan'),True,'0.3'):
            with self.assertRaises(ValueError):policy.configure(dict(grasp_objective='support',support_depth_fraction=value))
        with self.assertRaises(ValueError):policy.configure(dict(grasp_objective='travel',support_depth_fraction=.3))

    def test_staged_opening_reserves_target_motion_for_every_finger_link(self):
        self.recorded_policy()
        import mesh_arm_route
        policy=self.policy;parameters=dict(grasp_index=1,grasp_objective='support',support_preload_m=.0015,support_depth_fraction=.35)
        policy.configure(parameters)
        original=mesh_arm_route.support_shapes(policy.robot,policy.routes.geometry,self.layout,policy.mesh_grasp)[0]
        policy.configure(dict(parameters,transport_route='box_visible'))
        selected=mesh_arm_route.support_shapes(policy.robot,policy.routes.geometry,self.layout,policy.mesh_grasp)[0]
        for key in ('closed_hand','center_local_m'):
            self.assertEqual(selected[key],original[key])
        self.assertEqual(selected['precontact_target_clearance_m'],.0085)
        q=self.layout.initial_target.astype(float).copy()
        for name,value in selected['open_hand'].items():q[self.layout.names.index(name)]=value
        pose=policy.robot.pose(dict(zip(self.layout.names,q)))
        center=pose[:3,:3]@selected['center_local_m']+pose[:3,3]
        shifts=[np.array([.003*np.cos(angle),.003*np.sin(angle),z])
                for angle in np.linspace(0.,2*np.pi,8,endpoint=False) for z in (-.0015,.0015)]
        for finger in selected['fingers']:
            self.assertTrue(mesh_arm_route.finger_clearance(policy.routes.geometry,self.layout,q,center,.021+.0085,finger))
            for shift in shifts:
                self.assertTrue(mesh_arm_route.finger_clearance(policy.routes.geometry,self.layout,q,center+shift,.021+.005,finger))

    def test_stereo_horizontal_retention_keeps_current_identity_and_support_screens(self):
        from stereo_pair_silhouette import retain_stereo_horizontal
        from multi_view_gate import select
        proposal=dict(center=[.69,.41,.03],triangulated_center=[.70,.40,.02],pair_check=dict(accepted=True))
        alternate=retain_stereo_horizontal([proposal])
        self.assertEqual(proposal['center'],[.69,.41,.03])
        self.assertEqual(alternate[0]['center'],[.70,.40,.03])
        self.assertEqual(alternate[0]['pair_check'],proposal['pair_check'])
        self.assertFalse(retain_stereo_horizontal([dict(proposal,triangulated_center=[float('nan'),0.,0.])]))
        wrist=[dict(center=[.71,.40,.03])]
        self.assertIsNotNone(select(alternate,wrist,20,20,20)[0])
        self.assertIsNone(select(alternate,wrist,20,20,19)[0])
        self.assertIsNone(select(alternate,[dict(center=[.73,.40,.03])],20,20,20)[0])
        self.policy.configure(dict(refinement_mode='stereo_anchor'))
        self.assertEqual(self.policy.parameters['refinement_mode'],'stereo_anchor')

    def test_observation_route_rejects_hidden_capture_even_when_motion_is_clear(self):
        import mesh_arm_route
        p=self.policy;p.configure(dict(grasp_index=0,grasp_objective='travel',entry_route='observe'))
        q=self.layout.initial_target.copy()
        with patch.object(mesh_arm_route,'solutions',return_value=([(q,{})],[])),patch.object(mesh_arm_route,'clear',return_value=(True,{})),patch.object(mesh_arm_route,'segment',return_value=(True,{})),patch.object(mesh_arm_route,'box_visibility',return_value=[5,0]):
            route,report=mesh_arm_route._plan_route(p.robot,p.routes.geometry,self.layout,q,[.4,.3,.021],[.6,.1,.15],p.mesh_grasp,800)
        self.assertIsNone(route)
        self.assertEqual(report['endpoint_candidates'],0)
        self.assertTrue(any(item.get('reason')=='capture_blocks_all_nominal_stereo_box_rays' for row in report['records'] for item in row['rejections']))

    def test_open_approach_rejects_target_crossing_without_blocking_intended_closure(self):
        import mesh_arm_route
        policy=self.policy;policy.configure(dict(grasp_index=0,grasp_objective='travel'))
        q=self.layout.initial_target.copy();checks=[]
        def target_crossing(*args,**kwargs):
            checks.append(kwargs)
            return (False,dict(reason='coarse_target_clearance')) if kwargs.get('avoid_center') is not None else (True,{})
        with patch.object(mesh_arm_route,'solutions',return_value=([(q,{})],[])),patch.object(mesh_arm_route,'clear',return_value=(True,{})),patch.object(mesh_arm_route,'fit_local',return_value=(q,{})),patch.object(mesh_arm_route,'segment',side_effect=target_crossing),patch.object(mesh_arm_route,'drop_clear',return_value=(True,{})),patch.object(mesh_arm_route,'box_visibility',return_value=[5,5]):
            route,report=mesh_arm_route._plan_route(policy.robot,policy.routes.geometry,self.layout,q,[.4,.3,.021],[1.,1.,0.],policy.mesh_grasp,800)
        self.assertIsNone(route)
        self.assertGreater(report['endpoint_candidates'],0) # Closing contact is allowed.
        self.assertTrue(any(row.get('reason')=='finite_visible_approach_IK_missed' for row in report['records']))
        target_checks=[check for check in checks if check.get('avoid_center') is not None]
        self.assertTrue(target_checks)
        self.assertTrue(all(abs(check['avoid_radius']-.026)<1e-9 for check in target_checks))

    def test_open_approach_rejects_between_sample_crossing(self):
        import fcl
        from path_geometry import Geometry
        from mesh_arm_route import open_arm_path
        g=Geometry.__new__(Geometry)
        g.names=['right_palm_link','left_palm_link']
        g.required=['turn']
        g.roots=['base']
        axis=np.array([0.,0.,1.])
        offset=np.eye(4)
        offset[0,3]=.25
        fixed=offset.copy()
        g.joints=[('base','pivot','turn','revolute',np.eye(4),axis),
                  ('pivot',g.names[0],'mount','fixed',offset,axis),
                  ('base',g.names[1],'other','fixed',fixed,axis)]
        g.centers=np.zeros((2,3))
        g.half=np.full((2,3),.0005)
        g.bounds=np.stack([-g.half,g.half],axis=1)
        g.models=[fcl.Box(.001,.001,.001) for _ in g.names]
        g.pairs=np.array([[0,1]])
        layout=SimpleNamespace(names=['turn'])
        # All three samples are clear. The moving box passes through the
        # stationary box at zero radians, one quarter of the way along.
        for angle in (-.012,.012,.036):
            self.assertFalse(g.check({'turn':angle})['intersections'])
        self.assertTrue(g.check({'turn':0.})['intersections'])
        ok,report=open_arm_path(g,layout,[-.012],[.036])
        self.assertFalse(ok)
        self.assertEqual(report['pair'],g.names)
        self.assertLessEqual(report['gap_m'],0.)
        fixed[0,3]+=.008
        self.assertTrue(open_arm_path(g,layout,[-.012],[.036])[0])

    def test_nominal_container_visibility_distinguishes_blocked_camera_rays(self):
        from mesh_arm_route import box_visibility,segment
        vertices=np.array([[-2.,-2.,.45],[2.,-2.,.45],[2.,2.,.55],[-2.,2.,.55]])
        geometry=SimpleNamespace(names=['upper_arm_link'],meshes=[(vertices,np.array([[0,1,2],[0,2,3]]))],
            bounds=np.array([[vertices.min(0),vertices.max(0)]]),
            check=lambda named:dict(intersections=[]),poses=lambda named:{'upper_arm_link':np.eye(4)})
        measured=self.layout.initial_target.copy();box=np.array([.6,.1,.17])
        clear,_=segment(geometry,self.layout,measured,measured,0.,box)
        self.assertTrue(clear)
        self.assertEqual(box_visibility(geometry,self.layout,measured,box),[0,0])
        transform=np.eye(4);transform[0,3]=10.
        geometry.poses=lambda named:{'upper_arm_link':transform}
        self.assertEqual(box_visibility(geometry,self.layout,measured,box),[5,5])
        from stereo_surface import ORIGIN
        from vision import base
        midpoint=(base(ORIGIN)+box)/2
        geometry.bounds=np.array([[midpoint-.025,midpoint+.025]])
        geometry.poses=lambda named:{'upper_arm_link':np.eye(4)}
        overhead,paired=box_visibility(geometry,self.layout,measured,box)
        self.assertEqual(overhead,5)
        self.assertLess(paired,5)

    def test_observation_prediction_counts_slow_final_approach(self):
        import mesh_arm_route
        start=self.layout.initial_target.copy();goal=start.copy()
        goal[self.layout.names.index(self.layout.groups['right_arm'][0])]+=.30
        with patch.object(mesh_arm_route,'box_visibility',return_value=[5,0]):
            ordinary=mesh_arm_route.observation_path(None,self.layout,start,[goal],[.6,.1,.15])
            slow=mesh_arm_route.observation_path(None,self.layout,start,[goal],[.6,.1,.15],final_stage='approach')
        self.assertGreaterEqual(slow['occluded_motion_ticks'],20.)
        self.assertGreater(slow['occluded_motion_ticks'],ordinary['occluded_motion_ticks']*2)

    def test_orange_cloth_does_not_select_yellow_tennis(self):
        from vision import orange
        source=ROOT/'runs/lab/runs/20261220_030820_d6e3ad14/audit/observations/1974_1.npz'
        if not source.exists():self.skipTest('requires the retained G051 RGB counterexample')
        frame=np.load(source);detection=orange(frame['cam_overhead'])
        self.assertIsNotNone(detection)
        # Independently inspected RGB annotation; no simulator position is used.
        self.assertLess(np.linalg.norm(np.asarray(detection['pixel'][:2])-[420,237]),8)
        self.assertEqual(detection['source'],'orange_closed_gray_region')

    def test_textured_cloth_circle_only_requests_coarse_view(self):
        import h5py
        from chromatic_circles import texture_circles
        from b2d.lab.golf27.signals import load_current
        run=ROOT/'runs/lab/runs/20261220_053551_399c9b52'
        files=list((run/'recordings').rglob('*.hdf5'))
        if not files:self.skipTest('requires G065 retained RGB/q counterexample')
        self.assertEqual(texture_circles(np.full((480,640,3),180,np.uint8)),[])
        evidence=json.loads((ROOT/'runs/lab/studies/golf27/sessions/independent-20261220/G065_texture_coarse_validation.json').read_text())
        with h5py.File(files[0]) as data:
            obs,_=load_current(run,1985,310,data)
        candidates=texture_circles(obs.rgb['cam_overhead'])
        self.assertEqual(len(candidates),1)
        # Visible circle independently annotated in RGB, not simulator position.
        self.assertLess(np.linalg.norm(np.asarray(candidates[0]['pixel'][:2])-[362,111]),3)
        for row in evidence['rows'][:3]:
            self.assertTrue(row['candidates'][0]['coarse_only'])
            self.assertEqual(row['candidates'][0]['source'],'current_overhead_texture_supported_coarse')

    def test_wrist_edge_recovers_visible_ball_without_relaxing_support(self):
        self.recorded_policy()
        import h5py
        from vision import wrist_ball,orange_edges
        from b2d.lab.golf27.signals import load_current
        run=ROOT/'runs/lab/runs/20261220_034726_7f5a883c'
        files=list((run/'recordings').rglob('*.hdf5'))
        if not files:self.skipTest('requires retained G056 legal RGB/q counterexample')
        events=[json.loads(line) for line in (run/'policy.log').read_text().splitlines() if line.startswith('{')]
        previous=next(e['center'] for e in events if e.get('tick')==99 and e.get('skill_event')=='decision')
        source=next(e['calibration'] for e in events if e.get('tick')==100 and e.get('skill_event')=='attempt27_supported_source')
        support_z=source['plane_corrected'][2]-.75
        with h5py.File(files[0]) as data:obs,_=load_current(run,1979,100,data)
        cal=self.policy.calibration['right'];T=self.policy.robot.pose(dict(zip(self.layout.names,obs.q)),'wrist_3_link')@np.array(cal['mount'])
        detection=wrist_ball(obs.rgb['cam_wrist_right'],T,np.array(cal['K']),np.array(cal['dist']),.05,np.array(previous),support_z)
        self.assertIsNotNone(detection)
        self.assertLess(np.linalg.norm(np.array(detection['pixel'][:2])-[315,326]),4)
        self.assertEqual(detection['source'],'supported_current_edge_bearing')
        self.assertAlmostEqual(detection['center'][2],support_z+.05)
        self.assertEqual(orange_edges(np.full((480,640,3),[230,160,20],np.uint8)),[])

    def test_color_bearing_uses_current_support_only_when_apparent_size_agrees(self):
        import vision
        pose=np.eye(4);pose[:3,:3]=np.diag([1.,-1.,-1.]);pose[2,3]=.5
        ray=np.array([0.,0.,1.]);alpha=np.arcsin(.05/.46)
        proposal=([320.,240.,18.],ray,alpha,.9)
        with patch.object(vision,'circle_candidates',return_value=[proposal]):
            raw=vision.wrist_ball(self.rgb['cam_wrist_right'],pose,np.eye(3),np.zeros(4),.05,[0,0,.04])
            supported=vision.wrist_ball(self.rgb['cam_wrist_right'],pose,np.eye(3),np.zeros(4),.05,[0,0,.04],support_z=.01)
            invalid=vision.wrist_ball(self.rgb['cam_wrist_right'],pose,np.eye(3),np.zeros(4),.05,[0,0,.04],support_z=.3)
        self.assertAlmostEqual(raw['center'][2],.04)
        self.assertAlmostEqual(supported['center'][2],.06)
        self.assertEqual(supported['source'],'supported_current_color_bearing')
        self.assertIsNone(invalid)

    def test_fragmented_wrist_rim_requires_support_and_current_anchor(self):
        self.recorded_policy()
        import h5py,held_sphere
        from b2d.lab.golf27.signals import load_current
        run=ROOT/'runs/lab/runs/20261220_055722_900cdb84'
        files=list((run/'recordings').rglob('*.hdf5'))
        if not files:self.skipTest('requires G066 retained RGB/q counterexample')
        events=[json.loads(line) for line in (run/'policy.log').read_text().splitlines() if line.startswith('{')]
        entry=next(e for e in events if e.get('status')=='nominal_route_available')
        anchor=np.array(entry['selected_center']);table=entry['selected_route']['table_z_m'];p=self.policy
        layout=JointLayout.from_dict(json.loads((run/'audit/layout.json').read_text()));centers=[]
        with h5py.File(files[0]) as data:
            for tick in (349,350,351):
                obs,_=load_current(run,1986,tick,data)
                args=(obs,p.robot,p.routes.geometry,layout.names,p.mesh_wrist_prior,anchor,table)
                found,_=held_sphere.observe(*args,supported=True)
                self.assertEqual(len(found),1)
                x,y,w,h=found[0]['pixel_bounds']
                self.assertTrue(x<323<x+w and y<248<y+h) # Independent RGB annotation.
                centers.append(np.asarray(found[0]['center']))
                with patch.object(held_sphere,'texture_circles',return_value=[]) as texture:
                    held_sphere.observe(*args,supported=False)
                    texture.assert_not_called() # No supported-circle possession claim.
                wrong,_=held_sphere.observe(*args[:5],anchor+np.array([.2,0,0]),table,supported=True)
                self.assertEqual(wrong,[])
        self.assertLess(max(np.linalg.norm(c-centers[-1]) for c in centers),.008)

    def test_open_thumb_has_dynamic_limit_reserve_before_descent(self):
        import first_ball
        p=self.policy;p.reset();p.t=2;p.last_target=self.layout.initial_target.copy()
        thumb=self.layout.names.index('right_finger1_joint1');last=p.last_target.copy()
        with patch.object(first_ball,'orange',return_value=None),patch.object(first_ball,'wrist_ball',return_value=None),patch.object(first_ball,'multiview',return_value=None),patch.object(p.box_tracker,'update',return_value=None),patch.object(p.routes.geometry,'check',return_value={'intersections':[]}),contextlib.redirect_stdout(io.StringIO()):
            for tick in range(2,6):
                p.t=tick;action=first_ball.Policy.act(p,Obs(p.last_target.copy(),self.rgb,''))[0]
                self.assertLessEqual(abs(float(action[thumb]-p.last_target[thumb])),.080001)
                p.last_target=action
        self.assertGreaterEqual(float(action[thumb]),float(self.layout.lower[thumb])+.15999)
        arms=[self.layout.names.index(n) for group in ('left_arm','right_arm') for n in self.layout.groups[group]]
        np.testing.assert_array_equal(action[arms],last[arms])

    def test_airborne_first_ball_never_uses_support_projection(self):
        import first_ball
        p=self.policy
        for stage in ('descend','test_lift','transport','release'):
            p.reset();p.t=100;p.mode=stage;p.last_target=self.layout.initial_target.copy()
            p.C=np.array([.4,.25,.03]);p.goal=p.robot.pose(dict(zip(self.layout.names,p.last_target)))[:3,3].copy()
            p.support_source.plane=np.array([0.,0.,.73]);p.support_source.observed=99
            with patch.object(first_ball,'wrist_ball',return_value=None) as detector,patch.object(first_ball,'orange',return_value=None),patch.object(first_ball,'multiview',return_value=None),patch.object(p.support_source,'choose',return_value=(None,{})),patch.object(p.box_tracker,'update',return_value=None),contextlib.redirect_stdout(io.StringIO()):
                first_ball.Policy.act(p,Obs(p.last_target.copy(),self.rgb,''))
            for call in detector.call_args_list:
                if stage=='descend':self.assertAlmostEqual(call.kwargs['support_z'],-.02)
                else:self.assertIsNone(call.kwargs['support_z'])

    def test_detour_keeps_total_phase_limit_and_object_clearance(self):
        self.recorded_policy()
        from mesh_arm_route import segment,minimum_ticks
        source=ROOT/'runs/lab/studies/golf27/sessions/independent-20261220/supported_detour_validation.json'
        if not source.exists():self.skipTest('requires retained G052 planning fixture')
        evidence=json.loads(source.read_text());route=evidence['route'];previous=np.array(route['entry_q'])
        for stage in route['waypoints']:
            nodes=stage.get('cartesian_nodes',[stage['q']]);cost=0
            for node in nodes:
                goal=np.asarray(node);cost+=minimum_ticks(previous,goal,self.layout)+(2 if 'cartesian_nodes' in stage else 0)
                good,report=segment(self.policy.routes.geometry,self.layout,previous,goal,route['table_z_m'],np.array(route['box']))
                self.assertTrue(good,(stage['name'],report));previous=goal
            self.assertLessEqual(cost+8,100,stage['name'])
        q=np.array(route['entry_q']);palm=self.policy.robot.pose(dict(zip(self.layout.names,q)))[:3,3]
        good,report=segment(self.policy.routes.geometry,self.layout,q,q,route['table_z_m'],np.array(route['box']),avoid_center=palm,avoid_radius=.06)
        self.assertFalse(good);self.assertEqual(report['reason'],'coarse_target_clearance')

    def test_registration_samples_face_interiors_without_changing_coarse_model(self):
        from support_registration import model_vertices
        vertices=np.array([[0.,0.,0.],[1.,0.,0.],[1.,1.,0.],[0.,1.,0.]])
        geometry=SimpleNamespace(meshes=[(vertices.copy(),np.array([[0,1,2],[0,2,3]]))])
        np.testing.assert_array_equal(model_vertices(geometry,0),vertices)
        dense=model_vertices(geometry,0,dense=True)
        self.assertLess(np.linalg.norm(dense-[.5,.5,0.],axis=1).min(),.02)
        self.assertTrue(np.all(dense>=0));self.assertTrue(np.all(dense<=1))
        self.assertTrue(np.all(dense[:,2]==0))
        fresh=SimpleNamespace(meshes=geometry.meshes)
        np.testing.assert_array_equal(dense,model_vertices(fresh,0,dense=True))
        np.testing.assert_array_equal(model_vertices(geometry,0),vertices)
        np.testing.assert_array_equal(geometry.meshes[0][0],vertices)

    def test_current_rim_needs_all_sides_in_this_image(self):
        import cv2
        from box_tracker import current_rim
        rgb=np.random.default_rng(2).integers(0,160,(480,640,3),dtype=np.uint8)
        corners=np.array([[140,150],[330,150],[330,275],[140,275]],np.int32)
        cv2.polylines(rgb,[corners],True,(255,255,255),3)
        ref=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
        moved=np.roll(rgb,4,axis=1)
        result=current_rim(moved,corners,ref)
        np.testing.assert_allclose(result['translation_px'],[4.,0.],atol=.2)
        for bad in (np.zeros_like(rgb),np.roll(rgb,60,axis=1)):
            self.assertIsNone(current_rim(bad,corners,ref))
        moved[120:300,110:178]=0
        self.assertIsNone(current_rim(moved,corners,ref))

    def test_rigid_surface_sampling_starts_only_after_first_ball_handoff(self):
        import support_source
        p=self.policy;source=p.support_source;p.t=100;p.mode='retain';p.radius=.05
        obs=Obs(self.layout.initial_target.copy(),self.rgb,'')
        for started in (None,90):
            p.second_started=started;source.attempted=None;source.observed=50
            source.surface.last_surface=object()
            with patch.object(source.surface,'detect'),patch.object(support_source,'register_consensus',return_value={'available':False}) as register:
                source.choose(p,obs,None,[])
            self.assertEqual(register.call_args.kwargs['dense'],started is not None)
            self.assertEqual(source.observed,50)

    def test_missing_calibration_is_resampled_after_handoff(self):
        p=self.policy;p.reset();p.second_started=300;p.t=320;p.last_target=self.layout.initial_target.copy()
        with patch.object(p.support_source,'choose',return_value=(None,{})) as choose,patch.object(p,'entry_observation',return_value=(None,{})),patch.object(p.routes.geometry,'check',return_value={'intersections':[]}),contextlib.redirect_stdout(io.StringIO()):
            p.act(Obs(p.last_target.copy(),self.rgb,''))
        choose.assert_called_once()

    def test_container_identity_requires_cross_view_agreement(self):
        from stereo_surface import StereoSurface
        from box_tracker import BoxTracker
        source=ROOT/'runs/lab/runs/20261220_044114_9436acb8/audit/observations'
        if not source.exists():self.skipTest('requires retained G060 legal RGB counterexample')
        observer=StereoSurface();tracker=BoxTracker()
        for path in sorted(source.glob('*.npz')):
            raw=np.load(path);reference=tracker.update(raw['cam_overhead'])
            self.assertIsNotNone(reference)
            d,report=observer.box(raw['cam_stereo_left'],raw['cam_stereo_right'],reference['center'])
            self.assertIsNotNone(d);self.assertEqual(report['matched'],1)
            self.assertLess(np.linalg.norm(d['center'][:2]-reference['center'][:2]),.08)
            self.assertGreater(len(report['candidates']),1)
        missing,_=observer.box(raw['cam_stereo_left'],raw['cam_stereo_right'])
        wrong,_=observer.box(raw['cam_stereo_left'],raw['cam_stereo_right'],[3.,3.,.1])
        self.assertIsNone(missing);self.assertIsNone(wrong)

    def test_precontact_high_silhouette_is_rejected_but_lift_is_not(self):
        p=self.policy;p.reset();p.radius=.05;p.t=59;p.mode='approach'
        source=p.support_source;source.attempted=58;source.observed=58
        source.plane=np.array([0.,0.,.7363185888152133])
        high=dict(center=np.array([.30359677595656925,.3153044930650073,.2466207942605606]),source='orange_closed_gray_region',fill=1.)
        obs=Obs(self.layout.initial_target.copy(),self.rgb,'')
        rejected,report=source.choose(p,obs,high,[])
        self.assertIsNone(rejected)
        self.assertGreater(report['precontact_high_rejected'][0]['height_above_support_m'],.20)
        supported=dict(center=np.array([.428,.292,.04]),source='fresh_right_wrist',fill=.9)
        chosen,_=source.choose(p,obs,high,[supported])
        self.assertIs(chosen,supported)
        p.mode='test_lift';chosen,report=source.choose(p,obs,high,[])
        self.assertIs(chosen,high);self.assertEqual(report['precontact_high_rejected'],[])

    def test_first_ball_unreachable_stage_fails_in_finite_time(self):
        import first_ball
        p=self.policy;p.reset();p.t=240;p.mode='approach';p.age=180
        p.last_target=self.layout.initial_target.copy()
        with contextlib.redirect_stdout(io.StringIO()):action=first_ball.Policy.act(p,Obs(p.last_target.copy(),self.rgb,''))
        self.assertEqual(p.mode,'first_failed')
        np.testing.assert_array_equal(action,p.last_target[None,:])

    def test_measured_limit_trend_relaxes_pressure_without_reclosing(self):
        p=self.policy;p.reset();p.mode='close';p.last_target=self.layout.initial_target.copy()
        q=p.last_target.copy();opened=p.prior['open_hand'];closed=p.prior['closed_hand']
        self.assertEqual(p.guarded_grip(q,opened),closed)
        distal=self.layout.names.index('right_finger2_joint4')
        proximal=self.layout.names.index('right_finger2_joint1')
        p.last_target[proximal]=closed['right_finger2_joint1']
        q[distal]=self.layout.lower[distal]+.10;p.previous_hand_q=q.copy()
        q[distal]-=.05
        with contextlib.redirect_stdout(io.StringIO()):goal=p.guarded_grip(q,opened)
        self.assertLess(goal['right_finger2_joint1'],closed['right_finger2_joint1'])
        self.assertEqual(goal['right_finger3_joint1'],closed['right_finger3_joint1'])
        p.mode='test_lift';q[distal]+=.10
        self.assertEqual(p.guarded_grip(q,opened),goal)
        p.mode='retry_open';self.assertEqual(p.guarded_grip(q,opened),closed)

    def test_real_prelimit_measurements_trigger_before_old_fault(self):
        self.recorded_policy()
        source=ROOT/'runs/lab/runs/20261220_041520_3252dba3/audit/decisions.jsonl'
        if not source.exists():self.skipTest('requires retained G059 measured q counterexample')
        p=self.policy;p.reset();p.mode='close';p.last_target=self.layout.initial_target.copy();first=None
        with contextlib.redirect_stdout(io.StringIO()):
            for line in source.read_text().splitlines():
                e=json.loads(line);tick=e['query']-1
                if tick<139:continue
                if tick>146:break
                goal=p.guarded_grip(e['q'],p.prior['open_hand'])
                if first is None and 'right_finger2_joint1' in p.grip_caps:first=tick
                p.last_target=np.asarray(e['action'][0])
        self.assertIsNotNone(first);self.assertLess(first,146)
        # This is an open-loop command test, not proof of prevented physical overshoot.

    def test_missing_container_terminates_bounded_reobservation(self):
        p=self.policy;p.reset();p.t=300;p.age=40;p.mode='await_box'
        p.last_target=self.layout.initial_target.copy();q=p.last_target.copy()
        with patch.object(p.box_tracker,'update',return_value=None),contextlib.redirect_stdout(io.StringIO()):
            action=controller.FirstBall.act(p,Obs(q,self.rgb,''))
        self.assertEqual(p.mode,'first_failed');self.assertTrue(np.array_equal(action[0],q))

    def test_contour_depth_variants_do_not_become_multiple_objects(self):
        from stereo_pair_silhouette import same_image_identity
        def proposal(x,y):return dict(left=dict(pixel=[x,y,5]),right=dict(pixel=[x-30,y,5]),overhead=[dict(pixel=[x,y-30,8])])
        a=proposal(358.,189.);duplicate=proposal(359.,190.);other=proposal(365.,189.)
        self.assertTrue(same_image_identity(a,duplicate));self.assertFalse(same_image_identity(a,other))

    def test_current_wrist_disambiguates_instead_of_adding_identity(self):
        p=self.policy;p.reset();p.t=400;p.view_done=True
        p.mesh_memory.calibration={'plane_corrected':[0,0,.75]}
        first=dict(center=[.7,.4,.021],coarse_only=True);second=dict(center=[.5,.2,.021],coarse_only=True)
        wrist=dict(center=[.71,.4,.021],coarse_only=True)
        W=controller.world(wrist['center']);depth=1.8-W[2]
        top=dict(pixel=[320+controller.OVERHEAD_F*W[0]/depth,240-controller.OVERHEAD_F*W[1]/depth,.021*controller.OVERHEAD_F/depth])
        with patch.object(p.mesh_stereo,'coarse',return_value=([first,second],{})),patch.object(controller,'wrist_entry',return_value=([wrist],{})),patch.object(controller,'edge_circles',return_value=[top]):
            chosen,report=p.entry_observation(Obs(self.layout.initial_target,self.rgb,''))
        self.assertEqual(chosen['center'],first['center']);self.assertEqual(report['agreed_candidates'],1)

    def test_no_ACT_call_on_production_unknown_path(self):
        with patch('b2d.lab.act_adapter.OfficialACT',side_effect=AssertionError('ACT constructor called')):
            self.assertTrue(self.replay(np.zeros((20,len(self.layout.names)))))

    def test_environment_requires_fresh_box_retention_and_support(self):
        policy=self.policy;policy.t=100;policy.C=np.array([.2,.2,.05]);policy.radius=.05
        policy.B=np.array([.2,.2,.1]);policy.mesh_memory.calibration={'plane_corrected':[0,0,.75]}
        self.environment_patch.stop()
        observation=Obs(self.layout.initial_target.copy(),self.rgb,'')
        with patch.object(policy.box_tracker,'update',return_value=None),patch.object(controller,'orange',return_value=None):
            policy.box_seen=80;policy.first_retention_tick=99
            self.assertFalse(policy.environment_current(observation))
            policy.box_seen=99;policy.B=np.array([.2,.2,.1])
            self.assertTrue(policy.environment_current(observation))
            policy.first_retention_tick=80
            self.assertFalse(policy.environment_current(observation))
            policy.first_retention_tick=99;policy.mesh_memory.calibration=None
            self.assertFalse(policy.environment_current(observation))

    def test_successful_refinement_reaches_measured_approach_without_ACT(self):
        policy=self.policy;policy.reset();policy.t=350;policy.second_started=300
        policy.B=np.array([1.,1.,0.])
        policy.last_target=self.layout.initial_target.copy();policy.coarse_route=True
        route=dict(center=[.4,.3,.02],box=[1,1,0],table_z_m=-1,estimated_policy_ticks=100,
            waypoints=[dict(name='approach',q=policy.last_target.tolist()),dict(name='close',q=policy.last_target.tolist())])
        policy.mesh=controller.Segment(route,349,policy.mesh_grasp)
        policy.actor=NoActor(np.ones((20,len(self.layout.names))))
        with patch.object(controller,'held_observe',return_value=([dict(center=[.4,.3,.02])],{})),patch.object(controller,'plan',return_value=(route,{})) as planner,patch.object(policy,'event') as event:
            for tick in range(350,357):
                policy.t=tick
                policy.act(Obs(policy.last_target.copy(),self.rgb,''))
        self.assertEqual(planner.call_count,1)
        self.assertFalse(policy.coarse_route)
        self.assertEqual(policy.mesh.index,1)
        self.assertEqual(policy.actor.calls,0)
        self.assertTrue(any(call.kwargs.get('phase_complete') for call in event.call_args_list))
        settling=[call.kwargs['precontact_settling'] for call in event.call_args_list if call.kwargs.get('precontact_settling')]
        self.assertEqual(settling[-1]['settled_policy_ticks'],3)

    def test_staged_refinement_holds_until_complete_current_route(self):
        policy=self.policy;policy.configure(dict(transport_route='box_visible'));policy.reset()
        policy.t=350;policy.second_started=300;policy.B=np.array([1.,1.,0.])
        q=self.layout.initial_target.copy();policy.last_target=q.copy();policy.coarse_route=True
        route=dict(center=[.4,.3,.02],entry_q=q.tolist(),box=[1.,1.,0.],table_z_m=-1.,estimated_policy_ticks=100,
            waypoints=[dict(name='approach',q=q.tolist()),dict(name='close',q=q.tolist())])
        policy.mesh=controller.Segment(route,349,policy.mesh_grasp)
        policy.refinement_history=[np.array(route['center'])]*2
        coarse=policy.mesh;pending=dict(route=route,tick=349)
        with patch.object(controller,'held_observe',return_value=([dict(center=route['center'])],{})), \
                patch.object(controller,'plan_stage',side_effect=[(None,dict(planning_pending=True),pending),(route,{},None)]) as planner, \
                patch.object(policy,'event'):
            first=policy.act(Obs(q.copy(),self.rgb,''))
            self.assertIs(policy.mesh,coarse)
            self.assertTrue(policy.coarse_route)
            self.assertEqual(policy.control_report['owner'],'independent_reobserve')
            self.assertEqual(policy.control_report['reason'],'complete_route_required_before_manipulation')
            np.testing.assert_array_equal(first[0],q)
            policy.t+=1
            policy.act(Obs(q.copy(),self.rgb,''))
        self.assertEqual(planner.call_count,2)
        self.assertIsNone(policy.pending_route)
        self.assertIsNot(policy.mesh,coarse)
        self.assertFalse(policy.coarse_route)
        self.assertEqual(policy.mesh.index,0)

    def test_staged_direct_entry_completes_same_attempt_on_next_tick(self):
        policy=self.policy;policy.configure(dict(transport_route='box_visible'));policy.reset()
        policy.t=350;policy.second_started=300;policy.B=np.array([1.,1.,0.])
        q=self.layout.initial_target.copy();policy.last_target=q.copy()
        route=dict(center=[.4,.3,.02],entry_q=q.tolist(),box=[1.,1.,0.],table_z_m=-1.,estimated_policy_ticks=100,
            waypoints=[dict(name='approach',q=q.tolist()),dict(name='close',q=q.tolist())])
        pending=dict(route=route,tick=349)
        with patch.object(policy,'entry_observation',return_value=(dict(center=route['center']),{})) as observe, \
                patch.object(controller,'plan_stage',side_effect=[(None,dict(planning_pending=True),pending),(route,{},None)]) as planner, \
                patch.object(controller.Segment,'step',return_value=(q,dict(status='checked'))) as step,patch.object(policy,'event'):
            policy.act(Obs(q.copy(),self.rgb,''))
            self.assertIsNone(policy.mesh)
            self.assertEqual(policy.second_attempts,1)
            step.assert_not_called()
            policy.t+=1
            policy.act(Obs(q.copy(),self.rgb,''))
        self.assertEqual(planner.call_count,2)
        self.assertEqual(observe.call_args.args[1],route['center'])
        self.assertEqual(policy.second_attempts,1)
        self.assertIsNone(policy.pending_route)
        self.assertIsNotNone(policy.mesh)
        self.assertEqual(step.call_count,1)

    def test_pending_route_is_revoked_by_missing_environment_or_reset(self):
        policy=self.policy;policy.configure(dict(transport_route='box_visible'));policy.reset()
        policy.t=350;policy.second_started=300;policy.B=np.array([1.,1.,0.])
        q=self.layout.initial_target.copy();policy.last_target=q.copy()
        policy.pending_route=dict(route={},tick=348)
        with patch.object(policy,'environment_current',return_value=False),patch.object(controller,'plan_stage') as planner,patch.object(policy,'event'):
            policy.act(Obs(q.copy(),self.rgb,''))
        self.assertIsNone(policy.pending_route)
        planner.assert_not_called()
        policy.pending_route=dict(route={},tick=348)
        policy.reset()
        self.assertIsNone(policy.pending_route)

    def test_pending_refinement_requires_current_target_even_if_median_stays(self):
        policy=self.policy;policy.configure(dict(transport_route='box_visible'));policy.reset()
        policy.t=350;policy.second_started=300;policy.B=np.array([1.,1.,0.])
        q=self.layout.initial_target.copy();policy.last_target=q.copy();policy.coarse_route=True
        route=dict(center=[.4,.3,.02],entry_q=q.tolist(),box=[1.,1.,0.],table_z_m=-1.,estimated_policy_ticks=100,
            waypoints=[dict(name='approach',q=q.tolist())])
        policy.mesh=controller.Segment(route,348,policy.mesh_grasp)
        policy.refinement_history=[np.array(route['center'])]*2
        policy.pending_route=dict(route=route,tick=348)
        with patch.object(controller,'held_observe',return_value=([dict(center=[.407,.3,.02])],{})), \
                patch.object(controller,'plan_stage') as planner,patch.object(policy,'event'):
            policy.act(Obs(q.copy(),self.rgb,''))
        planner.assert_not_called()
        self.assertIsNone(policy.pending_route)
        self.assertEqual(policy.failure_reason,'staged_target_reobservation_failed')
        self.assertEqual(policy.recovery_count,1)

        self.assertEqual(policy.refinement_history,[])
        self.assertEqual(policy.control_report['reason'],'require_new_refinement_and_route')
        self.assertEqual(policy.refinement_started,349)
        with patch.object(controller,'held_observe',return_value=([dict(center=route['center'])],{})), \
                patch.object(controller,'plan_stage',return_value=(None,{},dict(route=route,tick=352))) as planner, \
                patch.object(policy,'event'):
            for _ in range(2):
                policy.t+=1
                policy.act(Obs(q.copy(),self.rgb,''))
            planner.assert_not_called()
            policy.t+=1
            policy.act(Obs(q.copy(),self.rgb,''))
            self.assertIsNone(planner.call_args.args[-2])
            policy.t+=1
            with patch.object(controller,'held_observe',return_value=([],{})):
                policy.act(Obs(q.copy(),self.rgb,''))
        self.assertIsNone(policy.pending_route)
        self.assertEqual(policy.recovery_count,2)
        self.assertIsNotNone(policy.recovery_after)

    def test_retention_cap_requires_two_current_unique_rims_inside_box_and_prior_handoff(self):
        import cv2
        p=self.policy;p.reset();p.t=501;p.C=np.array([.61,.09,.06]);p.radius=.05
        p.B=np.array([.64,.11,.16]);p.box_seen=500;p.first_retention_tick=470
        p.mesh_memory.calibration={'plane_corrected':[0,0,.75]}
        self.environment_patch.stop()
        def cap(x,extra=False):
            rgb=np.zeros_like(self.rgb['cam_stereo_left'])
            cv2.circle(rgb,(x,194),15,(255,152,10),-1)
            if extra:cv2.circle(rgb,(x-34,194),15,(255,152,10),-1)
            rgb[196:]=0
            return rgb
        left=cap(450);right=cap(417)
        obs=Obs(self.layout.initial_target.copy(),dict(self.rgb,cam_stereo_left=left,cam_stereo_right=right),'')
        with patch.object(p,'observe_box'),patch.object(controller,'orange',return_value=None),patch.object(p,'wrist_observations',return_value=[]),patch.object(p,'event'):
            self.assertFalse(p.environment_current(obs))
            p.second_started=330
            self.assertTrue(p.environment_current(obs))
            self.assertEqual(p.environment_report['retention_source'],'current_stereo_orange_cap')
            for other in (np.zeros_like(right),np.roll(right,7,axis=0),cap(407),cap(420)):
                self.assertIsNone(controller.retained_orange(left,other,p.B,p.C,p.radius))
            self.assertIsNone(controller.retained_orange(left,right,p.B+[.3,0,0],p.C,p.radius))
            self.assertIsNone(controller.retained_orange(left,right,p.B,p.C+[.2,0,0],p.radius))
            self.assertIsNone(controller.retained_orange(cap(450,True),cap(417,True),p.B+[0,.04,0],p.C+[0,.06,0],p.radius))

    def test_current_wrist_retention_survives_overhead_occlusion(self):
        policy=self.policy;policy.reset();policy.t=501;policy.C=np.array([.6,.1,.075]);policy.radius=.05
        policy.B=np.array([.64,.11,.12]);policy.box_seen=500;policy.first_retention_tick=480
        policy.mesh_memory.calibration={'plane_corrected':[0,0,.75]}
        self.environment_patch.stop()
        observation=Obs(self.layout.initial_target.copy(),self.rgb,'')
        with patch.object(policy,'observe_box'),patch.object(controller,'orange',return_value=None),patch.object(policy,'wrist_observations',return_value=[dict(center=[.588,.115,.064],source='fresh_right_wrist')]),patch.object(policy,'event'):
            self.assertTrue(policy.environment_current(observation))
        self.assertEqual(policy.first_retention_tick,500)
        self.assertEqual(policy.environment_report['retention_source'],'fresh_right_wrist')
        with patch.object(policy,'observe_box'),patch.object(controller,'orange',return_value=None),patch.object(policy,'wrist_observations',return_value=[dict(center=[.9,.4,.2],source='fresh_right_wrist')]),patch.object(policy,'event'):
            policy.t=512;policy.box_seen=511
            self.assertFalse(policy.environment_current(observation))

    def test_missing_retention_allows_only_bounded_checked_view(self):
        self.environment_patch.stop()
        for stage in ('view_scan','close'):
            policy=self.policy;policy.reset();policy.t=100;policy.second_started=80
            policy.B=np.array([1.,1.,.1]);policy.box_seen=99;policy.first_retention_tick=80
            policy.last_target=self.layout.initial_target.copy();policy.mesh_memory.calibration={'plane_corrected':[0,0,.75]};policy.mesh_memory.acquired_tick=99
            goal=policy.last_target.copy();arm=self.layout.names.index(self.layout.groups['right_arm'][0]);goal[arm]=.12
            route=dict(center=[.4,.3,.02],box=policy.B.tolist(),table_z_m=-1,estimated_policy_ticks=100,waypoints=[dict(name=stage,q=goal.tolist())])
            segment=controller.Segment(route,99,policy.mesh_grasp)
            if stage=='view_scan':policy.view=segment
            else:policy.mesh=segment
            observation=Obs(policy.last_target.copy(),self.rgb,'')
            with patch.object(policy,'observe_box'),patch.object(controller,'orange',return_value=None),patch.object(policy,'event'):
                action=policy.act(observation)[0]
                self.assertGreater(action[arm],0) if stage=='view_scan' else self.assertEqual(action[arm],0)
                policy.t=131;policy.box_seen=130
                action=policy.act(observation)[0]
            self.assertTrue(policy.second_failed)
            self.assertEqual(action[arm],0)

    def test_first_carry_needs_current_relative_observation_before_motion_or_release(self):
        import first_ball
        p=self.policy
        for stage in ('raise','transport','release'):
            for ball in (None, np.array([.1,0.,.2]), np.array([0.,0.,.2])):
                p.reset();p.t=100;p.mode=stage;p.box_seen=99;p.B=np.array([0.,0.,.1])
                p.C=np.array([0.,0.,.2]);p.carry_local=p.C.copy();p.goal=np.array([.2,0.,.2])
                q=self.layout.initial_target.copy();finger=self.layout.names.index('right_finger2_joint1')
                q[finger]=.5;p.last_target=q.copy()
                detection=None if ball is None else dict(center=ball,radius=.05)
                with patch.object(first_ball,'orange',return_value=detection),patch.object(p,'wrist_observations',return_value=[]),patch.object(first_ball,'multiview',return_value=None),patch.object(p,'observe_box',return_value=None),patch.object(first_ball,'minimum_hand_z',return_value=-.1),patch.object(p,'event'):
                    action=first_ball.Policy.act(p,Obs(q,self.rgb,''))[0]
                    if ball is None or ball[0]>.05:
                        np.testing.assert_array_equal(action,q)
                        self.assertFalse(p.release_authorized)
                        for _ in range(10):
                            p.t+=1;p.box_seen+=1;first_ball.Policy.act(p,Obs(q,self.rgb,''))
                        self.assertEqual(p.mode,'first_failed')
                    elif stage=='release':
                        self.assertTrue(p.release_authorized)
                        self.assertLess(action[finger],q[finger])

    def test_first_ball_stale_box_prevents_release(self):
        import first_ball
        policy=self.policy;policy.reset();policy.t=100;policy.mode='release';policy.box_seen=40
        policy.B=np.array([.3,.2,.1]);policy.last_target=self.layout.initial_target.copy()
        policy.goal=np.zeros(3)
        with patch.object(first_ball,'orange',return_value=None),patch.object(first_ball,'wrist_ball',return_value=None),patch.object(first_ball,'multiview',return_value=None),patch.object(policy.box_tracker,'update',return_value=None),contextlib.redirect_stdout(io.StringIO()):
            policy.act(Obs(policy.last_target.copy(),self.rgb,''))
        self.assertEqual(policy.mode,'await_box')
        self.assertFalse(policy.release_authorized)
        self.assertIn('proposal',policy.control_report)
        self.assertIn('guard',policy.control_report)

    def test_recovery_requires_new_information_and_is_bounded(self):
        policy=self.policy;policy.reset();policy.t=400;policy.second_started=300
        policy.last_target=self.layout.initial_target.copy()
        observation=Obs(policy.last_target.copy(),self.rgb,'')
        with patch.object(policy,'entry_observation',return_value=(None,{})),patch.object(policy,'event'):
            policy.recover(observation,'finite_search','approach')
            policy.t=431
            policy.act(observation)
        self.assertTrue(policy.second_failed)
        self.assertIsNone(policy.mesh)
        policy.second_failed=False;policy.recovery_count=2
        with patch.object(policy,'event'):policy.recover(observation,'finite_search','approach')
        self.assertTrue(policy.second_failed)

    def test_local_solver_rejects_nonfinite_but_accepts_unconverged_progress(self):
        import first_ball
        policy=self.policy
        for finite in (False,True):
            policy.reset();policy.t=2;policy.mode='clearance';policy.start_R=np.eye(3)
            policy.last_target=self.layout.initial_target.copy();policy.goal=np.array([.1,0,0])
            fitted=np.zeros(6);fitted[0]=.02 if finite else np.nan
            result=SimpleNamespace(x=fitted,fun=np.r_[.08,np.zeros(11)],success=False,status=0,nfev=12)
            with patch.object(first_ball,'least_squares',return_value=result),patch.object(first_ball,'orange',return_value=None),patch.object(first_ball,'wrist_ball',return_value=None),patch.object(first_ball,'multiview',return_value=None),patch.object(policy.support_source,'choose',return_value=(None,{})),patch.object(policy.box_tracker,'update',return_value=None),patch.object(policy,'event') as event:
                action=policy.act(Obs(policy.last_target.copy(),self.rgb,''))[0]
            admission=next(call.kwargs for call in event.call_args_list if call.args[0]=='local_IK_admission')
            self.assertEqual(admission['progress'],finite)
            self.assertFalse(admission['converged'])
            index=self.layout.names.index(self.layout.groups['right_arm'][0])
            self.assertAlmostEqual(action[index],.02 if finite else 0.)

    def test_route_unavailable_has_explicit_bounded_exit(self):
        import first_ball
        policy=self.policy;policy.reset();policy.t=200;policy.mode='route_unavailable';policy.age=29
        policy.last_target=self.layout.initial_target.copy()
        with patch.object(first_ball,'orange',return_value=None),patch.object(first_ball,'wrist_ball',return_value=None),patch.object(first_ball,'multiview',return_value=None),patch.object(policy.box_tracker,'update',return_value=None),patch.object(policy,'event'):
            policy.act(Obs(policy.last_target.copy(),self.rgb,''))
        self.assertEqual(policy.mode,'first_failed')

    def test_unverified_last_command_is_not_a_safe_fallback(self):
        policy=self.policy
        packet=dict(joint_action=dict(qpos=self.layout.initial_target.copy()),language='',
            observation={name:dict(rgb=value) for name,value in self.rgb.items()})
        for branch in ('finished','failed','first_failed'):
            with self.subTest(branch=branch),patch.object(policy,'event') as event,patch.object(controller,'plan') as planner:
                session=GolfSession(policy);session.dispatch(dict(command='reset'))
                policy.t=400;policy.last_target=self.layout.initial_target.copy()
                policy.second_started=None if branch=='first_failed' else 300
                policy.second_finished=branch=='finished';policy.second_failed=branch=='failed'
                if branch=='first_failed':policy.mode='first_failed'
                for query in range(6):
                    action=session.dispatch(dict(command='get_action_chunk',observation=packet))
                    self.assertEqual(action.shape,(1,len(self.layout.names)))
                with patch.object(policy.routes.geometry,'check',return_value=dict(intersections=['blocked'])):
                    with self.assertRaisesRegex(RuntimeError,'no verified safe command'):
                        session.dispatch(dict(command='get_action_chunk',observation=packet))
                planner.assert_not_called()
                self.assertEqual(event.call_args.args[0],'independent_control_stopped')
                self.assertEqual(event.call_args.kwargs['reason'],'no_checked_motion_available')

    def test_fresh_box_drift_rechecks_terminal_instruction(self):
        policy=self.policy;policy.reset();policy.t=400;policy.second_started=300;policy.second_finished=True
        policy.last_target=self.layout.initial_target.copy();policy.B=np.array([1.,1.,0.])
        policy.C=np.array([1.,1.,-.1]);policy.radius=.05
        policy.mesh=SimpleNamespace(route=dict(box=policy.B.tolist(),table_z_m=-1))
        vertices=np.array([[0,0,.1],[.01,0,.1],[0,.01,.12]])
        policy.routes.geometry=SimpleNamespace(names=['right_palm'],meshes=[(vertices,np.array([[0,1,2]]))],
            check=lambda named:dict(intersections=[]),poses=lambda named:{'right_palm':np.eye(4)})
        self.environment_patch.stop()
        with patch.object(policy.box_tracker,'update',return_value=dict(center=[0,0,.2])),patch.object(policy.stereo_box,'box',return_value=(dict(center=[0,0,.2]),{})),patch.object(controller,'orange',return_value=None),patch.object(policy,'event'):
            with self.assertRaisesRegex(RuntimeError,'no verified safe command'):
                policy.act(Obs(policy.last_target.copy(),self.rgb,''))
        np.testing.assert_array_equal(policy.B,[0,0,.2])
        np.testing.assert_array_equal(policy.mesh.route['box'],[1,1,0])

    def test_brake_on_unknown_load_keeps_closed_fingers_but_cancels_arm_error(self):
        p=self.policy;p.reset();p.t=500;p.B=np.array([1.,1.,.1])
        finger=self.layout.names.index('right_finger2_joint1')
        arm=self.layout.names.index('right_arm_joint_0')
        q=self.layout.initial_target.copy();q[finger]=.19
        p.last_target=q.copy();p.last_target[finger]=.20;p.last_target[arm]=.02
        p.mesh=SimpleNamespace(index=0,route=dict(table_z_m=-1.,waypoints=[dict(name='transport')]))
        with patch.object(controller,'checked_segment',return_value=(True,dict())) as guard:
            command=p.issue(Obs(q,self.rgb,''),q,'independent_terminal',hold_measured=True)[0]
        self.assertAlmostEqual(command[finger],.20)
        self.assertAlmostEqual(command[arm],0.)
        np.testing.assert_allclose(guard.call_args.args[3],command)

    def test_failed_release_brakes_with_grip_until_opening_begins(self):
        p=self.policy
        p.B=np.array([1.,1.,.1])
        q=self.layout.initial_target.copy()
        finger=self.layout.names.index('right_finger2_joint1')
        arm=self.layout.names.index('right_arm_joint_0')
        q[finger]=.18
        p.last_target=q.copy()
        p.last_target[finger]=.215
        p.last_target[arm]=.02
        p.mesh=SimpleNamespace(index=0,release_authorized=False,
            route=dict(table_z_m=-1.,waypoints=[dict(name='release')]))
        with patch.object(controller,'checked_segment',return_value=(True,dict())) as guard:
            for opened in (False,True):
                p.golf_opening_started=opened
                command=p.issue(Obs(q,self.rgb,''),q,'independent_terminal',hold_measured=True)[0]
                self.assertAlmostEqual(command[finger],.18 if opened else .215)
                self.assertAlmostEqual(command[arm],0.)
                np.testing.assert_allclose(guard.call_args.args[3],command)

    def test_occluded_golf_needs_paired_arcs_and_unique_overhead_match(self):
        import cv2
        import next_ball as nb
        def arc(u):
            im=np.full((480,640,3),[174,129,70],np.uint8)
            cv2.circle(im,(u,190),5,(135,150,150),-1)
            cv2.rectangle(im,(u-7,192),(u+7,201),(242,132,15),-1)
            return im
        left,right=arc(440),arc(408)
        cal=dict(pooled=dict(rotation=np.eye(3)))
        point,_=nb.triangulate([440,190,5],[408,190,5])
        world=nb.ROT@point+nb.ORIGIN
        scale=nb.F/(1.8-world[2])
        uv=np.rint([320+world[0]*scale,240-world[1]*scale]).astype(int)
        top=np.full_like(left,[174,129,70])
        cv2.circle(top,tuple(uv),round(.021*scale),(135,150,150),-1)
        rgb=dict(cam_overhead=top,cam_stereo_left=left,cam_stereo_right=right)
        box=nb.base(world)+[0.,0.,.11]
        with patch.object(nb,'effective_translation',return_value=np.zeros(3)):
            self.assertIsNotNone(nb.occluded_golf(rgb,box,cal))
            for camera in rgb:
                self.assertIsNone(nb.occluded_golf(dict(rgb,**{camera:np.zeros_like(top)}),box,cal))
            self.assertIsNone(nb.occluded_golf(dict(rgb,cam_stereo_right=arc(380)),box,cal))
            self.assertIsNone(nb.occluded_golf(rgb,box+[.10,0.,0.],cal))
            with patch.object(nb,'upper_disks',side_effect=lambda im: [[440,190,5]]*2 if im is left else [[408,190,5]]):
                self.assertIsNone(nb.occluded_golf(rgb,box,cal))

    def test_soccer_approach_waits_for_same_frame_reference_and_times_out(self):
        import bimanual
        p=self.policy
        p.t=745
        p.third_started=715
        p.mode='third_observe'
        p.B=np.array([.53,.15,.14])
        p.mesh_memory.calibration={'plane_corrected':[0.,0.,.75]}
        ball=np.array([.61,.55,.075,.075])
        p.third_history=[ball,ball]
        p.event=lambda *a,**kw:None
        obs=Obs(self.layout.initial_target.copy(),self.rgb,'')
        with patch.object(controller,'soccer',return_value=ball), \
             patch.object(controller,'retained_golf',return_value=p.B), \
             patch.object(bimanual,'supported_reference',return_value=None), \
             patch.object(bimanual,'plan') as plan, patch.object(p,'issue'):
            p.observe_third(obs,True)
            self.assertEqual(p.mode,'third_observe')
            p.t+=1
            p.observe_third(obs,True)
            plan.assert_not_called()
            self.assertEqual(p.failure_reason,'third_observation_incomplete')

    def test_soccer_motion_uses_current_three_views_and_supported_reference(self):
        import soccer_silhouette as sphere
        cal={'pooled':{'rotation':np.eye(3),'translation_m':np.zeros(3)}}
        start=np.array([.625,.68,.075])
        goal=start+[0.,-.18,.235]
        def render(point):
            # Project the sphere with a ray-distance test independent of the rim fit.
            rgb={}
            y,x=np.ogrid[-240:240,-320:320]
            for cam,(eye,R) in zip(sphere._CAMERAS,sphere._rig(cal)):
                f=sphere.F if cam=='cam_overhead' else sphere.SF
                v=R.T@(sphere.world(point)-eye)
                axial=(x*v[0]+y*v[1]+f*v[2])**2/(x*x+y*y+f*f)
                disk=v@v-axial<.075**2
                image=np.full((480,640,3),135,np.uint8)
                image[disk]=230
                image[disk&(abs(y-f*v[1]/v[2])<4)]=[92,50,119]
                rgb[cam]=image
            return rgb
        rgb=render(start)
        anchor=sphere.supported_reference(rgb,cal,np.r_[start,.075])
        self.assertIsNotNone(anchor)
        moved=render(goal)
        result=sphere.in_hands(moved,cal,goal,.075,anchor)
        self.assertIsNotNone(result)
        for center in result:self.assertLess(np.linalg.norm(center-goal),.004)
        self.assertIsNone(sphere.in_hands(moved,cal,goal,.075,None))
        self.assertIsNone(sphere.in_hands(rgb,cal,start+[0.,0.,.05],.075,anchor))
        moved['cam_stereo_left']=rgb['cam_stereo_left']
        self.assertIsNone(sphere.in_hands(moved,cal,goal,.075,anchor))

    def test_bimanual_carry_needs_current_sphere_and_two_sided_response(self):
        import bimanual
        p=self.policy
        q=self.layout.initial_target.copy()
        box=np.array([.5,.3,.16])
        p.B=box
        p.mesh_memory.calibration={'plane_corrected':[0.,0.,.75]}
        goal=q.copy()
        goal[self.layout.names.index('left_arm_joint_0')]=.04
        p.event=lambda *a,**kw:None
        for case in ('ready','unknown','static','one_hand','no_trial','lost_box','slip'):
            p.t=20
            p.last_target=q.copy()
            for side in ('left','right'):
                if side=='right' and case=='one_hand':continue
                p.last_target[self.layout.names.index(side+'_finger2_joint3')]=.01
            c=bimanual.Carry(p,[('carry',goal)],np.r_[bimanual.LOCAL,.075],
                               np.array([1.,1.,0.,.035]),0.,box,object())
            c.acquired=case!='no_trial'
            c.origin=(bimanual.LOCAL-[0.,0.,.05],bimanual.LOCAL-[0.,0.,.05])
            ball=bimanual.LOCAL.copy()
            if case=='static':ball[2]-=.05
            if case=='slip':ball[0]+=.03
            if case=='unknown':ball=None
            with patch.object(bimanual,'in_hands',return_value=None if ball is None else (ball,ball)):
                for k in range(3):
                    p.t+=1
                    cmd=c.step(p,Obs(q,self.rgb,''),case!='lost_box',True)
                    if k<2:self.assertIsNone(cmd)
                self.assertEqual(cmd is not None,case=='ready',case)
                if case!='ready':
                    for _ in range(10):
                        p.t+=1
                        self.assertIsNone(c.step(p,Obs(q,self.rgb,''),case!='lost_box',True))
                    self.assertTrue(c.finished)

    def test_bimanual_release_requires_current_retention_and_clear_drop(self):
        import bimanual
        p=self.policy
        q=self.layout.initial_target.copy()
        p.B=bimanual.LOCAL-[0.,0.,.13]
        p.mesh_memory.calibration={'plane_corrected':[0.,0.,.75]}
        p.event=lambda *a,**kw:None
        for case in ('ready','no_retention','blocked','outside','raw_outside','raw_slip','raw_blocked'):
            p.t=10
            p.last_target=q.copy()
            for side in ('left','right'):
                p.last_target[self.layout.names.index(side+'_finger2_joint3')]=.01
            box=p.B.copy()
            if case=='outside':box[0]+=.05
            c=bimanual.Carry(p,[('release',q)],np.r_[bimanual.LOCAL,.075],
                              np.array([1.,1.,0.,.035]),0.,box,object())
            c.acquired=True
            c.origin=(bimanual.LOCAL-[0.,0.,.05],bimanual.LOCAL-[0.,0.,.05])
            raw=bimanual.LOCAL.copy()
            if case=='raw_outside':
                raw[0]+=.025
                p.B[0]-=.011
                c.origin=(np.array([c.origin[0],c.origin[0]+[.018,0.,0.]]),c.origin[1])
            if case=='raw_slip':raw[1]+=.03
            if case=='raw_blocked':raw[0]+=.01
            def drop(geometry,layout,goal,center,box,radius):
                return case!='blocked' and not (case=='raw_blocked' and center[0]>box[0]+.005),{}
            with patch.object(bimanual,'in_hands',return_value=(bimanual.LOCAL,raw)), \
                 patch.object(bimanual,'drop_clear',side_effect=drop):
                for _ in range(3):
                    p.t+=1
                    c.step(p,Obs(q,self.rgb,''),True,case!='no_retention')
                self.assertEqual(c.releasing,case=='ready',case)
            if case=='raw_outside':p.B[0]+=.011

    def test_confirmed_golf_identity_is_only_available_on_open_soccer_approach(self):
        p=self.policy
        p.t=752
        p.third_started=730
        p.B=np.array([.45,.25,.15])
        delta=np.array([.01,.05,-.11])
        obs=Obs(self.layout.initial_target.copy(),self.rgb,'')
        for stage in ('open','reach','descend','close','trial','carry','release'):
            p.mode='third_'+stage
            p.carry=SimpleNamespace(finished=False,index=0,route=[(stage,obs.q)],
                                    step=lambda *args: None)
            for count in (14,15):
                p.delivery.history=[(700+t,delta) for t in range(count)]
                with patch.object(controller,'retained_golf',return_value=None) as check, \
                     patch.object(p,'issue'):
                    p.observe_third(obs,True)
                ref=check.call_args.args[3]
                if count==15 and stage in ('open','reach','descend'):
                    np.testing.assert_allclose(ref,delta)
                else:
                    self.assertIsNone(ref)

    def test_withdrawal_needs_current_stable_and_open_retention(self):
        window=controller.Retention()
        box=np.array([.4,.2,.15])
        center=box+[.01,.05,-.11]
        for tick in range(14):
            self.assertFalse(window.update(tick,center,box,True))
        self.assertFalse(window.update(14,center+[.02,0.,0.],box,True))
        self.assertFalse(window.update(15,center,box,False))
        for tick in range(16,30):
            self.assertFalse(window.update(tick,center,box,True))
        self.assertTrue(window.update(30,center,box,True))
        self.assertFalse(window.update(32,center,box,True))
        self.assertFalse(window.update(33,None,box,True))

    def test_terminal_hold_preserves_original_withdrawal_failure(self):
        p=self.policy
        p.reset()
        p.t=810
        p.second_started=300
        p.second_failed=True
        p.mode='second_withdraw'
        p.failure_reason='bounded_phase_progress_exhausted'
        p.last_target=self.layout.initial_target.copy()
        p.mesh=SimpleNamespace(active=False,route=dict(table_z_m=-1.),index=0)
        p.B=np.array([1.,1.,.1])
        self.environment_patch.stop()
        with patch.object(p,'environment_current',return_value=False),patch.object(p,'event'):
            p.act(Obs(p.last_target,self.rgb,''))
        self.assertEqual(p.control_report['reason'],'bounded_phase_progress_exhausted')

    def test_environment_failure_revokes_pending_release_from_measured_state(self):
        self.environment_patch.stop()
        policy=self.policy
        finger=self.layout.names.index('right_finger2_joint1')
        for finished in (False,True):
            policy.reset();policy.t=501;policy.second_started=300
            policy.B=np.array([1.,1.,0.]);policy.C=np.array([1.,1.,-.1])
            policy.first_retention_tick=480;policy.box_seen=499
            policy.mesh_memory.calibration={'plane_corrected':[0,0,.75]};policy.mesh_memory.acquired_tick=500
            measured=self.layout.initial_target.copy();measured[finger]=0. if finished else .20
            policy.last_target=measured.copy();policy.last_target[finger]=0. if finished else .10
            goal=measured.copy();goal[finger]=0.
            route=dict(center=[1.,1.,.1],box=policy.B.tolist(),table_z_m=-1,estimated_policy_ticks=100,
                waypoints=[dict(name='release',q=goal.tolist()),dict(name='withdraw',q=goal.tolist())])
            policy.mesh=controller.Segment(route,499,policy.mesh_grasp)
            policy.mesh.release_authorized=True;policy.mode='second_release'
            if finished:policy.mesh.index=1;policy.mode='second_withdraw'
            with patch.object(policy.box_tracker,'update',return_value=dict(center=[1.12,1.,0.])),patch.object(policy.stereo_box,'box',return_value=(dict(center=[1.12,1.,0.]),{})),patch.object(controller,'orange',return_value=None),patch.object(policy,'event'):
                for tick in range(501,507):
                    policy.t=tick;action=policy.act(Obs(measured,self.rgb,''))[0]
                    self.assertAlmostEqual(action[finger],measured[finger],places=6)
                    policy.last_target=action.copy()
            self.assertFalse(policy.mesh.release_authorized)
            self.assertFalse(policy.second_finished)

    def test_stale_center_does_not_authorize_first_ball_descent(self):
        import first_ball
        policy=self.policy
        for stage in ('approach','descend'):
            policy.reset();policy.t=100;policy.mode=stage;policy.last_target=self.layout.initial_target.copy()
            policy.C=np.array([.2,.2,.1]);policy.goal=np.zeros(3);policy.capture_R=np.eye(3)
            with patch.object(first_ball,'orange',return_value=None),patch.object(first_ball,'wrist_ball',return_value=None),patch.object(first_ball,'multiview',return_value=None),patch.object(policy.support_source,'choose',return_value=(None,{})),patch.object(policy.box_tracker,'update',return_value=None),patch.object(policy,'event'):
                target=policy.act(Obs(policy.last_target.copy(),self.rgb,''))[0]
            self.assertEqual(policy.mode,stage)
            arms=[self.layout.names.index(joint) for joint in self.layout.groups['right_arm']]
            np.testing.assert_array_equal(target[arms],policy.last_target[arms])

    def test_old_calibration_observations_cannot_be_retimestamped(self):
        memory=controller.CalibrationMemory()
        calibration=dict(available=True,pooled=dict(rotation=np.eye(3).tolist(),translation_m=[0,0,0]))
        for tick in range(3):memory.update(dict(observed=tick,calibration=calibration),100+tick)
        self.assertIsNone(memory.calibration)
        self.assertIsNone(memory.acquired_tick)

    def test_current_stereo_refreshes_box_when_overhead_is_biased_or_occluded(self):
        policy=self.policy;policy.reset();observation=Obs(self.layout.initial_target.copy(),self.rgb,'')
        center=np.array([.6,.1,.19]);found=dict(center=center,dimensions_m=[.37,.30])
        with patch.object(policy.stereo_box,'box',return_value=(found,{})),patch.object(policy,'event'):
            for tick in (3,8,13):
                policy.t=tick+1
                with patch.object(policy.box_tracker,'update',return_value=dict(center=center+[0,.06,-.04],border_support=[1.,1.,1.,1.])):
                    policy.observe_box(observation)
                self.assertEqual(policy.box_seen,tick)
                np.testing.assert_array_equal(policy.B,center)
            policy.t=19
            with patch.object(policy.box_tracker,'update',return_value=None):policy.observe_box(observation)
            self.assertEqual(policy.box_seen,18)
            self.assertEqual(policy.box_source,'current_stereo_identity_tracking')
        with patch.object(policy.stereo_box,'box',return_value=(None,{})),patch.object(policy.box_tracker,'update',return_value=None),patch.object(policy,'event'):
            policy.t=30;policy.observe_box(observation)
        self.assertIsNone(policy.B)
        self.assertEqual(policy.box_seen,18)

    def test_drifting_flow_cannot_veto_current_stereo_identity(self):
        policy=self.policy;policy.reset();policy.t=301
        center=np.array([.6,.1,.18]);policy.box_anchor=center.copy();policy.box_seen=290
        policy.box_dimensions=np.array([.36,.27])
        found=dict(center=center+[.002,0,0],dimensions_m=[.36,.27])
        drifted=dict(center=center+[.1,.1,0],border_support=[1.,1.,1.,1.])
        with patch.object(policy.stereo_box,'box',return_value=(found,{})) as detector,patch.object(policy.box_tracker,'update',return_value=drifted),patch.object(policy,'event'):
            policy.observe_box(Obs(self.layout.initial_target.copy(),self.rgb,''))
        np.testing.assert_array_equal(detector.call_args.kwargs['reference'],center)
        np.testing.assert_array_equal(policy.B,found['center'])
        self.assertEqual(policy.box_seen,300)

    def test_registration_consensus_uses_distinct_current_evidence_not_last_three_only(self):
        memory=controller.CalibrationMemory()
        for tick,offset in ((0,0.),(5,.001),(10,.03),(15,.002)):
            calibration=dict(available=True,pooled=dict(rotation=np.eye(3).tolist(),translation_m=[offset,0,0]))
            memory.update(dict(observed=tick,calibration=calibration),tick)
        self.assertIsNotNone(memory.calibration)
        self.assertEqual(memory.calibration['memory']['source_observation_ticks'],[0,5,15])
        self.assertEqual(memory.acquired_tick,15)
        memory.update(dict(observed=15,calibration=calibration),56)
        self.assertIsNone(memory.calibration)
        self.assertEqual(memory.acquired_tick,15)

    def test_calibration_cluster_uses_all_three_transforms_without_reducing_uncertainty(self):
        import copy
        from scipy.spatial.transform import Rotation
        from calibration_memory import fuse_calibrations
        from registration_transform import effective_translation
        from stereo_surface import ORIGIN
        sources=[]
        for angle,height,shift,residual in ((-.002,.751,-.002,5.),(0.,.752,0.,6.),(.002,.756,.003,7.)):
            rotation=Rotation.from_euler('z',angle).as_matrix()
            sources.append(dict(available=True,plane_corrected=[0.,0.,height],uncertainty_m=.008,
                pooled=dict(rotation=rotation.tolist(),translation_m=[shift,0.,0.],
                    median_robot_fit_mm=residual,table_scatter_mm=3.,plane_original=[0.,0.,height])))
        before=copy.deepcopy(sources)
        fused=fuse_calibrations(sources)
        np.testing.assert_allclose(fused['pooled']['rotation'],np.eye(3),atol=1e-12)
        np.testing.assert_allclose(effective_translation(fused['pooled'],ORIGIN),
            np.mean([effective_translation(item['pooled'],ORIGIN) for item in sources],axis=0),atol=1e-12)
        self.assertAlmostEqual(fused['plane_corrected'][2],(.751+.752+.756)/3)
        self.assertEqual(fused['uncertainty_m'],.008)
        self.assertEqual(fused['pooled']['median_robot_fit_mm'],7.)
        self.assertEqual(sources,before)

    def test_container_projection_requires_current_boundary_and_support(self):
        from stereo_surface import StereoSurface
        observer=StereoSurface();observer.last_surface=(None,None,None,None,np.array([0.,0.,.75]))
        top=dict(corners=[[420.,120.],[600.,120.],[600.,240.],[420.,240.]],border_support=[1.,1.,1.,1.])
        original=observer.project_box(top,.15)
        self.assertIsNotNone(original)
        moved=dict(top,corners=(np.asarray(top['corners'])+[60.,0.]).tolist())
        shifted=observer.project_box(moved,.15)
        self.assertGreater(np.linalg.norm(shifted['center']-original['center']),.10)
        self.assertIsNone(observer.project_box(dict(top,border_support=[1.,.2,.2,1.]),.15))
        observer.last_surface=None
        self.assertIsNone(observer.project_box(top,.15))
        shape=dict(dimensions_m=[.38,.28],axes_xy=np.eye(2).tolist())
        current=dict(center=np.array([.65,.1,.15]),dimensions_m=[.28,.28],axes_xy=np.eye(2).tolist())
        restored=observer.complete_footprint(current,[.6,.1,.15],shape)
        np.testing.assert_allclose(restored['center'],[.6,.1,.15])
        current['center'][0]+=.01
        moved=observer.complete_footprint(current,[.6,.1,.15],shape)
        np.testing.assert_allclose(moved['center'],[.61,.1,.15])
        ambiguous=dict(current,center=np.array([.6,.1,.15]),dimensions_m=[.32,.28])
        self.assertIsNone(observer.complete_footprint(ambiguous,[.6,.1,.15],shape))
        self.assertIsNone(observer.complete_footprint(dict(current,dimensions_m=[.2,.28]),[.6,.1,.15],shape))
        self.assertIsNone(observer.complete_footprint(dict(current,axes_xy=[[0,1],[1,0]]),[.6,.1,.15],shape))

    def test_held_box_reobservation_moves_only_on_checked_current_path(self):
        import first_ball
        for clear_path in (True,False):
            policy=self.policy;policy.reset();policy.t=200;policy.mode='await_box'
            policy.C=np.array([0.,0.,.2]);policy.carry_local=policy.C.copy()
            policy.stereo_box.last_surface=(None,None,None,None,np.array([0.,0.,.75]))
            observation=Obs(self.layout.initial_target.copy(),self.rgb,'')
            policy.last_target=observation.q.copy()
            proposal=observation.q.copy();arm=self.layout.names.index(self.layout.groups['right_arm'][0]);proposal[arm]=.04
            detection=dict(center=policy.C.copy(),radius=.05,source='current_test_RGB')
            with patch.object(first_ball,'orange',return_value=detection),patch.object(first_ball,'wrist_ball',return_value=None),patch.object(first_ball,'multiview',return_value=None),patch.object(policy,'observe_box',return_value=dict(center=[1,1,.15])),patch.object(first_ball,'fit_local',return_value=(proposal,{})),patch.object(first_ball,'segment',return_value=(clear_path,dict(reason='checked' if clear_path else 'collision'))),patch.object(policy,'event'):
                action=first_ball.Policy.act(policy,observation)[0]
            self.assertEqual(policy.box_reobservations,1)
            self.assertEqual(policy.mode,'await_box')
            self.assertGreater(action[arm],0) if clear_path else self.assertEqual(action[arm],0)
            self.assertIsNone(policy.B)

    def test_current_rim_replaces_missing_stereo_without_reusing_position(self):
        policy=self.policy;policy.reset();observation=Obs(self.layout.initial_target.copy(),self.rgb,'')
        policy.box_anchor=np.array([.6,.1,.19]);policy.box_seen=95
        policy.box_structure=dict(rim=.15,dimensions=np.array([.36,.24]),tick=5)
        projected=dict(center=np.array([.6,.1,.19]),dimensions_m=np.array([.36,.24]),source='current_overhead_rim_on_current_support')
        with patch.object(policy.stereo_box,'box',return_value=(None,{})),patch.object(policy.stereo_box,'project_box',return_value=projected),patch.object(policy.box_tracker,'update',return_value=dict(center=projected['center'])),patch.object(policy,'event'):
            policy.t=101;policy.observe_box(observation)
            np.testing.assert_array_equal(policy.B,projected['center'])
            self.assertEqual(policy.box_seen,100)
            projected['center']+=np.array([.12,0,0])
            policy.t=106;policy.observe_box(observation)
            np.testing.assert_array_equal(policy.B,policy.box_anchor)
            self.assertEqual(policy.box_seen,100)
        with patch.object(policy.stereo_box,'box',return_value=(None,{})),patch.object(policy.stereo_box,'project_box',return_value=None),patch.object(policy.box_tracker,'update',return_value=None),patch.object(policy,'event'):
            policy.t=117;policy.observe_box(observation)
            self.assertIsNone(policy.B)

    def test_cross_view_identity_calibrates_each_footprint_in_its_own_sensor(self):
        policy=self.policy;policy.reset();observation=Obs(self.layout.initial_target.copy(),self.rgb,'')
        center=np.array([.64,.10,.18]);stereo=dict(center=center,dimensions_m=[.37,.30],rim_above_support_m=.15)
        overhead=dict(center=center,corners=[[0,0],[1,0],[1,1],[0,1]],border_support=[1.]*4)
        projected=dict(center=center+[.005,0,0],dimensions_m=np.array([.28,.25]),source='current_overhead_rim_on_current_support')
        with patch.object(policy.stereo_box,'box',return_value=(stereo,dict(matched=1))),patch.object(policy.stereo_box,'project_box',return_value=projected),patch.object(policy.box_tracker,'update',return_value=overhead),patch.object(policy,'event'):
            for tick in (1,6,11):policy.t=tick+1;policy.observe_box(observation)
        self.assertIsNotNone(policy.box_structure)
        np.testing.assert_array_equal(policy.box_structure['dimensions'],projected['dimensions_m'])
        with patch.object(policy.stereo_box,'box',return_value=(None,dict(matched=0,candidates=[]))),patch.object(policy.stereo_box,'project_box',return_value=projected),patch.object(policy.box_tracker,'update',return_value=overhead),patch.object(policy,'event'):
            policy.t=17;policy.observe_box(observation)
        self.assertEqual(policy.box_seen,16)
        np.testing.assert_allclose(policy.B,center,atol=.006)
        policy.box_structure=None;policy.box_observed_tick=None
        stereo['dimensions_m']=[.37,.19]
        with patch.object(policy.stereo_box,'box',return_value=(stereo,dict(matched=1))),patch.object(policy.stereo_box,'project_box',return_value=projected),patch.object(policy.box_tracker,'update',return_value=overhead),patch.object(policy,'event'):
            policy.t=22;policy.observe_box(observation)
        self.assertIsNone(policy.box_structure)
        self.assertEqual(policy.box_seen,16)

    def test_fresh_complete_outline_recovers_from_fragment_flow_without_shape_relaxation(self):
        policy=self.policy;policy.reset();observation=Obs(self.layout.initial_target.copy(),self.rgb,'')
        surface=policy.stereo_box;surface.last_surface=(None,None,None,None,np.array([0.,0.,.75]))
        complete=dict(corners=[[420.,120.],[600.,120.],[600.,240.],[420.,240.]],border_support=[1.]*4,source='current_direct_rim')
        projected=surface.project_box(complete,.15)
        policy.box_anchor=projected['center'].copy();policy.B=policy.box_anchor.copy();policy.box_seen=95
        policy.box_structure=dict(rim=.15,dimensions=projected['dimensions_m'].copy(),tick=5)
        fragment=dict(complete,border_support=[1.,.2,1.,.5])
        policy.box_tracker.current_direct=complete
        with patch.object(surface,'box',return_value=(None,dict(candidates=[],matched=0))),patch.object(policy.box_tracker,'update',return_value=fragment),patch.object(policy,'event'):
            policy.t=101;policy.observe_box(observation)
            self.assertEqual(policy.box_seen,100)
            np.testing.assert_allclose(policy.B,projected['center'])
            policy.box_tracker.current_direct=dict(complete,corners=(np.asarray(complete['corners'])+[60.,0.]).tolist())
            policy.t=107;policy.observe_box(observation)
            self.assertEqual(policy.box_seen,100)
            policy.t=113;policy.observe_box(observation)
            self.assertIsNone(policy.B)

    def test_peripheral_disk_needs_margin_inside_both_rotated_walls(self):
        import next_ball as nb
        shape=dict(axes_xy=[[0.,1.],[-1.,0.]],dimensions_m=[.36,.26])
        self.assertTrue(nb.inside_rim(np.array([.084,.11,-.10]),shape))
        self.assertFalse(nb.inside_rim(np.array([.095,.11,-.10]),shape))
        self.assertFalse(nb.inside_rim(np.array([.084,-.15,-.10]),shape))
        self.assertFalse(nb.inside_rim(np.array([.084,.11,-.10]),None))

    def test_ambiguous_stereo_never_uses_current_disk_alone(self):
        p=self.policy
        p.t=752
        p.third_started=730
        p.B=np.array([.45,.25,.15])
        obs=Obs(self.layout.initial_target.copy(),self.rgb,'')
        p.mode='third_reach'
        p.carry=SimpleNamespace(finished=False,index=0,route=[('reach',obs.q)],step=lambda *args:None)
        p.delivery.history=[(700+t,np.array([.01,.05,-.11])) for t in range(15)]
        for source in ('ambiguous','missing'):
            def observe(*args,report,**kwargs):
                report['source']=source
                return None
            with patch.object(controller,'retained_golf',side_effect=observe), \
                 patch.object(controller,'still_visible',return_value=False) as disk,patch.object(p,'issue'):
                p.observe_third(obs,True)
                self.assertEqual(disk.called,source=='missing')

    def test_registered_rim_preserves_motion_and_needs_current_outline(self):
        p=self.policy
        observation=Obs(self.layout.initial_target.copy(),self.rgb,'')
        center=np.array([.65,.12,.16])
        dims=np.array([.28,.24])
        p.box_structure=dict(rim=.15,dimensions=dims,tick=0)
        p.mode='third_reach'
        p.carry=object()
        rim=dict(center=center,corners=[[0,0],[1,0],[1,1],[0,1]],border_support=[1.]*4)
        p.box_tracker.current_direct=rim
        stereo=dict(center=center,dimensions_m=dims,rim_above_support_m=.15)
        top=dict(center=center-[.023,0,0],dimensions_m=dims,source='current_rim')
        def see(t):
            p.t=t+1
            p.observe_box(observation)
        with patch.object(p.stereo_box,'box',return_value=(stereo,dict(matched=1))) as box, \
             patch.object(p.stereo_box,'project_box',return_value=top) as project, \
             patch.object(p.box_tracker,'update',return_value=rim),patch.object(p,'event'):
            for t in (1,6,11):see(t)
            self.assertEqual(len(p.rim_offsets),3)
            box.return_value=(None,dict(matched=0))
            see(16);see(21)
            np.testing.assert_allclose(p.B,center)
            top['center']=top['center']+[.029,0,0]
            see(26);see(31)
            self.assertGreater(np.linalg.norm(p.B-center),.02)
            project.return_value=None
            see(36);see(46)
            self.assertEqual(p.box_seen,31)
            self.assertIsNone(p.B)

    def test_confirmed_overhead_disk_rejects_shift_absence_and_ambiguity(self):
        import next_ball as nb
        from vision import base
        xyz=base([0.,0.,.8])
        disk=np.array([320.,240.,nb.F*.021])
        with patch.object(nb,'cool_disks',return_value=[disk]) as detect:
            self.assertTrue(nb.still_visible(None,xyz,disk))
            self.assertFalse(nb.still_visible(None,xyz,None))
            for obs in ([disk+[4.,0.,0.]],[],[disk,disk+[1.,1.,0.]]):
                detect.return_value=obs
                self.assertFalse(nb.still_visible(None,xyz,disk))

    def test_overhead_fallback_cannot_erase_identity_conflict(self):
        observation=Obs(self.layout.initial_target.copy(),self.rgb,'')
        for matches,shift in ((0,.30),(2,0.),(0,.01)):
            with self.subTest(matches=matches,shift=shift):
                policy=self.policy;policy.reset();policy.t=101
                policy.box_anchor=np.array([.6,.1,.19]);policy.B=policy.box_anchor.copy();policy.box_seen=95
                policy.box_structure=dict(rim=.15,dimensions=np.array([.36,.24]),tick=90)
                projected=dict(center=policy.box_anchor+[shift,0,0],dimensions_m=np.array([.36,.24]),source='current_overhead_rim_on_current_support')
                report=dict(matched=matches,candidates=[dict(center=policy.box_anchor.tolist())]*matches)
                with patch.object(policy.stereo_box,'box',return_value=(None,report)),patch.object(policy.stereo_box,'project_box',return_value=projected),patch.object(policy.box_tracker,'update',return_value={}),patch.object(policy,'event'):
                    policy.observe_box(observation)
                self.assertEqual(policy.box_seen,100 if matches==0 and shift<.04 else 95)

    def test_box_loss_pauses_then_rechecks_route_without_dropping_guards(self):
        self.environment_patch.stop()
        policy=self.policy;policy.reset();policy.t=101;policy.second_started=90
        policy.last_target=self.layout.initial_target.copy();policy.B=None;policy.box_seen=89
        policy.box_anchor=np.array([1.,1.,.1]);policy.first_retention_tick=100
        policy.mesh_memory.calibration={'plane_corrected':[0,0,-.25]};policy.mesh_memory.acquired_tick=100
        arm=self.layout.names.index(self.layout.groups['right_arm'][0]);goal=policy.last_target.copy();goal[arm]=.2
        route=dict(center=[.4,.3,.02],box=policy.box_anchor.tolist(),table_z_m=-1,estimated_policy_ticks=100,waypoints=[dict(name='approach',q=goal.tolist())])
        policy.mesh=controller.Segment(route,99,policy.mesh_grasp)
        observation=Obs(policy.last_target.copy(),self.rgb,'')
        with patch.object(policy,'observe_box'),patch.object(controller,'orange',return_value=None),patch.object(controller,'held_observe',return_value=([],{})),patch.object(policy,'event'):
            action=policy.act(observation)[0]
            np.testing.assert_array_equal(action,observation.q)
            self.assertEqual(policy.mesh.age,0)
            policy.t=102;policy.B=policy.box_anchor.copy();policy.box_seen=101
            action=policy.act(observation)[0]
            self.assertGreater(action[arm],observation.q[arm])
            policy.recover(observation,'test_reobservation','approach')
            self.assertIsNone(policy.mesh)
            with patch.object(controller,'checked_segment',return_value=(False,dict(reason='obstacle_uncertainty'))):
                with self.assertRaisesRegex(RuntimeError,'no verified safe command'):
                    policy.issue(observation,observation.q,'independent_reobserve',hold_measured=True)

    def test_recovery_does_not_repeat_the_same_view(self):
        policy=self.policy;policy.reset();policy.t=400;policy.second_started=300
        policy.last_target=self.layout.initial_target.copy();policy.B=np.array([1.,1.,0.])
        policy.mesh_memory.calibration={'plane_corrected':[0,0,.75]};policy.mesh_memory.acquired_tick=400
        route=dict(center=[.4,.3,.02],box=[1,1,0],table_z_m=0,estimated_policy_ticks=80,
            waypoints=[dict(name='view',q=policy.last_target.tolist())])
        observation=Obs(policy.last_target.copy(),self.rgb,'')
        with patch.object(policy,'entry_observation',return_value=(dict(center=[.4,.3,.02]),{})),patch.object(controller,'view_plan',return_value=(route,{})),patch.object(policy,'event'):
            for tick in (400,403):
                policy.t=tick;policy.recover(observation,'finite_search','approach')
                policy.t=tick+2;policy.act(observation)
        self.assertTrue(policy.second_failed)
        self.assertEqual(policy.failure_reason,'no_untried_recovery_view')

    def test_box_identity_compares_shape_from_the_same_sensor(self):
        policy=self.policy;policy.reset();policy.t=372
        policy.box_anchor=np.array([.62,.09,.175]);policy.B=policy.box_anchor.copy();policy.box_seen=366
        policy.box_dimensions=np.array([.34,.24])
        policy.stereo_box_dimensions=np.array([.38,.29])
        current=dict(center=np.array([.625,.093,.175]),dimensions_m=np.array([.387,.293]),source='current_stereo')
        observation=Obs(self.layout.initial_target.copy(),self.rgb,'')
        with patch.object(policy.stereo_box,'box',return_value=(current,{})),patch.object(policy.box_tracker,'update',return_value=None),patch.object(policy,'event'):
            policy.observe_box(observation)
            self.assertEqual(policy.box_seen,371)
            np.testing.assert_array_equal(policy.B,current['center'])
            current['dimensions_m']=np.array([.5,.29]);policy.t=377
            policy.observe_box(observation)
            self.assertEqual(policy.box_seen,371)
            policy.t=383;policy.observe_box(observation)
            self.assertIsNone(policy.B)
        policy.reset();policy.t=1
        current['dimensions_m']=np.array([.38,.29])
        with patch.object(policy.stereo_box,'box',return_value=(current,{})),patch.object(policy.box_tracker,'update',return_value=dict(center=current['center'],border_support=[1.]*4)),patch.object(policy,'event'):
            policy.observe_box(observation)
            for tick,width in ((6,.27),(11,.25),(16,.23),(21,.21)):
                current['dimensions_m']=np.array([.38,width]);policy.t=tick
                policy.observe_box(observation)
            np.testing.assert_array_equal(policy.stereo_box_dimensions,[.38,.29])
            self.assertLess(policy.box_seen,15)
            current['dimensions_m']=np.array([.38,.28]);policy.t=26
            policy.observe_box(observation)
            self.assertEqual(policy.box_seen,25)
        policy.t=100
        current['dimensions_m']=np.array([.38,.19])
        with patch.object(policy.stereo_box,'box',return_value=(current,{'matched':1})),patch.object(policy.box_tracker,'update',return_value=dict(center=current['center'],border_support=[1.]*4)),patch.object(policy,'event'):
            policy.observe_box(observation)
        self.assertEqual(policy.box_seen,25)
        self.assertIsNone(policy.B)

if __name__=='__main__':unittest.main()
