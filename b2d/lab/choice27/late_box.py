"""Current legal box-model recovery for an already carried firstball after400."""
import numpy as np
from .active_view import raw_artifacts
from .post_view_wrist import serial


class LateBox:
    def __init__(self):
        from box_belief import MaskedBox,BoxBelief
        self.detector=MaskedBox();self.belief=BoxBelief();self.history=[];self.active=False;self.last_update=None;self.sequence=0

    def update(self,p,obs,legacy,ball,enabled):
        tick=p.t-1
        if legacy is not None:self.history=(self.history+[dict(tick=tick,center_m=np.asarray(legacy['center']).tolist(),source=legacy.get('source','original_box_tracker'))])[-10:]
        self.history=[r for r in self.history if 0<=tick-r['tick']<=20]
        points=np.array([r['center_m'][:2] for r in self.history]);span=None if not len(points) else float(np.max(np.linalg.norm(points[:,None,:]-points[None,:,:],axis=2)))
        trigger=bool(tick>=400 and p.box_anchor is None and p.mode in ('raise','transport','await_box') and len(self.history)>=3 and span>.08)
        newly=not self.active and trigger
        self.active=self.active or trigger
        if not self.active:return None
        update=self.last_update is None or tick-self.last_update>=5;proposal=None;raw={}
        if update:
            named=dict(zip(p.layout.names,map(float,obs.q)));proposal,evidence=self.detector.box(obs.rgb['cam_stereo_left'],obs.rgb['cam_stereo_right'],named,p.routes.geometry);self.belief.observe(proposal,tick);self.last_update=tick
            raw=raw_artifacts({k:obs.rgb[k] for k in ['cam_stereo_left','cam_stereo_right']},tick)
        from collision_geometry import minimum_hand_z
        low=minimum_hand_z(p.robot,p.hand_bounds,dict(zip(p.layout.names,map(float,obs.q))));clear=self.belief.center is not None and low>self.belief.center[2]+.06;status=self.belief.assess(tick,clear);chosen=self.belief.center if status['usable'] else None
        state={k:serial(getattr(p,k)) for k in ['mode','age','radius','C','B','goal','carry_local','capture_R','cart_ref','cart_step','last_visible','last_center','velocity','loss_count','recoveries','confirm','box_seen','route_target','attempts','held_local','lift_origin','start_R','box_anchor','box_anchor_tick','box_history']}
        result=dict(sequence=self.sequence,input_cutoff_tick=tick,before_divergent_action=True,enabled=bool(enabled),names=list(p.layout.names),q_measured=np.asarray(obs.q).tolist(),previous_target=p.last_target.tolist(),phase=p.mode,legacy_proposal=serial(legacy),ball_observation=serial(ball),legacy_history=list(self.history),legacy_xy_span_m=span,inconsistency_boundary_m=.08,newly_activated=bool(newly),active=True,current_stereo_updated=bool(update),current_stereo_proposal=serial(proposal),model_samples=serial(self.belief.samples),model_dimensions_m=serial(self.belief.dimensions),model_center_m=serial(self.belief.center),model_observed_tick=self.belief.last_observed,minimum_hand_z_m=float(low),hand_clear=bool(clear),status=status,selected_center_m=serial(chosen),raw_RGB=raw,state=state,predicts_grasp=False)
        p.event('choice27_late_box_prediction',**result);self.sequence+=1;return result
