"""Edit Policy.act to issue actions. The example preserves the validated command already issued by native homing."""
import numpy as np
from b2d.control import Obs, JointLayout


class Policy:
    def __init__(self, layout: JointLayout | None = None):
        self.layout = layout
        self.reset()

    def reset(self):
        self.initial_q = None
        self.last_target = None
        self.t = 0

    def observe(self, obs: Obs):
        if self.initial_q is None:
            self.initial_q = obs.q.copy()
            # Do not command tiny physical hard-stop overshoot from a measured
            # qpos. Preserve the existing validated native homing command.
            # The measurement is retained unchanged; no action clipping occurs.
            prior = self.layout.initial_target if self.layout is not None else None
            self.last_target = prior.copy() if prior is not None else obs.q.copy()
        self.t += 1

    def act(self, obs: Obs) -> np.ndarray:
        # Called after observe(). Smoke test only, no task-solving claims.
        if self.layout is None:
            return self.last_target[None, :].copy()
        targets = self.layout.unpack(self.last_target)
        # Put name-based absolute joint targets here, in radians for revolute
        # joints. Change targets["left_arm"], targets["left_hand"],
        # targets["right_arm"], targets["right_hand"] before the single pack().
        # Keep an explicit hold target for groups that should not move.
        return self.layout.pack(targets)[None, :]  # [1, D_active]
