"""Persistent observation-driven contact/lift skill, with explicit ACT handoff.
All geometry is inferred from wrist RGB and q. Contact is only an estimate;
controlled object motion is checked from fresh RGB before declaring handoff.
"""
import json,numpy as np
from scipy.optimize import least_squares,lsq_linear
from scipy.spatial.transform import Rotation
from b2d.lab.act_adapter import OfficialACT
from tracker import Policy as Tracker
class Policy(Tracker):
 def reset(self):
  super().reset();self.mode='act';self.age=0;self.ready=0;self.cooldown=0;self.world_center=None;self.belief_age=100;self.filtered_radius=None;self.capture_stable=0;self.carry_stable=0;self.support=[]
 def event(self,name,**data):print(json.dumps({'capture_skill':self.t,'event':name,'mode':self.mode,'before_action':True,**data}),flush=True)
 def bounded(self,raw):
  if not np.isfinite(raw).all():raise ValueError('Nonfinite ACT reference')
  bad=np.flatnonzero((raw<self.layout.lower)|(raw>self.layout.upper))
  if not len(bad):return raw.copy()
  fit=lsq_linear(np.eye(len(raw)),raw,bounds=(self.layout.lower.astype(float)+1e-5,self.layout.upper.astype(float)-1e-5),method='bvls')
  if not fit.success:raise ValueError('ACT reference feasibility failed')
  self.event('bounded_reference',joints=[self.layout.names[i] for i in bad]);return fit.x.astype(np.float32)
 def contact_command(self,obs,raw):
  q=dict(zip(self.layout.names,obs.q));ref=dict(zip(self.layout.names,raw));names=list(self.layout.groups['right_arm'])+[f'right_finger{i}_joint{j}' for i in (1,2,3) for j in (1,2,3,4)];ids=[self.layout.names.index(n) for n in names];seed=self.last_target[ids].astype(float);span=np.r_[np.ones(6)*.03,np.ones(12)*.10];lo=np.maximum(self.layout.lower[ids]+1e-5,seed-span);hi=np.minimum(self.layout.upper[ids]-1e-5,seed+span)
  center=self.world_center;rad=self.filtered_radius+.004;axis,side=self.capture_axis,self.capture_side;goals=np.array([center-axis*rad,center+(axis*np.cos(.3)+side*np.sin(.3))*rad,center+(axis*np.cos(.3)-side*np.sin(.3))*rad])
  def error(x):
   trial=q.copy();trial.update(zip(names,x));tips=np.array([self.robot.pose(trial,f'right_finger{i}_tip_link')[:3,3] for i in (1,2,3)]);P=self.robot.pose(trial)
   return np.r_[(tips-goals).ravel(),.10*Rotation.from_matrix(self.capture_orientation.T@P[:3,:3]).as_rotvec(),.04*(x[:6]-seed[:6]),.008*(x[6:]-seed[6:]),2*np.maximum(0.,self.support_height+.003-tips[:,2]),max(0.,self.filtered_radius+.02-np.linalg.norm(P[:3,3]-center))]
  fit=least_squares(error,seed,bounds=(lo,hi),max_nfev=12,ftol=1e-4,xtol=1e-4,gtol=1e-4);target=raw.copy();target[ids]=fit.x
  actual=np.array([self.robot.pose(q,f'right_finger{i}_tip_link')[:3,3] for i in (1,2,3)]);e=np.linalg.norm(actual-goals,axis=1);u=actual-center;u/=np.maximum(1e-6,np.linalg.norm(u,axis=1))[:,None];opposition=float(u[0]@np.mean(u[1:],axis=0));good=float(np.sqrt(np.mean(e**2)))<.028 and float(np.max(e))<.04 and opposition<-.4 and self.belief_age<=3
  self.capture_stable=self.capture_stable+1 if good else 0
  if self.age%5==0:self.event('contact_progress',age=self.age,contact_error_m=e.tolist(),opposition_dot=opposition,belief_age=self.belief_age,predicted_error_m=float(np.linalg.norm(error(fit.x)[:9])))
  if self.capture_stable>=3 or (self.age>=35 and float(np.max(e))<.05 and opposition<-.5 and self.belief_age<=3):
   self.mode='lift';self.age=0;self.lift_pose=self.robot.pose(q);self.lift_pose[2,3]+=.08;self.lift_origin_center=self.world_center.copy();self.relative_at_lift=self.world_center-self.robot.pose(q)[:3,3];self.grip=target[[self.layout.names.index(n) for n in self.layout.groups['right_hand']]].copy();self.event('lift_probe_start',contact_error_m=e.tolist())
  elif self.age>=70 or self.belief_age>20:self.mode='handoff_fail';self.age=0;self.event('contact_not_confirmed')
  return target
 def lift_command(self,obs,raw):
  q=dict(zip(self.layout.names,obs.q));arm=list(self.layout.groups['right_arm']);ids=[self.layout.names.index(n) for n in arm];seed=self.last_target[ids].astype(float);lo=np.maximum(self.layout.lower[ids]+1e-5,seed-.035);hi=np.minimum(self.layout.upper[ids]-1e-5,seed+.035)
  def error(x):
   trial=q.copy();trial.update(zip(arm,x));P=self.robot.pose(trial);return np.r_[P[:3,3]-self.lift_pose[:3,3],.10*Rotation.from_matrix(self.lift_pose[:3,:3].T@P[:3,:3]).as_rotvec(),.01*(x-seed)]
  fit=least_squares(error,seed,bounds=(lo,hi),max_nfev=12);target=raw.copy();target[ids]=fit.x;hand=[self.layout.names.index(n) for n in self.layout.groups['right_hand']];target[hand]=self.grip
  P=self.robot.pose(q);dz=float(self.world_center[2]-self.lift_origin_center[2]);rel=float(np.linalg.norm(self.world_center-P[:3,3]-self.relative_at_lift));good=dz>.035 and rel<.025 and self.belief_age==0;self.carry_stable=self.carry_stable+1 if good else 0
  if self.age%5==0:self.event('lift_progress',age=self.age,ball_height_change_m=dz,relative_motion_error_m=rel,belief_age=self.belief_age)
  if self.carry_stable>=5:self.mode='handoff';self.age=0;self.event('observed_carry')
  elif self.age>=50:self.mode='handoff_fail';self.age=0;self.event('lift_not_confirmed')
  return target
 def act(self,obs):
  raw=self.bounded(OfficialACT.act(self,obs)[0])
  if self.t==1:return self.last_target[None,:].copy()
  q=dict(zip(self.layout.names,obs.q));det=self.locate(obs,q)
  if det is not None:
   center,radius,_,gap,u=det;alpha=1. if self.mode=='lift' else .4;self.world_center=center.copy() if self.world_center is None else (1-alpha)*self.world_center+alpha*center;self.filtered_radius=radius if self.filtered_radius is None else .8*self.filtered_radius+.2*radius;self.belief_age=0
   if self.mode=='act' and not self.support and self.cooldown==0:self.support.append(float(center[2]-radius))
   elif self.mode=='act' and len(self.support)<8 and self.cooldown==0:self.support.append(float(center[2]-radius))
  else:self.belief_age+=1
  target=raw.copy();self.age+=1
  if self.mode=='act':
   if self.cooldown:self.cooldown-=1
   elif det is not None:
    tips=np.array([self.robot.pose(q,f'right_finger{i}_tip_link')[:3,3] for i in (1,2,3)]);dist=np.linalg.norm(tips-self.world_center,axis=1);closed=np.mean([raw[self.layout.names.index(f'right_finger{i}_joint1')] for i in (2,3,4)])
    gate=min(dist)<self.filtered_radius+.06 and max(dist)<self.filtered_radius+.14 and closed>.4;self.ready=self.ready+1 if gate else 0
    if self.ready>=3:
     self.mode='contact';self.age=0;self.capture_stable=0;self.carry_stable=0;self.capture_orientation=self.robot.pose(q)[:3,:3];axis=np.mean(tips[1:],axis=0)-tips[0];self.capture_axis=axis/max(1e-6,np.linalg.norm(axis));side=tips[1]-tips[2];side-=self.capture_axis*np.dot(side,self.capture_axis);self.capture_side=side/max(1e-6,np.linalg.norm(side));self.support_height=float(np.median(self.support)) if self.support else self.world_center[2]-self.filtered_radius;self.event('capture_start',radius_m=self.filtered_radius)
  if self.mode=='contact':target=self.contact_command(obs,raw)
  elif self.mode=='lift':target=self.lift_command(obs,raw)
  elif self.mode in ('handoff','handoff_fail'):
   ids=[self.layout.names.index(n) for g in ('right_arm','right_hand') for n in self.layout.groups[g]];alpha=min(1.,self.age/12.);target[ids]=(1-alpha)*self.last_target[ids]+alpha*raw[ids]
   if self.age>=12:
    successful=self.mode=='handoff';self.mode='act';self.age=0;self.cooldown=180 if successful else 40;self.ready=0;self.event('return_to_ACT',carry_confirmed=successful)
  return self.layout.pack(self.layout.unpack(target))[None,:]
