"""Finite bimanual soccer route from fresh supported RGB estimates and measured joints."""
import time
import cv2
import numpy as np
from scipy.spatial.transform import Rotation
from joint_equivalents import minimum_ticks
from mesh_arm_route import segment, fit_local, drop_clear
from vision import base, F
from soccer_silhouette import in_hands, supported_reference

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
    yaw=Rotation.from_euler('z',120 if left else 65.37,degrees=True).as_matrix()
    tilt=Rotation.from_euler('y',30+10*u if left else 34.05,degrees=True).as_matrix()
    pose=yaw@np.diag([-1,1,-1] if left else [1,-1,-1])@tilt
    return pose if left else pose@Rotation.from_euler('x',-22.78,degrees=True).as_matrix()


def solve_arm(p,q,side,points):
    indices=[p.layout.names.index(n) for n in p.layout.groups[side+'_arm']]
    seeds=[q.copy()]
    if side=='right':
        # Search the elbow branch that leaves the stereo rig clear above the ball.
        outer=q.copy()
        outer[indices]=[2.,-.8,1.,-1.,5.,-1.]
        seeds.insert(0,outer)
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
    if side=='left':
        candidates.sort(key=lambda v:np.max(abs(v-q)))
    for start in candidates:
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
    # Reserve descent tracking error above the separate support-plane guard.
    points=[(C+[0.,0.,h],0.) for h in (.005,.06,.13,.19,.23)]
    points.extend(((1-u)*top+u*goal,u) for u in np.linspace(.1,1.,10))
    paths=[solve_arm(p,q,side,points) for side in SIDES]
    if any(x is None for x in paths):return None,dict(reason='paired_branch_unavailable')
    path=paths[0]+paths[1]-q
    opened=path[-1]
    bend=.215+(.075-ball[3])/.155
    # Keep the existing small-radius command while increasing opposition
    # for large apparent silhouettes. Check the resulting full route below.
    bend=max(.205,bend)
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


class Carry:
    """A checked approach, a short trial and a load-gated two-arm carry."""
    def __init__(self,p,route,ball,obstacle,table,box,reference):
        self.reference=reference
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
        box_delta=None if p.B is None else float(np.linalg.norm(p.B-self.box))
        table_delta=None if cal is None else float(abs(cal['plane_corrected'][2]-.75-self.table))
        valid=bool(environment and tick-self.last_inside<=10 and box_delta is not None
                   and box_delta<.02 and table_delta is not None and table_delta<.01)
        if not valid and self.releasing:self.stop('third_release_environment_changed')
        named=dict(zip(p.layout.names,measured))
        palms=[p.robot.pose(named,side+'_palm_link') for side in SIDES]
        estimated=[M[:3,:3]@LOCAL+M[:3,3] for M in palms]
        grasp=np.mean(estimated,axis=0)
        response=[]
        for side in SIDES:
            fingers=[[p.layout.names.index(f'{side}_finger{f}_joint{j}') for j in (1,2,3,4)] for f in (2,3,4,5)]
            response.append(int(np.sum(np.linalg.norm((last-measured)[fingers],axis=1)>.003)))
        centers=None
        if valid and not self.releasing:
            if stage in ('close','trial','carry','release'):
                centers=in_hands(obs.rgb,cal,grasp,self.ball[3],self.reference)
            elif stage=='descend':
                position=in_hands(obs.rgb,cal,self.ball[:3],self.ball[3],self.reference)
                if position is not None and np.linalg.norm(position[0]-self.ball[:3])<.016:
                    self.last_seen=tick
                valid=tick-self.last_seen<=4
        if centers is None or (self.tracks and self.tracks[-1][0]!=tick-1):
            self.tracks=[]
        if centers is not None:
            centers=np.asarray(centers)
            self.tracks=(self.tracks+[(tick,centers,grasp)])[-3:]
        # Both the support-referenced and uncorrected centers must move with the hands.
        stable=len(self.tracks)==3 and all(
            np.max(np.linalg.norm(x-g-centers+grasp,axis=1))<.016 for _,x,g in self.tracks)
        loaded=False
        if stage in ('trial','carry','release') and not self.releasing:
            if self.origin is None:self.stop('unverified_closure')
            elif stable and min(response)>=1 and np.linalg.norm(estimated[0]-estimated[1])<.025:
                base_ball,base_grasp=self.origin
                displacement=centers-base_ball
                motion=grasp-base_grasp
                relative=np.linalg.norm(displacement-motion,axis=1)
                loaded=bool(min(displacement[:,2])>=.03 and motion[2]>=.035 and max(relative)<.022)
                if stage=='trial' and loaded:self.acquired=True
        if stage=='carry':valid=valid and self.acquired and loaded
        if stage=='release' and not self.releasing:
            valid=valid and inside and self.acquired and loaded
            if valid:
                valid=all(np.linalg.norm(center[:2]-p.B[:2])<.035 and
                          center[2]>p.B[2]+self.ball[3]+.025 and
                          drop_clear(p.routes.geometry,p.layout,goal,center,p.B,self.ball[3]+.004)[0]
                          for center in centers)
                if valid:self.releasing=True
        if stage=='close' and not self.tracks:valid=False
        self.uncertain=0 if valid else self.uncertain+1
        if self.uncertain>10:self.stop('third_evidence_expired')
        p.event('third_control',stage=stage,node=self.index,age=self.age,valid=bool(valid),
                second_inside=bool(inside),environment_valid=bool(environment),
                box_delta_m=box_delta,table_delta_m=table_delta,
                second_age=tick-self.last_inside,soccer_age=tick-self.last_seen,
                observed=None if centers is None else centers[0].tolist(),
                raw_center=None if centers is None else centers[1].tolist(),expected=grasp.tolist(),
                responses=response,held=loaded,release=self.releasing,reason=self.reason)
        if self.finished or not valid:
            self.settled=0
            return None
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
            if stage=='close':self.origin=(centers.copy(),grasp.copy())
            if self.index==len(self.route)-1:self.stop('third_release_unconfirmed')
            else:self.index+=1
            self.age=self.settled=0
        return proposal
