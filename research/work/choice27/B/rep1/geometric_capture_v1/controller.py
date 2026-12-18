"""Preserve exact first400; independently own one golf approach/capture segment."""
import numpy as np
from parent_controller import Policy as Parent
from geometric_capture import Capture
class Policy(Parent):
    def reset(self):
        super().reset();self.capture_replacement=None;self.capture_finished=False
    def act(self,obs):
        if self.t-1>=400 and not self.capture_finished and self.downstream and self.bridge_done and not self.owned and not self.downstream_stopped:
            if self.capture_replacement is None:self.capture_replacement=Capture(self,obs)
            target=self.capture_replacement.step(obs)
            if self.capture_replacement.done:
                self.capture_finished=True
                if self.actor is not None:
                    from policy.ACT.deploy_policy import reset_model
                    reset_model(self.actor)
                self.event('choice27_ACT_handoff',stale_temporal_actions_discarded=True,current_q_next=True,simulator_not_reset=True)
            return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
        return super().act(obs)
