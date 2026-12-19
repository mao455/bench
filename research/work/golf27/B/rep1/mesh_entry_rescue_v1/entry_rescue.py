"""Create an empty-hand entry margin without treating an initial shortfall as collision.

Offline prototype. The original M, joint limits and box checks remain mandatory.
Only an already-positive upper-arm support gap can be monotonically increased.
No hand near the table, negative initial gap, or worsening gap is admitted.
"""
import itertools
import numpy as np
from table_domain import support_gap
from arm_route_v3 import clear as original_clear


def margins(robot,geometry,layout,q,table_z):
    named=dict(zip(layout.names,map(float,q)));poses=geometry.poses(named);upper=None;hand=float('inf')
    for i,name in enumerate(geometry.names):
        if name!='upper_arm_link' and not name.startswith(('right_finger','right_palm')):continue
        T=poses[name];vertices=geometry.meshes[i][0]@T[:3,:3].T+T[:3,3]
        if name=='upper_arm_link':upper=support_gap(vertices,geometry.meshes[i][1],table_z)
        else:hand=min(hand,float(vertices[:,2].min()-table_z))
    return upper,hand,robot.pose(named)


def admissible_gap(initial,current):
    return bool(initial is not None and current is not None and initial>0 and current>=initial-1e-6)


def recovery_clear(geometry,layout,q,table_z,box,initial):
    named=dict(zip(layout.names,map(float,q)));bad=geometry.check(named)['intersections']
    if bad:return False,dict(reason='original_M_rejected',pairs=bad)
    poses=geometry.poses(named);hand_min=float('inf');upper=None
    for i,name in enumerate(geometry.names):
        moving=name.startswith(('right_finger','right_palm')) or name in ['upper_arm_link','forearm_link','wrist_1_link','wrist_2_link','wrist_3_link']
        if not moving:continue
        T=poses[name];v=geometry.meshes[i][0]@T[:3,:3].T+T[:3,3];lower=float(v[:,2].min()-table_z);gap=lower if lower>=.003 else support_gap(v,geometry.meshes[i][1],table_z)
        if name=='upper_arm_link':
            upper=gap
            if not admissible_gap(initial,gap):return False,dict(reason='existing_upper_arm_gap_worsened',gap_m=gap,initial_m=initial)
        elif gap<.003:return False,dict(reason='other_support_clearance_failed',link=name,gap_m=gap)
        if name.startswith(('right_finger','right_palm')):hand_min=min(hand_min,lower)
        if box is not None:
            lo=v.min(0);hi=v.max(0);half=np.array([.20,.16]);overlap=np.all(hi[:2]>box[:2]-half)&np.all(lo[:2]<box[:2]+half)
            if overlap and lo[2]<box[2]+.02:return False,dict(reason='unchanged_box_boundary',link=name)
    if hand_min<.18:return False,dict(reason='not_high_empty_hand_entry',hand_gap_m=hand_min)
    return True,dict(reason='nonworsening_positive_support_margin',upper_gap_m=upper,hand_gap_m=hand_min)


def propose(robot,geometry,layout,measured,table_z,box):
    start=np.asarray(measured,float);box=None if box is None else np.asarray(box,float);initial,hand,P=margins(robot,geometry,layout,start,table_z);normal,reason=original_clear(geometry,layout,start,table_z,box)
    if normal:return None,dict(reason='ordinary_entry_already_available',initial_upper_gap_m=initial)
    if reason.get('link')!='upper_arm_link' or not admissible_gap(initial,initial) or hand<.18:return None,dict(reason='not_the_positive_upper_arm_entry_shortfall',original_rejection=reason,initial_upper_gap_m=initial,initial_hand_gap_m=hand)
    if not (np.all(start>=layout.lower-1e-4) and np.all(start<=layout.upper+1e-4)):return None,dict(reason='current_measured_joint_outside_limit')
    indices=[layout.names.index(n) for n in ['shoulder_pan_joint','shoulder_lift_joint']];records=[];solutions=[];largest=initial
    for pan,lift in itertools.product([0.,-.06,.06,-.12,.12],[-.24,-.12,-.06,0.,.06,.12,.24]):
        if pan==lift==0:continue
        goal=start.copy();goal[indices]+=[pan,lift]
        if np.any(goal<layout.lower+1e-5) or np.any(goal>layout.upper-1e-5):continue
        gap,h,Q=margins(robot,geometry,layout,goal,table_z);largest=max(largest,gap);row=dict(pan_delta_rad=pan,lift_delta_rad=lift,endpoint_upper_gap_m=gap,endpoint_hand_gap_m=h,palm_displacement_m=float(np.linalg.norm(Q[:3,3]-P[:3,3])))
        if gap<.012 or row['palm_displacement_m']>.15:row['reason']='endpoint_domain_not_created';records.append(row);continue
        count=max(3,int(np.ceil(max(abs(pan),abs(lift))/.02))+1);valid=True
        for u in np.linspace(0,1,count):
            valid,witness=recovery_clear(geometry,layout,start+u*(goal-start),table_z,box,initial)
            if not valid:row.update(reason='recovery_path_rejected',fraction=float(u),witness=witness);break
        if valid:
            normal,witness=original_clear(geometry,layout,goal,table_z,box);valid=normal
            row.update(reason='original_entry_restored' if valid else 'original_entry_still_rejected',witness=witness)
        if valid:solutions.append((max(abs(pan),abs(lift)),goal,row))
        records.append(row)
    selected=min(solutions,key=lambda r:r[0]) if solutions else None
    return None if selected is None else selected[1],dict(reason='empty_hand_recovery_available' if selected else 'finite_recovery_search_no_route',initial_upper_gap_m=initial,initial_hand_gap_m=hand,largest_nominal_endpoint_gap_m=largest,records=records,selected=None if selected is None else selected[2],scope='positive nominal gap monotonicity and sampled geometry only; no force, dynamic clearance or task-success claim')
