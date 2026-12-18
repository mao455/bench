"""Plane-conditioned overhead golf hypotheses using current RGB only."""
import numpy as np
from stereo_surface import StereoSurface
from golf_vision import circles
from vision import base,F
class PlaneGolf:
    def __init__(self):self.surface=StereoSurface();self.samples=[];self.latest=None;self.tick=None;self.plane=None
    def update(self,tick,rgb,anchor):
        if self.tick is not None and tick-self.tick<5:return self.latest if self.tick is not None and tick-self.tick<=4 else None
        if self.tick is not None and tick-self.tick>5:self.samples=[]
        self.tick=tick;self.surface.detect(rgb['cam_stereo_left'],rgb['cam_stereo_right']);self.latest=None
        if self.surface.last_surface is None:self.samples=[];self.plane=None;return None
        plane=self.surface.last_surface[-1];self.plane=plane.copy();origin=np.array([0.,0.,1.8]);candidates=[]
        for pix,_,alpha,fill in circles(rgb['cam_overhead']):
            u,v,r=pix;ray=np.array([(u-320)/F,-(v-240)/F,-1.]);ray/=np.linalg.norm(ray);div=ray[2]-plane[0]*ray[0]-plane[1]*ray[1]
            if abs(div)<.1:continue
            depth=(plane[2]+.021-origin[2]+plane[0]*origin[0]+plane[1]*origin[1])/div
            if not .1<depth<2:continue
            C=base(origin+depth*ray);size=r*depth/F;move=float(np.linalg.norm(C-anchor))
            if not .014<size<.030 or move>.15 or np.linalg.norm(C)>1.10:continue
            score=abs(size-.021)+.1*move-.004*fill;candidates.append((score,C,pix,size))
        if not candidates:self.samples=[];return None
        _,C,pix,size=min(candidates,key=lambda x:x[0]);self.samples.append(C);self.samples=self.samples[-3:]
        if len(self.samples)<3:return None
        spread=float(np.max(np.linalg.norm(np.array(self.samples)-np.median(self.samples,axis=0),axis=1)))
        if spread>.015:return None
        self.latest=dict(center=C.copy(),pixel=pix,radius_m=size,spread_m=spread,observed_tick=tick,source='overhead circle plus independently observed stereo support plane');return self.latest
