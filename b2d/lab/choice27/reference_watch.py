"""Prospective stalled-reference witness, only legal pre-action control history."""
import numpy as np
class ReferenceWatch:
    def __init__(self):self.history=[]
    def update(self,tick,palm,commanded,goal,phase):
        self.history=[r for r in self.history if 0<tick-r[0]<=5 and r[3]==phase]
        palm=np.asarray(palm,float);commanded=np.asarray(commanded,float);goal=np.asarray(goal,float)
        progress=None if not self.history else float(np.linalg.norm(palm-self.history[0][1]));drift=None if not self.history else max(float(np.linalg.norm(goal-r[2])) for r in self.history);remaining=float(np.linalg.norm(goal-palm));tracking=float(np.linalg.norm(commanded-palm));enough=len(self.history)>=5
        eligible=phase in ('align','descend') and enough and progress<.002 and drift<=.003 and remaining>.012 and tracking>=.003
        self.history.append((tick,palm.copy(),goal.copy(),phase))
        return dict(eligible=bool(eligible),input_cutoff_tick=int(tick),phase=phase,progress5_mm=None if progress is None else progress*1000,goal_drift_mm=None if drift is None else drift*1000,remaining_mm=remaining*1000,issued_tracking_mm=tracking*1000,history_frames=len(self.history),prediction='B restores>=5mm progress/10ticks; A stays<2mm; otherwise reject reference-only explanation',thresholds=dict(progress5_mm=2.,goal_drift_mm=3.,remaining_mm=12.,issued_tracking_mm=3.))
