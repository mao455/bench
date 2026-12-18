"""Finite sphere-goal routes with a retreating partner arm; nominal evidence only."""
import numpy as np,fcl
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

def path_clear(g,names,a,b,box=None):
    count=max(3,int(np.ceil(np.max(abs(b-a))/.02))+1)
    for u in np.linspace(0,1,count):
        q=dict(zip(names,map(float,a+u*(b-a))));r=g.check(q)
        if r['intersections']:return False,dict(kind='self',pairs=r['intersections'])
        gap,pair=cross_hand_gap(g,q)
        if gap<.015:return False,dict(kind='cross_hand_margin',pair=pair,gap_m=gap)
        if box is not None:
            ps=g.poses(q)
            for n,(v,_) in zip(g.names,g.meshes):
                if not n.startswith('left_'):continue
                P=ps[n];vv=v@P[:3,:3].T+P[:3,3];lo=vv.min(0);hi=vv.max(0)
                overlap=np.all(hi[:2]>box[:2]-[.20,.16]) and np.all(lo[:2]<box[:2]+[.20,.16])
                if overlap and lo[2]<box[2]+.055:return False,dict(kind='estimated_box_clearance',link=n,minimum_z_m=float(lo[2]))
    return True,dict(samples=count)

def drop_clear(g,names,q,start,end,radius):
    ps=g.poses(dict(zip(names,map(float,q))));objects=[]
    for i,n in enumerate(g.names):
        if n.startswith('left_'):continue
        P=ps[n];objects.append((n,fcl.CollisionObject(g.models[i],fcl.Transform(P[:3,:3],P[:3,3]))))
    count=max(2,int(np.ceil(np.linalg.norm(end-start)/.005))+1);sphere=fcl.Sphere(radius+.0175)
    for u in np.linspace(0,1,count):
        obj=fcl.CollisionObject(sphere,fcl.Transform(np.eye(3),start+u*(end-start)))
        for name,other in objects:
            result=fcl.CollisionResult();fcl.collide(obj,other,fcl.CollisionRequest(num_max_contacts=1),result)
            if result.is_collision:return False,name
    return True,None

