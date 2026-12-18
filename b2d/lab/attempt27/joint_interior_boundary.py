"""One function for replay and actual final-command interior-range admission."""
import numpy as np
from .joint_margin import interior_proposal

def apply(p,obs,nominal,previous_q=None):
 from tracking_guard import checked
 target,report=interior_proposal(p.layout.names,p.layout.groups,p.layout.lower,p.layout.upper,obs.q,p.last_target,nominal,previous_q)
 if not report['changed']:return target,report
 valid,bad,samples=checked(p.routes.geometry,p.layout.names,obs.q,target)
 support=p.surface_guard;clearance=None;domain='unknown'
 if len(support.history)>=3:
  plane=np.median([v for _,v in support.history],axis=0);before=support.clearance(p,nominal,plane);after=support.clearance(p,target,plane)
  # Never consume a parent's already-small surface margin. A genuinely
  # improved finger pose can still be tested; this is not contact evidence.
  admitted=all(a>=min(b,support.margin)-1e-5 for a,b in zip(after,before));clearance=dict(before_m=before,after_m=after,admitted=admitted);domain='known_current_history' if p.t-1-support.observed_tick<=10 else 'stale_history'
  valid=bool(valid and admitted)
 if not valid:target=np.asarray(nominal).copy()
 report.update(changed=bool(np.max(abs(target-nominal))>1e-7),decision_after_protection='admit_interior_setpoint' if valid else 'retain_parent_protection',path_valid=valid,blocking_pairs=bad,path_samples=samples,support=clearance,support_observation=domain,final_command=target.tolist(),extra_ACT_calls=0)
 return target,report
