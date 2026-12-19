"""Current RGB box evidence separated from bounded stationarity under clearance."""
import itertools,cv2,numpy as np
from stereo_surface import StereoSurface,F,ORIGIN,ROT
from vision import BASE_R,BASE_T
class MaskedBox(StereoSurface):
    def __init__(self):super().__init__();self.robot_mask=None
    def box(self,left,right,q,geometry):
        mask=np.zeros(left.shape[:2],np.uint8);poses=geometry.poses(q)
        for k,n in enumerate(geometry.names):
            lo,hi=geometry.bounds[k];V=np.array(list(itertools.product(*zip(lo,hi))));T=poses[n];V=V@T[:3,:3].T+T[:3,3];W=V@BASE_R.T+BASE_T;pc=(W-ORIGIN)@ROT
            if np.min(pc[:,2])<=.04:continue
            uv=pc[:,:2]/pc[:,2,None]*F+[320,240]
            if uv[:,0].max()<0 or uv[:,0].min()>640 or uv[:,1].max()<0 or uv[:,1].min()>480:continue
            cv2.fillConvexPoly(mask,cv2.convexHull(np.clip(np.round(uv),-2000,2000).astype(np.int32)),255)
        self.robot_mask=cv2.dilate(mask,np.ones((17,17),np.uint8))>0
        return super().box(left,right)
    def detect(self,left,right,radius=.05):
        result=super().detect(left,right,radius)
        if self.last_surface is not None and self.robot_mask is not None:
            W,valid,height,hsv,plane=self.last_surface;self.last_surface=(W,valid&~self.robot_mask,height,hsv,plane)
        return result
class BoxBelief:
    def __init__(self):
        self.center=None;self.dimensions=None;self.last_observed=None;self.samples=[];self.last_reason='uninitialized'
    def observe(self,proposal,tick):
        self.last_reason='missing_current_surface'
        if proposal is None:self.samples=[];return
        C=np.asarray(proposal['center'],float);dims=np.asarray(proposal['dimensions_m'],float)
        if self.dimensions is not None and np.max(abs(dims-self.dimensions))>.05:
            self.samples=[];self.last_reason='footprint_changed_or_partly_occluded';return
        conflict=self.center is not None and np.linalg.norm(C-self.center)>.04
        self.samples.append((C,dims));self.samples=self.samples[-3:]
        if len(self.samples)<3:self.last_reason='position_conflict_pending' if conflict else 'waiting_for_three_observations';return
        if np.max(np.linalg.norm(np.array([x[0] for x in self.samples])-C,axis=1))>.025:self.last_reason='inconsistent_current_positions';return
        new=np.median([x[0] for x in self.samples],axis=0);self.last_reason='initial_observation' if self.center is None else 'position_revised' if np.linalg.norm(new-self.center)>.04 else 'current_observation'
        self.center=new;self.dimensions=np.median([x[1] for x in self.samples],axis=0) if self.dimensions is None else self.dimensions;self.last_observed=tick
    def assess(self,tick,hand_clear):
        age=None if self.last_observed is None else tick-self.last_observed;conflict=self.last_reason in ('position_conflict_pending','inconsistent_current_positions');fresh=age is not None and age<=5 and not conflict;memory=age is not None and age<=40 and hand_clear and not conflict
        return dict(usable=bool(fresh or memory),fresh=bool(fresh),bounded_stationarity=bool(not fresh and memory),age_ticks=age,reason=self.last_reason,position_error_m=.04)
