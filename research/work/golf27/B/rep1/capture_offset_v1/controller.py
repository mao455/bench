"""Candidate alternative, not registered until the preceding batch is judged."""
import numpy as np
from reference_controller import Policy as Parent
from approach_offset import propose
class Policy(Parent):
 def reset(self):super().reset();self.capture_path_offset=0.
 def event(self,event,**kw):
  if event=="golf27_domain_command" and "joint" in kw:event="golf27_reference_command"
  super().event(event,**kw)
 def act(self,obs):
  before=self.act_queries;action=super().act(obs);enabled=self.act_queries>before and self.bridge_done and not self.downstream_stopped and not self.owned
  active=enabled and not self.preshape.finished
  wanted=.012 if active else 0.;self.capture_path_offset+=float(np.clip(wanted-self.capture_path_offset,-.001,.001))
  if not enabled:return action
  target,report=propose(self,obs,action[0].astype(float),self.capture_path_offset)
  self.event('golf27_approach_offset',**report)
  self.event('golf27_domain_command',domain='available' if active else 'unavailable',prediction='higher_capture_path_with_same_finger_reference' if active else 'restore_parent_path',parent_command=action[0].tolist(),candidate_command=target.tolist(),protection_accepted=report['accepted'],extra_ACT_calls=0,offset_m=self.capture_path_offset)
  return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
