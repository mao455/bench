"""A legal observed-motion witness for grasp poses outside a fixed prior."""
import numpy as np
class CaptureMotion:
    def __init__(self):self.history=[]
    def reset(self):self.history=[]
    def update(self,tick,center,palm,origin):
        if center is None or origin is None:self.history=[];return dict(eligible=False,reason='missing_observation')
        C=np.asarray(center,float);P=np.asarray(palm,float)
        if not np.isfinite(C).all() or not np.isfinite(P).all():raise ValueError('Nonfinite capture observation')
        local=P[:3,:3].T@(C-P[:3,3])
        if self.history and tick!=self.history[-1][0]+1:self.history=[]
        self.history.append((tick,C.copy(),P.copy(),local));self.history=self.history[-8:]
        if len(self.history)<5:return dict(eligible=False,reason='insufficient_contiguous_history',frames=len(self.history))
        Cs=np.array([x[1] for x in self.history]);Ps=np.array([x[2] for x in self.history]);ls=np.array([x[3] for x in self.history]);median=np.median(ls,axis=0);spread=float(np.max(np.linalg.norm(ls-median,axis=1)));sphere_motion=float(Cs[-1,2]-Cs[0,2]);palm_motion=float(Ps[-1,2,3]-Ps[0,2,3]);lift=float(C[2]-np.asarray(origin)[2]);eligible=sphere_motion>=.02 and palm_motion>=.02 and spread<=.012 and np.linalg.norm(local)<.20 and lift>.025
        return dict(eligible=bool(eligible),reason='observed_sphere_and_palm_comotion' if eligible else 'motion_witness_not_met',frames=len(self.history),sphere_window_lift_m=sphere_motion,palm_window_lift_m=palm_motion,relative_spread_m=spread,total_observed_lift_m=lift,held_center_local_m=median.tolist(),fixed_prior_required=False)
