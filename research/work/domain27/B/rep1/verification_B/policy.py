"""Replace instantaneous correction with support-aware approach and trial lift.
Owns right arm and hand from visual entrance to observed carry/failure; ACT is
queried exactly once per observation in the background. No truth-derived pose.
"""
import json,numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from parent import Policy as Parent
class Policy(Parent):
 def reset(self):
  super().reset();self.mode='common';self.age=0;self.done=False;self.support=[];self.history=[];self.ready=0;self.confirm=0;self.center=None;self.rad=None;self.branch=None
 def emit(self,event,**kw):
  print(json.dumps({'domain_event':event,'tick':self.t,'mode':self.mode,'before_action':True,**kw}),flush=True)
 def solve(self,obs,reference,phase):
  q=dict(zip(self.layout.names,obs.q));P=self.robot.pose(q);arm=list(self.layout.groups['right_arm']);hand=list(self.layout.groups['right_hand']);names=arm+hand;ids=[self.layout.names.index(n) for n in names]
  seed=self.last_target[ids].astype(float);span=np.array([.035]*len(arm)+[.10]*len(hand));lo=np.maximum(self.layout.lower[ids]+1e-5,seed-span);hi=np.minimum(self.layout.upper[ids]-1e-5,seed+span);seed=np.maximum(lo+1e-8,np.minimum(hi-1e-8,seed))
  if phase=='lift':
   goal=self.lift_pose
   def err(x):
    trial=q.copy();trial.update(zip(names,x));T=self.robot.pose(trial)
    return np.r_[T[:3,3]-goal[:3,3],.08*Rotation.from_matrix(goal[:3,:3].T@T[:3,:3]).as_rotvec(),.15*(x[len(arm):]-self.grip),.01*(x-seed)]
  else:
   C=self.center;rad=self.rad+(.018 if phase=='surround' else -.004)
   goals=C+rad*self.directions;goals[:,2]=np.maximum(goals[:,2],self.floor+.008)
   def err(x):
    trial=q.copy();trial.update(zip(names,x));tips=np.array([self.robot.pose(trial,f'right_finger{i}_tip_link')[:3,3] for i in range(1,6)]);T=self.robot.pose(trial)
    return np.r_[(tips-goals).ravel(),.08*Rotation.from_matrix(self.orientation.T@T[:3,:3]).as_rotvec(),3*np.maximum(0,self.floor+.005-tips[:,2]),.018*(x-seed),max(0,self.rad+.025-np.linalg.norm(T[:3,3]-C))]
  fit=least_squares(err,seed,bounds=(lo,hi),max_nfev=8,ftol=1e-4,xtol=1e-4,gtol=1e-4)
  target=reference.copy();target[ids]=fit.x
  self.fit_error=float(np.linalg.norm(err(fit.x)));return target
 def modify(self,obs,reference):
  common=super().modify(obs,reference);q=dict(zip(self.layout.names,obs.q));P=self.robot.pose(q);d=self.visible_record
  tips=np.array([self.robot.pose(q,f'right_finger{i}_tip_link')[:3,3] for i in range(1,6)])
  if d is not None:
   self.center=d[0].copy();self.rad=d[1];self.history.append((self.t,self.center.copy(),P.copy()));self.history=self.history[-12:]
   if self.mode=='common' and not self.done:self.support.append(float(d[0][2]-d[1]));self.support=self.support[-12:]
  target=common.copy();event=None
  if self.mode=='common' and not self.done and d is not None and len(self.support)>=3:
   dist=np.linalg.norm(tips[:3]-self.center,axis=1);closed=np.mean([reference[self.layout.names.index(f'right_finger{i}_joint1')] for i in (2,3,4)])
   # Common prefix ends at this perceptual event, never at a memorized tick.
   if closed>.42 and min(dist)<self.rad+.065 and max(dist)<self.rad+.15:
    self.floor=float(np.median(self.support));refq=dict(zip(self.layout.names,reference));predtips=np.array([self.robot.pose(refq,f'right_finger{i}_tip_link')[:3,3] for i in range(1,6)])
    x=float(min(predtips[:,2])-self.floor);self.branch={'tick':self.t,'x_m':x,'boundary_m':.0,'delta_m':.02,'prediction':'B' if x<-.02 else 'A' if x>.02 else 'uncertain','reason':'negative support clearance predicts native contact interference; B repositions before closing','window':360,'preaction':True}
    self.emit('branch',**self.branch);self.mode='surround';self.age=0;self.orientation=P[:3,:3].copy()
    direction=tips-self.center;direction[:,2]=np.maximum(direction[:,2],-.2*np.linalg.norm(direction,axis=1));direction/=np.maximum(np.linalg.norm(direction,axis=1)[:,None],1e-5)
    # Preserve thumb opposition, broaden the other four directions at the equator.
    axis=direction[0];side=direction[1]-direction[-1];side-=axis*np.dot(side,axis);side/=max(1e-5,np.linalg.norm(side));self.directions=np.array([axis]+[-axis*np.cos(a)+side*np.sin(a) for a in np.linspace(-.5,.5,4)])
    self.directions[:,2]=np.maximum(self.directions[:,2],-.2);self.directions/=np.maximum(np.linalg.norm(self.directions,axis=1)[:,None],1e-5);event='takeover'
  if self.mode in ('surround','close','lift'):
   self.age+=1
   if self.lost>6:
    self.mode='return';self.age=0;event='fresh_geometry_lost';self.emit(event)
   else:
    target=self.solve(obs,reference,self.mode);self.branch_event=True
    if self.mode in ('surround','close'):
     gaps=np.linalg.norm(tips-self.center,axis=1)-self.rad
     if self.mode=='surround':
      good=d is not None and max(np.abs(gaps-.018))<.035 and min(tips[:,2])>self.floor-.003
      self.ready=self.ready+1 if good else 0
      if self.ready>=3:self.mode='close';self.age=0;self.ready=0;event='surround_observed'
      elif self.age>=55:self.mode='return';self.age=0;event='surround_not_reached'
     else:
      ids=[self.layout.names.index(n) for n in self.layout.groups['right_hand']];lag=float(np.percentile(np.abs(self.last_target[ids]-obs.q[ids]),75))
      good=d is not None and np.max(gaps)<.035 and lag>.07
      self.ready=self.ready+1 if good else 0
      if self.ready>=4:
       self.mode='lift';self.age=0;self.origin=self.center.copy();self.relative=self.center-P[:3,3];self.lift_pose=P.copy();self.lift_pose[2,3]+=.06;self.grip=target[ids].copy();event='trial_lift_start'
      elif self.age>=35:self.mode='return';self.age=0;event='closure_not_confirmed'
    else:
     good=d is not None and self.center[2]-self.origin[2]>.03 and np.linalg.norm(self.center-P[:3,3]-self.relative)<.025
     self.confirm=self.confirm+1 if good else 0
     if self.confirm>=5:self.mode='return';self.age=0;event='fresh_visual_carry';self.emit(event,carry=True)
     elif self.age>=45:self.mode='return';self.age=0;event='carry_not_confirmed'
  if self.mode=='return':
   self.age+=1;ids=[self.layout.names.index(n) for g in ('right_arm','right_hand') for n in self.layout.groups[g]];span=np.array([.035 if n in self.layout.groups['right_arm'] else .10 for n in np.array(self.layout.names)[ids]])
   target[ids]=self.last_target[ids]+np.clip(reference[ids]-self.last_target[ids],-span,span)
   if max(abs(target[ids]-reference[ids]))<.02:self.mode='common';self.done=True;event='return_to_ACT';self.emit(event,carry_confirmed=self.confirm>=5)
  if event:self.emit(event,age=self.age)
  rec=self.domain_trace;rec.update(method='B',mode=self.mode,command=target.tolist(),changed=bool(np.max(abs(target-reference))>1e-5),branch=self.branch,control_delta_vs_A=float(max(abs(target-common))),fit_error=getattr(self,'fit_error',None))
  self.domain_trace=rec;print(json.dumps(rec),flush=True);return target
