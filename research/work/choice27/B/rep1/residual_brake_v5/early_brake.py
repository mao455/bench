"""Override only right-arm descent after an unexpected encoder residual warning."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.lab.choice27.residual_boundary import ResidualWatch
from tracking_guard import checked

class EarlyBrake:
    def __init__(self):self.watch=ResidualWatch();self.floor=None;self.used=False;self.trigger_tick=None
    def step(self,p,obs,nominal):
        tick=p.t-1;q=np.asarray(obs.q);last=p.last_target.astype(float);names=p.layout.names
        measured=p.robot.pose(dict(zip(names,map(float,q))));issued=p.robot.pose(dict(zip(names,map(float,last))));proposal=p.robot.pose(dict(zip(names,map(float,nominal))))
        pred=self.watch.update(tick,names,q,last,measured[:3,3],issued[:3,3]);p.event('choice27_residual_prediction',before_divergent_action=True,**pred)
        if pred['eligible'] and self.floor is None and not self.used and not p.golf_done:
            self.floor=float(measured[2,3]+.010);self.used=True;self.trigger_tick=tick
            p.event('choice27_residual_brake_trigger',before_divergent_action=True,minimum_palm_reference_m=self.floor,**pred)
        if self.floor is None:return nominal
        if measured[2,3]>self.floor+.020 and proposal[2,3]>self.floor+.030:
            p.event('choice27_residual_brake_release',input_cutoff_tick=tick,measured_palm_z_m=float(measured[2,3]),proposal_palm_z_m=float(proposal[2,3]),minimum_palm_reference_m=self.floor,elapsed_ticks=tick-self.trigger_tick)
            self.floor=None;return nominal
        if proposal[2,3]>=self.floor:return nominal
        arm=p.layout.groups['right_arm'];ai=[names.index(n) for n in arm];seed=last[ai];lo=np.maximum(p.layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(p.layout.upper[ai]-1e-5,seed+.04);goal=proposal[:3,3].copy();goal[2]=self.floor
        def residual(x):
            d=dict(zip(names,map(float,nominal)));d.update(zip(arm,x));T=p.robot.pose(d)
            return np.r_[T[:3,3]-goal,.10*Rotation.from_matrix(proposal[:3,:3].T@T[:3,:3]).as_rotvec(),.001*(x-seed)]
        fit=least_squares(residual,np.clip(seed,lo+1e-6,hi-1e-6),bounds=(lo,hi),max_nfev=30);target=np.asarray(nominal,float).copy();target[ai]=fit.x;reason='raised_palm_reference';valid,bad,count=checked(p.routes.geometry,names,q,target)
        if np.max(abs(target[ai]-q[ai]))>.08 or not valid:
            target=np.asarray(nominal,float).copy();target[ai]=last[ai]+np.clip(q[ai]-last[ai],-.04,.04);reason='cancel_pending_arm_tracking';valid,bad,count=checked(p.routes.geometry,names,q,target)
        if not valid:target=np.asarray(nominal,float).copy();reason='path_rejected_keep_parent'
        other=[i for i in range(len(names)) if i not in ai];assert np.array_equal(target[other],np.asarray(nominal)[other])
        target_pose=p.robot.pose(dict(zip(names,map(float,target))))
        p.event('choice27_residual_brake_command',input_cutoff_tick=tick,selection=reason,accepted=valid,command_difference_from_parent_rad=float(np.max(abs(target-nominal))),issued_step_rad=float(np.max(abs(target[ai]-last[ai]))),arm_tracking_rad=float(np.max(abs(target[ai]-q[ai]))),measured_palm_z_m=float(measured[2,3]),parent_palm_z_m=float(proposal[2,3]),corrected_palm_z_m=float(target_pose[2,3]),goal_palm_z_m=self.floor,hand_and_left_targets_unchanged=True,path_samples=count,blocking_pairs=bad,ACT_role='one actual parent proposal; no second inference')
        return target
