"""Ablation: native ACT reference with declared bounds, first hold and slew only."""
import json,numpy as np
from scipy.optimize import lsq_linear
from b2d.lab.act_adapter import OfficialACT
class Policy(OfficialACT):
 def act(self,obs):
  raw=super().act(obs)[0]
  if not np.isfinite(raw).all():raise ValueError('Nonfinite ACT reference')
  if self.t==1:return self.last_target[None,:].copy()
  target=raw.copy();bad=np.flatnonzero((raw<self.layout.lower)|(raw>self.layout.upper))
  if len(bad):
   fit=lsq_linear(np.eye(len(raw)),raw,bounds=(self.layout.lower.astype(float)+1e-5,self.layout.upper.astype(float)-1e-5),method='bvls',tol=1e-10)
   if not fit.success:raise ValueError('Reference feasibility solve failed')
   target=fit.x.astype(np.float32);print(json.dumps({'bounded_reference':self.t,'joints':[self.layout.names[i] for i in bad],'correction_rad':float(np.max(np.abs(target-raw)))}),flush=True)
  for group,names in self.layout.groups.items():
   ids=[self.layout.names.index(n) for n in names];d=target[ids]-self.last_target[ids];limit=.045 if 'arm' in group else .10;alpha=min(1.,limit/(np.max(np.abs(d))+1e-12));target[ids]=self.last_target[ids]+alpha*d
  return self.layout.pack(self.layout.unpack(target))[None,:]
