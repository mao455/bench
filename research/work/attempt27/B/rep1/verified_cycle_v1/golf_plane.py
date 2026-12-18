"""Plane-conditioned sphere history observed before the hand occludes the scene."""
import numpy as np
from stereo_surface import StereoSurface
from golf_vision import circles
from golf_memory import SphereMemory
from vision import base,F
class PlaneGolf:
    def __init__(self):self.surface=StereoSurface();self.memory=SphereMemory();self.tick=None;self.plane=None
    def update(self,tick,rgb,anchor):
        if self.tick is not None and 0<=tick-self.tick<5:return self.memory.select(tick,anchor)
        self.tick=tick;self.surface.detect(rgb['cam_stereo_left'],rgb['cam_stereo_right']);candidates=[]
        self.plane=None if self.surface.last_surface is None else self.surface.last_surface[-1].copy()
        if self.plane is not None:
            plane=self.plane;origin=np.array([0.,0.,1.8])
            for pix,_,alpha,fill in circles(rgb['cam_overhead']):
                u,v,r=pix;ray=np.array([(u-320)/F,-(v-240)/F,-1.]);ray/=np.linalg.norm(ray);div=ray[2]-plane[0]*ray[0]-plane[1]*ray[1]
                if abs(div)<.1:continue
                depth=(plane[2]+.021-origin[2]+plane[0]*origin[0]+plane[1]*origin[1])/div
                if not .1<depth<2:continue
                C=base(origin+depth*ray);size=r*depth/F
                if not .014<size<.030 or np.linalg.norm(C)>1.10:continue
                if any(np.linalg.norm(C-np.asarray(x['center']))<.012 for x in candidates):continue
                candidates.append(dict(center=C.tolist(),pixel=pix,radius_m=size,fill=fill))
        return self.memory.update(tick,candidates,anchor)
