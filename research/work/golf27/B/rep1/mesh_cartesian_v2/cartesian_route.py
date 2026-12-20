"""Checked camera approach; complete contact planning lives in mesh_arm_route."""
import time
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from mesh_arm_route import plan,fit_local,segment
from joint_equivalents import minimum_ticks


def view_plan(robot,geometry,layout,measured,box,table_z,prior,remaining_ticks,seconds=5,center=None,lateral=False):
    """One checked open-hand camera view, independent of any object or ACT goal."""
    from table_domain import BOUNDS
    if box is None:return None,dict(reason='missing_current_box')
    begin=time.monotonic();q=np.asarray(measured,float);named=dict(zip(layout.names,q));palm=robot.pose(named);camera=prior['camera'];mount=np.eye(4);mount[:3,:3]=Rotation.from_euler('xyz',camera['offset_rpy']).as_matrix();mount[:3,3]=camera['offset_xyz'];target=np.r_[BOUNDS.mean(0),table_z+.03] if center is None else np.asarray(center,float);arm=[layout.names.index(n) for n in layout.groups['right_arm']];seed=q[arm];lo=layout.lower[arm]+.08;hi=layout.upper[arm]-.08;records=[]
    view_height=max(table_z+.28,np.asarray(box)[2]+.12,palm[2,3])
    positions=[palm[:3,3]+[0,0,rise] for rise in (0.,.08)] if center is None else [np.r_[target[:2],view_height],np.r_[.5*(target[:2]+palm[:2,3]),view_height]]
    if lateral:
        if center is None:return None,dict(reason='lateral_view_requires_current_anchor')
        # Move from the measured reachable view toward the target. A far-side
        # wrist position can be outside the finite IK domain even when a nearer
        # observation is reachable. Keep the existing object/desk path guards.
        positions=[]
        for fraction in (.35,.20,.50):
            desired=palm[:3,3]+fraction*(target-palm[:3,3])
            desired[2]=max(desired[2],view_height)
            positions.append(desired)
    for desired in positions:
        def residual(x):
            values=named.copy();values.update(zip(layout.groups['right_arm'],x));P=robot.pose(values);T=robot.pose(values,camera['parent_link'])@mount;direction=target-T[:3,3];direction/=np.linalg.norm(direction);return np.r_[P[:3,3]-desired,.15*(T[:3,2]-direction),.0001*(x-seed)]
        for delta in (0.,.8,-.8):
            if time.monotonic()-begin>seconds:return None,dict(reason='finite_view_search_timeout',records=records)
            initial=seed.copy();initial[4]+=delta;fit=least_squares(residual,np.clip(initial,lo+1e-6,hi-1e-6),bounds=(lo,hi),max_nfev=100);error=residual(fit.x);goal=q.copy();goal[arm]=fit.x;row=dict(position_error_m=float(np.linalg.norm(error[:3])),look_vector_error=float(np.linalg.norm(error[3:6])/.15));records.append(row)
            if row['position_error_m']>.004 or row['look_vector_error']>.05:continue
            ticks=minimum_ticks(q,goal,layout)
            if ticks+10>100 or ticks+20>remaining_ticks:continue
            valid,check=segment(geometry,layout,q,goal,table_z,box,avoid_center=None if center is None else target,avoid_radius=.021+.04);row['path']=check
            if valid:
                waypoints=[dict(name='view_scan' if center is None else 'open_over_target',q=goal.tolist())]
                if center is not None:waypoints.append(dict(name='approach',q=goal.tolist()))
                return dict(waypoints=waypoints,center=target.tolist(),box=np.asarray(box).tolist(),table_z_m=table_z,estimated_policy_ticks=ticks+50),dict(reason='checked_camera_view_available',records=records)
    return None,dict(reason='finite_view_search_missed',records=records)
