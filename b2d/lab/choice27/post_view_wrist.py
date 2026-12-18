"""Independent causal wrist history after a reached active view.

Uses current RGB/q, known-radius/calibration priors and nominal robot geometry.
No native object, contact, score, episode ID, or future data is read.
"""
import copy
import fcl
import numpy as np
from .active_view import wrist_observations, raw_artifacts


def serial(value):
    if isinstance(value,dict):return {k:serial(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [serial(v) for v in value]
    return value.tolist() if hasattr(value,'tolist') else value


def robot_region_clear(geometry,poses,center):
    ball=fcl.CollisionObject(fcl.Sphere(.021+.015),fcl.Transform(np.eye(3),np.asarray(center)))
    for name,model in zip(geometry.names,geometry.models):
        T=poses[name];body=fcl.CollisionObject(model,fcl.Transform(T[:3,:3],T[:3,3]));result=fcl.CollisionResult();fcl.collide(body,ball,fcl.CollisionRequest(),result)
        if result.is_collision:return False,name
    return True,None


class ViewWrist:
    def __init__(self):
        from golf_memory import SphereMemory
        self.memory=SphereMemory();self.reference=None;self.last_tick=None;self.last_result=None;self.sequence=0

    def update(self,policy,obs,center,surface,arrived_tick,original,phase):
        tick=policy.t-1
        if self.last_tick==tick:return self.last_result
        if self.reference is None:self.reference=np.asarray(center,float).copy()
        reference=self.reference.copy();q=np.asarray(obs.q);g=policy.routes.geometry;poses=g.poses(dict(zip(policy.layout.names,map(float,q))))
        candidates=wrist_observations(policy,obs,reference,surface);kept=[];decisions=[]
        for candidate in candidates:
            clear,link=robot_region_clear(g,poses,candidate['center_m']);decisions.append(dict(candidate,robot_region_clear=clear,blocking_link=link))
            if clear:kept.append(dict(center=candidate['center_m'],pixel=candidate['pixel'],radius_m=.021,view=candidate['view']))
        previous=copy.deepcopy(self.memory.tracks);selected=self.memory.update(tick,kept,reference)
        for track in self.memory.tracks:
            if track['tick']!=tick:continue
            near=[x for x in previous if 0<tick-x['tick']<=20 and np.linalg.norm(np.asarray(track['center'])-np.asarray(x['center']))<.02]
            prior=min(near,key=lambda x:np.linalg.norm(np.asarray(track['center'])-np.asarray(x['center']))) if near else None
            track['observation_ticks']=([] if prior is None else prior.get('observation_ticks',[])[-4:])+[tick]
        ticks=[]
        if selected is not None:
            selected=dict(selected,source='current known-radius wrist history after reached view')
        if selected is not None:
            tracks=[x for x in self.memory.tracks if x['tick']==selected['observed_tick'] and np.linalg.norm(np.asarray(x['center'])-selected['center'])<1e-9]
            if tracks:ticks=list(tracks[0].get('observation_ticks',[]))
        valid=selected is not None and len(set(ticks))>=3 and all(arrived_tick<t<=tick for t in ticks) and selected['spread_m']<=.015 and 0<=tick-selected['observed_tick']<=10
        missing=original is None or tick-int(original.get('observed_tick',tick))>10
        current=selected is not None and selected['observed_tick']==tick
        eligible=bool(valid and missing and (phase!='view_observe' or current))
        if valid and current:self.reference=selected['center'].copy()
        result=dict(sequence=self.sequence,input_cutoff_tick=tick,before_divergent_action=True,names=list(policy.layout.names),q_measured=q.tolist(),previous_target=policy.last_target.tolist(),reference_m=reference.tolist(),next_reference_m=self.reference.tolist(),support_z_m=surface,arrived_tick=arrived_tick,phase=phase,original_selected=serial(original),original_missing_or_expired=bool(missing),proposals=decisions,kept=kept,history=serial(self.memory.tracks),selected=serial(selected),observation_ticks=ticks,current_source_update=bool(current),eligible=eligible,uncertainty_radius_m=.036,correspondence_m=.035,maximum_spread_m=.015,predicts_grasp_success=False)
        self.last_tick=tick;self.sequence+=1;self.last_result=result;return result


def record(policy,obs,tracker,center,surface,arrived_tick,original,phase,enabled,capture_state):
    result=tracker.update(policy,obs,center,surface,arrived_tick,original,phase)
    policy.event('choice27_post_view_wrist_prediction',enabled=enabled,capture_state=capture_state,raw_RGB=raw_artifacts({k:obs.rgb[k] for k in ['cam_wrist_left','cam_wrist_right']},policy.t-1),**result)
    return result
