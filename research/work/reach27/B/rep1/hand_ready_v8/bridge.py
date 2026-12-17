"""Empty-hand bridge through nominal self and container clearance before ACT ownership."""
import numpy as np,fcl,time
class Bridge:
    def __init__(self,routes,layout,B,prior):
        self.routes=routes;self.g=routes.geometry;self.layout=layout;self.prior=prior;B=np.asarray(B);h=prior['box_proxy_half_xy_m'];low=B[2]-prior['box_proxy_depth_m'];high=B[2]+prior['box_proxy_top_margin_m'];self.lo=np.r_[B[:2]-h,low];self.hi=np.r_[B[:2]+h,high]
        self.box=fcl.CollisionObject(fcl.Box(2*h,2*h,high-low),fcl.Transform(np.eye(3),np.r_[B[:2],(high+low)/2]))
    def clear(self,qvector):
        q=dict(zip(self.layout.names,map(float,qvector)));res=self.g.check(q)
        if res['intersections']:return False,dict(kind='self',pairs=res['intersections'])
        poses=self.g.poses(q);Ts=np.array([poses[n] for n in self.g.names]);R=Ts[:,:3,:3];t=Ts[:,:3,3];C=np.einsum('nij,nj->ni',R,self.g.centers)+t;H=np.einsum('nij,nj->ni',abs(R),self.g.half);lo=C-H;hi=C+H
        indices=np.flatnonzero(np.all(hi>=self.lo,axis=1)&np.all(lo<=self.hi,axis=1))
        for i in indices:
            ob=fcl.CollisionObject(self.g.models[i],fcl.Transform(R[i],t[i]));r=fcl.CollisionResult();fcl.collide(ob,self.box,fcl.CollisionRequest(),r)
            if r.is_collision:return False,dict(kind='nominal_box_envelope',link=self.g.names[i])
        return True,None
    def segment(self,a,b):
        count=max(2,int(np.ceil(np.max(abs(b-a))/.03))+1)
        for x in np.linspace(0,1,count):
            ok,reason=self.clear(a+x*(b-a))
            if not ok:return False,dict(fraction=float(x),reason=reason)
        return True,None
    def plan(self,start):
        begin=time.monotonic();start=np.asarray(start,dtype=float);names=self.layout.names;target=self.layout.initial_target.astype(float).copy()
        for n,v in dict(self.prior['arms'],**self.prior.get('hands',{})).items():target[names.index(n)]=v
        arm=self.layout.groups['right_arm'];ai=[names.index(n) for n in arm];lo=self.layout.lower[ai]+1e-5;hi=self.layout.upper[ai]-1e-5
        q=dict(zip(names,start));pref=self.routes.robot.pose(dict(zip(names,target)));P=self.routes.robot.pose(q);records=[];solutions=[]
        for raise_target in (0.,.08,.16):
            end=target.copy()
            if raise_target:
                x=self.routes.solve(dict(zip(names,end)),arm,end[ai],pref[:3,3]+[0,0,raise_target],pref[:3,:3],lo,hi)
                if x is None:records.append(dict(target_raise_m=raise_target,reason='target IK no solution found'));continue
                end[ai]=x
            ok,reason=self.segment(start,end);records.append(dict(target_raise_m=raise_target,route='direct_synchronized',valid=ok,reason=reason))
            if ok:solutions.append(([end],raise_target,'direct_synchronized'));break
            for lift in (.10,.18):
                high=start.copy();x=self.routes.solve(q,arm,start[ai],P[:3,3]+[0,0,lift],P[:3,:3],lo,hi)
                if x is None:continue
                high[ai]=x;aligned=high.copy();x=self.routes.solve(dict(zip(names,high)),arm,end[ai],P[:3,3]+[0,0,lift],pref[:3,:3],lo,hi)
                if x is None:continue
                aligned[ai]=x;chain=[high,aligned,end];valid=True;reason=None
                for a,b in zip([start]+chain,chain):
                    valid,reason=self.segment(a,b)
                    if not valid:break
                records.append(dict(target_raise_m=raise_target,route='lift_rotate_transfer',lift_m=lift,valid=valid,reason=reason))
                if valid:solutions.append((chain,raise_target,'lift_rotate_transfer'));break
            if solutions:break
        if not solutions:return None,dict(success=False,search=records,elapsed_s=time.monotonic()-begin,scope='finite nominal routes; no physical impossibility claim')
        chain,height,kind=solutions[0]
        return chain,dict(success=True,route=kind,target_raise_m=height,search=records,waypoints=[q.tolist() for q in chain],elapsed_s=time.monotonic()-begin,scope='nominal geometry; real tracking and box response still require measurement')
