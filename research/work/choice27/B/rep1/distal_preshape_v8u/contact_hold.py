"""Retain measured support pose while legal thumb motion approaches its bound."""
import numpy as np
from b2d.lab.choice27.thumb_limit_boundary import ThumbLimitWatch
from tracking_guard import checked
from hold_mode import HOLD_ENABLED
class ContactHold:
    def __init__(self):self.watch=ThumbLimitWatch();self.used=False;self.active=None
    def step(self,p,obs,nominal,raw):
        tick=p.t-1;names=p.layout.names;q=np.asarray(obs.q);last=p.last_target.astype(float);g=p.routes.geometry
        arm=[names.index(n) for n in p.layout.groups['right_arm']]
        rule=self.watch.update(tick,names,q,last,p.layout.lower)
        active_shape=p.preshape.started and not p.preshape.finished and not p.preshape.releasing
        if active_shape:
            p.event('choice27_thumb_limit_prediction',before_divergent_action=True,known_before_action=True,hold_enabled=HOLD_ENABLED,**rule)
        measured=p.robot.pose(dict(zip(names,map(float,q))));rawP=p.robot.pose(dict(zip(names,map(float,raw))))
        if HOLD_ENABLED and active_shape and rule['eligible'] and not self.used:
            self.used=True;self.active=dict(tick=tick,arm=q[arm].copy(),palm=measured[:3,3].copy())
            p.event('choice27_contact_hold_trigger',input_cutoff_tick=tick,before_divergent_action=True,warning=rule,reference_arm_rad=self.active['arm'].tolist(),reference_palm_m=self.active['palm'].tolist(),extra_ACT_calls=0)
        if self.active is None:return nominal
        ref=self.active;reason=None
        if not active_shape:reason='preshape_release_or_finish'
        elif rawP[2,3]>ref['palm'][2]+.030:reason='current_raw_ACT_upward_departure30mm'
        elif tick-ref['tick']>=50:reason='50tick_hold_budget'
        if reason is not None:
            p.event('choice27_contact_hold_release',input_cutoff_tick=tick,reason=reason,held_ticks=tick-ref['tick'],raw_ACT_palm_m=rawP[:3,3].tolist(),reference_palm_m=ref['palm'].tolist());self.active=None;return nominal
        target=nominal.copy();target[arm]=last[arm]+np.clip(ref['arm']-last[arm],-.04,.04)
        tracking=float(np.max(abs(target[arm]-q[arm])));valid,bad,count=checked(g,names,q,target)
        accepted=bool(valid and tracking<=.08)
        if not accepted:target=nominal.copy()
        other=[i for i in range(len(names)) if i not in arm];assert np.array_equal(target[other],nominal[other])
        issued=p.robot.pose(dict(zip(names,map(float,target))))
        p.event('choice27_contact_hold_command',input_cutoff_tick=tick,accepted=accepted,held_ticks=tick-ref['tick'],arm_tracking_rad=tracking,arm_step_rad=float(np.max(abs(target[arm]-last[arm]))),command_difference_from_parent_rad=float(np.max(abs(target-nominal))),measured_palm_m=measured[:3,3].tolist(),issued_palm_m=issued[:3,3].tolist(),reference_palm_m=ref['palm'].tolist(),path_samples=count,blocking_pairs=bad,reason='measured_arm_hold_without_upward_unload' if accepted else 'rejected_keep_parent',raw_ACT_proposal=raw.tolist(),preoverride_nominal=nominal.tolist(),extra_ACT_calls=0)
        return target
