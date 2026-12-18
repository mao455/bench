"""Preaction supported-sphere reachability using existing legal visual history."""
import numpy as np


def history_gate(values):
    age = values['observation_age_ticks']
    recent = age is not None and 0 <= age <= 10
    distance = values['folded_midpoint_distance_mm']
    far = distance is not None and distance > 36.
    supported = bool(values.get('support_available', False))
    return dict(recent=recent, outside_capture_band=far, support_available=supported, eligible_history=bool(recent and far and supported),
                maximum_age_ticks=10, sphere_radius_mm=21., provisional_error_mm=15.,
                capture_band_mm=36.)


def forecast(policy, obs, checked):
    names = policy.layout.names; q = np.asarray(obs.q)
    last = policy.last_target.astype(float)
    palm = policy.robot.pose(dict(zip(names,map(float,q))))
    anchor = palm[:3,:3] @ policy.golf_local + palm[:3,3]
    observation = policy.golf_observer.memory.select(policy.t-1, anchor)
    folded = last.copy()
    for n in policy.layout.groups['right_arm']: folded[names.index(n)] = q[names.index(n)]
    for n in policy.layout.groups['right_hand']: folded[names.index(n)] = q[names.index(n)]
    for finger in range(2,6):
        folded[names.index(f'right_finger{finger}_joint3')] = .6
        folded[names.index(f'right_finger{finger}_joint4')] = .5
    fp = policy.routes.geometry.poses(dict(zip(names,map(float,folded))))
    middle = (fp['right_finger1_tip_link'][:3,3]+fp['right_finger2_tip_link'][:3,3])/2
    values = dict(observation_age_ticks=None if observation is None else observation['age_ticks'],
                  support_available=policy.golf_observer.plane is not None,
                  folded_midpoint_distance_mm=None if observation is None else float(np.linalg.norm(observation['center']-middle)*1000))
    decision = history_gate(values)
    out = dict(condition_inputs=values, **decision, route_feasible=False, eligible=False,
               observation=None if observation is None else {k:v.tolist() if hasattr(v,'tolist') else v for k,v in observation.items()},
               input_history=policy.golf_observer.memory.tracks,
               predictor_inputs=dict(names=list(names),q_measured=q.tolist(),last_issued=last.tolist(),folded=folded.tolist(),
                                     anchor_m=anchor.tolist(),folded_midpoint_m=middle.tolist(),
                                     support_plane=None if policy.golf_observer.plane is None else policy.golf_observer.plane.tolist()),
               G_forecast=None, align_forecast=None, extra_ACT_calls=0)
    if not decision['eligible_history']: out['reason']='no_recent_outside_band_observation'; return out
    within_bounds = bool(np.all(folded >= policy.layout.lower) and np.all(folded <= policy.layout.upper))
    out['folded_targets_within_bounds'] = within_bounds
    if not within_bounds: out['reason']='measured_preshape_reference_outside_joint_bounds'; return out
    valid,bad,samples = checked(policy.routes.geometry,names,q,folded)
    out.update(preshape_path_valid=valid,preshape_path_samples=samples,preshape_blocking_pairs=bad)
    if not valid: out['reason']='preshape_path_rejected'; return out
    arm = policy.layout.groups['right_arm']; ai=[names.index(n) for n in arm]
    local = palm[:3,:3].T @ (middle-palm[:3,3])
    goal = observation['center']-palm[:3,:3]@local+np.array([0.,0.,.07])
    endpoint = policy.routes.solve(dict(zip(names,map(float,folded))),arm,folded[ai],goal,palm[:3,:3],
                                   policy.layout.lower[ai]+1e-5,policy.layout.upper[ai]-1e-5)
    out['nominal_pregrasp_goal_m']=goal.tolist()
    if endpoint is None: out['reason']='nominal_pregrasp_endpoint_not_found'; return out
    target=folded.copy();target[ai]=endpoint
    valid,bad,samples=checked(policy.routes.geometry,names,folded,target)
    out.update(route_feasible=valid,eligible=valid,nominal_pregrasp_target=target.tolist(),
               pregrasp_path_samples=samples,pregrasp_blocking_pairs=bad,
               reason='recent_supported_sphere_and_nominal_pregrasp_path' if valid else 'nominal_pregrasp_path_rejected',
               align_forecast=True if valid else None)
    return out
