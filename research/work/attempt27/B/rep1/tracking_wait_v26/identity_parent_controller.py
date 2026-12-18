"""Conditional independent capture from the current supported-sphere history."""
import numpy as np
from warm_parent_controller import Policy as Parent
from geometric_capture import Capture
from tracking_guard import checked
from supported_mode import ENABLED
from b2d.lab.choice27.warm_capture_boundary import forecast
from b2d.lab.choice27.tracking_admission import wait_before_takeover
class Policy(Parent):
    def reset(self):
        super().reset();self.supported_capture=None;self.supported_finished=False;self.supported_gate_seen=False;self.supported_sequence=0;self.tracking_wait_used=False;self.tracking_wait_deadline=None
    def act(self,obs):
        eligible_stage=self.t-1>=400 and self.downstream and self.bridge_done and not self.owned and not self.downstream_stopped
        if eligible_stage and not self.supported_finished:
            if self.supported_capture is None and not self.supported_gate_seen:
                prediction=forecast(self,obs,checked)
                self.event('choice27_supported_prediction',sequence=self.supported_sequence,input_cutoff_tick=self.t-1,before_divergent_action=True,enabled=ENABLED,**prediction)
                self.supported_sequence+=1
                if wait_before_takeover(self,obs,prediction,checked):
                    self.choice27_raw_ACT_proposal=None
                    return self.layout.pack(self.layout.unpack(self.last_target.astype(np.float32)))[None,:]
                if prediction['eligible']:
                    self.supported_gate_seen=True
                    self.event('choice27_supported_gate',input_cutoff_tick=self.t-1,before_divergent_action=True,enabled=ENABLED,reason=prediction['reason'])
                    if ENABLED:
                        self.supported_capture=Capture(self,obs)
                        self.event('choice27_supported_takeover',input_cutoff_tick=self.t-1,before_divergent_action=True,enabled=True)
            if self.supported_capture is not None:
                self.choice27_raw_ACT_proposal=None
                target=self.supported_capture.step(obs)
                if self.supported_capture.done:
                    self.supported_finished=True;self.preshape.started=True;self.preshape.finished=True
                    if self.actor is not None:
                        from policy.ACT.deploy_policy import reset_model
                        reset_model(self.actor)
                    self.event('choice27_ACT_handoff',stale_temporal_actions_discarded=True,current_q_next=True,simulator_not_reset=True,duplicate_preshape_disabled=True)
                return self.layout.pack(self.layout.unpack(target.astype(np.float32)))[None,:]
        return super().act(obs)
