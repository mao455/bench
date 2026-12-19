"""Find physical counterexamples before choosing an experiment; no named cases."""
from collections import defaultdict
from b2d.lab.core import digest,LabError

def discover(records):
 groups=defaultdict(list)
 for r in records:
  for e in r.get('events',[]):
   kind=e.get('kind')
   if kind in ('joint_excursion','joint_numerical_excursion','support_guard_expired_with_unsafe_proposal','measured_geometry_intersection'): key=('command_to_measured_motion','joint_compliance')
   elif kind=='repeated_encirclement': key=('approach_capture','retry_without_changed_entry')
   elif kind=='container_motion': key=('transport_contact','side_effect_on_container')
   elif kind=='lost_after_lift': key=('lift_to_transport','unverified_possession')
   elif kind=='completion_without_object_progress': key=('observer_disable','unverified_cycle_exit')
   elif kind=='source_discontinuity': key=('observe_to_close','inconsistent_target_version')
   elif kind=='retention_not_confirmed': key=('delivery_to_next_operation','unconfirmed_retention')
   elif kind=='wrong_target_feedback': key=('admit_observation_to_reference','unverified_visual_correction')
   elif kind=='held_without_delivery': key=('transport_target','held_but_unreachable_delivery')
   elif kind in ('ineffective_motion','stalled_with_remaining_work','unconfirmed_acquisition_stale','preparation_without_approach_progress'): key=('continuation_or_handoff','no_object_progress')
   elif kind=='not_reached': key=('predecessor_handoff','unreached_method')
   else: continue
   groups[key].append(dict(run=r['run'],layout=r.get('layout'),event=e))
 out=[]
 for (decision,problem),ev in groups.items():
  severe=problem=='joint_compliance';loss=sum(bool(e['event'].get('lost_delivery')) for e in ev)
  out.append(dict(problem=problem,earliest_decision=decision,severe=severe,independent_layouts=len(set(e['layout'] for e in ev)),event_count=len(ev),observed_delivery_losses=loss,evidence=ev,alternatives=['cancel_operation','change_predecessor_output','replace_current_mechanism','observe_or_rebuild_target'],unknown=['counterfactual_net_delivery_gain'],priority_band=0 if severe else 1 if loss else 2))
 return sorted(out,key=lambda p:(p['priority_band'],-p['independent_layouts'],-p['observed_delivery_losses'],p['problem']))

def select_problem(records):
 p=discover(records)
 return {'candidates':p,'chosen_problem':p[0]['problem'] if p else None,'evidence_hash':digest(records),'rule':'compliance first, then affected independent layouts and measured lost delivery; unknown benefit unscored'}

def validate_selection(spec,records):
 found=select_problem(records)
 if not found['candidates']:raise LabError('No observed candidate problem; select cannot precede measured evidence')
 if spec.get('problem')!=found['chosen_problem'] and not spec.get('priority_override_evidence'):
  raise LabError('Higher-priority physical counterexample requires verifiable override evidence')
 return found
