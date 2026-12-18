"""Preserve first400 and ACT; intervene earlier on measured tracking evidence."""
import numpy as np
from residual_parent import Policy as Parent
from early_brake import EarlyBrake
class Policy(Parent):
    def reset(self):super().reset();self.early_brake=EarlyBrake()
    def act(self,obs):
        action=super().act(obs)
        if self.t<=400 or self.owned or self.downstream_stopped or not self.downstream or not self.bridge_done or self.actor_decision is None:return action
        target=self.early_brake.step(self,obs,action[0].astype(float))
        return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
