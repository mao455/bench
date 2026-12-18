"""Small legal-input contracts shared by replay, prediction and control."""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Observation:
 center: tuple
 tick: int
 identity: str | None
 frame: str
 version: int
 source: str
 uncertainty_m: float
 conflicting: bool=False

@dataclass(frozen=True)
class Target:
 center: tuple
 identity: str
 frame: str
 observation_version: int


def closure(now,observation,target,remaining,minimum_ticks=40):
 reasons=[];margins={}
 if observation is None:
  return dict(allow=False,decision='bounded_reobserve',reasons=['missing_observation'],margins={},physical_feasibility='unknown',method_domain='unknown',observation_sufficient=False,time_sufficient=remaining>=minimum_ticks)
 age=now-observation.tick;margins['freshness_ticks']=10-age
 if age<0 or age>10:reasons.append('stale_or_future_observation')
 if observation.identity is None:reasons.append('unknown_identity')
 elif observation.identity!=target.identity:reasons.append('identity_mismatch')
 if observation.frame!=target.frame:reasons.append('coordinate_frame_mismatch')
 if observation.version!=target.observation_version:reasons.append('target_observation_version_mismatch')
 if observation.conflicting:reasons.append('fresh_source_conflict')
 distance=float(np.linalg.norm(np.asarray(observation.center)-target.center));margins['center_consistency_m']=.025-distance-observation.uncertainty_m
 if margins['center_consistency_m']<0:reasons.append('target_center_not_consistent')
 margins['remaining_ticks']=remaining-minimum_ticks
 if remaining<minimum_ticks:reasons.append('insufficient_time')
 return dict(allow=not reasons,decision='close' if not reasons else 'replan' if any('mismatch' in x or 'conflict' in x or 'consistent' in x for x in reasons) else 'bounded_reobserve',reasons=reasons,margins=margins,physical_feasibility='not_proven_by_observation_contract',method_domain='inside' if not reasons else 'outside_or_unknown',observation_sufficient=not any(x!='insufficient_time' for x in reasons),time_sufficient=remaining>=minimum_ticks)


def retry(previous,current,change_thresholds):
 changes={k:float(abs(current[k]-previous[k])) for k in change_thresholds if k in current and k in previous}
 meaningful={k:v for k,v in changes.items() if v>=change_thresholds[k]}
 return dict(allow=bool(meaningful),changed=meaningful,decision='reestimate_method' if meaningful else 'change_predecessor_or_probe',reason='No random-retry benefit has been demonstrated')


def support_domain(measured_clearance,issued_clearance,plane_age,plane_spread,remaining,margin=.03):
 observed=plane_age is not None and 0<=plane_age<=10 and plane_spread is not None and plane_spread<=.012
 risk=min(issued_clearance)<margin
 return dict(allow=observed and not risk,observation_sufficient=observed,time_sufficient=remaining>=10,physical_feasibility='unknown_without_contact_forces',method_domain='surface_margin' if observed else 'unknown',decision='raise_reference' if observed and risk else 'retain_checked_parent',margin_m=[float(v-margin) for v in issued_clearance],measured_margin_m=[float(v-margin) for v in measured_clearance],plane_age_ticks=plane_age,plane_spread_m=plane_spread,remaining_ticks=remaining,uncertainty_scope='30mm engineering screening margin, not a proven worst-case calibration bound')
