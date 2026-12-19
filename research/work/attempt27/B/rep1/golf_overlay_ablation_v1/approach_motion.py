"""Observed noncarried sphere during approach; not a contact-force estimate."""
import numpy as np
class ApproachMotion:
    def __init__(self):self.history=[]
    def update(self,tick,center,palm):
        if center is None:self.history=[];return dict(noncarried=False,condition='unknown_missing_center',samples=0)
        center=np.asarray(center,float);local=palm[:3,:3].T@(center-palm[:3,3])
        if self.history and tick-self.history[-1][0]!=1:self.history=[]
        self.history.append((tick,center.copy(),palm[:3,3].copy(),local));self.history=self.history[-11:]
        if len(self.history)<11:return dict(noncarried=False,condition='unknown_short_history',samples=len(self.history))
        spread=float(max(np.linalg.norm(x[1]-center) for x in self.history));motion=float(np.linalg.norm(palm[:3,3]-self.history[0][2]));relative=float(np.linalg.norm(local-self.history[0][3]));ok=spread<=.012 and motion>=.025 and relative>=.025
        return dict(noncarried=bool(ok),condition='stationary_sphere_during_relative_hand_approach' if ok else 'motion_evidence_not_met',samples=11,window_intervals=10,sphere_spread_m=spread,palm_translation_m=motion,local_relation_change_m=relative)
