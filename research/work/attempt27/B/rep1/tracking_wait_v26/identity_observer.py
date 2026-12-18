"""Two causal histories; the original history remains action-identical in A."""
import hashlib,os
from pathlib import Path
import numpy as np
from golf_plane import PlaneGolf
from golf_memory import SphereMemory
from b2d.lab.choice27.identity_boundary import screen,comparison


def serial(d):
    if isinstance(d,dict):return {k:serial(v) for k,v in d.items()}
    if isinstance(d,(list,tuple)):return [serial(v) for v in d]
    if hasattr(d,'tolist'):return d.tolist()
    return d


class DualPlane:
    def __init__(self,policy,mode):
        self.p=policy;self.mode=mode;self.original=PlaneGolf();self.shape_memory=SphereMemory();self.current_tick=-1;self.q=None;self.sequence=0
    def context(self,obs,tick):self.q=np.asarray(obs.q).copy();self.current_tick=tick
    @property
    def memory(self):return self.shape_memory if self.mode=='shape' and self.current_tick>=400 else self.original.memory
    @property
    def plane(self):return self.original.plane
    @property
    def surface(self):return self.original.surface
    def update(self,tick,rgb,anchor):
        previous=self.original.tick;old=self.original.update(tick,rgb,anchor);updated=previous!=self.original.tick
        if updated:
            poses=self.p.routes.geometry.poses(dict(zip(self.p.layout.names,map(float,self.q))))
            candidates,decisions=screen(rgb['cam_overhead'],self.p.routes.geometry,poses,self.plane)
            new=self.shape_memory.update(tick,candidates,anchor)
            artifact=None;root=os.environ.get('B2D_AUDIT_DIR')
            if root:
                from PIL import Image
                artifact=f'choice27_identity_rgb_{os.getpid()}/{tick:06d}.png';path=Path(root)/artifact;path.parent.mkdir(exist_ok=True);Image.fromarray(rgb['cam_overhead']).save(path)
            self.p.event('choice27_identity_observation',sequence=self.sequence,input_cutoff_tick=tick,before_divergent_action=True,
                names=list(self.p.layout.names),q_measured=self.q.tolist(),support_plane=None if self.plane is None else self.plane.tolist(),anchor_m=np.asarray(anchor).tolist(),
                raw_RGB_sha256=hashlib.sha256(np.asarray(rgb['cam_overhead']).tobytes()).hexdigest(),raw_RGB_artifact=artifact,
                shape_candidates=candidates,proposal_decisions=decisions,old_history=serial(self.original.memory.tracks),shape_history=serial(self.shape_memory.tracks),
                old_selected=serial(old),shape_selected=serial(new),**comparison(old,new));self.sequence+=1
        else:new=self.shape_memory.select(tick,anchor)
        return new if self.mode=='shape' and self.current_tick>=400 else old
