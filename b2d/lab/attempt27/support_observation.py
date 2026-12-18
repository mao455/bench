"""Legal support consistency before accepting a sphere observation as a goal."""
import numpy as np

def choose_supported(primary,alternatives,plane,plane_age,radius,base_R,base_T,uncertainty=.018):
 report=dict(changed=False,decision='retain_original_source',physical_feasibility='unknown',method_domain='unchanged',plane_age_ticks=plane_age,lower_height_tolerance_m=uncertainty,observations=[])
 if primary is None or plane is None or plane_age is None or not 0<=plane_age<=10:
  report['reason']='no_primary_or_current_registered_support';return primary,report
 def residual(d):
  c=base_R@np.asarray(d['center'])+base_T;return float(c[2]-np.dot(c[:2],plane[:2])-plane[2]-radius)
 candidates=[primary]+[d for d in alternatives if d is not primary]
 for d in candidates:report['observations'].append(dict(source=d.get('source','unknown'),center_m=np.asarray(d['center']).tolist(),height_above_lower_bound_m=residual(d)+uncertainty))
 if residual(primary)>=-uncertainty:
  report.update(reason='current_source_not_below_registered_support',physical_feasibility='lower_support_bound_only');return primary,report
 good=[d for d in alternatives if residual(d)>=-uncertainty]
 chosen=max(good,key=lambda d:d.get('fill',0)) if good else None
 report.update(changed=True,decision='replace_source' if chosen is not None else 'bounded_reobserve',reason='primary_sphere_center_below_registered_support_domain',physical_feasibility='primary_inconsistent_with_supported_sphere',method_domain='reject_primary_goal',selected_source=None if chosen is None else chosen.get('source'),selected_center_m=None if chosen is None else np.asarray(chosen['center']).tolist(),scope='18mm consists of8mm empirically checked registration,5mm radius/shape allowance,5mm contour allowance; engineering screen, not a certified bound; does not prove identity, grasp or support for airborne objects')
 return chosen,report
