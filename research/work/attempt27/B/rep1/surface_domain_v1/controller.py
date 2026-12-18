"""Frozen v8r with a shared physical-domain check at the final command boundary."""
import numpy as np
from preshape_base import Policy as Parent
from surface_guard import SurfaceGuard
class Policy(Parent):
 def reset(self):super().reset();self.surface_guard=SurfaceGuard()
 def act(self,obs):
  action=super().act(obs)
  if self.t<=400 or self.downstream_stopped or not self.downstream or not self.bridge_done:return action
  target,report=self.surface_guard.apply(self,obs,action[0].astype(float),self.t-1)
  self.event('attempt27_surface_contract',**report,extra_ACT_calls=0)
  return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
