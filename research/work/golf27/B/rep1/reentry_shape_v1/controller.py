"""Keep original ACT call count; expose final propagation of renewed distal shape."""
import numpy as np
from entry_reference_controller import Policy as Parent
class Policy(Parent):
 def event(self,event,**kw):
  if event=='golf27_domain_command' and 'joint' in kw:event='golf27_reference_command'
  super().event(event,**kw)
 def act(self,obs):
  self._reentry_capture=None;action=super().act(obs);c=self._reentry_capture
  if c is not None and c['cycle']>0:
   final=action[0].astype(float);parent=final.copy();ids=[self.layout.names.index(f'right_finger{k}_joint{j}') for k in range(2,6) for j in (3,4)];parent[ids]=c['nominal'][ids]
   same=bool(np.max(abs(final[ids]-c['shaped'][ids]))<=1e-6)
   self.event('golf27_domain_command',domain='available',prediction='renewed_compact_approach',parent_command=parent.tolist(),candidate_command=final.tolist(),protection_accepted=same,reentry_cycle=c['cycle'],counterfactual_scope='same current nominal command before renewed shaping, no claimed parent dynamics',extra_ACT_calls=0)
  return action
