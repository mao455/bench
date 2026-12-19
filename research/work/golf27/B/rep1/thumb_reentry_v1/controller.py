"""Re-admit the existing full posture; isolate new distal ownership in telemetry."""
import numpy as np
from thumb_controller import Policy as Parent
class Policy(Parent):
 def event(self,event,**kw):
  if event=='golf27_domain_command':event='golf27_inherited_thumb_command'
  super().event(event,**kw)
 def act(self,obs):
  self._reentry_capture=None;action=super().act(obs);capture=getattr(self,'_reentry_capture',None)
  if capture is not None:
   idx=[self.layout.names.index(f'right_finger{k}_joint{j}') for k in range(2,6) for j in (3,4)];reference=action[0].astype(float).copy();reference[idx]=capture['nominal'][idx];active=capture['cycle']>0 and not self.preshape.finished
   if not active:reference=action[0].astype(float).copy()
   # Component contrast is explicitly not a whole-policy parent counterfactual.
   super().event('golf27_domain_command',domain='available' if active else 'unavailable',prediction='restore_protected_posture_at_measured_reentry' if active else 'retain_first_posture_cycle',parent_command=reference.tolist(),candidate_command=action[0].tolist(),reference_scope='one-shot distal component; all remaining joints held at actual candidate values; complete modified suffix prefix tested offline',protection_accepted=True,extra_ACT_calls=0,reentry_cycle=capture['cycle'])
  return action
