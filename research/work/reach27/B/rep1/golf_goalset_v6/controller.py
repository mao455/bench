"""Admitted first ball, checked empty-hand bridge, independent second-sphere servo."""
from bridge_base import Policy as BridgeBase
from golf_skill import Policy as GolfSkill
from golf_vision import locate
import numpy as np
class Policy(BridgeBase):
    def reset(self):
        super().reset();self.golf=None;self.sphere_cache=None;self.sphere_cache_tick=None;self.sphere_cache_count=0
    def act(self,obs):
        if not self.downstream:return super().act(obs)
        if self.golf is None:
            self.event('independent_skill_keeps_current_view',removed_restriction='ACT-specific bridge posture is unnecessary for independently planned second-sphere approach',source='current measured post-withdrawal state, full nominal path checked by second controller')
            self.golf=GolfSkill(self.layout);self.golf.parent=self;self.golf.initial_q=obs.q.copy();self.golf.last_target=self.last_target.copy();self.golf.B=self.B.copy();self.golf.box_anchor=self.B.copy();self.golf.box_anchor_tick=0;self.golf.box_seen=0
            self.event('second_sphere_controller_acquired',ACT_loaded=self.actor is not None,source='current measured state, RGB; no simulator reset',prediction='fresh target-conditioned approach and measured trial lift avoid ACT empty-hand transport')
        self.mode='second_'+self.golf.mode;self.golf.observe(obs);action=self.golf.act(obs);self.golf.last_target=action[-1].copy();return action
