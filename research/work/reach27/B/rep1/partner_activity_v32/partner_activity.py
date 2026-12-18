"""Measured partner activity gate, not an empty-hand or stage-success certificate."""
import numpy as np
class PartnerActivity:
    def __init__(self):self.history=[]
    def update(self,tick,palm,hand,tracking,planned_step):
        if self.history and tick!=self.history[-1][0]+1:self.history=[]
        self.history.append((tick,np.asarray(palm).copy(),np.asarray(hand).copy()));self.history=self.history[-6:]
        complete=len(self.history)==6;travel=None if not complete else float(np.linalg.norm(self.history[-1][1]-self.history[0][1]));change=None if not complete else float(np.max(abs(self.history[-1][2]-self.history[0][2])))
        eligible=complete and travel<=.020 and change<=.04 and tracking<=.04 and planned_step<=.01
        return dict(eligible=bool(eligible),condition='conditions_met' if eligible else 'boundary_uncertain' if not complete else 'current_method_conditions_not_met',right_palm_motion5_m=travel,right_hand_change5_rad=change,right_arm_tracking_rad=float(tracking),right_arm_planned_step_rad=float(planned_step),window_ticks=5,empty_hand_certified=False,earlier_stages_certified=False)
