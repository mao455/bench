"""Transfer capture/transport/release ownership at the measured tennis approach."""
from pathlib import Path
import json,numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from bridge_base import Policy as Base
from tennis_vision import multiview,wrist_ball
from stereo_surface import StereoSurface
from vision import world
from transport_progress import ProgressWatch
class Policy(Base):
    def __init__(self,layout=None):
        self.tennis_prior=json.loads(Path(__file__).with_name('tennis_prior.json').read_text());super().__init__(layout)
    def reset(self):
        super().reset();self.actor_decision=None;self.owned=False;self.skill_phase='approach_monitor';self.skill_age=0;self.skill_confirm=0;self.tennis_C=None;self.tennis_origin=None;self.hold_local=None;self.skill_R=None;self.skill_goal=None;self.skill_ref=None;self.skill_open=None;self.skill_closed=None;self.skill_fixed=None;self.box_surface=StereoSurface();self.skill_box=None;self.skill_box_tick=None;self.skill_boxes=[];self.skill_arrived=0;self.last_measured=None;self.measured_step=None;self.skill_previous_palm=None;self.skill_still=0;self.transport_watch=ProgressWatch()
    def observe(self,obs):
        self.measured_step=None if self.last_measured is None else float(np.max(abs(obs.q-self.last_measured)));self.last_measured=obs.q.copy();super().observe(obs)
    def event(self,event,**kw):
        if event=='decision' and kw.get('actor')=='frozen_ACT':self.actor_decision=kw;return
        super().event(event,**kw)
    def locate(self,obs,q):
        d=multiview(obs,q,self.robot,self.calibration,self.tennis_C)
        if d is None:
            cal=self.calibration['left'];T=self.robot.pose(q,'L_arm_wrist_3_link')@np.array(cal['mount']);d=wrist_ball(obs.rgb['cam_wrist_left'],T,np.array(cal['K']),np.array(cal['dist']),self.tennis_prior['radius_m'],self.tennis_C)
        if d is not None:self.tennis_C=d['center'].copy()
        return d
    def phase(self,p):
        self.event('tennis_skill_transition',from_phase=self.skill_phase,to_phase=p);self.skill_phase=p;self.skill_age=0;self.skill_confirm=0
    def act(self,obs):
        self.actor_decision=None
        if self.owned:return self.skill_act(obs)
        action=super().act(obs)
        if self.actor_decision is None or self.downstream_stopped:return action
        q=dict(zip(self.layout.names,map(float,obs.q)));P=self.robot.pose(q,'left_palm_link');raw=action[0];T=self.robot.pose(dict(zip(self.layout.names,map(float,raw))),'left_palm_link');d=self.locate(obs,q);left=[self.layout.names.index(n) for n in self.layout.groups['left_hand'] if n.endswith('joint1')];right=[self.layout.names.index(n) for n in self.layout.groups['right_hand'] if n.endswith('joint1')];local=np.array(self.tennis_prior['held_center_local_m']);gap=None if d is None else float(np.linalg.norm(d['center']-(T[:3,:3]@local+T[:3,3])));ok=d is not None and gap<.10 and P[2,3]<d['center'][2]+.16 and .55<float(np.mean(raw[left]))<1.1 and float(np.mean(obs.q[right]))<.90
        support_height=None
        if ok:
            self.box_surface.detect(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'])
            if self.box_surface.last_surface is not None:
                plane=self.box_surface.last_surface[-1];W=world(d['center']);support_height=float(W[2]-(plane[0]*W[0]+plane[1]*W[1]+plane[2]))
            ok=support_height is not None and -.015<support_height<self.tennis_prior['radius_m']+.025
        self.skill_confirm=self.skill_confirm+1 if ok else 0
        self.event('tennis_skill_condition',support_height_m=support_height,condition='conditions_met' if ok else 'boundary_uncertain' if d is None else 'current_method_conditions_not_met',gap_m=gap,center_m=None if d is None else d['center'].tolist(),prediction='measured alignment before closure and fresh-box delivery replace continued ACT capture/opening')
        if self.skill_confirm>=3:
            self.owned=True;self.skill_R=P[:3,:3].copy();self.tennis_origin=d['center'].copy();self.skill_fixed=self.last_target.copy();self.skill_open=dict(self.tennis_prior['open_hand']);self.skill_open['left_finger1_joint1']=float(self.layout.initial_target[self.layout.names.index('left_finger1_joint1')]);self.skill_closed=dict(self.tennis_prior['closed_hand']);self.skill_goal=P[:3,3].copy();self.skill_ref=P[:3,3].copy();self.phase('preopen');self.event('tennis_action_owner_changed',from_actor='frozen_ACT',to_actor='observed_tennis_skill',right_hand_open_measured=True,remaining_ticks=1190-self.t);return self.skill_act(obs)
        super().event('decision',**self.actor_decision);return action
    def skill_act(self,obs):
        self.skill_age+=1;q=dict(zip(self.layout.names,map(float,obs.q)));P=self.robot.pose(q,'left_palm_link');d=self.locate(obs,q);C=None if d is None else d['center'];local=np.array(self.tennis_prior['held_center_local_m']);target=self.skill_fixed.copy();hand=self.skill_open if self.skill_phase in ('preopen','align','release','withdraw','finished') else self.skill_closed
        for n,v in hand.items():
            i=self.layout.names.index(n);target[i]=self.last_target[i]+np.clip(v-self.last_target[i],-.08,.08)
        if self.skill_phase=='preopen':
            opened=max(abs(obs.q[self.layout.names.index(n)]-v) for n,v in self.skill_open.items())<.10
            self.skill_confirm=self.skill_confirm+1 if opened else 0
            if self.skill_confirm>=3:self.phase('align')
            elif self.skill_age>30:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='measured pre-open failed before palm advance; no blind approach')
        elif self.skill_phase=='align':
            if C is not None:self.skill_goal=C-self.skill_R@local
            aligned=C is not None and np.linalg.norm(P[:3,3]-self.skill_goal)<.008
            self.skill_confirm=self.skill_confirm+1 if aligned else 0
            if self.skill_confirm>=3:self.tennis_origin=C.copy();self.phase('close')
            elif self.skill_age>75:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='alignment did not converge; no repeated local retuning')
        elif self.skill_phase=='close':
            if self.skill_age>=24:self.skill_goal=P[:3,3]+[0,0,.07];self.phase('trial_lift')
        elif self.skill_phase=='trial_lift':
            relative=None if C is None else P[:3,:3].T@(C-P[:3,3]);held=C is not None and C[2]-self.tennis_origin[2]>.025 and np.linalg.norm(relative-local)<.04
            self.skill_confirm=self.skill_confirm+1 if held else 0
            if self.skill_confirm>=3:self.hold_local=relative.copy();self.phase('transport');self.event('tennis_trial_lift_observed',sphere_lift_m=float(C[2]-self.tennis_origin[2]),local_center_m=relative.tolist())
            elif self.skill_age>35:self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='actual visual trial lift failed; no automatic release or blind replay')
        if self.skill_phase=='transport':
            box,evidence=self.box_surface.box(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'])
            if box is not None:
                self.skill_boxes.append(box['center']);self.skill_boxes=self.skill_boxes[-3:]
                if len(self.skill_boxes)==3 and np.max(np.linalg.norm(np.array(self.skill_boxes)-self.skill_boxes[-1],axis=1))<.025:self.skill_box=np.median(self.skill_boxes,axis=0);self.skill_box_tick=self.t
            else:self.skill_boxes=[]
            fresh_box=self.skill_box is not None and self.t-self.skill_box_tick<=5
            if fresh_box:
                g=self.routes.geometry;poses=g.poses(q);low=min(float((poses[n][:3,:3]@g.centers[k]+poses[n][:3,3])[2]-abs(poses[n][2,:3])@g.half[k]) for k,n in enumerate(g.names) if n.startswith('left_'))
                self.skill_goal=self.skill_box-self.skill_R@self.hold_local;self.skill_goal[2]=max(self.skill_box[2]+(P[2,3]-low)+.06,self.skill_box[2]-(self.skill_R@self.hold_local)[2]+self.tennis_prior['radius_m']+.04)
            still=self.skill_previous_palm is not None and np.linalg.norm(P[:3,3]-self.skill_previous_palm)<.002;self.skill_still=self.skill_still+1 if still else 0
            allowed=fresh_box and C is not None and np.linalg.norm(C[:2]-self.skill_box[:2])<.035 and C[2]>self.skill_box[2]+self.tennis_prior['radius_m']+.025 and np.linalg.norm(P[:3,3]-self.skill_goal)<.015 and self.skill_still>=3
            self.skill_confirm=self.skill_confirm+1 if allowed else 0
            self.event('tennis_measured_release_gate',eligible=bool(allowed),sphere_m=None if C is None else C.tolist(),box_m=None if self.skill_box is None else self.skill_box.tolist(),fresh_box=bool(fresh_box),measured_goal_error_m=float(np.linalg.norm(P[:3,3]-self.skill_goal)),solver_status_used=False)
            if self.skill_confirm>=3:self.phase('release')
        elif self.skill_phase=='release':
            opened=max(abs(obs.q[self.layout.names.index(n)]-v) for n,v in self.skill_open.items())<.12
            if opened and self.skill_age>=12:self.skill_goal=P[:3,3]+[0,0,.12];self.phase('withdraw')
        elif self.skill_phase=='withdraw':
            if np.linalg.norm(P[:3,3]-self.skill_goal)<.015:self.phase('finished')
        self.skill_previous_palm=P[:3,3].copy();fit=None;final_goal=self.skill_goal.copy()
        if self.skill_phase=='transport':
            progress=self.transport_watch.update(final_goal,P[:3,3],self.skill_box is not None and self.t-self.skill_box_tick<=5)
            self.event('tennis_transport_progress',**progress)
            if progress['stalled']:
                self.phase('blocked');self.event('tennis_skill_choice_revoked',reason='20 measured intervals without2mm progress toward one stable goal; keep possible held object',error_m=progress['current_error_m'])
        if self.skill_phase in ('blocked','finished'):target=self.last_target.copy()
        else:
            delta=final_goal-self.skill_ref;self.skill_ref+=delta*min(1.,.005/max(np.linalg.norm(delta),1e-9));arm=self.layout.groups['left_arm'];ai=[self.layout.names.index(n) for n in arm];seed=self.last_target[ai].astype(float);lo=np.maximum(self.layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(self.layout.upper[ai]-1e-5,seed+.04)
            def residual(x):
                trial=dict(zip(self.layout.names,map(float,target)));trial.update(zip(arm,x));pose=self.robot.pose(trial,'left_palm_link');return np.r_[pose[:3,3]-self.skill_ref,.1*Rotation.from_matrix(self.skill_R.T@pose[:3,:3]).as_rotvec(),.008*(x-seed)]
            fit=least_squares(residual,np.clip(seed,lo+1e-7,hi-1e-7),bounds=(lo,hi),max_nfev=12);target[ai]=fit.x;bad=[];count=max(2,int(np.ceil(np.max(abs(target-obs.q))/.03))+1)
            for u in np.linspace(0,1,count):
                bad=self.routes.geometry.check(dict(zip(self.layout.names,map(float,obs.q+u*(target-obs.q)))))['intersections']
                if bad:break
            if bad:target=self.last_target.copy();self.phase('blocked');self.event('tennis_skill_geometry_rejected',pairs=bad)
        target=np.clip(target,self.layout.lower+1e-6,self.layout.upper-1e-6).astype(np.float32);solved=self.robot.pose(dict(zip(self.layout.names,map(float,target))),'left_palm_link')
        self.event('decision',actor='observed_tennis_skill',skill_phase=self.skill_phase,visible=C is not None,center=None if C is None else C.tolist(),box=None if self.skill_box is None else self.skill_box.tolist(),palm=self.robot.pose(q)[:3,3].tolist(),left_palm_m=P[:3,3].tolist(),goal=final_goal.tolist(),limited_reference_m=self.skill_ref.tolist(),solved_left_palm_m=solved[:3,3].tolist(),measured_goal_error_m=float(np.linalg.norm(P[:3,3]-final_goal)),solver_success=None if fit is None else bool(fit.success),solver_nfev=None if fit is None else fit.nfev,solver_exit=None if fit is None else fit.message,solver_residual_m=None if fit is None else float(np.linalg.norm(solved[:3,3]-self.skill_ref)),command_delta_rad=float(np.max(abs(target-self.last_target))),actual_delta_rad=self.measured_step,measured_step_rad=self.measured_step)
        return target[None,:]
