"""Finite bimanual soccer route from fresh supported RGB estimates and measured joints."""
import time
import cv2
import numpy as np
from scipy.spatial.transform import Rotation
from joint_equivalents import minimum_ticks
from mesh_arm_route import segment, fit_local, drop_clear
from vision import base, F

LOCAL=np.array([.092,0.,.195])
SIDES=('left','right')


def tennis(rgb,cal):
    hsv=cv2.cvtColor(rgb['cam_overhead'],cv2.COLOR_RGB2HSV)
    mask=cv2.inRange(hsv,(25,90,85),(65,255,255))
    out=[]
    for v in cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
        (u,y),r=cv2.minEnclosingCircle(v)
        if 11<r<22 and cv2.contourArea(v)>.55*np.pi*r*r:
            scale=(1.8-cal['plane_corrected'][2])/(F+r)
            out.append(np.r_[base([(u-320)*scale,(240-y)*scale,1.8-scale*F]),r*scale])
    return out[0] if len(out)==1 else None


def hand(layout,q,bend):
    out=q.copy()
    for side in SIDES:
        for f in range(1,6):
            for j in range(1,5):
                i=layout.names.index(f'{side}_finger{f}_joint{j}')
                out[i]=(.16 if j==1 else 0.) if f==1 else (0. if j==2 else bend)
    return out


def orientation(side,u):
    left=side=='left'
    yaw=Rotation.from_euler('z',120 if left else 95,degrees=True).as_matrix()
    tilt=Rotation.from_euler('y',30+10*u if left else 30,degrees=True).as_matrix()
    return yaw@np.diag([-1,1,-1] if left else [1,-1,-1])@tilt


def solve_arm(p,q,side,points):
    indices=[p.layout.names.index(n) for n in p.layout.groups[side+'_arm']]
    seeds=[q.copy()]
    for sign in (-1,1):
        for elbow in (1,-1):
            a=q.copy()
            a[indices[:5]]+=[sign*.4,-elbow,elbow*1.7-a[indices[2]],-.6*elbow,sign*1.4-a[indices[4]]]
            seeds.append(a)
    candidates=[]
    for seed in seeds:
        R=orientation(side,0)
        start,_=fit_local(p.robot,p.layout,seed,q,points[0][0]-R@LOCAL,R,side)
        if start is None or any(np.max(abs(v-start))<.01 for v in candidates):continue
        candidates.append(start)
    for start in sorted(candidates,key=lambda v:np.max(abs(v-q))):
        path=[start]
        for target,u in points[1:]:
            R=orientation(side,u)
            x,_=fit_local(p.robot,p.layout,path[-1],q,target-R@LOCAL,R,side)
            if x is None or np.max(abs(x-path[-1]))>.7:break
            path.append(x)
        else:return np.asarray(path)
    return None


def plan(p,measured,ball,obstacle,table,box,remaining,deadline):
    if obstacle is None or not .069<=ball[3]<=.080:
        return None,dict(reason='uncertain_size_or_obstacle')
    layout=p.layout
    geom=p.routes.geometry
    q=hand(layout,measured,0.)
    C=ball[:3]
    top=C+[0.,0.,.23]
    goal=box+[0.,.015,.138]
    points=[(C+[0.,0.,h],0.) for h in (0.,.06,.13,.19,.23)]
    points.extend(((1-u)*top+u*goal,u) for u in np.linspace(.1,1.,10))
    paths=[solve_arm(p,q,side,points) for side in SIDES]
    if any(x is None for x in paths):return None,dict(reason='paired_branch_unavailable')
    path=paths[0]+paths[1]-q
    opened=path[-1]
    bend=.215+(.075-ball[3])/.155
    if not drop_clear(geom,layout,opened,goal,box,ball[3]+.004)[0]:
        return None,dict(reason='drop_clearance')
    entry=path[4]
    steps=minimum_ticks(q,entry,layout)
    left=[layout.names.index(n) for n in layout.groups['left_arm']]
    right=[layout.names.index(n) for n in layout.groups['right_arm']]
    fail={}
    for delay in (-12,12,-6):
        early,late=(left,right) if delay<0 else (right,left)
        delta=entry-q
        lead=q.copy()
        lead[early]+=delta[early]*abs(delay)/steps
        follow=entry.copy()
        follow[late]-=delta[late]*abs(delay)/steps
        route=[('open',q),('reach',lead),('reach',follow),('reach',entry)]
        route.extend(('descend',x) for x in path[3::-1])
        route.append(('close',hand(layout,path[0],bend)))
        route.extend(('trial' if k==1 else 'carry',hand(layout,x,bend)) for k,x in enumerate(path[1:],1))
        route.append(('release',opened))
        previous=measured
        ticks=0
        for stage,target in route:
            if time.monotonic()>deadline:return None,dict(reason='planning_deadline')
            if np.any(target<layout.lower) or np.any(target>layout.upper):
                return None,dict(reason='joint_bounds')
            valid,check=segment(geom,layout,previous,target,table,box+[0.,0.,.01],
                    obstacle[:3],obstacle[3]+.012,both=True)
            if valid and stage in ('open','reach','descend'):
                valid,check=segment(geom,layout,previous,target,table,box+[0.,0.,.01],
                        C,ball[3]+.012,both=True)
            if not valid:
                fail=dict(reason='paired_path_rejected',stage=stage,detail=check)
                break
            ticks+=minimum_ticks(previous,target,layout)*(2 if stage in ('descend','trial','carry') else 1)+3
            previous=target
        else:
            if ticks+30>remaining:return None,dict(reason='remaining_time',ticks=ticks)
            return route,dict(reason='checked_pair',delay=delay,ticks=ticks,bend=bend)
    return None,fail


