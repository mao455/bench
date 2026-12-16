"""Left-hand green sphere contact search, using RGB geometry only."""
import json,numpy as np
from scipy.optimize import least_squares,lsq_linear
from scipy.spatial.transform import Rotation
from green_tracker import Policy as Vision
class LeftPolicy(Vision):
 def __init__(self,robot,calibration):
  self.native=None;self.layout=None;self.robot=robot;self.calibration=calibration;self.reset()
 def reset(self):
  super().reset();self.ready_frames=0
 def modify(self,obs,reference):
  q=dict(zip(self.layout.names,obs.q));ref=dict(zip(self.layout.names,reference));palm=self.robot.pose(q,'left_palm_link');d=self.locate(obs,q);target=reference.copy()
  if d is not None:
   center,self.radius,pixel,gap,uncertainty=d;self.sphere_local=palm[:3,:3].T@(center-palm[:3,3]);self.lost=0
   if self.active_count==0 and len(self.support_samples)<8:self.support_samples.append(float(center[2]-self.radius))
  else:self.lost+=1
  if self.sphere_local is None or self.lost>8:return target
  center=palm[:3,:3]@self.sphere_local+palm[:3,3]
  tips=np.array([self.robot.pose(q,f'left_finger{i}_tip_link')[:3,3] for i in (1,2,3)]);dist=np.linalg.norm(tips-center,axis=1)
  closing=float(np.mean([ref[f'left_finger{i}_joint1'] for i in (2,3,4)]))
  if not(closing>.42 and np.min(dist)<self.radius+.045 and np.max(dist)<self.radius+.12):self.correction=None;self.ready_frames=0;return target
  self.ready_frames+=1
  if self.ready_frames<3:return target
  self.active_count+=1
  arm=list(self.layout.groups['left_arm']);hand=[f'left_finger{i}_joint{j}' for i in (1,2,3) for j in (1,3)];names=arm+hand;ids=[self.layout.names.index(n) for n in names]
  if self.active_count%3==1 or self.correction is None:
   desired=self.robot.pose(ref,'left_palm_link');axis=np.mean(tips[1:],axis=0)-tips[0];axis/=max(1e-6,np.linalg.norm(axis));side=tips[1]-tips[2];side-=axis*np.dot(axis,side);side/=max(1e-6,np.linalg.norm(side))
   # Transport the local goal by ACT's intended palm displacement, so this
   # contact search does not pin a carried ball to its previous world point.
   gc=center+desired[:3,3]-palm[:3,3];rad=self.radius+.004
   goals=np.array([gc-axis*rad,gc+(axis*np.cos(.3)+side*np.sin(.3))*rad,gc+(axis*np.cos(.3)-side*np.sin(.3))*rad])
   floor=float(np.median(self.support_samples)) if self.support_samples else center[2]-self.radius;seed=reference[ids].astype(float);span=np.r_[np.ones(6)*.10,np.ones(6)*.40];lo=np.maximum(self.layout.lower[ids]+1e-5,seed-span);hi=np.minimum(self.layout.upper[ids]-1e-5,seed+span)
   def error(x):
    trial=ref.copy();trial.update(zip(names,x));now=np.array([self.robot.pose(trial,f'left_finger{i}_tip_link')[:3,3] for i in (1,2,3)]);P=self.robot.pose(trial,'left_palm_link')
    return np.r_[(now-goals).ravel(),.10*Rotation.from_matrix(desired[:3,:3].T@P[:3,:3]).as_rotvec(),.07*(x[:6]-seed[:6]),.012*(x[6:]-seed[6:]),2*np.maximum(0.,floor+.003-now[:,2]),max(0.,self.radius+.020-np.linalg.norm(P[:3,3]-gc))]
   fit=least_squares(error,seed,bounds=(lo,hi),max_nfev=10,ftol=1e-4,xtol=1e-4,gtol=1e-4);delta=fit.x-seed
   self.correction=delta if self.correction is None else .5*self.correction+.5*delta
   print(json.dumps({'left_contact':self.t,'rgb_visible':d is not None,'estimated_radius_m':self.radius,'ray_gap_m':None if d is None else gap,'radius_uncertainty_m':None if d is None else uncertainty,'tip_distance_m':dist.tolist(),'before_error_m':float(np.linalg.norm(error(seed)[:9])),'after_error_m':float(np.linalg.norm(error(fit.x)[:9])),'arm_delta_rad':self.correction[:6].tolist(),'finger_delta_rad':self.correction[6:].tolist(),'collision_proxy':'tip-to-visual-horizontal-support and palm-to-estimated-sphere; no full mesh collision','before_action':True}),flush=True)
  fit=lsq_linear(np.eye(len(ids)),reference[ids]+self.correction,bounds=(self.layout.lower[ids]+1e-5,self.layout.upper[ids]-1e-5),method='bvls')
  if not fit.success:raise ValueError('Joint contact bounds failed')
  target[ids]=fit.x
  return target
