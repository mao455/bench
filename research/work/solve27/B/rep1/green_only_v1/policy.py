"""Left-skill-only ablation: preserve the feasible native ACT right-side policy."""
from combined import Policy as Combined
class Policy(Combined):
 def modify(self,obs,reference):
  self.left_skill.layout=self.layout;self.left_skill.t=self.t
  return self.left_skill.modify(obs,reference)
