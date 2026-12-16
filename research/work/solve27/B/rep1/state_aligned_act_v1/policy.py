"""Replan from the current image chunk, aligning predicted arm state to measured q.
Official weights and preprocessing remain unchanged. A model prediction is not a
future observation. Whole arm/hand vectors share the selected chunk index.
"""
import json,numpy as np
from scipy.optimize import lsq_linear
from b2d.lab.act_adapter import OfficialACT
class Policy(OfficialACT):
 def act(self,obs):
  if self.t==1:return self.last_target[None,:].copy()
  super().act(obs)
  model=self.native._model
  chunk=model.post_process(model.all_actions[0].detach().cpu().numpy()).astype(np.float32)
  if chunk.ndim!=2 or chunk.shape[1]!=len(self.layout.names) or not np.isfinite(chunk).all():raise ValueError('Invalid current ACT prediction chunk')
  arms=[self.layout.names.index(n) for g in ('left_arm','right_arm') for n in self.layout.groups[g]]
  # Contact-obstructed finger errors must not stall arm phase selection.
  state_cost=np.mean((chunk[:,arms]-obs.q[arms])**2,axis=1)
  continuity=.1*np.mean((chunk[:,arms]-self.last_target[arms])**2,axis=1)
  nearest=int(np.argmin(state_cost+continuity));index=min(nearest+1,len(chunk)-1);raw=chunk[index]
  target=raw.copy();bad=np.flatnonzero((raw<self.layout.lower)|(raw>self.layout.upper))
  if len(bad):
   fit=lsq_linear(np.eye(len(raw)),raw,bounds=(self.layout.lower.astype(float)+1e-5,self.layout.upper.astype(float)-1e-5),method='bvls',tol=1e-10)
   if not fit.success:raise ValueError('Reference feasibility solve failed')
   target=fit.x.astype(np.float32)
   print(json.dumps({'bounded_reference':self.t,'joints':[self.layout.names[i] for i in bad],'max_correction_rad':float(np.max(np.abs(target-raw)))}),flush=True)
  if self.t%10==0:print(json.dumps({'state_alignment':self.t,'nearest_prediction':nearest,'executed_prediction':index,'arm_rms_distance_rad':float(np.sqrt(state_cost[nearest])),'criterion':'current predicted arm state closest to measured q then advance one predicted step','before_action':True}),flush=True)
  return self.layout.pack(self.layout.unpack(target))[None,:]
