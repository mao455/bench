"""One legal-input proposal for replay and real command admission."""
import numpy as np

def proposal(layout,q,last,nominal,previous,enabled):
 target=np.asarray(nominal,float).copy();name='right_finger1_joint2';i=layout.names.index(name);lo=float(layout.lower[i]);hi=float(layout.upper[i]);q=np.asarray(q);dq=0. if previous is None else float(q[i]-previous[i]);near=min(float(q[i]-lo),float(hi-q[i]));direction=-1 if nominal[i]<(lo+hi)/2 else 1
 outward=max(0.,direction*dq);lag=max(0.,direction*float(q[i]-last[i]));reserve=min(.08,.04+2*outward+lag)
 desired=float(np.clip(target[i],lo+reserve,hi-reserve));risk=abs(desired-target[i])>1e-7
 active=enabled and previous is not None and np.isfinite(q).all() and risk
 if active:target[i]=last[i]+np.clip(desired-last[i],-.08,.08)
 return target,dict(domain='available' if active else 'unavailable' if not enabled else 'unknown' if previous is None else 'available_no_risk',prediction='move_thumb_reference_inward' if active else 'retain_parent',joint=name,measured_margin_rad=near,velocity_rad_s=dq*20,tracking_error_rad=float(q[i]-last[i]),reference_reserve_rad=reserve,nominal_rad=float(nominal[i]),candidate_rad=float(target[i]),forecast_margin_rad=min(float(q[i]+2*dq-lo),float(hi-q[i]-2*dq)),physical_feasibility='unknown under unmeasured external load',changed=bool(np.max(abs(target-nominal))>1e-7),allowed_side_effects='right thumb joint2 only; <=0.08rad per policy tick; original checks retained',deadline_ticks=1)

def admit(p,obs,nominal,previous,enabled):
 from tracking_guard import checked
 target,report=proposal(p.layout,obs.q,p.last_target,nominal,previous,enabled)
 valid=True;bad=[];samples=0
 if report['changed']:valid,bad,samples=checked(p.routes.geometry,p.layout.names,np.asarray(obs.q),target)
 if not valid:target=np.asarray(nominal).copy()
 report.update(protection_accepted=bool(valid),path_pairs=bad,path_samples=samples,parent_command=np.asarray(nominal).tolist(),candidate_command=target.tolist(),changed=bool(np.max(abs(target-nominal))>1e-7),extra_ACT_calls=0)
 return target,report
