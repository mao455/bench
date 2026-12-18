"""Measured hand geometry controls the unload reference; ACT remains the proposer."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.lab.choice27.residual_boundary import ResidualWatch
from tracking_guard import checked
from brake_mode import MODE

def finger_lows(geometry,names,q):
    poses=geometry.poses(dict(zip(names,map(float,q))))
    out=np.full(5,np.inf)
    for name,(vertices,_) in zip(geometry.names,geometry.meshes):
        if not name.startswith('right_finger'):continue
        finger=int(name.split('_')[1].removeprefix('finger'))-1
        T=poses[name]
        out[finger]=min(out[finger],float((vertices@T[:3,:3].T+T[:3,3])[:,2].min()))
    if not np.isfinite(out).all():raise ValueError('Incomplete right finger collision model')
    return out

class EarlyBrake:
    def __init__(self):
        self.watch=ResidualWatch();self.floor=None;self.used=False;self.trigger_tick=None;self.surface_floor=None;self.warning_R=None
    def step(self,p,obs,nominal):
        tick=p.t-1;q=np.asarray(obs.q);last=p.last_target.astype(float);names=p.layout.names;geometry=p.routes.geometry
        measured=p.robot.pose(dict(zip(names,map(float,q))));issued=p.robot.pose(dict(zip(names,map(float,last))));proposal=p.robot.pose(dict(zip(names,map(float,nominal))))
        pred=self.watch.update(tick,names,q,last,measured[:3,3],issued[:3,3]);p.event('choice27_residual_prediction',before_divergent_action=True,**pred)
        if pred['eligible'] and self.floor is None and not self.used and not p.golf_done:
            self.floor=float(measured[2,3]+.010);self.surface_floor=finger_lows(geometry,names,q)+.010;self.warning_R=measured[:3,:3].copy();self.used=True;self.trigger_tick=tick
            p.event('choice27_residual_brake_trigger',before_divergent_action=True,reference_mode=MODE,minimum_palm_reference_m=self.floor,per_finger_reference_m=self.surface_floor.tolist(),**pred)
        if self.floor is None:return nominal
        measured_low=finger_lows(geometry,names,q);proposed_low=finger_lows(geometry,names,nominal)
        if measured[2,3]>self.floor+.020 and proposal[2,3]>self.floor+.030:
            p.event('choice27_residual_brake_release',input_cutoff_tick=tick,reference_mode=MODE,measured_palm_z_m=float(measured[2,3]),proposal_palm_z_m=float(proposal[2,3]),minimum_palm_reference_m=self.floor,elapsed_ticks=tick-self.trigger_tick,measured_finger_low_m=measured_low.tolist(),proposed_finger_low_m=proposed_low.tolist())
            self.floor=None;return nominal
        goal=proposal[:3,3].copy();goal[2]=max(goal[2],self.floor)
        if MODE=='surface':
            goal[2]=max(goal[2],proposal[2,3]+float(np.max(self.surface_floor-proposed_low)))
            if goal[2]<=proposal[2,3]+1e-9:return nominal
        desired_R=self.warning_R if MODE=='orientation' else proposal[:3,:3]
        p.event('choice27_surface_forecast',before_divergent_action=True,input_cutoff_tick=tick,reference_mode=MODE,measured_finger_low_m=measured_low.tolist(),parent_finger_low_m=proposed_low.tolist(),per_finger_reference_m=self.surface_floor.tolist(),required_palm_raise_mm=float(goal[2]-proposal[2,3])*1000,forecast='nominal per-finger geometry should avoid renewed downward sweep during the25tick unload window; ball capture remains unknown',predicted_G=None)
        arm=p.layout.groups['right_arm'];ai=[names.index(n) for n in arm];seed=last[ai];lo=np.maximum(p.layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(p.layout.upper[ai]-1e-5,seed+.04)
        def residual(x):
            d=dict(zip(names,map(float,nominal)));d.update(zip(arm,x));T=p.robot.pose(d)
            return np.r_[T[:3,3]-goal,.10*Rotation.from_matrix(desired_R.T@T[:3,:3]).as_rotvec(),.001*(x-seed)]
        fit=least_squares(residual,np.clip(seed,lo+1e-6,hi-1e-6),bounds=(lo,hi),max_nfev=30);target=np.asarray(nominal,float).copy();target[ai]=fit.x;reason='geometry_resolved_unload';valid,bad,count=checked(geometry,names,q,target)
        if np.max(abs(target[ai]-q[ai]))>.08 or not valid:
            target=np.asarray(nominal,float).copy();target[ai]=last[ai]+np.clip(q[ai]-last[ai],-.04,.04);reason='cancel_pending_arm_tracking';valid,bad,count=checked(geometry,names,q,target)
        if not valid:target=np.asarray(nominal,float).copy();reason='path_rejected_keep_parent'
        other=[i for i in range(len(names)) if i not in ai];assert np.array_equal(target[other],np.asarray(nominal)[other])
        target_pose=p.robot.pose(dict(zip(names,map(float,target))));target_low=finger_lows(geometry,names,target)
        p.event('choice27_residual_brake_command',input_cutoff_tick=tick,reference_mode=MODE,selection=reason,accepted=valid,command_difference_from_parent_rad=float(np.max(abs(target-nominal))),issued_step_rad=float(np.max(abs(target[ai]-last[ai]))),arm_tracking_rad=float(np.max(abs(target[ai]-q[ai]))),measured_palm_z_m=float(measured[2,3]),parent_palm_z_m=float(proposal[2,3]),corrected_palm_z_m=float(target_pose[2,3]),goal_palm_z_m=float(goal[2]),goal_position_residual_mm=float(np.linalg.norm(target_pose[:3,3]-goal))*1000,orientation_residual_rad=float(np.linalg.norm(Rotation.from_matrix(desired_R.T@target_pose[:3,:3]).as_rotvec())),hand_and_left_targets_unchanged=True,measured_finger_low_m=measured_low.tolist(),target_finger_low_m=target_low.tolist(),surface_reference_shortfall_mm=(np.maximum(self.surface_floor-target_low,0)*1000).tolist(),path_samples=count,blocking_pairs=bad,ACT_role='one actual parent proposal; no second inference')
        return target
