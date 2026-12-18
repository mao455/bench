"""Nominal yaw alternatives from legal sphere and box hypotheses only."""
import time
import numpy as np
from scipy.spatial.transform import Rotation


def plan(p, obs, center, hand, remaining, checked):
    names=p.layout.names;q=np.asarray(obs.q);last=p.last_target.astype(float)
    box=getattr(p,'B',None);arm=p.layout.groups['right_arm'];ai=[names.index(n) for n in arm]
    P=p.robot.pose(dict(zip(names,map(float,q))));R0=P[:3,:3]
    folded=last.copy();folded[ai]=q[ai]
    for name,value in hand.items():folded[names.index(name)]=value
    poses=p.routes.geometry.poses(dict(zip(names,map(float,folded))))
    middle=(poses['right_finger1_tip_link'][:3,3]+poses['right_finger2_tip_link'][:3,3])/2
    local=R0.T@(middle-P[:3,3]);offset=-R0@local
    result=dict(input_cutoff_tick=p.t-1,before_divergent_action=True,
                predictor_inputs=dict(names=list(names),q_measured=q.tolist(),last_issued=last.tolist(),
                    sphere_m=np.asarray(center).tolist(),box_m=None if box is None else np.asarray(box).tolist(),
                    box_seen_tick=getattr(p,'box_seen',None),hand_goals=dict(hand),remaining_owned_ticks=remaining,
                    folded=folded.tolist(),palm_matrix=P.tolist(),local_midpoint_m=local.tolist()),
                provisional_box_error_mm=40.,selected=None,candidates=[],G_forecast=None)
    if box is None:result['reason']='missing_legal_box_hypothesis';return result
    away=np.asarray(center)[:2]-np.asarray(box)[:2];length=np.linalg.norm(away)
    if length<=.08:result['reason']='sphere_box_direction_within_combined_uncertainty';return result
    direction=away/length;original=float(np.dot(offset[:2],direction)*1000)
    result['original_palm_outward_projection_mm']=original
    if original>=40.:result['reason']='existing_approach_already_outward';return result
    full=float(np.arctan2(away[1],away[0])-np.arctan2(offset[1],offset[0]));full=float(np.arctan2(np.sin(full),np.cos(full)))
    angles=[np.sign(full)*x for x in np.arange(np.pi/6,abs(full),np.pi/6)]+[full]
    begin=time.monotonic()
    for angle in angles:
        R=Rotation.from_euler('z',angle).as_matrix()@R0;projection=float(np.dot((-R@local)[:2],direction)*1000)
        record=dict(yaw_rad=float(angle),outward_projection_mm=projection,stages=[])
        result['candidates'].append(record)
        if projection<40.:record['rejected']='outward_projection_below40mm';continue
        previous=folded.copy();steps=0;chain=[];valid=True
        for phase,goal in [('rotate',P[:3,3]),('align',np.asarray(center)-R@local+[0,0,.07]),('descend',np.asarray(center)-R@local)]:
            if time.monotonic()-begin>25.:valid=False;record['rejected']='original25second_search_budget';break
            endpoint=p.routes.solve(dict(zip(names,map(float,previous))),arm,previous[ai],goal,R,
                                    p.layout.lower[ai]+1e-5,p.layout.upper[ai]-1e-5)
            stage=dict(phase=phase,goal_m=np.asarray(goal).tolist(),endpoint_found=endpoint is not None);record['stages'].append(stage)
            if endpoint is None:valid=False;record['rejected']='nominal_endpoint_not_found';break
            target=folded.copy();target[ai]=endpoint
            clear,bad,samples=checked(p.routes.geometry,names,previous,target)
            steps+=int(np.ceil(np.max(abs(target[ai]-previous[ai]))/.04))
            stage.update(path_valid=clear,path_samples=samples,blocking_pairs=bad,target=target.tolist())
            if not clear:valid=False;record['rejected']='nominal_robot_path_rejected';break
            chain.append(target);previous=target
        record['nominal_joint_ticks']=steps
        # Original close20 + trial40 + settling10 remain inside original220.
        record['required_with_original_closure_trial_ticks']=steps+70
        if valid and steps+70>remaining:valid=False;record['rejected']='remaining_original_owned_budget'
        if valid:
            result['selected']=dict(yaw_rad=float(angle),R=R.tolist(),rotation_target=chain[0].tolist(),
                                    rotation_ticks=int(np.ceil(np.max(abs(chain[0][ai]-q[ai]))/.04))+10,
                                    outward_projection_mm=projection,local_midpoint_m=local.tolist(),
                                    nominal_joint_ticks=steps)
            result['reason']='first_feasible_outward_yaw';return result
    result['reason']='no_nominal_outward_path_in_finite_family';return result
