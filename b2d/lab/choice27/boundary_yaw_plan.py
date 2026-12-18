"""Complete-path rescue at the unchanged legal40mm projection boundary."""
import time
import numpy as np
from scipy.optimize import brentq
from scipy.spatial.transform import Rotation


def crossing_angle(angles,projection):
    for a,b in zip([0.]+list(angles),angles):
        if projection(a)<40. and projection(b)>40.0001:
            return float(brentq(lambda x:projection(x)-40.0001,min(a,b),max(a,b)))
    return None


def plan(p,obs,center,hand,remaining,checked,original,available_s):
    out=dict(input_cutoff_tick=p.t-1,before_divergent_action=True,original_prediction=original,
             available_search_s=float(max(0,available_s)),selected=None,stages=[],G_forecast=None)
    if original['selected'] is not None:out['reason']='preserve_original_selected_route';return out
    if original['reason']!='no_nominal_outward_path_in_finite_family':out['reason']='original_gate_not_search_exhaustion';return out
    if available_s<=0:out['reason']='original25second_search_budget';return out
    begin=time.monotonic();v=original['predictor_inputs'];P=np.asarray(v['palm_matrix']);local=np.asarray(v['local_midpoint_m']);C=np.asarray(v['sphere_m']);box=np.asarray(v['box_m'])
    direction=(C-box)[:2];direction/=np.linalg.norm(direction)
    def projection(yaw):return float(np.dot((-Rotation.from_euler('z',yaw).as_matrix()@P[:3,:3]@local)[:2],direction)*1000)
    angle=crossing_angle([x['yaw_rad'] for x in original['candidates']],projection)
    out['boundary_yaw_rad']=angle
    if angle is None:out['reason']='no_straddling_original_clearance_interval';return out
    R=Rotation.from_euler('z',angle).as_matrix()@P[:3,:3];out['outward_projection_mm']=projection(angle)
    names=p.layout.names;arm=p.layout.groups['right_arm'];ai=[names.index(n) for n in arm];folded=np.asarray(v['folded']);previous=folded.copy();chain=[];steps=0
    for phase,goal in [('rotate',P[:3,3]),('align',C-R@local+[0,0,.07]),('descend',C-R@local)]:
        if time.monotonic()-begin>available_s:out['reason']='original25second_search_budget';return out
        endpoint=p.routes.solve(dict(zip(names,map(float,previous))),arm,previous[ai],goal,R,p.layout.lower[ai]+1e-5,p.layout.upper[ai]-1e-5)
        stage=dict(phase=phase,goal_m=np.asarray(goal).tolist(),endpoint_found=endpoint is not None);out['stages'].append(stage)
        if endpoint is None:out['reason']='boundary_endpoint_not_found';return out
        target=folded.copy();target[ai]=endpoint;clear,bad,samples=checked(p.routes.geometry,names,previous,target)
        steps+=int(np.ceil(np.max(abs(target[ai]-previous[ai]))/.04));stage.update(path_valid=bool(clear),path_samples=samples,blocking_pairs=bad,target=target.tolist())
        if not clear:out['reason']='boundary_nominal_robot_path_rejected';return out
        chain.append(target);previous=target
    out['required_ticks']=steps+70
    if steps+70>remaining:out['reason']='remaining_original_owned_budget';return out
    out['selected']=dict(yaw_rad=angle,R=R.tolist(),rotation_target=chain[0].tolist(),rotation_ticks=int(np.ceil(np.max(abs(chain[0][ai]-np.asarray(obs.q)[ai]))/.04))+10,outward_projection_mm=projection(angle),local_midpoint_m=local.tolist(),nominal_joint_ticks=steps)
    out['reason']='complete_path_at_original_projection_boundary';return out
