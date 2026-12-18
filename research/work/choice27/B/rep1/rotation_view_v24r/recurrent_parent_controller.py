"""One ACT proposal and original distal preshape, with optional measured arm hold."""
import numpy as np
from shape_parent_controller import Policy as Parent
from contact_hold import ContactHold
class Policy(Parent):
    def reset(self):super().reset();self.contact_hold=ContactHold()
    def act(self,obs):
        action=super().act(obs)
        if self.t<=400 or self.choice27_raw_ACT_proposal is None or not self.preshape.started:return action
        target=self.contact_hold.step(self,obs,action[0].astype(float),self.choice27_raw_ACT_proposal)
        return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
