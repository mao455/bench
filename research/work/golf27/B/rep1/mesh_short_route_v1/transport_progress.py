"""Measured progress must compare motion toward the same final goal."""
from collections import deque
import numpy as np
class ProgressWatch:
    def __init__(self):
        self.anchor=None;self.points=deque(maxlen=21)
    def update(self,goal,measured,eligible):
        goal=np.asarray(goal,float);measured=np.asarray(measured,float);error=float(np.linalg.norm(goal-measured));changed=self.anchor is None or float(np.linalg.norm(goal-self.anchor))>.020
        if not eligible:
            self.anchor=None;self.points.clear();return dict(stalled=False,window_intervals=0,progress_m=None,current_error_m=error,goal_reset=True,eligible=False)
        if changed:self.anchor=goal.copy();self.points.clear()
        self.points.append(measured.copy());progress=float(np.linalg.norm(self.anchor-self.points[0])-np.linalg.norm(self.anchor-self.points[-1]));intervals=len(self.points)-1
        return dict(stalled=intervals>=20 and error>.020 and progress<.002,window_intervals=intervals,progress_m=progress,current_error_m=error,goal_reset=changed,eligible=True)
