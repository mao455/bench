"""Task-level recovery: restore a visible approach instead of inventing contact.
Does not execute the old enclosure optimizer. The recovery opens the right hand
and retreats the wrist, then yields only after fresh observation and measured
arrival, or an explicitly logged timeout. No sequence is indexed by layout/time.
"""
import json,numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from parent import Policy as Parent
class Policy(Parent):
 def reset(self):
  super().reset();self.mode='native';self.age=0;self.done=False;self.visible_history=[];self.first_center=None;self.branch=None;self.confirm=0;self.restore_target=None
 def event(self,name,**kw):print(json.dumps({'domain_event':name,'tick':self.t,'mode':self.mode,'before_action':True,**kw}),flush=True)
 def modify(self,obs,reference):
  # Only use parent's observation. Its finger proposal is deliberately discarded.
  super().modify(obs,reference);target=reference.copy();q=dict(zip(self.layout.names,obs.q));P=self.robot.pose(q);d=self.visible_record
  if d is not None:
   if self.first_center is None:self.first_center=d[0].copy()
   self.visible_history.append((self.t,d[0].copy(),P.copy(),d[4]));self.visible_history=self.visible_history[-16:]
  arm=list(self.layout.groups['right_arm']);hand=list(self.layout.groups['right_hand']);ai=[self.layout.names.index(n) for n in arm];hi=[self.layout.names.index(n) for n in hand]
  if self.mode=='native' and not self.done and self.lost==2 and len(self.visible_history)>=5:
   now=self.visible_history[-1];prev=next((v for v in reversed(self.visible_history[:-1]) if 3<=now[0]-v[0]<=6),None)
   if prev is not None:
    C=now[1];Q=now[2];a=prev[1];T=prev[2];world=float(np.linalg.norm(C-a));local=float(np.linalg.norm(Q[:3,:3].T@(C-Q[:3,3])-T[:3,:3].T@(a-T[:3,3])));x=world-local
    tips=np.array([self.robot.pose(q,f'right_finger{i}_tip_link')[:3,3] for i in (1,2,3)]);near=min(np.linalg.norm(tips-C,axis=1))<self.radius+.09;closing=np.mean([reference[self.layout.names.index(f'right_finger{i}_joint1')] for i in (2,3,4)])>.42;low=abs(C[2]-self.first_center[2])<.02
    if near and closing and low and x<-.015 and max(prev[3],now[3])<.02:
     self.branch={'tick':self.t,'x_m':x,'boundary_m':0.,'delta_m':.015,'prediction':'B restores visibility; G360 benefit unproven','world_displacement_m':world,'palm_relative_displacement_m':local,'preaction':True};self.event('branch',**self.branch)
     self.mode='reobserve';self.age=0;self.confirm=0;self.goal=P.copy();away=P[:3,3]-C;away[2]=0.;away/=max(1e-6,np.linalg.norm(away));self.goal[:3,3]+=.04*away+np.array([0,0,.05]);self.event('takeover_reobserve',target_palm=self.goal[:3,3].tolist())
  if self.mode=='reobserve':
   self.age+=1;seed=self.last_target[ai].astype(float);lo=np.maximum(self.layout.lower[ai]+1e-5,seed-.035);up=np.minimum(self.layout.upper[ai]-1e-5,seed+.035)
   def error(x):
    trial=q.copy();trial.update(zip(arm,x));Q=self.robot.pose(trial)
    return np.r_[Q[:3,3]-self.goal[:3,3],.10*Rotation.from_matrix(self.goal[:3,:3].T@Q[:3,:3]).as_rotvec(),.015*(x-seed)]
   fit=least_squares(error,seed,bounds=(lo,up),max_nfev=8);target[ai]=fit.x
   # Open toward the verified initial runtime target; no demo grasp constants.
   target[hi]=self.last_target[hi]+np.clip(self.layout.initial_target[hi]-self.last_target[hi],-.10,.10)
   arrived=float(np.linalg.norm(P[:3,3]-self.goal[:3,3]))<.012
   self.confirm=self.confirm+1 if d is not None and arrived else 0
   if self.confirm>=3:self.mode='return';self.age=0;self.event('reobserved_measured_arrival')
   elif self.age>=40:self.mode='return';self.age=0;self.event('reobserve_timeout')
  if self.mode=='return':
   self.age+=1;ids=ai+hi;span=np.r_[np.ones(len(ai))*.035,np.ones(len(hi))*.10]
   target[ids]=self.last_target[ids]+np.clip(reference[ids]-self.last_target[ids],-span,span)
   if max(abs(target[ids]-reference[ids]))<.02 and max(abs(obs.q[ai]-target[ai]))<.04:
    self.mode='native';self.done=True;self.event('return_to_ACT',fresh_reobserved=self.confirm>=3,measured_arm_error_rad=float(max(abs(obs.q[ai]-target[ai]))))
   elif self.age>=60:self.mode='native';self.done=True;self.event('return_timeout',fresh_reobserved=self.confirm>=3)
  rec=self.domain_trace;rec.update(method='reobserve_B',mode=self.mode,command=target.tolist(),changed=bool(max(abs(target-reference))>1e-5),control_delta_vs_A=float(max(abs(target-reference))),branch=self.branch)
  print(json.dumps(rec),flush=True);return target
