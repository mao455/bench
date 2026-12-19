"""Translate the early ACT capture path before contact; no inferred contact force."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

def propose(p,obs,parent,offset):
 from tracking_guard import checked
 names=p.layout.names;ai=[names.index(n) for n in p.layout.groups['right_arm']];nominal=np.asarray(parent,float);target=nominal.copy();q=np.asarray(obs.q);P=p.robot.pose(dict(zip(names,map(float,nominal))));goal=P[:3,3]+[0.,0.,offset];seed=nominal[ai];lo=np.maximum(p.layout.lower[ai]+1e-5,p.last_target[ai]-.04);hi=np.minimum(p.layout.upper[ai]-1e-5,p.last_target[ai]+.04)
 if abs(offset)<1e-7:return target,dict(accepted=True,reason='zero_offset',offset_m=offset)
 def residual(x):
  d=dict(zip(names,map(float,nominal)));d.update(zip(p.layout.groups['right_arm'],x));T=p.robot.pose(d);return np.r_[T[:3,3]-goal,.12*Rotation.from_matrix(P[:3,:3].T@T[:3,:3]).as_rotvec(),.001*(x-seed)]
 fit=least_squares(residual,np.clip(seed,lo+1e-7,hi-1e-7),bounds=(lo,hi),max_nfev=20);target[ai]=fit.x;T=p.robot.pose(dict(zip(names,map(float,target))));error=float(np.linalg.norm(T[:3,3]-goal));tracking=float(np.max(abs(target[ai]-q[ai])));valid=error<.004 and tracking<=.08
 bad=[];count=0
 if valid:valid,bad,count=checked(p.routes.geometry,names,q,target)
 if not valid:target=nominal.copy()
 return target,dict(accepted=bool(valid),reason='translated_capture_reference' if valid else 'retain_parent',offset_m=offset,endpoint_error_m=error,following_error_rad=tracking,path_pairs=bad,path_samples=count,solver_status=int(fit.status),nfev=int(fit.nfev),solver_scope='finite bounded IK; failure is not proof of infeasibility',remaining_controls='unchanged fingers, left arm and all parent protections')
