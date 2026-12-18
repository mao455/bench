"""Existing legal active-view search at a completed rotation with an expired source."""
import numpy as np
from . import active_view


def record(cap,obs,surface,original,enabled):
    p=cap.p
    from tracking_guard import checked
    result=active_view.plan(p,obs,cap.C,surface,checked)
    s=dict(R=cap.R.tolist(),local=cap.local.tolist(),goal=cap.goal.tolist(),hand=dict(cap.hand),center=cap.C.tolist(),center_tick=cap.Ctick,phase=cap.phase,age=cap.age,total=cap.total,plane=None if cap.plane is None else cap.plane.tolist(),detector_selected=None if original is None else dict(center=np.asarray(original['center']).tolist(),observed_tick=int(original.get('observed_tick',p.t-1))),yaw_target=cap.yaw_target.tolist(),yaw_R=cap.yaw_R.tolist(),yaw_start=cap.yaw_start)
    p.event('choice27_rotation_view_prediction',enabled=enabled,capture_state=s,model_observed_tick=cap.Ctick,remaining_owned_ticks=220-cap.total,raw_RGB=active_view.raw_artifacts(obs.rgb,p.t-1),**result)
    return result