def in_hands(rgb,cal,expected,radius):
    """Intersect current rays. No support plane or assumed hand height in the fit."""
    from next_ball import large_ball, ROT, ORIGIN, effective_translation, SF
    top,left,right=[large_ball(rgb['cam_'+n],n=='overhead') for n in ('overhead','stereo_left','stereo_right')]
    reg=cal['pooled']
    R=np.asarray(reg['rotation'])
    origin=R@ORIGIN+effective_translation(reg,ORIGIN)
    optical=R@ROT
    out=[]
    for a in top:
        for b in left:
            for c in right:
                if abs(b[1]-c[1])>3 or abs(b[2]-c[2])>4 or not 15<b[0]-c[0]<90:continue
                rays=[np.r_[a[0]-320,240-a[1],-F],
                      optical@np.r_[b[0]-320,b[1]-240,SF],
                      optical@np.r_[c[0]-320,c[1]-240,SF]]
                eyes=np.array([[0,0,1.8],origin,origin+.12*optical[:,0]])
                mats=[np.eye(3)-np.outer(d,d)/(d@d) for d in rays]
                if np.linalg.cond(sum(mats))>100:continue
                center=np.linalg.solve(sum(mats),sum(m@v for m,v in zip(mats,eyes)))
                if max(np.linalg.norm(m@(center-v)) for m,v in zip(mats,eyes))>.012:continue
                depths=[1.8-center[2],optical[:,2]@(center-origin)]
                if min(depths)<=.1:continue
                sizes=[a[2]*depths[0]/F,b[2]*depths[1]/SF,c[2]*depths[1]/SF]
                if max(abs(y-radius) for y in sizes)>.014:continue
                if np.linalg.norm(base(center)-expected)<.035:out.append(base(center))
    return out[0] if len(out)==1 else None


