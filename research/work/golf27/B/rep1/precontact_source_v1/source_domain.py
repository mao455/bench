"""A still-supported, remote sphere cannot acquire unsupported height by consensus."""
import numpy as np

def choose(primary,alternatives,plane,age,previous,radius,hand_gap,base_R,base_T,uncertainty=.018):
 report=dict(domain='unknown',changed=False,reason='missing_current_support_or_previous_identity',hand_gap_m=hand_gap,plane_age_ticks=age,upper_tolerance_m=uncertainty,selected_source=None)
 if primary is None or previous is None or plane is None or age is None or not 0<=age<=10:return primary,report
 def residual(C):
  W=base_R@np.asarray(C)+base_T;return float(W[2]-np.dot(W[:2],plane[:2])-plane[2]-radius)
 old=residual(previous);current=residual(primary['center']);report.update(previous_support_residual_m=old,primary_support_residual_m=current)
 remote=hand_gap is not None and hand_gap>.04
 if not remote or abs(old)>uncertainty:return primary,dict(report,domain='unavailable',reason='possible_contact_or_uncertain_previous_support')
 report.update(domain='available',reason='current_primary_within_precontact_support_domain')
 if current<=uncertainty:return primary,report
 good=[d for d in alternatives if abs(residual(d['center']))<=uncertainty and np.linalg.norm(np.asarray(d['center'])-previous)<.12]
 selected=max(good,key=lambda d:d.get('fill',0)) if good else None
 report.update(changed=True,reason='remote_supported_sphere_cannot_jump_above_support',selected_source=None if selected is None else selected.get('source'),selected_center_m=None if selected is None else np.asarray(selected['center']).tolist(),prediction='reject unsupported source before persistent-visual-reacquisition can replace the goal',physical_feasibility='conditional on nominal robot separation and current registered support, not force sensing')
 return selected,report

def hand_gap(geometry,names,q,center,radius):
 if center is None:return None
 poses=geometry.poses(dict(zip(names,map(float,q))));best=float('inf')
 for i,name in enumerate(geometry.names):
  if not name.startswith(('right_finger','left_finger','right_palm','left_palm')):continue
  T=poses[name];local=T[:3,:3].T@(np.asarray(center)-T[:3,3]);lo,hi=geometry.bounds[i];d=float(np.linalg.norm(np.maximum(np.maximum(lo-local,local-hi),0)))-radius;best=min(best,d)
 return None if not np.isfinite(best) else best
