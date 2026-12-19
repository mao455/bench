"""Finite measured-entry route search for a whole golf manipulation segment.

Accepts legal q and estimated centers only. The returned route is nominal,
sampled geometry; online observation and measured holding are separate gates.
"""
import time
import numpy as np
import fcl
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from table_domain import support_gap
from joint_equivalents import equivalent_targets, minimum_ticks


def solutions(robot,layout,q,xyz,R):
    arm=layout.groups['right_arm'];indices=[layout.names.index(n) for n in arm];seed=q[indices].copy();lo=layout.lower[indices]+.08;hi=layout.upper[indices]-.08;seeds=[seed.copy()]
    for sign in [-1,1]:
        candidate=seed.copy();candidate[3]+=sign*np.pi;candidate[4]*=-1;candidate[5]+=sign*np.pi;seeds.append(candidate)
    for elbow in [-1,1]:
        for wrist in [-1,1]:
            candidate=seed.copy();candidate[1]+=elbow*.9;candidate[2]*=-1;candidate[3]+=wrist*1.6;candidate[4]*=-1;seeds.append(candidate)
    def residual(x):
        named=dict(zip(layout.names,map(float,q)));named.update(zip(arm,x));P=robot.pose(named);return np.r_[P[:3,3]-xyz,.12*Rotation.from_matrix(R.T@P[:3,:3]).as_rotvec(),.0001*(x-seed)]
    found=[];reports=[]
    for index,initial in enumerate(seeds):
        fit=least_squares(residual,np.clip(initial,lo+1e-7,hi-1e-7),bounds=(lo,hi),max_nfev=80);error=residual(fit.x);report=dict(seed=index,nfev=int(fit.nfev),position_error_m=float(np.linalg.norm(error[:3])),orientation_error_rad=float(np.linalg.norm(error[3:6])/.12),solver_status=int(fit.status));reports.append(report)
        if report['position_error_m']>.004 or report['orientation_error_rad']>.05:continue
        target=q.copy();target[indices]=fit.x
        for variant,offsets in equivalent_targets(target,q,layout):
            if not any(np.max(abs(variant-v[0]))<.001 for v in found):found.append((variant,dict(report,equivalent_offsets_rad=offsets)))
    found.sort(key=lambda v:float(np.max(abs(v[0][indices]-seed))))
    return found,reports


def clear(geometry,layout,q,table_z,box,table_margin=.003):
    named=dict(zip(layout.names,map(float,q)));bad=geometry.check(named)['intersections']
    if bad:return False,dict(reason='self_intersection',pairs=bad)
    poses=geometry.poses(named);table=float('inf');box_gap=float('inf')
    for i,name in enumerate(geometry.names):
        moving=name.startswith(('right_finger','right_palm')) or name in ['upper_arm_link','forearm_link','wrist_1_link','wrist_2_link','wrist_3_link']
        if not moving:continue
        T=poses[name];v=geometry.meshes[i][0]@T[:3,:3].T+T[:3,3];lower_bound=float(v[:,2].min()-table_z);minimum=lower_bound if lower_bound>=table_margin else support_gap(v,geometry.meshes[i][1],table_z);table=min(table,minimum)
        if minimum<table_margin:return False,dict(reason='moving_right_body_support_plane',link=name,table_gap_m=minimum)
        if box is not None:
            lo=v.min(0);hi=v.max(0);half=np.array([.20,.16]);overlap=np.all(hi[:2]>box[:2]-half)&np.all(lo[:2]<box[:2]+half);gap=float(lo[2]-box[2]-.02)
            if overlap:
                box_gap=min(box_gap,gap)
                if gap<0:return False,dict(reason='conservative_box_envelope',link=name,vertical_gap_m=gap)
    return True,dict(reason='sampled_nominal_clear',table_gap_m=table,box_vertical_gap_m=None if not np.isfinite(box_gap) else box_gap)


def segment(geometry,layout,a,b,table_z,box):
    count=max(3,int(np.ceil(np.max(abs(b-a))/.025))+1);minimum=float('inf')
    for u in np.linspace(0,1,count):
        good,report=clear(geometry,layout,a+u*(b-a),table_z,box)
        if not good:return False,dict(report,fraction=float(u),samples=count)
        minimum=min(minimum,report['table_gap_m'])
    return True,dict(samples=count,minimum_table_gap_m=minimum)


def drop_clear(geometry,layout,q,center,box,radius):
    poses=geometry.poses(dict(zip(layout.names,map(float,q))));obstacles=[]
    for i,name in enumerate(geometry.names):
        P=poses[name];obstacles.append((name,fcl.CollisionObject(geometry.models[i],fcl.Transform(P[:3,:3],P[:3,3]))))
    end=np.r_[center[:2],box[2]-.02];count=max(3,int(np.ceil(np.linalg.norm(end-center)/.003))+1)
    for u in np.linspace(0,1,count):
        ball=fcl.CollisionObject(fcl.Sphere(radius+.002),fcl.Transform(np.eye(3),center+u*(end-center)))
        for name,obj in obstacles:
            result=fcl.CollisionResult();fcl.collide(ball,obj,fcl.CollisionRequest(),result)
            if result.is_collision:return False,dict(link=name,fraction=float(u),samples=count)
    return True,dict(samples=count)


