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

@unittest.skipUnless((ROOT/'runs/lab/runs/20261219_225549_0bc53569/audit/layout_episode_001967.json').exists(), 'requires the retained legal-observation fixture and local robot assets')
class IndependentControl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global controller
        cls.module_names={p.stem for p in CANDIDATE.glob('*.py')}
        cls.previous_modules={n:sys.modules.pop(n) for n in cls.module_names if n in sys.modules}
        cls.previous_path=sys.path.copy();sys.path.insert(0,str(CANDIDATE))
        controller=importlib.import_module('controller')
        cls.cwd=Path.cwd();os.chdir(ROOT/'data/Bench2Dex')
        cls.layout=JointLayout.from_dict(json.loads((ROOT/'runs/lab/runs/20261219_225549_0bc53569/audit/layout_episode_001967.json').read_text()))
        cls.rgb={k:np.zeros((480,640,3),np.uint8) for k in ('cam_overhead','cam_wrist_left','cam_wrist_right','cam_stereo_left','cam_stereo_right')}
    def setUp(self):self.policy=controller.Policy(self.layout)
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
            result=[]
            frames=sorted((ROOT/'runs/lab/runs/20261219_225549_0bc53569/audit/observations').glob('*.npz')) if real else [None]*6
            with patch.object(controller,'plan',return_value=(None,{'reason':'finite_search_no_admitted_route'})):
                for frame in frames:
                    if frame is None:rgb=self.rgb
                    else:
                        f=np.load(frame);q=f['q'];rgb={k:f[k] for k in self.rgb}
                    packet={'joint_action':{'qpos':q},'language':'Move the balls into the box in the instructed order.','observation':{k:{'rgb':v} for k,v in rgb.items()}}
                    with contextlib.redirect_stdout(io.StringIO()):action=session.dispatch({'command':'get_action_chunk','observation':packet})
                    result.append(dict(action=action.tolist(),stage=p.mode,t=p.t,started=p.second_started,failed=p.second_failed,finished=p.second_finished,attempts=p.second_attempts,report=p.control_report,last=p.last_target.tolist()))
            self.assertEqual(p.actor.calls,0)
        return json.dumps(result,sort_keys=True)
    def test_complete_blocks_all_fallbacks_and_future_RPC_state(self):
        rng=np.random.default_rng(41);base=np.tile(self.layout.initial_target,(20,1));fingers=[i for i,n in enumerate(self.layout.names) if 'finger' in n]
        blocks=[base.copy() for _ in range(4)];blocks[1][:,fingers]=0;blocks[2][:,fingers]=blocks[2][:,fingers[::-1]];blocks[3][:,fingers]=rng.uniform(-2,2,(20,len(fingers)))
        for branch in ('unknown','no_route','failed','finished','timeout'):
            expected=self.replay(blocks[0],branch)
            for block in blocks[1:]:self.assertEqual(expected,self.replay(block,branch),branch)
    def test_legal_recorded_RGB_prefix_is_independent(self):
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
        p.mesh=SimpleNamespace(active=True,index=0,route={'center':[.4,.3,.02],'waypoints':[{'name':'approach'}]})
        q=p.last_target.copy();issued=[]
        with patch.object(controller,'held_observe',return_value=([],{'reason':'occluded'})),patch.object(p.routes.geometry,'check',return_value={'intersections':[]}),contextlib.redirect_stdout(io.StringIO()):
            for tick in range(350,383):
                p.t=tick;issued.append(p.act(Obs(q,self.rgb,''))[0])
        self.assertTrue(p.second_failed)
        self.assertTrue(all(np.array_equal(x,q) for x in issued))

    def test_three_current_refinements_are_serializable_before_replanning(self):
        p=self.policy;p.reset();p.t=372;p.second_started=320;p.coarse_route=True;p.last_target=self.layout.initial_target.copy()
        p.mesh=SimpleNamespace(active=True,index=0,route={'center':[.4,.3,.02],'waypoints':[{'name':'approach'}]})
        detection=[{'center':[.401,.300,.021]}];output=io.StringIO()
        with patch.object(p,'event',controller.FirstBall.event.__get__(p)),patch.object(controller,'held_observe',return_value=(detection,{})),patch.object(controller,'plan',return_value=(None,{'reason':'finite_route_search_failed'})) as planner,patch.object(p.routes.geometry,'check',return_value={'intersections':[]}),contextlib.redirect_stdout(output):
            for tick in range(372,375):
                p.t=tick;p.act(Obs(p.last_target.copy(),self.rgb,''))
        events=[json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual([e['ready'] for e in events if e.get('skill_event')=='independent_target_refinement'],[False,False,True])
        self.assertEqual(planner.call_count,1)
        self.assertTrue(p.second_failed)

    def test_missing_refinement_gets_one_checked_view_then_bounded_failure(self):
        p=self.policy;p.reset();p.second_started=300;p.coarse_route=True;p.last_target=self.layout.initial_target.copy();p.B=np.array([.5,.2,.1])
        route=dict(center=[.4,.3,.02],waypoints=[dict(name='approach',q=p.last_target.tolist())])
        p.mesh=SimpleNamespace(active=True,index=0,route=route)
        with patch.object(controller,'held_observe',return_value=([],{})),patch.object(controller,'view_plan',return_value=(route,{})) as planner,patch.object(p.routes.geometry,'check',return_value={'intersections':[]}),contextlib.redirect_stdout(io.StringIO()):
            for tick in range(350,394):p.t=tick;p.act(Obs(p.last_target.copy(),self.rgb,''))
        self.assertEqual(planner.call_count,1)
        self.assertTrue(planner.call_args.kwargs['lateral'])
        self.assertTrue(p.second_failed)

    def test_measured_view_recovery_keeps_object_and_phase_guards(self):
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

    def test_contact_first_route_keeps_phase_and_full_path_guards(self):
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
        from b2d.lab.golf27.observations_v2 import load_current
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
        import h5py
        from vision import wrist_ball,orange_edges
        from b2d.lab.golf27.observations_v2 import load_current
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

    def test_fragmented_wrist_rim_requires_support_and_current_anchor(self):
        import h5py,held_sphere
        from b2d.lab.golf27.observations_v2 import load_current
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

    def test_no_ACT_dependency_in_active_MRO(self):
        self.assertEqual([c.__module__ for c in type(self.policy).__mro__[:3]],['controller','first_ball','b2d.policies.custom'])
        self.assertFalse(any(n.startswith(('torch','act.','lerobot')) for n in sys.modules))

if __name__=='__main__':unittest.main()
