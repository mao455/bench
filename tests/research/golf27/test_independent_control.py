"""ACT-free production control: synthetic branch isolation plus legal RGB replay."""
import contextlib,io,json,os,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
CANDIDATE=ROOT/'research/work/golf27/B/rep1/mesh_cartesian_v2'
sys.path.insert(0,str(CANDIDATE))
import controller
from b2d.control import JointLayout,Obs
from b2d.lab.golf27.service import GolfSession

class NoActor:
    def __init__(self,block):self.all_actions=block;self.calls=0
    def get_action(self,*args):self.calls+=1;raise AssertionError('ACT was queried')

@unittest.skipUnless((ROOT/'runs/lab/runs/20261219_225549_0bc53569/audit/layout_episode_001967.json').exists(), 'requires the retained legal-observation fixture and local robot assets')
class IndependentControl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cwd=Path.cwd();os.chdir(ROOT/'data/Bench2Dex')
        cls.layout=JointLayout.from_dict(json.loads((ROOT/'runs/lab/runs/20261219_225549_0bc53569/audit/layout_episode_001967.json').read_text()))
        cls.policy=controller.Policy(cls.layout)
        cls.rgb={k:np.zeros((480,640,3),np.uint8) for k in ('cam_overhead','cam_wrist_left','cam_wrist_right','cam_stereo_left','cam_stereo_right')}
    @classmethod
    def tearDownClass(cls):os.chdir(cls.cwd)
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

    def test_no_ACT_dependency_in_active_MRO(self):
        self.assertEqual([c.__module__ for c in type(self.policy).__mro__[:3]],['controller','first_ball','b2d.policies.custom'])
        self.assertFalse(any(n.startswith(('torch','act.','lerobot')) for n in sys.modules))

if __name__=='__main__':unittest.main()
