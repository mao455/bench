"""Final hand setpoint reserve, retaining parent surface and path protections."""
import numpy as np
from margin_base import Policy as Parent
from b2d.lab.attempt27.joint_interior_boundary import apply
class Policy(Parent):
 def reset(self):super().reset();self.interior_previous_q=None
 def act(self,obs):
  action=super().act(obs);previous=self.interior_previous_q;self.interior_previous_q=np.asarray(obs.q).copy()
  if self.t<=400 or self.downstream_stopped or not self.downstream or not self.bridge_done:return action
  target,report=apply(self,obs,action[0].astype(float),previous)
  self.event('attempt27_joint_interior_contract',**report)
  return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
