"""ACT proposes the next grasp; current RGB closes the left palm/tennis relation."""
from pathlib import Path
import json,numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from bridge_base import Policy as Base
from tennis_vision import multiview,wrist_ball
class Policy(Base):
    def __init__(self,layout=None):
        self.tennis_prior=json.loads(Path(__file__).with_name('tennis_prior.json').read_text());super().__init__(layout)
    def reset(self):
        super().reset();self.tennis_previous=None;self.tennis_bias=np.zeros(3);self.tennis_count=0;self.tennis_engaged=False;self.tennis_done=False;self.tennis_started=None;self.tennis_low=None;self.tennis_lift_count=0;self.tennis_carried=False;self.actor_decision=None;self.prev_measured=None;self.measured_step=None
    def observe(self,obs):
        self.measured_step=None if self.prev_measured is None else float(np.max(abs(obs.q-self.prev_measured)));self.prev_measured=obs.q.copy();super().observe(obs)
    def event(self,event,**kw):
        if event=='decision' and kw.get('actor')=='frozen_ACT':self.actor_decision=kw;return
        super().event(event,**kw)
    def correct(self,obs,raw):
        raw=np.asarray(raw,float);q=dict(zip(self.layout.names,map(float,obs.q)));target_q=dict(zip(self.layout.names,map(float,raw)));P=self.robot.pose(q,'left_palm_link');T=self.robot.pose(target_q,'left_palm_link');local=np.array(self.tennis_prior['held_center_local_m']);expected=T[:3,:3]@local+T[:3,3];arm=self.layout.groups['left_arm'];ai=[self.layout.names.index(n) for n in arm];hi=[self.layout.names.index(n) for n in self.layout.groups['left_hand'] if n.endswith('joint1')];closing=float(np.mean(raw[hi]))>.60;d=None;condition='not_reached'
        if not self.tennis_done:
            d=multiview(obs,q,self.robot,self.calibration,self.tennis_previous)
            if d is None:
                cal=self.calibration['left'];cam=self.robot.pose(q,'L_arm_wrist_3_link')@np.array(cal['mount']);d=wrist_ball(obs.rgb['cam_wrist_left'],cam,np.array(cal['K']),np.array(cal['dist']),self.tennis_prior['radius_m'],self.tennis_previous)
        desired=self.tennis_bias.copy();gap=None;C=None
        if d is not None:
            C=d['center'];self.tennis_previous=C.copy();gap=float(np.linalg.norm(C-expected));condition='conditions_met' if gap<.10 and closing and P[2,3]<C[2]+.16 else 'current_method_conditions_not_met'
            self.event('tennis_prospective_condition',condition=condition,center_m=C.tolist(),expected_center_m=expected.tolist(),gap_m=gap,source=d['source'],uncertainty_m=d.get('uncertainty',.025),prediction='local visual correction reduces capture error; measured ball lift and final ordered retention still required')
            if condition=='conditions_met' and not self.tennis_carried:
                self.tennis_count+=1
                if self.tennis_count>=3:
                    desired=C-expected;desired*=min(1.,.060/max(np.linalg.norm(desired),1e-9))
                    if not self.tennis_engaged:self.tennis_started=self.t;self.tennis_low=C[2];self.event('tennis_capture_engaged',parent_decision='frozen ACT arm target treated as sufficient capture alignment',freedom='change left palm position from current RGB while preserving learned finger sequence and grasp orientation')
                    self.tennis_engaged=True
            else:self.tennis_count=0
            if self.tennis_engaged:
                relative=P[:3,:3].T@(C-P[:3,3]);held=bool(C[2]-self.tennis_low>.035 and np.linalg.norm(relative-local)<.035);self.tennis_lift_count=self.tennis_lift_count+1 if held else 0
                if self.tennis_lift_count>=3 and not self.tennis_carried:self.tennis_carried=True;self.event('tennis_visual_hold_observed',lift_m=float(C[2]-self.tennis_low),relative_error_m=float(np.linalg.norm(relative-local)),contact_force='not observed')
                if self.tennis_carried and np.mean(raw[hi])<.95:self.tennis_done=True;self.event('tennis_ACT_opening',release_decided_by='frozen ACT from current RGB/q; solver status never used',delivery_status='requires independent raw audit')
        else:self.tennis_count=0;condition='boundary_uncertain'
        if self.tennis_engaged and self.t-self.tennis_started>140:self.tennis_done=True
        if self.tennis_done:desired=np.zeros(3)
        change=desired-self.tennis_bias;self.tennis_bias+=change*min(1.,.002/max(np.linalg.norm(change),1e-9));target=raw.copy();fit=None
        if np.linalg.norm(self.tennis_bias)>1e-6:
            goal=T[:3,3]+self.tennis_bias;seed=self.last_target[ai].astype(float);lo=np.maximum(self.layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(self.layout.upper[ai]-1e-5,seed+.04)
            def residual(x):
                trial=target_q.copy();trial.update(zip(arm,x));pose=self.robot.pose(trial,'left_palm_link');return np.r_[pose[:3,3]-goal,.10*Rotation.from_matrix(T[:3,:3].T@pose[:3,:3]).as_rotvec(),.008*(x-seed)]
            fit=least_squares(residual,np.clip(raw[ai],lo+1e-7,hi-1e-7),bounds=(lo,hi),max_nfev=12);target[ai]=fit.x
            count=max(2,int(np.ceil(np.max(abs(target-obs.q))/.03))+1);bad=[]
            for u in np.linspace(0,1,count):
                bad=self.routes.geometry.check(dict(zip(self.layout.names,map(float,obs.q+u*(target-obs.q)))))['intersections']
                if bad:break
            if bad:target=raw;self.tennis_done=True;self.tennis_bias[:]=0.;self.event('tennis_correction_revoked',pairs=bad,reason='nominal geometric counterexample; return to checked parent proposal')
        target=np.clip(target,self.layout.lower+1e-6,self.layout.upper-1e-6).astype(np.float32)
        info=dict(visible=C is not None,center=None if C is None else C.tolist(),capture_condition=condition,capture_gap_m=gap,capture_bias_m=self.tennis_bias.tolist(),correction_command_change_rad=float(np.max(abs(target-raw))),solver_success=None if fit is None else bool(fit.success),solver_is_release_gate=False,measured_step_rad=self.measured_step,command_delta_rad=float(np.max(abs(target-self.last_target))),actual_delta_rad=self.measured_step)
        return target,info
    def act(self,obs):
        self.actor_decision=None;action=super().act(obs)
        if self.actor_decision is None or self.downstream_stopped:return action
        target,info=self.correct(obs,action[0]);d=dict(self.actor_decision);d.update(info,actor='frozen_ACT_plus_RGB_tennis_capture');super().event('decision',**d);return target[None,:]
