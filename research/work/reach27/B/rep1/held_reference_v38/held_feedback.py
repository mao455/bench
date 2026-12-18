"""Finite update of a held-sphere reference after measured endpoint stagnation."""
import numpy as np
class HeldFeedback:
    def __init__(self):self.history=[]
    def update(self,tick,settled,local,error,old_local):
        if self.history and tick!=self.history[-1][0]+1:self.history=[]
        if not settled or local is None or error<.015:self.history=[];return dict(replan=False,revoke=False,window=0,reason='not_a_settled_goal_counterexample')
        self.history.append((tick,np.asarray(local).copy()));self.history=self.history[-20:]
        if len(self.history)<20:return dict(replan=False,revoke=False,window=len(self.history),reason='collect_measured_stagnation')
        values=np.array([r[1] for r in self.history[-10:]]);median=np.median(values,axis=0);spread=float(np.max(np.linalg.norm(values-median,axis=1)));change=float(np.linalg.norm(median-np.asarray(old_local)));self.history=[]
        valid=spread<=.010 and .005<change<.040
        return dict(replan=bool(valid),revoke=not bool(valid),window=20,reason='new_stable_held_relation' if valid else 'no_new_bounded_held_relation',median_local_m=median.tolist(),spread_m=spread,reference_change_m=change)
