"""Intervene at the actual ACT reference entry; never a fixed tick or episode."""
import numpy as np
from reference_base import Policy as Parent
from reference_domain import admit
class Policy(Parent):
 def reset(self):super().reset();self.reference_previous_q=None
 def act(self,obs):
  before=self.act_queries;action=super().act(obs);previous=self.reference_previous_q;self.reference_previous_q=np.asarray(obs.q).copy()
  enabled=self.act_queries>before and self.downstream and self.bridge_done and not self.downstream_stopped
  target,report=admit(self,obs,action[0].astype(float),previous,enabled)
  self.event('golf27_domain_command',**report)
  return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