class Carry:
    """A checked approach, a short trial and a load-gated two-arm carry."""
    def __init__(self,p,route,ball,obstacle,table,box):
        self.route=route
        self.ball=ball
        self.obstacle=obstacle
        self.table=table
        self.box=box.copy()
        self.index=self.age=self.uncertain=self.settled=0
        self.origin=None
        self.tracks=[]
        self.acquired=False
        self.releasing=False
        self.finished=False
        self.reason=None
        self.arms=[p.layout.names.index(n) for side in SIDES for n in p.layout.groups[side+'_arm']]
        self.hands=[p.layout.names.index(n) for side in SIDES for n in p.layout.groups[side+'_hand']]
        self.last_inside=p.t-1
        self.last_seen=p.t-1

    def stop(self,reason):
        self.reason=reason
        self.finished=True

    def step(self,p,obs,environment,inside):
        tick=p.t-1
        measured=np.asarray(obs.q,float)
        last=np.asarray(p.last_target,float)
        stage,goal=self.route[self.index]
        p.mode='third_'+stage
        self.age+=1
        if self.age>110 or tick>=1188:self.stop('third_stage_deadline')
        if inside:self.last_inside=tick
        cal=p.mesh_memory.calibration
        valid=bool(environment and tick-self.last_inside<=10 and np.linalg.norm(p.B-self.box)<.02
                   and abs(cal['plane_corrected'][2]-.75-self.table)<.01)
        if not valid and self.releasing:self.stop('third_release_environment_changed')
        named=dict(zip(p.layout.names,measured))
        palms=[p.robot.pose(named,side+'_palm_link') for side in SIDES]
        estimated=[M[:3,:3]@LOCAL+M[:3,3] for M in palms]
        grasp=np.mean(estimated,axis=0)
        response=[]
        for side in SIDES:
            fingers=[[p.layout.names.index(f'{side}_finger{f}_joint{j}') for j in (1,2,3,4)] for f in (2,3,4,5)]
            response.append(int(np.sum(np.linalg.norm((last-measured)[fingers],axis=1)>.003)))
        observe=stage in ('close','trial','carry','release')
        current=None
        if valid and not self.releasing:
            if observe:
                current=in_hands(obs.rgb,cal,grasp,self.ball[3])
            elif stage=='descend':
                from next_ball import soccer
                x=soccer(obs.rgb,cal)
                if x is not None and np.linalg.norm(x[:3]-self.ball[:3])<.016:self.last_seen=tick
                valid=tick-self.last_seen<=4
        if current is None or (self.tracks and self.tracks[-1][0]!=tick-1):
            self.tracks=[]
        if current is not None:
            self.tracks=(self.tracks+[(tick,current,grasp)])[-5:]
        stable=len(self.tracks)>=3 and all(np.linalg.norm(x-g-current+grasp)<.016 for _,x,g in self.tracks[-3:])
        loaded=False
        if stage in ('trial','carry','release') and not self.releasing:
            if self.origin is None:self.stop('unverified_closure')
            elif stable and min(response)>=1 and np.linalg.norm(estimated[0]-estimated[1])<.025:
                base_ball,base_grasp=self.origin
                rise=current[2]-base_ball[2]
                hand_rise=grasp[2]-base_grasp[2]
                relative=np.linalg.norm((current-grasp)-(base_ball-base_grasp))
                loaded=bool(rise>=.03 and hand_rise>=.035 and relative<.022)
                if stage=='trial' and loaded:self.acquired=True
        if stage=='carry':valid=valid and self.acquired and loaded
        if stage=='release' and not self.releasing:
            valid=valid and inside and self.acquired and loaded
            if valid:
                valid=(np.linalg.norm(current[:2]-p.B[:2])<.035 and
                       current[2]>p.B[2]+self.ball[3]+.025 and
                       drop_clear(p.routes.geometry,p.layout,goal,current,p.B,self.ball[3]+.004)[0])
                if valid:self.releasing=True
        if stage=='close' and not self.tracks:valid=False
        self.uncertain=0 if valid else self.uncertain+1
        if self.uncertain>10:self.stop('third_evidence_expired')
        p.event('third_control',stage=stage,node=self.index,age=self.age,valid=bool(valid),
                second_inside=bool(inside),environment_valid=bool(environment),
                second_age=tick-self.last_inside,soccer_age=tick-self.last_seen,
                observed=None if current is None else current.tolist(),expected=grasp.tolist(),
                responses=response,held=loaded,release=self.releasing,reason=self.reason)
        if self.finished or not valid:return None
        error=goal-last
        step=.02 if stage in ('descend','trial','carry') else .04
        ratio=max(1.,np.max(abs(error[self.arms]))/step,np.max(abs(error[self.hands]))/.06)
        proposal=last+error/ratio
        arm_error=float(np.max(abs(measured[self.arms]-goal[self.arms])))
        hand_error=float(np.max(abs(measured[self.hands]-goal[self.hands])))
        ready=ratio==1 and arm_error<.018 and hand_error<(.04 if stage=='close' else .09)
        if stage=='close':ready=ready and stable and min(response)>=1
        if stage=='trial':ready=ready and loaded
        self.settled=self.settled+1 if ready else 0
        if self.settled>=(3 if stage in ('close','trial','release') else 1):
            if stage=='close':self.origin=(current.copy(),grasp.copy())
            if self.index==len(self.route)-1:self.stop('third_release_unconfirmed')
            else:self.index+=1
            self.age=self.settled=0
        return proposal
