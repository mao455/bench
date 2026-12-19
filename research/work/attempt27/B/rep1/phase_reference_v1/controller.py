"""Preserve the parent; test independent arm/hand tracking at the final boundary."""
import numpy as np
from phase_parent import Policy as Parent
from b2d.lab.attempt27.phase_guard import select
class Policy(Parent):
 def act(self,obs):
  action=super().act(obs)
  if self.t<=400 or self.downstream_stopped or not self.downstream or not self.bridge_done:return action
  nominal=action[0].astype(float);guard=self.surface_guard;check=None
  pred=guard.last_prediction
  if pred is not None and pred.get('observation_sufficient') and len(guard.history)>=3:
   plane=np.median([v for _,v in guard.history],axis=0);minimum=np.minimum(guard.clearance(self,nominal,plane),guard.margin)
   check=lambda trial:bool(np.all(np.asarray(guard.clearance(self,trial,plane))>=minimum-1e-6))
  target,report=select(self.layout,self.routes.geometry,obs.q,self.last_target,nominal,check)
  self.event('attempt27_phase_contract',**report,extra_ACT_calls=0)
  return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
