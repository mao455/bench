"""Frozen first-ball prefix; one prospective golf segment with legal feedback."""
from pathlib import Path
import json,numpy as np
from baseline_controller import Policy as Parent
from calibration_memory import CalibrationMemory
from action_goal_prior import propose
from stereo_pair_silhouette import Observer as StereoObserver
from wrist_support import observe as wrist_entry
from held_sphere import observe as held_observe
from multi_view_gate import select
from cartesian_route import plan
from cartesian_skill import Segment

class Policy(Parent):
    def __init__(self,layout=None):
        folder=Path(__file__).parent;self.mesh_grasp=json.loads((folder/'mesh_nominal_grasps.json').read_text())['plans'][0];self.mesh_wrist_prior=json.loads((folder/'wrist_nominal_prior_v2.json').read_text());super().__init__(layout)
    def reset(self):
        super().reset();self.mesh_memory=CalibrationMemory();self.mesh_stereo=StereoObserver();self.mesh=None;self.mesh_attempted=False;self.mesh_previous_center=None;self.mesh_last_plan_tick=None;self.mesh_last_plan_state=None
    def entry_observation(self,obs,anchor):
        t=self.t-1;cal=self.mesh_memory.calibration
        stereo,sr=self.mesh_stereo.observe(obs,self.routes.geometry,self.layout.names,t,cal,anchor);support=None if cal is None else cal['plane_corrected'][2]-.75;wrist,wr=wrist_entry(obs,self.robot,self.routes.geometry,self.layout.names,self.mesh_wrist_prior,anchor,support);d,gate=select(stereo,wrist,t,t,t)
        if d:d['tick']=t
        return d,dict(stereo=sr,wrist=wr,gate=gate)
    def keep_actor_current(self,obs):
        cams={k:{'rgb':v} for k,v in obs.rgb.items()};cams.update(head_camera=cams['cam_overhead'],left_camera=cams['cam_wrist_left'],right_camera=cams['cam_wrist_right']);packet={'joint_action':{'qpos':np.asarray(obs.q)[self.to_model]},'observation':cams,'language':obs.instruction};raw=np.asarray(self.actor.get_action(self.encode_actor(packet)),float)
        if raw.shape!=(1,len(self.layout.names)) or not np.isfinite(raw).all():raise ValueError('Invalid continuing ACT output')
        self.act_queries+=1
    def act(self,obs):
        source=self.support_source;self.mesh_memory.update(dict(observed=source.observed,calibration=source.calibration),self.t-1)
        if self.mesh is not None:
            if not self.mesh.active:
                if self.mesh.failed:return self.last_target[None,:].copy()
                return super().act(obs)
            self.keep_actor_current(obs);P=self.robot.pose(dict(zip(self.layout.names,map(float,obs.q))));anchor=P[:3,:3]@np.array(self.mesh_grasp['center_local_m'])+P[:3,3];found,vision=held_observe(obs,self.robot,self.routes.geometry,self.layout.names,self.mesh_wrist_prior,anchor,anchor[2]-self.mesh_grasp['radius_m']);d=found[0] if len(found)==1 else None
            if d:d['tick']=self.t-1
            release_seen=False
            if self.mesh.route['waypoints'][self.mesh.index]['name']=='withdraw':
                released,_=self.entry_observation(obs,np.array(self.mesh.route['box']));release_seen=released is not None and np.linalg.norm(np.array(released['center'])[:2]-np.array(self.mesh.route['box'])[:2])<.07
            target,report=self.mesh.step(self,obs,d,release_seen);self.event('mesh27_control',**report,vision=vision,candidate_command=target.tolist(),observation_tick=self.t-1)
            if self.mesh.finished:self.golf_done=True;self.preshape.finished=True;self.mode='act_downstream';self.event('mesh27_handoff',status='visual_release_and_withdrawal_observed',strict_delivery='offline_only')
            return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
        before=self.act_queries;nominal=super().act(obs)
        enabled=self.act_queries>before and self.bridge_done and self.downstream and not self.downstream_stopped and not self.owned and not self.mesh_attempted
        if not enabled:return nominal
        chunk=getattr(self.actor,'all_actions',None)
        if chunk is None:return nominal
        predicted=self.actor.post_process(chunk.detach().cpu().numpy());anchor,prior_report=propose(self.robot,self.layout,predicted,self.component['training_joint_names'],self.golf_local);d,observation=self.entry_observation(obs,anchor)
        if d is None:self.event('mesh27_domain',status='unknown_observation',observation=observation);return nominal
        if self.mesh_last_plan_tick is not None and self.t-1-self.mesh_last_plan_tick<20:return nominal
        arm_indices=[self.layout.names.index(n) for n in self.layout.groups['right_arm']];state=np.concatenate((np.asarray(d['center']),np.asarray(self.B),np.asarray(obs.q)[arm_indices]))
        if self.mesh_last_plan_state is not None:
            change=state-self.mesh_last_plan_state
            if np.linalg.norm(change[:3])<.015 and np.linalg.norm(change[3:6])<.010 and np.max(abs(change[6:]))<.08:return nominal
        self.mesh_last_plan_state=state.copy();self.mesh_last_plan_tick=self.t-1;route,report=plan(self.robot,self.routes.geometry,self.layout,np.asarray(obs.q),d['center'],self.B,self.mesh_grasp,1190-(self.t-1));self.event('mesh27_domain',status='nominal_route_available' if route else 'finite_route_search_failed',observation=observation,route_report=report,selected_center=list(map(float,d['center'])),selected_observation_tick=self.t-1,selected_route=route,remaining_ticks=1190-(self.t-1),prediction='measured approach then short lift must show current sphere/palm comotion before transport',allowed_side_effects='no planned box displacement, original M/limits/slew maintained')
        if route is None:return nominal
        self.mesh_attempted=True;self.mesh=Segment(route,self.t-1,self.mesh_grasp);target,progress=self.mesh.step(self,obs);self.event('mesh27_control',**progress,parent_command=nominal[0].tolist(),candidate_command=target.tolist(),difference_from_parent_rad=float(np.max(abs(target-nominal[0]))))
        self.event('golf27_domain_command',domain='available' if self.mesh.active else 'unavailable',prediction='complete_capture_with_visual_trial_lift',parent_command=nominal[0].tolist(),candidate_command=target.tolist(),protection_accepted=bool(self.mesh.active),changed=bool(np.max(abs(target-nominal[0]))>1e-7),scope='first suffix command only; later nominal-parent counterfactual is not reconstructed')
        return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
