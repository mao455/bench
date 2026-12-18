"""Finite nominal approach search; never send a solved joint jump directly."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

def plan(robot,geometry,layout,measured,center,rotation,local,open_hand,remaining_ticks):
    arm=layout.groups['left_arm'];ai=[layout.names.index(n) for n in arm];q=dict(zip(layout.names,map(float,measured)));P=robot.pose(q,'left_palm_link');goal=np.asarray(center)-rotation@np.asarray(local);trial=q.copy();trial.update(open_hand);seed=np.asarray(measured)[ai].astype(float)
    def residual(x):
        d=trial.copy();d.update(zip(arm,x));T=robot.pose(d,'left_palm_link');return np.r_[T[:3,3]-goal,.1*Rotation.from_matrix(rotation.T@T[:3,:3]).as_rotvec(),.0001*(x-seed)]
    lo=layout.lower[ai]+1e-5;hi=layout.upper[ai]-1e-5;fit=least_squares(residual,np.clip(seed,lo+1e-7,hi-1e-7),bounds=(lo,hi),max_nfev=80);dest=trial.copy();dest.update(zip(arm,fit.x));T=robot.pose(dest,'left_palm_link');error=float(np.linalg.norm(T[:3,3]-goal));angle=float(np.linalg.norm(Rotation.from_matrix(rotation.T@T[:3,:3]).as_rotvec()));bad=[];count=max(2,int(np.ceil(max(abs(fit.x-seed))/.02))+1)
    if error<.008 and angle<.05:
        for u in np.linspace(0.,1.,count):
            d=trial.copy();d.update(zip(arm,seed+u*(fit.x-seed)));bad=geometry.check(d)['intersections']
            if bad:break
    approach=max(int(np.ceil(np.linalg.norm(goal-P[:3,3])/.005)),int(np.ceil(max(abs(fit.x-seed))/.04)))
    # Registered existing phase ceilings: preopen30, close24, trial35, release12, withdrawal24.
    reserve=30+24+35+12+24;slack=int(remaining_ticks)-approach-reserve
    viable=error<.008 and angle<.05 and not bad and slack>=0
    return dict(viable=bool(viable),condition='boundary_uncertain_transport_time' if viable else 'current_method_conditions_not_met',endpoint_error_m=error,endpoint_orientation_error_rad=angle,path_intersections=bad,path_samples=count,approach_ticks=approach,known_phase_reserve_ticks=reserve,remaining_ticks=int(remaining_ticks),transport_slack_ticks=slack,transport_feasibility='unknown until current box and actual hold are observed',solver_success=bool(fit.success),solver_nfev=int(fit.nfev),nominal_goal_q=dict(zip(arm,map(float,fit.x))),execution='preopen then existing continuous measured alignment; never send endpoint jump')
