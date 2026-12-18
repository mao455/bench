"""Preserve first grasp; repeat right distal shaping only on later ACT cycles."""
import numpy as np
from recurrent_parent_controller import Policy as Parent
from recurrent_shape import RecurrentShape
class Policy(Parent):
    def reset(self):super().reset();self.recurrent_shape=RecurrentShape()
    def act(self,obs):
        action=super().act(obs)
        if self.t<=400 or self.choice27_raw_ACT_proposal is None:return action
        raw=self.choice27_raw_ACT_proposal;nominal=action[0].astype(float)
        self.event('choice27_ACT_proposal',input_cutoff_tick=self.t-1,raw_ACT_proposal=raw.tolist(),preoverride_nominal=nominal.tolist(),extra_ACT_calls=0)
        target=self.recurrent_shape.step(self,obs,nominal,raw)
        return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
