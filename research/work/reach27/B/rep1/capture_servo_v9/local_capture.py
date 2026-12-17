"""Local RGB sphere correction conditioned on the current learned grasp proposal."""
import numpy as np
from golf_vision import circles
from stereo_surface import StereoSurface,F as SF,ORIGIN,ROT
from vision import F,base
class LocalCapture:
    def __init__(self,policy):self.p=policy;self.surface=StereoSurface();self.previous=None;self.last_report={}
    def observe(self,obs,q,expected,radius):
        self.surface.detect(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'])
        if self.surface.last_surface is None:self.last_report=dict(condition='boundary_uncertain',reason='no current stereo support');return None
        _,valid,height,_,plane=self.surface.last_surface;out=[];p=self.p;g=p.routes.geometry;poses=g.poses(q);camera=base([0,0,1.8]);counts=dict(raw=0,near_proposal=0,unoccluded=0)
        for pix,ray,alpha,fill in circles(obs.rgb['cam_overhead']):
            counts['raw']+=1;u,v,rp=pix;den=ray[2]-plane[0]*ray[0]-plane[1]*ray[1]
            if abs(den)<.1:continue
            t=(plane[2]+radius-1.8)/den
            if not .3<t<1.6:continue
            W=np.array([0.,0.,1.8])+t*ray;C=base(W);size=rp*t/F;gap=float(np.linalg.norm(C-expected))
            if not .014<size<.030 or gap>.11:continue
            counts['near_proposal']+=1;direction=C-camera;hidden=False
            for k,name in enumerate(g.names):
                T=poses[name];o=T[:3,:3].T@(camera-T[:3,3]);d=T[:3,:3].T@direction;safe=np.where(abs(d)>1e-9,d,1e-9);a=(g.centers[k]-g.half[k]-o)/safe;b=(g.centers[k]+g.half[k]-o)/safe;enter=max(0.,float(np.max(np.minimum(a,b))));leave=min(1.,float(np.min(np.maximum(a,b))))
                if enter<leave and enter<1-.025/max(np.linalg.norm(direction),1e-6):hidden=True;break
            if hidden:continue
            counts['unoccluded']+=1;pc=ROT.T@(W-ORIGIN);uv=pc[:2]/pc[2]*SF+[320,240];rr=SF*radius/pc[2];x,y=uv;pad=max(3,int(rr+2));x0=max(0,int(x)-pad);x1=min(640,int(x)+pad+1);y0=max(0,int(y)-pad);y1=min(480,int(y)+pad+1)
            if x1<=x0 or y1<=y0:continue
            yy,xx=np.ogrid[y0:y1,x0:x1];mask=((xx-x)**2+(yy-y)**2<(rr+1.5)**2)&valid[y0:y1,x0:x1];hh=height[y0:y1,x0:x1][mask]
            if len(hh)<6:continue
            raised=float(np.percentile(hh,75))
            if not .005<raised<.10:continue
            move=0 if self.previous is None else np.linalg.norm(C-self.previous)
            if move>.06:continue
            score=.3*gap+abs(size-radius)+.02*(1-fill)+.15*move;out.append((score,C,pix,gap,raised))
        self.last_report=dict(condition='current_method_conditions_not_met',counts=counts,consistent_candidates=len(out),prediction='near-proposal sphere geometry may correct capture; observed lift and final retained delivery still required')
        if not out:return None
        _,C,pix,gap,raised=min(out,key=lambda x:x[0]);self.previous=C.copy();self.last_report.update(condition='conditions_met',center=C.tolist(),pixel=pix,proposal_gap_m=gap,stereo_height_m=raised);return C
