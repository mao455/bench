"""Finite thumb posture planning around a historical visual capture cavity.

This is a geometric grasp hypothesis, not a current sphere/force observation.
It changes all four thumb joints together while retaining the parent arm path.
"""
import numpy as np
from scipy.optimize import least_squares

def solve(robot,layout,nominal,center_local,radius):
 names=layout.names;idx=[names.index(f'right_finger1_joint{k}') for k in range(1,5)];q=np.asarray(nominal,float);named=dict(zip(names,q));P=robot.pose(named);C=P[:3,:3]@np.asarray(center_local)+P[:3,3];tip=robot.pose(named,'right_finger1_tip_link')[:3,3];direction=tip-C
 if np.linalg.norm(direction)<1e-6:return None,dict(reason='undefined_opposition_side')
 # The 8mm nominal tip-surface offset is an explicit geometric approximation.
 goal=C+(radius+.008)*direction/np.linalg.norm(direction);lo=layout.lower[idx]+.08;hi=layout.upper[idx]-.08;seed=np.clip(q[idx],lo+1e-6,hi-1e-6);best=None
 def residual(x):
  d=named.copy();d.update(zip([names[i] for i in idx],x));tip=robot.pose(d,'right_finger1_tip_link')[:3,3];return np.r_[tip-goal,.001*(x-seed)]
 for initial in (seed,(lo+hi)/2):
  fit=least_squares(residual,initial,bounds=(lo,hi),max_nfev=40);distance=float(np.linalg.norm(residual(fit.x)[:3]));cost=distance+.0001*float(np.linalg.norm(fit.x-seed))
  if best is None or cost<best[0]:best=(cost,distance,fit)
 _,distance,fit=best;report=dict(reason='finite_geometric_solution' if distance<.008 else 'finite_search_not_admitted',residual_m=distance,planned_thumb_rad=fit.x.tolist(),nominal_thumb_rad=q[idx].tolist(),target_tip_local_m=(P[:3,:3].T@(goal-P[:3,3])).tolist(),nominal_cavity_local_m=list(center_local),radius_m=radius,tip_surface_offset_m=.008,joint_reserve_rad=.08,nfev=int(fit.nfev),solver_status=int(fit.status),physical_feasibility='unknown: cavity prior and unmeasured load',failed_search_is_infeasibility_proof=False)
 return (fit.x.copy() if distance<.008 else None),report

def admit(p,obs,parent,planned):
 from tracking_guard import checked
 target=np.asarray(parent,float).copy();idx=[p.layout.names.index(f'right_finger1_joint{k}') for k in range(1,5)]
 if planned is None:return target,dict(accepted=False,reason='no_admitted_posture')
 target[idx]=p.last_target[idx]+np.clip(planned-p.last_target[idx],-.06,.06)
 valid,bad,count=checked(p.routes.geometry,p.layout.names,np.asarray(obs.q),target)
 if not valid:target=np.asarray(parent,float).copy()
 return target,dict(accepted=bool(valid),reason='whole_thumb_opposition' if valid else 'parent_retained_path_rejected',path_samples=count,path_pairs=bad)
