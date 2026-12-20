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
        if not np.isfinite(fit.x).all() or not np.isfinite(error).all() or report['position_error_m']>.004 or report['orientation_error_rad']>.05:continue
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


def segment(geometry,layout,a,b,table_z,box,avoid_center=None,avoid_radius=0.):
    count=max(3,int(np.ceil(np.max(abs(b-a))/.025))+1);minimum=float('inf')
    for u in np.linspace(0,1,count):
        good,report=clear(geometry,layout,a+u*(b-a),table_z,box)
        if not good:return False,dict(report,fraction=float(u),samples=count)
        if avoid_center is not None:
            ball=fcl.CollisionObject(fcl.Sphere(avoid_radius),fcl.Transform(np.eye(3),np.asarray(avoid_center,float)))
            poses=geometry.poses(dict(zip(layout.names,map(float,a+u*(b-a)))))
            for i,name in enumerate(geometry.names):
                P=poses[name];obj=fcl.CollisionObject(geometry.models[i],fcl.Transform(P[:3,:3],P[:3,3]));result=fcl.CollisionResult();fcl.collide(ball,obj,fcl.CollisionRequest(),result)
                if result.is_collision:return False,dict(reason='coarse_target_clearance',link=name,fraction=float(u),radius_m=avoid_radius,samples=count)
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



def fit_local(robot,layout,seed,template,position,orientation):
    arm=[layout.names.index(n) for n in layout.groups['right_arm']]
    q=np.array(template,float);initial=np.asarray(seed)[arm];lo=layout.lower[arm]+.08;hi=layout.upper[arm]-.08
    def residual(x):
        q[arm]=x;P=robot.pose(dict(zip(layout.names,q)))
        return np.r_[P[:3,3]-position,.12*Rotation.from_matrix(orientation.T@P[:3,:3]).as_rotvec(),.0001*(x-initial)]
    result=least_squares(residual,np.clip(initial,lo+1e-7,hi-1e-7),bounds=(lo,hi),max_nfev=50)
    error=residual(result.x);q[arm]=result.x
    if not np.isfinite(result.x).all() or not np.isfinite(error).all() or np.linalg.norm(error[:3])>.0015 or np.linalg.norm(error[3:6])/.12>.015:return None,dict(reason='finite_local_IK_missed',position_error_m=float(np.linalg.norm(error[:3])),orientation_error_rad=float(np.linalg.norm(error[3:6])/.12))
    return q.copy(),dict(position_error_m=float(np.linalg.norm(error[:3])),orientation_error_rad=float(np.linalg.norm(error[3:6])/.12),nfev=int(result.nfev))


def connect(geometry,layout,a,b,table,box,deadline):
    """At most one geometric detour, retaining the 100-tick phase contract."""
    arm=[layout.names.index(n) for n in layout.groups['right_arm']]
    for fraction in (.5,.25,.75):
        for magnitude in (.2,.4,.6,.8):
            for index in arm:
                for sign in (-1,1):
                    if time.monotonic()>deadline:return None,dict(reason='finite_connection_budget_exhausted')
                    middle=a+fraction*(b-a);middle[index]+=sign*magnitude
                    if np.any(middle[arm]<layout.lower[arm]+.08) or np.any(middle[arm]>layout.upper[arm]-.08):continue
                    ticks=minimum_ticks(a,middle,layout)+minimum_ticks(middle,b,layout)+4
                    if ticks+8>100:continue
                    good,_=clear(geometry,layout,middle,table,box)
                    if not good:continue
                    first,fr=segment(geometry,layout,a,middle,table,box)
                    if not first:continue
                    second,sr=segment(geometry,layout,middle,b,table,box)
                    if second:return [middle.tolist(),b.tolist()],dict(reason='checked_two_edge_connection',minimum_policy_ticks=ticks,phase_limit_ticks=100,paths=[fr,sr])
    return None,dict(reason='finite_connection_search_missed')


