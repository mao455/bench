"""One new grasp decision: replace the thumb posture, not its limit threshold."""
import json
from pathlib import Path
import numpy as np
from reference_controller import Policy as Parent
from grasp_thumb import solve,admit
class Policy(Parent):
 def reset(self):
  super().reset();self.thumb_plan=None;self.thumb_report={};self.thumb_last_plan=None
 def event(self,event,**kw):
  if event=='golf27_domain_command' and 'joint' in kw:event='golf27_reference_command'
  super().event(event,**kw)
 def act(self,obs):
  before=self.act_queries;action=super().act(obs);raw=getattr(self,'choice27_raw_ACT_proposal',None)
  enabled=self.act_queries>before and self.bridge_done and not self.downstream_stopped and not self.owned and self.preshape.started and not self.preshape.finished and raw is not None
  target=action[0].astype(float);report=dict(accepted=True,reason='unchanged_parent')
  if enabled:
   if self.thumb_last_plan is None or self.t-self.thumb_last_plan>=5:
    prior=json.loads(Path(__file__).with_name('capture_prior.json').read_text());self.thumb_plan,self.thumb_report=solve(self.robot,self.layout,raw,prior['held_center_local_m'],prior['radius_m']);self.thumb_last_plan=self.t
    self.event('golf27_thumb_posture_plan',**self.thumb_report)
   target,report=admit(self,obs,target,self.thumb_plan)
  self.event('golf27_domain_command',domain='available' if enabled and self.thumb_plan is not None else 'unknown' if enabled else 'unavailable',prediction='interior_thumb_opposition_around_capture_cavity' if enabled else 'retain_parent',parent_command=action[0].tolist(),candidate_command=target.tolist(),protection_accepted=report['accepted'],extra_ACT_calls=0,posture_report=report,object_identity='not established by this interface; existing ACT capture proposal is retained')
  return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
