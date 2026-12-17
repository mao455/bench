"""Bounded official ACT with observational estimator; no fingertip correction."""
import json,numpy as np
from parent import Policy as Parent
class Policy(Parent):
 def modify(self,obs,reference):
  # Geometric proposal is computed once for audit, never executed by this branch.
  super().modify(obs,reference)
  self.domain_trace.update(method='native_A',command=reference.tolist(),changed=False)
  print(json.dumps(self.domain_trace),flush=True)
  return reference.copy()
