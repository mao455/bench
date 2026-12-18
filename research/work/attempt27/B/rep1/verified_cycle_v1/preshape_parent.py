"""Current visual planar correction before ACT's first later-ball grasp."""
from pathlib import Path
import json,numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from transport_base import Policy as Parent
from golf_plane import PlaneGolf
from golf_vision import ray_locate
from b2d.lab.attempt27.cycle_completion import CycleCompletion
from vision import world
from tracking_guard import select as tracking_select
from lateral_control import slew_offset,preserve_parent_other_joints
class Policy(Parent):
    def reset(self):
        super().reset();self.golf_observer=PlaneGolf();self.golf_low=None;self.golf_done=False;self.cycle_completion=CycleCompletion();self.golf_correction=np.zeros(2);self.golf_previous_palm=None;self.golf_local=np.array(json.loads(Path(__file__).with_name('capture_prior.json').read_text())['held_center_local_m'])
    def act(self,obs):
        action=super().act(obs)
        if self.t<=400:
            P=self.robot.pose(dict(zip(self.layout.names,map(float,obs.q))));self.golf_observer.update(self.t-1,obs.rgb,P[:3,:3]@self.golf_local+P[:3,3]);return action
        if self.owned or self.downstream_stopped or not self.downstream or not self.bridge_done or self.actor_decision is None:return action
        q=dict(zip(self.layout.names,map(float,obs.q)));P=self.robot.pose(q);anchor=P[:3,:3]@self.golf_local+P[:3,3];d=None if self.golf_done else self.golf_observer.update(self.t-1,obs.rgb,anchor);height=None
        if self.golf_observer.plane is not None:
            w=world(P[:3,3]);plane=self.golf_observer.plane;height=float(w[2]-(plane[0]*w[0]+plane[1]*w[1]+plane[2]));self.golf_low=height if self.golf_low is None else min(self.golf_low,height)
            prior_exit=self.golf_low<.20 and height>self.golf_low+.08
            observation=None
            if prior_exit and not self.golf_done:
                observation=ray_locate(obs,q,self.robot,self.calibration,self.cycle_completion.last_center)
            completion=self.cycle_completion.update(self.t-1,d,observation,P,self.B)
            self.golf_done=self.golf_done or completion['confirmed_held_or_delivered']
            self.event('attempt27_cycle_completion',original_hand_motion_exit=bool(prior_exit),**completion,extra_ACT_calls=0)
        eligible=not self.golf_done and d is not None and height is not None and .04<height<.24
        desired=np.zeros(2)
        if eligible:
            desired=(d['center']-anchor)[:2];desired*=min(1.,.04/max(np.linalg.norm(desired),1e-12))
        self.golf_correction=slew_offset(self.golf_correction,desired);target=action[0].astype(float).copy();ai=[self.layout.names.index(n) for n in self.layout.groups['right_arm']];nominal=target.copy();solved=self.robot.pose(dict(zip(self.layout.names,map(float,nominal))));goal=solved[:3,3]+np.r_[self.golf_correction,0.]
        applied=False;reason='no_observation_or_small_correction'
        if np.linalg.norm(self.golf_correction)>.0005:
            seed=target[ai];lo=np.maximum(self.layout.lower[ai]+1e-5,self.last_target[ai]-.04);hi=np.minimum(self.layout.upper[ai]-1e-5,self.last_target[ai]+.04)
            def residual(x):
                trial=dict(zip(self.layout.names,map(float,target)));trial.update(zip(self.layout.groups['right_arm'],x));T=self.robot.pose(trial);return np.r_[T[:3,3]-goal,.1*Rotation.from_matrix(solved[:3,:3].T@T[:3,:3]).as_rotvec(),.001*(x-seed)]
            fit=least_squares(residual,np.clip(seed,lo+1e-7,hi-1e-7),bounds=(lo,hi),max_nfev=12);proposal=target.copy();proposal[ai]=fit.x;checked,report=tracking_select(self.layout,self.routes.geometry,np.asarray(obs.q),self.last_target,proposal)
            target,accepted=preserve_parent_other_joints(self.layout,nominal,checked)
            applied=accepted and bool(np.max(abs(target-nominal))>1e-7);reason=report['selected'] if accepted else 'correction_rejected_keep_checked_parent'
        self.event('golf_lateral_prospective',condition='conditions_met' if eligible else 'current_method_conditions_not_met',center_m=None if d is None else d['center'].tolist(),center_source=None if d is None else d['source'],observation_age_ticks=None if d is None else d['age_ticks'],support_palm_height_m=height,prior_capture_anchor_m=anchor.tolist(),desired_xy_correction_m=desired.tolist(),bounded_xy_correction_m=self.golf_correction.tolist(),command_changed=applied,reason=reason,first_low_cycle_finished=self.golf_done,assumption='consistent supported sphere identity and historical grasp anchor are hypotheses; no force or current object truth')
        self.event('golf_lateral_issued_command',actor='ACT_with_observed_planar_arm_correction',command_delta_rad=float(np.max(abs(target-self.last_target))),difference_from_parent_rad=float(np.max(abs(target-nominal))),actual_delta_rad=self.measured_step,finger_commands_unchanged=bool(np.array_equal(target[[i for i,n in enumerate(self.layout.names) if 'finger' in n]],nominal[[i for i,n in enumerate(self.layout.names) if 'finger' in n]])))
        return np.clip(target,self.layout.lower+1e-6,self.layout.upper-1e-6).astype(np.float32)[None,:]
