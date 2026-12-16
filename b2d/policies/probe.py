"""Simulation-only directional test for one checked, free revolute joint."""
import math
from b2d.policies.custom import Policy


class Probe(Policy):
    def __init__(self, layout, joint):
        if layout is None or joint not in layout.names:
            raise ValueError("A verified active layout and joint name are required")
        self.name = joint
        self.group = next(k for k, group in layout.groups.items() if joint in group)
        self.idx = layout.names.index(joint)
        super().__init__(layout)

    def act(self, obs):
        targets = self.layout.unpack(self.initial_q)
        start = float(self.initial_q[self.idx])
        up = float(self.layout.upper[self.idx]) - start
        down = start - float(self.layout.lower[self.idx])
        if max(up, down) < .02:
            raise ValueError("Choose a joint with at least 0.02 rad of headroom")
        phase = min(1., max(0., (self.t - 5) / 20.))
        step = (.01 if up >= down else -.01) * math.sin(math.pi * phase)**2 if phase < 1. else 0.
        targets[self.group][self.name] = start + step
        return self.layout.pack(targets)[None, :]
