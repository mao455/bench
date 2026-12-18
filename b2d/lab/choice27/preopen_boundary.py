"""Preopen verdict on the final target that will actually be issued."""
import numpy as np


def verdict(settled, actual_clear, issued_clear, previous_count):
    eligible=bool(settled and actual_clear and issued_clear)
    count=int(previous_count)+1 if eligible else 0
    return dict(eligible=eligible,confirmation_count=count,next_align=bool(count>=3),required_confirmations=3,
                scope='Nominal capture corridor and measured settling only; neither possession nor task success')


def forecast(geometry, names, q, previous, target, center, local, radius, settled, previous_count, corridor):
    measured=corridor(geometry,dict(zip(names,map(float,q))),center,local,radius)
    issued=corridor(geometry,dict(zip(names,map(float,target))),center,local,radius)
    return dict(**verdict(settled,measured['clear'],issued['clear'],previous_count),
                measured_corridor=measured,issued_corridor=issued,G_forecast=None,
                predictor_inputs=dict(names=list(names),q_measured=np.asarray(q).tolist(),previous_target=np.asarray(previous).tolist(),
                                      final_target=np.asarray(target).tolist(),sphere_m=None if center is None else np.asarray(center).tolist(),
                                      local_capture_m=np.asarray(local).tolist(),radius_m=float(radius),settled=bool(settled),
                                      previous_confirmation_count=int(previous_count)))
