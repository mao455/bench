"""One action owner; candidate-defined handoff constraints, no hidden task logic."""
from typing import Protocol
import numpy as np
class Skill(Protocol):
    def reset(self,context): ...
    def assess(self,history): ...
    def act(self,obs): ...
    def status(self,obs): ...
class Scheduler:
    def __init__(self,layout,max_delta):
        self.layout=layout;self.max_delta=np.asarray(max_delta);self.last=layout.initial_target.copy();self.events=[];self.active=None
    def handoff(self,skill,name,obs,history,remaining_budget,holding_state=None):
        assessment=skill.assess(history)
        if assessment.get('feasible') is not True:return {'accepted':False,'reason':assessment.get('reason','unknown feasibility')}
        skill.reset({'last_target':self.last.copy(),'q':obs.q.copy(),'history':history,'remaining_budget':remaining_budget,'holding_state':holding_state})
        proposal=np.asarray(skill.act(obs),dtype=np.float32).reshape(-1);proposal=self.layout.pack(self.layout.unpack(proposal))
        delta=np.abs(proposal-self.last)
        if np.any(delta>self.max_delta):return {'accepted':False,'reason':'candidate handoff command-jump bound','delta':delta.tolist()}
        self.events.append({'from':self.active,'to':name,'max_jump':float(delta.max()),'holding_state':holding_state,'remaining_budget':remaining_budget});self.active=name;self.last=proposal.copy()
        return {'accepted':True,'target':proposal,'status':skill.status(obs)}
