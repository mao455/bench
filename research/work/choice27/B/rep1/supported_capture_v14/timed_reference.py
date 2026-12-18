"""Allocate transport time from legal remaining budget and observed route length."""
import numpy as np
class TimedReference:
    def __init__(self):self.rate=.005
    def advance(self,reference,measured,goal,path_remaining_m,ticks_remaining,feedback_ok):
        reserve=32;available=max(1,int(ticks_remaining)-reserve);required=float(path_remaining_m)/available
        requested=float(np.clip(required,.005,.012));lag=float(np.linalg.norm(reference-measured))
        self.rate+=float(np.clip(requested-self.rate,-.001,.001))
        delta=goal-reference;distance=float(np.linalg.norm(delta));step=min(self.rate,(2*.001*distance)**.5,distance,max(0.,.020-lag)) if feedback_ok else 0.
        new=reference+delta*(step/max(distance,1e-12))
        return new,dict(required_step_m=required,selected_step_m=step,rate_m_per_tick=self.rate,reference_tracking_m=lag,remaining_route_m=float(path_remaining_m),remaining_ticks=int(ticks_remaining),release_withdraw_settle_reserve_ticks=reserve,feedback_ok=bool(feedback_ok),within_registered_rate_capacity=bool(required<=.012))
