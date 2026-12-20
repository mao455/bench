"""Fixed-camera calibration history is distinct from current object observations."""
import copy,itertools,numpy as np
from registration_transform import effective_translation
from stereo_surface import ORIGIN

class CalibrationMemory:
    def __init__(self):self.seen=set();self.history=[];self.calibration=None;self.acquired_tick=None
    def update(self,source,current_tick):
        observed=source.get('observed');cal=source.get('calibration') or {}
        if self.calibration is not None and self.acquired_tick is not None and current_tick-self.acquired_tick>40:
            self.calibration=None
        if self.calibration is not None and observed in self.seen:return self.calibration
        if observed is None or not 0<=current_tick-observed<=10 or observed in self.seen or not cal.get('available'):return None
        self.seen.add(observed);self.history.append((observed,copy.deepcopy(cal)))
        self.history=[entry for entry in self.history if current_tick-entry[0]<=40]
        if len(self.history)<3:return None
        probes=np.array([ORIGIN,[0.,0.,.75],[.5,.5,.75],[-.5,.5,.75]]);mapped=[]
        for _,entry in self.history:
            reg=entry['pooled'];mapped.append(probes@np.array(reg['rotation']).T+effective_translation(reg,ORIGIN))
        mapped=np.asarray(mapped);groups=[]
        for ids in itertools.combinations(range(len(mapped)),3):
            cluster=mapped[list(ids)];center=cluster.mean(axis=0)
            spread=float(np.max(np.linalg.norm(cluster-center,axis=2)))
            if spread<=.008:groups.append((ids,center,spread))
        if not groups:return self.calibration
        centers=np.array([item[1] for item in groups])
        if np.max(np.linalg.norm(centers-centers.mean(axis=0),axis=2))>.008:
            self.calibration=None;return None
        ids,_,spread=max(groups,key=lambda item:(self.history[item[0][-1]][0],-item[2]))
        newest=self.history[ids[-1]][0]
        self.calibration=copy.deepcopy(self.history[ids[-1]][1]);self.acquired_tick=newest
        self.calibration['memory']=dict(calibration_acquired_tick=newest,source_observation_ticks=[self.history[i][0] for i in ids],transform_spread_m=spread,static_camera_and_support_prior=True,object_is_not_assumed_stationary=True,scope='recent consistent calibration under original fixed camera/table protocol; new objects still require current RGB')
        return self.calibration
