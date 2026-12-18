"""One bounded preownership wait for the original slew/tracking intersection."""
import numpy as np


def wait_before_takeover(p,obs,prediction,checked):
    tick=p.t-1;ai=[p.layout.names.index(n) for n in p.layout.groups['right_arm']]
    error=float(np.max(abs(np.asarray(obs.q)[ai]-p.last_target[ai])))
    active=getattr(p,'tracking_wait_deadline',None) is not None
    conflict=error>.12
    if not active and not getattr(p,'tracking_wait_used',False) and prediction['eligible'] and conflict:
        age=prediction['condition_inputs']['observation_age_ticks']
        p.tracking_wait_deadline=tick+max(0,min(10,10-age));p.tracking_wait_used=True;active=True
    if not active:return False
    available=prediction['eligible'] and tick<=p.tracking_wait_deadline
    valid=True;bad=[];samples=0
    if available and conflict:valid,bad,samples=checked(p.routes.geometry,p.layout.names,np.asarray(obs.q),p.last_target)
    wait=bool(available and conflict and valid)
    p.event('choice27_tracking_admission',input_cutoff_tick=tick,before_divergent_action=True,
        q_measured=np.asarray(obs.q).tolist(),previous_target=p.last_target.tolist(),names=list(p.layout.names),
        right_arm_names=list(p.layout.groups['right_arm']),previous_error_rad=error,command_step_rad=.04,
        tracking_limit_rad=.08,intersection_boundary_rad=.12,intersection_possible=not conflict,
        current_gate_eligible=bool(prediction['eligible']),source_age_ticks=prediction['condition_inputs']['observation_age_ticks'],
        deadline_tick=p.tracking_wait_deadline,path_valid=bool(valid),path_samples=samples,blocking_pairs=bad,
        wait=wait,outcome='wait' if wait else 'admit' if available and not conflict else 'abort_to_original_flow',predicts_grasp=False)
    if not wait:p.tracking_wait_deadline=None
    return wait
