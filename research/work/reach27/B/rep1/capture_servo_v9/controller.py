"""Frozen first ball and ACT bridge; bounded visual correction of the next grasp."""
from pathlib import Path
import json,numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from bridge_base import Policy as Base
from local_capture import LocalCapture
class Policy(Base):
    def __init__(self,layout=None):
        self.capture_prior=json.loads(Path(__file__).with_name('capture_prior.json').read_text());super().__init__(layout)
    def reset(self):
        super().reset();self.local_capture=None;self.capture_bias=np.zeros(3);self.capture_engaged=False;self.capture_carry=False;self.capture_done=False;self.capture_low=None;self.capture_confirm=0;self.actor_decision=None;self.previous_q=None;self.measured_step=None
    def observe(self,obs):
        self.measured_step=None if self.previous_q is None else float(np.max(abs(obs.q-self.previous_q)));self.previous_q=obs.q.copy();super().observe(obs)
    def event(self,event,**kw):
        if event=='decision' and kw.get('actor')=='frozen_ACT':self.actor_decision=kw;return
        super().event(event,**kw)
    def act(self,obs):
        self.actor_decision=None;action=super().act(obs)
        if self.actor_decision is None or self.downstream_stopped:return action
        raw=action[0].astype(float);q=dict(zip(self.layout.names,map(float,obs.q)));target_q=dict(zip(self.layout.names,map(float,raw)));P=self.robot.pose(q);T=self.robot.pose(target_q);local=np.array(self.capture_prior['held_center_local_m']);expected=T[:3,:3]@local+T[:3,3];arm=self.layout.groups['right_arm'];ai=[self.layout.names.index(n) for n in arm];hand=[self.layout.names.index(n) for n in self.layout.groups['right_hand'] if n.endswith('joint1')];closed=float(np.mean(raw[hand]))>.75
        if self.local_capture is None:self.local_capture=LocalCapture(self)
        C=None;condition='not_reached';desired=self.capture_bias.copy()
        if not self.capture_done and not self.capture_carry and self.B is not None and P[2,3]<self.B[2]+.10 and closed:
            C=self.local_capture.observe(obs,q,expected,self.capture_prior['radius_m']);condition=self.local_capture.last_report['condition'];self.event('capture_prospective_condition',**self.local_capture.last_report,raw_expected_center=expected.tolist())
            if C is not None:
                self.capture_confirm+=1
                if self.capture_confirm>=3:
                    desired=C-expected;desired*=min(1.,.060/max(np.linalg.norm(desired),1e-9));self.capture_engaged=True
            else:self.capture_confirm=0
        if self.capture_engaged:
            self.capture_low=P[2,3] if self.capture_low is None else min(self.capture_low,P[2,3])
            if P[2,3]-self.capture_low>.055 and closed and not self.capture_carry:
                self.capture_carry=True;self.event('capture_palm_lift',measured_lift_m=float(P[2,3]-self.capture_low),object_hold='unknown unless separately observed; no contact force input',keep_bias_during_carry=True)
            if self.capture_carry and not closed and P[2,3]>self.B[2]+.05:self.capture_done=True
        if self.capture_done:desired=np.zeros(3)
        change=desired-self.capture_bias;self.capture_bias+=change*min(1.,.002/max(np.linalg.norm(change),1e-9));target=raw.copy();fit=None
        if np.linalg.norm(self.capture_bias)>1e-6:
            goal=T[:3,3]+self.capture_bias;seed=self.last_target[ai].astype(float);lo=np.maximum(self.layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(self.layout.upper[ai]-1e-5,seed+.04)
            def residual(x):
                trial=target_q.copy();trial.update(zip(arm,x));pose=self.robot.pose(trial);return np.r_[pose[:3,3]-goal,.1*Rotation.from_matrix(T[:3,:3].T@pose[:3,:3]).as_rotvec(),.008*(x-seed)]
            fit=least_squares(residual,np.clip(raw[ai],lo+1e-7,hi-1e-7),bounds=(lo,hi),max_nfev=12);target[ai]=fit.x
            count=max(2,int(np.ceil(np.max(abs(target-obs.q))/.03))+1);bad=[]
            for u in np.linspace(0,1,count):
                bad=self.routes.geometry.check(dict(zip(self.layout.names,map(float,obs.q+u*(target-obs.q)))))['intersections']
                if bad:break
            if bad:
                target=raw;self.capture_done=True;self.capture_bias[:]=0.;self.event('capture_correction_revoked',pairs=bad,reason='nominal geometric counterexample; return to independently checked parent proposal')
        target=np.clip(target,self.layout.lower+1e-6,self.layout.upper-1e-6).astype(np.float32);d=dict(self.actor_decision);d.update(actor='frozen_ACT_plus_local_RGB_capture',visible=C is not None,center=None if C is None else C.tolist(),measured_step_rad=self.measured_step,command_delta_rad=float(np.max(abs(target-self.last_target))),actual_delta_rad=self.measured_step,capture_bias_m=self.capture_bias.tolist(),capture_condition=condition,correction_command_change_rad=float(np.max(abs(target-raw))),solver_success=None if fit is None else bool(fit.success),solver_is_release_gate=False)
        super().event('decision',**d);return target[None,:]
