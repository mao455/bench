"""Compare legal RGB goal hypotheses before committing an approach or identity."""
import time,numpy as np
from golf_vision import circles
from stereo_surface import StereoSurface,ORIGIN,ROT,F as SF
from vision import base,world,F
class GoalSet:
    def __init__(self,policy):self.policy=policy;self.surface=StereoSurface();self.selected=None;self.last_report={}
    def observe(self,obs,q,B,previous):
        start=time.monotonic();self.surface.detect(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'])
        if self.surface.last_surface is None:self.last_report=dict(condition='boundary_uncertain',reason='stereo support unavailable');return None
        pts,valid,height,hsv,plane=self.surface.last_surface;p=self.policy;g=p.routes.geometry;poses=g.poses(q);camera=base([0,0,1.8]);radius=float(p.prior['physical_radius_prior_m']);proposals=[];rejected={};raw=circles(obs.rgb['cam_overhead'])
        def reject(key):rejected[key]=rejected.get(key,0)+1
        def occluded(C):
            direction=C-camera
            for k,name in enumerate(g.names):
                T=poses[name];o=T[:3,:3].T@(camera-T[:3,3]);d=T[:3,:3].T@direction;lo=g.centers[k]-g.half[k];hi=g.centers[k]+g.half[k];safe=np.where(abs(d)>1e-9,d,1e-9);a=(lo-o)/safe;b=(hi-o)/safe;enter=max(0.,float(np.max(np.minimum(a,b))));leave=min(1.,float(np.min(np.maximum(a,b))))
                if enter<leave and enter<1-.025/max(np.linalg.norm(direction),1e-6):return True
            return False
        for pixel,ray,alpha,fill in raw:
            u,v,rp=pixel;den=ray[2]-plane[0]*ray[0]-plane[1]*ray[1]
            if abs(den)<.1:continue
            distance=(plane[2]+radius-1.8)/den
            if not .3<distance<1.6:continue
            W=np.array([0.,0.,1.8])+distance*ray;C=base(W);size=rp*distance/F
            if not .014<size<.030:reject('size');continue
            if np.linalg.norm(C)>1.1:reject('workspace');continue
            if B is not None and np.linalg.norm(C[:2]-B[:2])<.20:reject('already_in_container_or_rim');continue
            if occluded(C):reject('robot_ray_occlusion');continue
            pc=ROT.T@(W-ORIGIN);uv=pc[:2]/pc[2]*SF+[320,240];r=SF*radius/pc[2];x,y=uv;pad=max(3,int(np.ceil(r+2)));x0=max(0,int(x)-pad);x1=min(640,int(x)+pad+1);y0=max(0,int(y)-pad);y1=min(480,int(y)+pad+1)
            if x1<=x0 or y1<=y0:continue
            yy,xx=np.ogrid[y0:y1,x0:x1];mask=((xx-x)**2+(yy-y)**2<(r+1.5)**2)&valid[y0:y1,x0:x1];hh=height[y0:y1,x0:x1][mask]
            if len(hh)<6:reject('stereo_missing');continue
            upper=float(np.percentile(hh,75));median=float(np.median(hh))
            tracked=self.selected is not None and np.linalg.norm(C-self.selected)<.025
            if (upper<.008 or median>.12) and not tracked:reject('not_raised_small_object');continue
            move=0 if previous is None else np.linalg.norm(C-previous)
            score=abs(size-radius)+.03*(1-fill)+.15*move+.1*abs(upper-radius)
            proposals.append(dict(center=C,radius=radius,pixel=pixel,fill=fill,source='unpruned_RGB_goal_set_with_stereo_support_and_robot_visibility',uncertainty=.025,score=score,stereo_height_m=upper))
        proposals.sort(key=lambda x:x['score']);report=dict(condition='current_method_conditions_not_met',image_proposals=len(raw),physically_consistent=len(proposals),rejected=rejected,examined_routes=[],source='current RGB and measured q only',elapsed_s=0.)
        selected=None
        if self.selected is not None:
            near=[c for c in proposals if np.linalg.norm(c['center']-self.selected)<.06]
            if near:selected=min(near,key=lambda x:np.linalg.norm(x['center']-self.selected));report['identity']='fresh consistent reobservation'
        if selected is None and self.selected is not None:
            report.update(condition='boundary_uncertain',reason='selected identity absent; no evidence to replace it with a distant feasible goal',retained_identity=self.selected.tolist(),elapsed_s=time.monotonic()-start);self.last_report=report;return None
        if selected is None:
            arm=p.layout.groups['right_arm'];ai=[p.layout.names.index(n) for n in arm]
            for c in proposals:
                if time.monotonic()-start>20:report['search_truncated_by_wall_budget']=True;break
                if B is None:break
                route,check=p.routes.plan(q,arm,p.layout.lower[ai]+1e-5,p.layout.upper[ai]-1e-5,c['center'],B,p.prior,seconds=2.)
                report['examined_routes'].append(dict(center=c['center'].tolist(),route_found=route is not None,checked=len(check['candidates'])))
                if route is not None:selected=c;report['selected_route_cost_rad']=route['cost_rad'];break
        if selected is not None:self.selected=selected['center'].copy();report.update(condition='conditions_met',selected=selected['center'].tolist(),prediction='physically consistent fresh goal and a found route still require measured closure, lift and retained delivery')
        report['elapsed_s']=time.monotonic()-start;self.last_report=report;return selected