def alternate_plan(robot,geometry,layout,measured,center,box,grasp,remaining_ticks,seconds=25):
    start=np.asarray(measured,float);C=np.asarray(center,float);B=None if box is None else np.asarray(box,float);table=C[2]-grasp['radius_m'];begin=time.monotonic();records=[];arm=[layout.names.index(n) for n in layout.groups['right_arm']];hand=[layout.names.index(n) for n in layout.groups['right_hand']];local=np.array(grasp['center_local_m']);original=np.array(grasp['orientation']);startP=robot.pose(dict(zip(layout.names,start)))
    if B is None or not np.isfinite(C).all() or not np.isfinite(B).all():return None,dict(reason='missing_current_target_or_box',records=[])
    away=C[:2]-B[:2];palm_offset=(-original@local)[:2];base_yaw=float(np.arctan2(away[1],away[0])-np.arctan2(palm_offset[1],palm_offset[0]))
    for yaw in [base_yaw+x for x in [0.,np.pi/6,-np.pi/6,np.pi/3,-np.pi/3,np.pi/2,-np.pi/2,np.pi]]:
        if time.monotonic()-begin>seconds:break
        R=Rotation.from_euler('z',yaw).as_matrix()@original;commands=[];prev=start.copy();row=dict(yaw_rad=float(yaw),yaw_base_away_from_observed_box_rad=base_yaw,stages=[]);failed=False
        stages=[('entry_raise',startP[:3,3]+[0,0,.10],startP[:3,:3],None),('open_over_target',C+[0,0,.16]-R@local,R,'open_hand'),('approach',C-R@local,R,'open_hand'),('close',C-R@local,R,'closed_hand'),('trial_lift',C+[0,0,.06]-R@local,R,'closed_hand'),('transport_raise',C+[0,0,max(.18,B[2]-C[2]+.18)]-R@local,R,'closed_hand'),('transport',B+[0,0,.18]-R@local,R,'closed_hand'),('release',B+[0,0,.18]-R@local,R,'open_hand'),('withdraw',B+[0,0,.26]-R@local,R,'open_hand')]
        for name,xyz,orientation,hand_state in stages:
            q=prev.copy()
            if hand_state:
                for joint,value in grasp[hand_state].items():q[layout.names.index(joint)]=value
            options,fits=solutions(robot,layout,q,np.asarray(xyz),orientation);report=dict(name=name,fit_attempts=fits,path_attempts=[]);target=None
            for possible,fit in options:
                ticks=minimum_ticks(prev,possible,layout)
                if ticks+8>100:
                    report['path_attempts'].append(dict(fit=fit,path=dict(reason='phase_deadline_infeasible',minimum_policy_ticks=ticks,settling_reserve_ticks=8,phase_limit_ticks=100)));continue
                valid,path=segment(geometry,layout,prev,possible,table,B);report['path_attempts'].append(dict(fit=fit,path=path,minimum_policy_ticks=ticks))
                if not valid:continue
                if name=='release':
                    drop,witness=drop_clear(geometry,layout,possible,B+[0,0,.18],B,grasp['radius_m']);report['drop']=witness
                    if not drop:continue
                target=possible;break
            if target is None:report['reason']='finite_IK_search_missed' if not options else 'sampled_paths_rejected';failed=True
            row['stages'].append(report)
            if failed:break
            commands.append(dict(name=name,q=target.tolist()));prev=target
        records.append(row)
        if not failed:
            prev=start;cost=0
            for item in commands:
                q=np.array(item['q']);cost+=int(np.ceil(max(np.max(abs(q[arm]-prev[arm]))/.04,np.max(abs(q[hand]-prev[hand]))/.08)))+6;prev=q
            # Observation/holding windows and a bounded recovery reserve are real costs.
            cost+=60
            if cost>remaining_ticks:row['reason']='insufficient_remaining_ticks';continue
            return dict(waypoints=commands,orientation=R.tolist(),center=C.tolist(),box=B.tolist(),table_z_m=float(table),estimated_policy_ticks=cost),dict(reason='nominal_complete_segment',records=records,elapsed_s=time.monotonic()-begin,scope='current-point estimates, joint-linear25mrad samples, nominal finite tabletop/box and original M; seven IK seeds per stage; no dynamic holding or actual object response')
    return None,dict(reason='finite_search_no_admitted_route',records=records,elapsed_s=time.monotonic()-begin,search_timed_out=bool(time.monotonic()-begin>seconds),scope='finite search failure, not task infeasibility')


def plan(robot,geometry,layout,measured,center,box,grasp,remaining_ticks,seconds=25):
    from route_original import plan as original_plan
    begin=time.monotonic();primary,report=original_plan(robot,geometry,layout,measured,center,box,grasp,remaining_ticks,seconds=seconds);failures=[]
    if primary is not None:
        previous=np.asarray(measured,float)
        for stage in primary['waypoints']:
            goal=np.array(stage['q']);ticks=minimum_ticks(previous,goal,layout)
            if ticks+8>100:failures.append(dict(stage=stage['name'],minimum_ticks=ticks,settling_reserve_ticks=8,phase_limit_ticks=100))
            previous=goal
        if not failures:return primary,dict(report,phase_time_audit='original_route_retained',original_route_unchanged=True)
    available=seconds-(time.monotonic()-begin)
    if available<=0:return None,dict(reason='finite_search_budget_exhausted',original_report=report,phase_time_failures=failures,elapsed_s=time.monotonic()-begin)
    route,alternative=alternate_plan(robot,geometry,layout,measured,center,box,grasp,remaining_ticks,seconds=available)
    return route,dict(alternative,original_report=report,phase_time_failures=failures,original_route_unchanged=False,total_elapsed_s=time.monotonic()-begin)