def plan(robot,geometry,layout,measured,center,box,grasp,remaining_ticks,seconds=25):
    """Choose a feasible contact branch before connecting its approach and delivery.

    The hand is preshaped at the measured wrist, then the arm moves. Each
    candidate includes closure, a fixed trial lift, checked transport and release.
    Geometry ranks feasibility and travel; only visual comotion can accept holding.
    """
    begin=time.monotonic();start=np.asarray(measured,float);C=np.asarray(center,float)
    if box is None or not np.isfinite(C).all():return None,dict(reason='missing_current_target_or_box')
    B=np.asarray(box,float);table=float(C[2]-grasp['radius_m']);local=np.array(grasp['center_local_m']);original=np.array(grasp['orientation']);records=[]
    if not np.isfinite(B).all():return None,dict(reason='missing_current_box')
    def hand_target(q,state):
        q=q.copy()
        for joint,value in grasp[state].items():q[layout.names.index(joint)]=value
        return q
    def admitted(a,b):
        ticks=minimum_ticks(a,b,layout)
        if ticks+8>100:return False,dict(reason='phase_deadline_infeasible',minimum_policy_ticks=ticks,phase_limit_ticks=100)
        valid,report=segment(geometry,layout,a,b,table,B)
        return valid,dict(report,minimum_policy_ticks=ticks)
    shaped=hand_target(start,'open_hand');valid,check=admitted(start,shaped)
    if not valid:return None,dict(reason='measured_pose_preshape_rejected',path=check)
    away=C[:2]-B[:2];offset=(-original@local)[:2];base_yaw=float(np.arctan2(away[1],away[0])-np.arctan2(offset[1],offset[0]))
    angles=sorted(np.linspace(-np.pi,np.pi,32,endpoint=False),key=lambda y:abs(np.arctan2(np.sin(y-base_yaw),np.cos(y-base_yaw))))
    endpoints=[]
    for yaw in angles:
        if time.monotonic()-begin>seconds*.45:break
        R=Rotation.from_euler('z',yaw).as_matrix()@original
        options,fits=solutions(robot,layout,shaped,C-R@local,R);row=dict(yaw_rad=float(yaw),fit_count=len(fits),endpoint_options=len(options),rejections=[]);records.append(row)
        for q,fit in options:
            if minimum_ticks(shaped,q,layout)+8>100:continue
            good,why=clear(geometry,layout,q,table,B)
            if not good:
                if len(row['rejections'])<6:row['rejections'].append(why)
                continue
            closed=hand_target(q,'closed_hand');good,why=admitted(q,closed)
            if good:endpoints.append((minimum_ticks(shaped,q,layout),R,q,closed,row))
            elif len(row['rejections'])<6:row['rejections'].append(why)
    endpoints.sort(key=lambda x:x[0])
    for cost,R,capture,closed,row in endpoints:
        if time.monotonic()-begin>seconds:break
        row['connections']=[]
        above,fit=fit_local(robot,layout,capture,capture,C+[0,0,.16]-R@local,R)
        if above is None:row['reason']='backward_approach_IK_missed';continue
        checks=[admitted(shaped,above),admitted(above,capture)];entry_nodes=None
        if not checks[0][0] and checks[1][0] and checks[0][1].get('reason')=='conservative_box_envelope':
            entry_nodes,connection=connect(geometry,layout,shaped,above,table,B,begin+seconds)
            checks[0]=(entry_nodes is not None,connection)
        row['connections'].extend(report for _,report in checks)
        if not all(good for good,_ in checks):continue
        lift,fit=fit_local(robot,layout,closed,closed,C+[0,0,.06]-R@local,R)
        if lift is None:row['reason']='trial_lift_IK_missed';continue
        good,why=admitted(closed,lift);row['connections'].append(why)
        if not good:continue
        for rise in (.12,.16,.20):
            if time.monotonic()-begin>seconds:break
            raised,fit=fit_local(robot,layout,lift,lift,C+[0,0,rise]-R@local,R)
            if raised is None:continue
            good,why=admitted(lift,raised)
            if not good:continue
            for height in (.12,.16,.20):
                if time.monotonic()-begin>seconds:break
                transport,fit=fit_local(robot,layout,raised,raised,B+[0,0,height]-R@local,R)
                if transport is None:continue
                released=hand_target(transport,'open_hand')
                withdraw,fit=fit_local(robot,layout,released,released,B+[0,0,height+.06]-R@local,R)
                if withdraw is None:row['suffix_failure']='withdraw_IK';continue
                checks=[admitted(raised,transport),admitted(transport,released),admitted(released,withdraw)]
                if not all(good for good,_ in checks):row['suffix_failure']=[r for g,r in checks if not g];continue
                drop,witness=drop_clear(geometry,layout,released,B+[0,0,height],B,grasp['radius_m'])
                if not drop:continue
                commands=[('preshape',shaped),('open_over_target',above),('approach',capture),('close',closed),('trial_lift',lift),('transport_raise',raised),('transport',transport),('release',released),('withdraw',withdraw)]
                previous=start;total=60
                for name,q in commands:
                    if name=='open_over_target' and entry_nodes:
                        for node in entry_nodes:total+=minimum_ticks(previous,np.asarray(node),layout)+2;previous=np.asarray(node)
                        total+=8
                    else:total+=minimum_ticks(previous,q,layout)+8;previous=q
                if total>remaining_ticks:row['reason']='insufficient_remaining_ticks';continue
                quality=dict(status='unknown',hypothesis='multi_side_surfaces_can_support_and_limit_escape',
                    prediction='current_visual_lift_then_low_relative_slip_during_short_transport',
                    falsifier='executed_closure_followed_by_observable_empty_lift_or_slip',
                    force_certificate=False,required_observation='current_template_alignment_and_measured_following_then_load_witness')
                route=dict(travel_cost_policy_ticks=int(cost),grasp_quality=quality,entry_q=start.tolist(),
                    waypoints=[dict(name=name,q=q.tolist()) for name,q in commands],orientation=R.tolist(),
                    center=C.tolist(),box=B.tolist(),table_z_m=table,estimated_policy_ticks=total)
                if entry_nodes:route['waypoints'][1]['cartesian_nodes']=entry_nodes
                return route,dict(reason='nominal_complete_segment',records=records,elapsed_s=time.monotonic()-begin,ranking='minimum_ticks travel cost among hard-feasible endpoints; grasp quality unknown',travel_cost_policy_ticks=int(cost),grasp_quality=route['grasp_quality'],endpoint_candidates=len(endpoints),drop=witness,transport_checks=[r for _,r in checks])
    return None,dict(reason='finite_contact_first_search_no_admitted_route',records=records,endpoint_candidates=len(endpoints),elapsed_s=time.monotonic()-begin,search_timed_out=bool(time.monotonic()-begin>seconds))
