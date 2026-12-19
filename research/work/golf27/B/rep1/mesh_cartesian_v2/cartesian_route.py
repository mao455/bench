"""Keep capture orientation during descent; preserve checked physical goals.

Only legal estimated targets, q and nominal geometry are accepted. All original
path, limit, slew, tracking and phase-time protections remain in force.
"""
import copy,time
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from mesh_arm_route import plan as reference_plan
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


def view_plan(robot,geometry,layout,measured,box,table_z,prior,remaining_ticks,seconds=5):
    """One checked open-hand camera view, independent of any object or ACT goal."""
    from table_domain import BOUNDS
    begin=time.monotonic();q=np.asarray(measured,float);named=dict(zip(layout.names,q));palm=robot.pose(named);camera=prior['camera'];mount=np.eye(4);mount[:3,:3]=Rotation.from_euler('xyz',camera['offset_rpy']).as_matrix();mount[:3,3]=camera['offset_xyz'];target=np.r_[BOUNDS.mean(0),table_z+.03];arm=[layout.names.index(n) for n in layout.groups['right_arm']];seed=q[arm];lo=layout.lower[arm]+.08;hi=layout.upper[arm]-.08;records=[]
    for rise in (0.,.08):
        desired=palm[:3,3]+[0,0,rise]
        def residual(x):
            values=named.copy();values.update(zip(layout.groups['right_arm'],x));P=robot.pose(values);T=robot.pose(values,camera['parent_link'])@mount;direction=target-T[:3,3];direction/=np.linalg.norm(direction);return np.r_[P[:3,3]-desired,.15*(T[:3,2]-direction),.0001*(x-seed)]
        for delta in (0.,.8,-.8):
            if time.monotonic()-begin>seconds:return None,dict(reason='finite_view_search_timeout',records=records)
            initial=seed.copy();initial[4]+=delta;fit=least_squares(residual,np.clip(initial,lo+1e-6,hi-1e-6),bounds=(lo,hi),max_nfev=100);error=residual(fit.x);goal=q.copy();goal[arm]=fit.x;row=dict(position_error_m=float(np.linalg.norm(error[:3])),look_vector_error=float(np.linalg.norm(error[3:6])/.15));records.append(row)
            if row['position_error_m']>.004 or row['look_vector_error']>.05:continue
            ticks=minimum_ticks(q,goal,layout)
            if ticks+10>100 or ticks+20>remaining_ticks:continue
            valid,check=segment(geometry,layout,q,goal,table_z,box);row['path']=check
            if valid:return dict(waypoints=[dict(name='view_scan',q=goal.tolist())],center=target.tolist(),box=np.asarray(box).tolist(),table_z_m=table_z,estimated_policy_ticks=ticks+20),dict(reason='checked_camera_view_available',records=records)
    return None,dict(reason='finite_view_search_missed',records=records)
