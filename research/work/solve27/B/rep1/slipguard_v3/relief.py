"""ACT-assisted bounded Cartesian compliance against inferred finger obstruction.
No contact truth. A persistent positive finger tracking error may be table OR ball.
The falsifiable intervention is raising the nominal palm until flexion can follow.
"""
from pathlib import Path
import json,numpy as np
from scipy.optimize import least_squares,lsq_linear
from scipy.spatial.transform import Rotation
from b2d.lab.act_adapter import OfficialACT
from robot import Robot
class Policy(OfficialACT):
 def __init__(self,layout=None):
  super().__init__(layout);self.robot=Robot(Path.cwd().parent/'dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf')
 def reset(self):
  super().reset();self.offset={'left':0.,'right':0.};self.resistance={'left':0,'right':0}
 def act(self,obs):
  proposal=super().act(obs)[0]
  if not np.isfinite(proposal).all():raise ValueError('Nonfinite ACT reference')
  bad=np.flatnonzero((proposal<self.layout.lower)|(proposal>self.layout.upper))
  if len(bad):
   raw=proposal.copy()
   fit=lsq_linear(np.eye(len(raw)),raw,bounds=(self.layout.lower.astype(float)+1e-5,self.layout.upper.astype(float)-1e-5),method='bvls',tol=1e-10)
   if not fit.success:raise ValueError('Bounded reference optimization failed')
   proposal=fit.x.astype(np.float32)
   print(json.dumps({'bounded_reference_optimization':self.t,'objective':'min squared joint distance to ACT reference subject to runtime limits','violating_joints':[self.layout.names[i] for i in bad],'raw_values':raw[bad].tolist(),'feasible_values':proposal[bad].tolist(),'max_correction_rad':float(np.max(np.abs(proposal-raw)))}),flush=True)
  self.layout.pack(self.layout.unpack(proposal))
  if self.t==1:return self.last_target[None,:].copy()
  target=proposal.astype(float).copy();qd=dict(zip(self.layout.names,proposal))
  for side in ('left','right'):
   joints=[f'{side}_finger{i}_joint1' for i in range(2,6)];idx=[self.layout.names.index(n) for n in joints]
   residual=float(np.median(self.last_target[idx]-obs.q[idx]));self.resistance[side]=self.resistance[side]+1 if residual>.20 else 0
   if self.resistance[side]>=3:self.offset[side]=min(.045,self.offset[side]+.002)
   elif residual<.08:self.offset[side]=max(0.,self.offset[side]-.0004)
   arm=self.layout.groups[side+'_arm'];ids=[self.layout.names.index(n) for n in arm];lo=self.layout.lower[ids]+1e-5;hi=self.layout.upper[ids]-1e-5
   # Bounded nonlinear least squares is the declared feasible action generator.
   # It preserves nominal wrist rotation while adding a bounded relief height.
   if self.offset[side]>0:
    link=side+'_palm_link';desired=self.robot.pose(qd,link);desired[2,3]+=self.offset[side]
    seed=proposal[ids].astype(float)
    def err(x):
     q=qd.copy();q.update(zip(arm,x));T=self.robot.pose(q,link)
     return np.r_[T[:3,3]-desired[:3,3],.12*Rotation.from_matrix(desired[:3,:3].T@T[:3,:3]).as_rotvec(),.003*(x-seed)]
    fit=least_squares(err,seed,bounds=(lo,hi),max_nfev=12,ftol=1e-5,xtol=1e-5,gtol=1e-5)
    target[ids]=fit.x
    if self.t%20==0:print(json.dumps({'relief':side,'query':self.t,'offset_m':self.offset[side],'residual_proxy_rad':residual,'fit_residual':float(np.linalg.norm(err(fit.x)[:3])),'contact_claim':False}),flush=True)
  # Slew-limited interpolation of feasible targets; measurements are never clipped.
  for group,names in self.layout.groups.items():
   ids=[self.layout.names.index(n) for n in names];d=target[ids]-self.last_target[ids];limit=.045 if 'arm' in group else .10;alpha=min(1.,limit/(np.max(np.abs(d))+1e-12));target[ids]=self.last_target[ids]+alpha*d
  return self.layout.pack(self.layout.unpack(target))[None,:]
