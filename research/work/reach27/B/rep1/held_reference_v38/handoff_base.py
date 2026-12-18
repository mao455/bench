"""Frozen first-ball controller, then a real-state handoff to frozen official ACT weights."""
from pathlib import Path
import json,hashlib,gc
import numpy as np
from first_ball import Policy as FirstBall
from tracking_guard import select as tracking_select

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()

class Policy(FirstBall):
    def __init__(self,layout=None):
        self.actor=None
        self.component=json.loads(Path(__file__).with_name('act_component.json').read_text())
        if sha(Path(__file__).with_name('first_ball.py'))!=self.component['first_ball_source_sha256']:raise ValueError('First-ball source drift')
        super().__init__(layout)
    def reset(self):
        if getattr(self,'actor',None) is not None:
            self.actor=None;gc.collect()
            import torch
            torch.cuda.empty_cache()
        super().reset();self.downstream=False;self.handoff_ready=0;self.actor=None;self.geometry_rejections=0;self.downstream_stopped=False;self.act_queries=0
    def load_actor(self):
        import yaml
        from policy.ACT.deploy_policy import get_model,encode_obs
        root=Path.cwd();folder=root.parent/'policy_ckpt/27/multi_ur5_wuji_with_flange/act'
        for name,h in self.component['files'].items():
            if sha(folder/name)!=h:raise ValueError('Official ACT artifact drift')
        cfg=yaml.safe_load((root/'policy/ACT/deploy_policy.yml').read_text())
        cfg.update(task_name='27_ball_box_loading',robot_key='multi_ur5_wuji_with_flange',use_active_dof=True,ckpt_dir=str(folder),ckpt_name='policy_best.ckpt',temporal_agg=True,temporal_agg_k=.2)
        self.actor=get_model(cfg);self.encode_actor=encode_obs
        expected=self.component['training_joint_names']
        if set(expected)!=set(self.layout.names):raise ValueError('ACT/runtime joint-name set mismatch')
        self.to_model=[self.layout.names.index(n) for n in expected]
        self.from_model=[expected.index(n) for n in self.layout.names]
        self.event('native_ACT_loaded',weights_sha256=self.component['files']['policy_best.ckpt'],stats_sha256=self.component['files']['dataset_stats.pkl'],parameter_count=sum(p.numel() for p in self.actor.policy.parameters()),training=self.actor.policy.training,optimizer_steps=0,observations='current measured q, RGB only; no reset of simulator or injected state',P0=False)
    def act(self,obs):
        if not self.downstream:
            action=super().act(obs)
            hand=self.layout.groups['right_hand'];opened=max(abs(float(obs.q[self.layout.names.index(n)])-float(self.layout.initial_target[self.layout.names.index(n)])) for n in hand)<.12
            observed=self.C is not None and self.B is not None and self.last_visible is not None and self.t-self.last_visible<=10
            inside=observed and np.linalg.norm(self.C[:2]-self.B[:2])<.16 and self.B[2]-.30<self.C[2]<self.B[2]+.06
            ready=self.mode=='retain' and opened and inside
            self.handoff_ready=self.handoff_ready+1 if ready else 0
            if self.handoff_ready>=3:
                self.downstream=True;self.mode='act_downstream'
                self.event('handoff_to_ACT',first_ACT_action_tick=self.t,remaining_policy_ticks=1190-self.t,measured_open_hand=opened,visual_box_relation=bool(inside),unchanged_first_prefix_ticks=self.t-1,first400_behavior_changed=True,handoff_rule="measured retain, open hand and current visual ball-box relation confirmed3ticks")
            return action
        if self.downstream_stopped:
            self.event('decision',visible=False,center=None,box=None,palm=self.robot.pose(dict(zip(self.layout.names,map(float,obs.q))))[:3,3].tolist(),goal=None,command_delta_rad=0.,actual_delta_rad=0.,actor='stopped_after_geometry_counterexample')
            return self.last_target[None,:].copy()
        if self.actor is None:self.load_actor()
        cams={k:{'rgb':v} for k,v in obs.rgb.items()}
        cams.update(head_camera=cams['cam_overhead'],left_camera=cams['cam_wrist_left'],right_camera=cams['cam_wrist_right'])
        packet={'joint_action':{'qpos':np.asarray(obs.q)[self.to_model]},'observation':cams,'language':obs.instruction}
        raw=np.asarray(self.actor.get_action(self.encode_actor(packet)),dtype=float)
        if raw.ndim!=2 or raw.shape[0]!=1 or raw.shape[1]!=len(self.layout.names) or not np.isfinite(raw).all():raise ValueError('ACT must return finite one-step named action')
        proposal=raw[0,self.from_model].copy();limit=np.full(len(proposal),.08)
        for group in ('right_arm','left_arm'):
            for name in self.layout.groups[group]:
                i=self.layout.names.index(name);equiv=[proposal[i]+2*np.pi*k for k in (-1,0,1) if self.layout.lower[i]<proposal[i]+2*np.pi*k<self.layout.upper[i]]
                if equiv:proposal[i]=min(equiv,key=lambda x:abs(x-self.last_target[i]))
                limit[i]=.04
        bounded=np.clip(proposal,self.layout.lower+1e-5,self.layout.upper-1e-5)
        nominal=self.last_target+np.clip(bounded-self.last_target,-limit,limit);bad=[]
        if self.t>400 and getattr(self,'split_control_active',False):
            from split_control import indices
            self.split_ACT_unmasked=nominal.copy();left_owned=indices(self.layout,'left');nominal[left_owned]=self.last_target[left_owned]
        if self.t<=400:
            target=nominal
            for fraction in (.5,1.):
                trial=dict(zip(self.layout.names,map(float,obs.q+fraction*(target-obs.q))));bad=self.routes.geometry.check(trial)['intersections']
                if bad:break
            self.geometry_rejections=self.geometry_rejections+1 if bad else 0
            if bad:target=self.last_target.copy();self.event('ACT_geometry_rejected',pairs=bad,consecutive=self.geometry_rejections)
            if self.geometry_rejections>=3:self.downstream_stopped=True;self.mode='downstream_blocked';self.event('ACT_choice_revoked',reason='repeated geometric counterexample; preserve measured progress, no repeated unchanged proposals')
        else:
            target,choice=tracking_select(self.layout,self.routes.geometry,np.asarray(obs.q),self.last_target,nominal)
            self.event('ACT_measured_reference_choice',**choice)
            if target is None:
                self.downstream_stopped=True;self.mode='downstream_blocked';target=self.last_target.copy();self.event('ACT_choice_revoked',reason='measured-reference increment and bounded measured-arm brake both rejected; no certified alternative; retained command is NOT a clearance certificate',pairs=choice['nominal_pairs'])
            else:
                self.geometry_rejections=0
                if choice['selected']=='checked_arm_brake':self.event('ACT_tracking_brake',grasp_command_preserved=True,measured_progress='must be independently checked')
        self.act_queries+=1
        self.event('decision',visible=False,center=None,box=None,palm=self.robot.pose(dict(zip(self.layout.names,map(float,obs.q))))[:3,3].tolist(),goal=None,command_delta_rad=float(np.max(abs(target-self.last_target))),actual_delta_rad=getattr(self,'measured_step',None),actor='frozen_ACT',ACT_queries=self.act_queries,proposal_tracking_error_rad=float(np.max(abs(proposal-obs.q))),bounded_values=int(np.sum(abs(bounded-proposal)>1e-8)))
        return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
