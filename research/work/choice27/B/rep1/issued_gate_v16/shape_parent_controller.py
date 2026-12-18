"""Retain one genuine ACT proposal; change distal preshape before contact."""
import numpy as np
from preshape_parent import Policy as Parent
from preshape import Preshape
class Policy(Parent):
    def reset(self):
        super().reset();self.preshape=Preshape();self.choice27_raw_ACT_proposal=None
    def act(self,obs):
        self.choice27_raw_ACT_proposal=None
        action=super().act(obs)
        if self.t<=400 or self.owned or self.downstream_stopped or not self.downstream or not self.bridge_done or self.actor_decision is None or self.choice27_raw_ACT_proposal is None:return action
        target=self.preshape.step(self,obs,action[0].astype(float),self.choice27_raw_ACT_proposal)
        return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
