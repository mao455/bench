"""Keep capture orientation during descent; preserve checked physical goals.

Only legal estimated targets, q and nominal geometry are accepted. All original
path, limit, slew, tracking and phase-time protections remain in force.
"""
import copy,time
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from preload_route import plan as reference_plan
from mesh_arm_route import segment,drop_clear
from joint_equivalents import minimum_ticks


def fit_local(robot,layout,seed,template,position,orientation):
    arm=[layout.names.index(n) for n in layout.groups['right_arm']]
    q=np.array(template,float);initial=np.asarray(seed)[arm];lo=layout.lower[arm]+.08;hi=layout.upper[arm]-.08
    def residual(x):
        q[arm]=x;P=robot.pose(dict(zip(layout.names,q)))
        return np.r_[P[:3,3]-position,.12*Rotation.from_matrix(orientation.T@P[:3,:3]).as_rotvec(),.0001*(x-initial)]
    result=least_squares(residual,np.clip(initial,lo+1e-7,hi-1e-7),bounds=(lo,hi),max_nfev=50)
    error=residual(result.x);q[arm]=result.x
    if np.linalg.norm(error[:3])>.0015 or np.linalg.norm(error[3:6])/.12>.015:return None,dict(reason='finite_local_IK_missed',position_error_m=float(np.linalg.norm(error[:3])),orientation_error_rad=float(np.linalg.norm(error[3:6])/.12))
    return q.copy(),dict(position_error_m=float(np.linalg.norm(error[:3])),orientation_error_rad=float(np.linalg.norm(error[3:6])/.12),nfev=int(result.nfev))


def transform(route,robot,geometry,layout,remaining_ticks,seconds):
    begin=time.monotonic();source=route['waypoints'];index=next(i for i,w in enumerate(source) if w['name']=='approach');above=np.array(source[index-1]['q']);bottom=np.array(source[index]['q']);entry=np.array(source[index-2]['q']);pose=robot.pose(dict(zip(layout.names,above)));goal=robot.pose(dict(zip(layout.names,bottom)));records=[]
    if Rotation.from_matrix(pose[:3,:3].T@goal[:3,:3]).magnitude()>.04:return route,dict(accepted=False,reason='source_approach_orientations_differ')
    for variant in ['original_above','bottom_branch_above']:
        if time.monotonic()-begin>=seconds:break
        start=above.copy()
        if variant=='bottom_branch_above':
            start,fit=fit_local(robot,layout,bottom,above,pose[:3,3],pose[:3,:3])
            if start is None:records.append(dict(variant=variant,reason='backward_local_IK_missed',fit=fit));continue
        if minimum_ticks(entry,start,layout)+8>100:records.append(dict(variant=variant,reason='unchanged_overhead_phase_deadline'));continue
        valid,path=segment(geometry,layout,entry,start,route['table_z_m'],np.array(route['box']))
        if not valid:records.append(dict(variant=variant,reason='overhead_path_rejected',path=path));continue
        previous=start.copy();nodes=[];checks=[];cost=0;failed=False;count=max(2,int(np.ceil(np.linalg.norm(goal[:3,3]-pose[:3,3])/.010)))
        for u in np.linspace(0.,1.,count+1)[1:]:
            if time.monotonic()-begin>=seconds:failed=True;checks.append(dict(reason='shared_compute_budget_exhausted'));break
            position=pose[:3,3]+u*(goal[:3,3]-pose[:3,3]);q,fit=fit_local(robot,layout,previous,bottom,position,goal[:3,:3])
            if q is None:failed=True;checks.append(dict(reason='finite_local_IK_missed',fit=fit));break
            if u==1.:
                if np.max(abs(q-bottom))>.001:failed=True;checks.append(dict(reason='different_endpoint_joint_branch'));break
                q=bottom.copy()
            valid,path=segment(geometry,layout,previous,q,route['table_z_m'],np.array(route['box']));checks.append(dict(fit=fit,path=path))
            if not valid:failed=True;break
            cost+=minimum_ticks(previous,q,layout)+2;nodes.append(q.tolist());previous=q
        records.append(dict(variant=variant,checks=checks,minimum_policy_ticks=cost))
        if failed or not nodes:continue
        if cost+8>100:records[-1]['reason']='unchanged_approach_phase_deadline';continue
        candidate=copy.deepcopy(route);candidate['waypoints'][index-1]['q']=start.tolist();candidate['waypoints'][index]['cartesian_nodes']=nodes
        extra=max(0,minimum_ticks(entry,start,layout)-minimum_ticks(entry,above,layout))+max(0,cost-minimum_ticks(above,bottom,layout));candidate['estimated_policy_ticks']+=extra
        if candidate['estimated_policy_ticks']>remaining_ticks:records[-1]['reason']='insufficient_remaining_task_time';continue
        if time.monotonic()-begin>=seconds:break
        candidate['cartesian_reference_route']=copy.deepcopy(route);candidate['approach_intervention']='fixed_orientation_piecewise_cartesian'
        return candidate,dict(accepted=True,reason='checked_cartesian_entry_original_capture_and_suffix_retained',records=records,variant=variant,elapsed_s=time.monotonic()-begin,scope='only overhead joint branch and descent path may change; exact original close and suffix targets retained; no dynamics claim')
    return route,dict(accepted=False,reason='finite_cartesian_entry_search_not_admitted',records=records,elapsed_s=time.monotonic()-begin)


def plan(robot,geometry,layout,measured,center,box,grasp,remaining_ticks,seconds=25):
    begin=time.monotonic();route,report=reference_plan(robot,geometry,layout,measured,center,box,grasp,remaining_ticks,seconds)
    if route is None:return None,report
    candidate,change=transform(route,robot,geometry,layout,remaining_ticks,max(0.,seconds-(time.monotonic()-begin)))
    return candidate,dict(report,cartesian=change)
