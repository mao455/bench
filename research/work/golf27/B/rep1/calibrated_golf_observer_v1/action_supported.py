"""Current ACT supplies only a search XY prior; current RGB support supplies height.

Only the supported two-view model is used; no unconstrained fallback source.
This is a search hypothesis, not proof of current possession or object identity.
"""
import numpy as np
from stereo_surface import StereoSurface,F as SF,ORIGIN,ROT
from vision import base,F,BASE_R,BASE_T
class Observer:
    def __init__(self):self.surface=StereoSurface()
    def locate(self,obs,circle_fn,anchor=None,radius=.021):
        self.surface.detect(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'])
        if self.surface.last_surface is None:return None
        world,valid,height,hsv,plane=self.surface.last_surface
        previous=None
        if anchor is not None:
            W=BASE_R@np.r_[np.asarray(anchor)[:2],0.]+BASE_T
            previous=np.r_[np.asarray(anchor)[:2],W[:2]@plane[:2]+plane[2]-BASE_T[2]+radius]
        top=[];left=[]
        def intersect(origin,ray):
            divisor=ray[2]-plane[0]*ray[0]-plane[1]*ray[1]
            if abs(divisor)<.1:return None
            t=(plane[2]+radius-origin[2]+plane[0]*origin[0]+plane[1]*origin[1])/divisor
            if not .1<t<2:return None
            return origin+ray*t,t
        for pix,_,alpha,fill in circle_fn(obs.rgb['cam_overhead']):
            u,v,r=pix;ray=np.array([(u-320)/F,-(v-240)/F,-1.]);ray/=np.linalg.norm(ray);hit=intersect(np.array([0.,0.,1.8]),ray)
            if hit is None:continue
            W,t=hit;size=r*t/F;C=base(W)
            if .014<size<.030 and np.linalg.norm(C)<1.10:top.append((C,pix,fill,size))
        for pix,_,alpha,fill in circle_fn(obs.rgb['cam_stereo_left']):
            u,v,r=pix;ray=np.array([(u-320)/SF,(v-240)/SF,1.]);ray/=np.linalg.norm(ray);hit=intersect(ORIGIN,ROT@ray)
            if hit is None:continue
            W,t=hit;size=r*t/SF;C=base(W)
            if not .014<size<.030 or np.linalg.norm(C)>1.10:continue
            x0=max(0,int(u-r));x1=min(640,int(u+r+1));y0=max(0,int(v-r));y1=min(480,int(v+r+1));yy,xx=np.ogrid[y0:y1,x0:x1];mask=((xx-u)**2+(yy-v)**2<(.65*r)**2)&valid[y0:y1,x0:x1];h=height[y0:y1,x0:x1][mask]
            if len(h)<6 or not .005<float(np.median(h))<.09:continue
            left.append((C,pix,fill,size,float(np.median(h))))
        pairs=[]
        for a in top:
            for b in left:
                gap=np.linalg.norm(a[0]-b[0]);C=(a[0]+b[0])/2;move=0 if previous is None else np.linalg.norm(C-previous)
                if gap>.035 or move>.15:continue
                score=gap+.1*move+abs(a[3]-radius)+abs(b[3]-radius)-.004*(a[2]+b[2]);pairs.append((score,C,a,b,gap))
        if not pairs:return None
        _,C,a,b,gap=min(pairs,key=lambda x:x[0]);return dict(center=C,radius=radius,ray_gap=float(gap),views=['overhead','stereo_left_support_plane'],pixels=[a[1],b[1]],uncertainty_m=.015+float(gap)/2,support_plane=plane.tolist(),measured_surface_above_support_m=b[4])