def plan(robot,g,layout,measured,last,local,box,radius,remaining,partner_joint_goal=None):
    names=layout.names;left=[names.index(n) for n in layout.groups['left_arm']];right=[names.index(n) for n in layout.groups['right_arm']];arms=left+right;start=np.asarray(measured,float).copy();template=np.asarray(last,float).copy();template[arms]=start[arms]
    def pose(q,link):return robot.pose(dict(zip(names,map(float,q))),link)
    R=pose(start,'right_palm_link');rp=R[:3,3]+[0,0,.18]
    def rr(x):
        q=template.copy();q[right]=x;P=pose(q,'right_palm_link');return np.r_[P[:3,3]-rp,.1*Rotation.from_matrix(R[:3,:3].T@P[:3,:3]).as_rotvec(),.0001*(x-start[right])]
    if partner_joint_goal is None:
        fit=least_squares(rr,start[right],bounds=(layout.lower[right]+1e-5,layout.upper[right]-1e-5),max_nfev=100);base=template.copy();base[right]=fit.x
        right_error=float(np.linalg.norm(pose(base,'right_palm_link')[:3,3]-rp))
    else:
        partner_joint_goal=np.asarray(partner_joint_goal,float)
        if partner_joint_goal.shape!=(len(right),) or not np.isfinite(partner_joint_goal).all() or np.any(partner_joint_goal<=layout.lower[right]) or np.any(partner_joint_goal>=layout.upper[right]):return None,dict(found=False,reason='invalid_previous_partner_goal')
        base=template.copy();base[right]=partner_joint_goal;right_error=0.

    if right_error>.008:return None,dict(found=False,reason='partner_retreat_not_found',right_endpoint_error_m=right_error)
    P=pose(start,'left_palm_link');C0=P[:3,3]+P[:3,:3]@local
    def sphere(q):
        P=pose(q,'left_palm_link');return P[:3,3]+P[:3,:3]@local
    def solve(seed,target):
        def residual(x):
            q=seed.copy();q[left]=x;return np.r_[sphere(q)-target,.0001*(x-seed[left])]
        f=least_squares(residual,seed[left],bounds=(layout.lower[left]+1e-5,layout.upper[left]-1e-5),max_nfev=100);q=seed.copy();q[left]=f.x;return q,float(np.linalg.norm(sphere(q)-target))
    attempts=[];offsets=[np.zeros(2)]+[.035*np.array([np.cos(a),np.sin(a)]) for a in np.arange(8)*np.pi/4]
    for height in (.08,.16,.24,.32,.40):
        for offset in offsets:
            goal=box+np.r_[offset,height];up=C0.copy();up[2]=max(up[2],goal[2]);qu,eu=solve(base,up);qe,ee=solve(qu,goal);valid=max(eu,ee)<.008;ok1,r1=path_clear(g,names,start,qu,box) if valid else (False,{});ok2,r2=path_clear(g,names,qu,qe,box) if valid and ok1 else (False,{});drop,link=drop_clear(g,names,qe,goal,np.r_[goal[:2],box[2]-.04],radius) if valid and ok2 else (False,None);ticks=int(np.ceil(max(np.linalg.norm(up-C0)/.012,np.max(abs(qu[arms]-start[arms]))/.04)+max(np.linalg.norm(goal-up)/.012,np.max(abs(qe[arms]-qu[arms]))/.04)))+46
            record=dict(height_m=height,offset_m=offset.tolist(),sphere_endpoint_error_m=max(eu,ee),raise_path=r1,transport_path=r2,drop_clear=drop,drop_blocking_link=link,estimated_ticks=ticks,remaining_ticks=int(remaining));attempts.append(record)
            if valid and ok1 and ok2 and drop and ticks<=remaining:return dict(waypoints=[qu,qe],sphere_goal=goal,box=box.copy(),local=local.copy()),dict(found=True,selected=record,searched=len(attempts),right_endpoint_error_m=right_error,orientation_constraint='none; current-held sphere center and minimum joint travel',finger_commands='retained; no partner opening',scope='sampled nominal geometry and execution-time estimate, actual observation still required')
    return None,dict(found=False,reason='finite_nominal_route_search_no_solution',searched=len(attempts),attempts=attempts)


def cross_hand_gap(g,q):
    ps=g.poses(q);items={}
    for i,n in enumerate(g.names):
        if not n.startswith(('right_finger','right_palm','left_finger','left_palm')):continue
        P=ps[n];v=g.meshes[i][0]@P[:3,:3].T+P[:3,3];items[i]=(v.min(0),v.max(0),P)
    best=float('inf');pair=None
    for i,j in g.pairs:
        if i not in items or j not in items or g.names[i].startswith('left_')==g.names[j].startswith('left_'):continue
        al,ah,A=items[i];bl,bh,B=items[j];lower=float(np.linalg.norm(np.maximum(np.maximum(al-bh,bl-ah),0)))
        if lower>=min(best,.015):continue
        a=fcl.CollisionObject(g.models[i],fcl.Transform(A[:3,:3],A[:3,3]));b=fcl.CollisionObject(g.models[j],fcl.Transform(B[:3,:3],B[:3,3]));distance=float(fcl.distance(a,b,fcl.DistanceRequest(),fcl.DistanceResult()))
        if distance<best:best=distance;pair=[g.names[i],g.names[j]]
    return best,pair

def release_allowed(center,goal,box,radius,hand_clear,still_ticks,drop_is_clear,arrived,transport_active):
    if center is None or goal is None or box is None:return False
    center=np.asarray(center);goal=np.asarray(goal);box=np.asarray(box)
    return bool(arrived and transport_active and np.linalg.norm(center-goal)<.015 and np.linalg.norm(center[:2]-box[:2])<.05 and center[2]>box[2]+radius+.025 and hand_clear and still_ticks>=3 and drop_is_clear)
