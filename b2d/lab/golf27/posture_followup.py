"""Evidence-bound redesign after approach translation; no automatic offset sweep."""
import random
from collections import defaultdict
from b2d.lab.core import *
from .state import SP,candidate_hash
from .auto_state import choose_plan,register_plan

def selection(observation,winner=None):
 base=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';child=PROJECT/'research/work/golf27/B/rep1/thumb_opposition_v1'
 def cands(p):return {a:dict(path=str(v.relative_to(PROJECT)),sha256=candidate_hash(v)) for a,v in p.items()}
 if observation['any_frozen_candidate_joint_feasible']:
  if winner is None:raise LabError('Missing auditable winning candidate')
  return dict(method=Path(winner).name+'_independent_validation',design='five_fresh_layouts_frozen_validation',candidates=cands({'B':Path(winner)}),slots=[dict(arm='B',layout_offset=i) for i in range(5)])
 if not observation['all_audits_complete']:raise LabError('Finish physical audit first')
 if not observation['whole_thumb_replay_early_change']:raise LabError('No timely candidate command evidence')
 if not observation['full_visual_capture_not_supported']:raise LabError('Reassess strongest replacement with observation evidence')
 return dict(method='thumb_opposition_v1',design='randomized_new_layouts_whole_thumb_posture',candidates=cands({'A':base,'B':child}),slots=None)

def build(bid,lock):
 dest=SP/'plans'/f'posture_after_{bid}.json'
 if dest.exists():return dest
 b=read(SP/'batches'/f'{bid}.json');rp=SP/'batch_reviews'/f'{bid}.json';r=read(rp);rr=[read(SP/'records'/f'golf27_{c["id"]}.json') for c in b['cards']];wins=[c['candidate'] for c,v in zip(b['cards'],rr) if v.get('joint_event_success') is True];winner=wins[0] if wins else None
 replay_path=SP/'thumb_opposition_replay.json';replay=read(replay_path);early=[x['card'] for x in replay['rows'] if any(v['admission']['accepted'] and v['changed_rad']>.03 and v['before_first_formal'] is True for v in x['results'])]
 probes=[SP/'anchored_vision_probe.json',SP/'stereo_golf_probe.json',SP/'contrast_vision_probe.json'];false_labels=[]
 for p in probes:
  probe=read(p)
  for row in probe['rows']:
   e=row.get('offline_errors_m');v=list(e.values()) if isinstance(e,dict) else e
   false_labels.extend(x for x in v if x is not None and x>.05)
 obs=dict(any_frozen_candidate_joint_feasible=bool(wins),all_audits_complete=all(x.get('status')=='complete' for x in rr),whole_thumb_replay_early_change=len(early)>=3,full_visual_capture_not_supported=len(false_labels)>0)
 chosen=selection(obs,winner)
 assignment_seed=None
 if chosen['slots'] is None:
  assignment_seed=random.SystemRandom().getrandbits(64);order=['A','A','B','B'];random.Random(assignment_seed).shuffle(order);chosen['slots']=[dict(arm=a,layout_offset=i) for i,a in enumerate(order)]
 source=SP/'evidence'/f'{bid}_posture_choice.json';evidence=dict(batch=bid,selection_observation=obs,winner=winner,review_source=str(rp.relative_to(PROJECT)),review_sha256=sha(rp),replay_source=str(replay_path.relative_to(PROJECT)),replay_sha256=sha(replay_path),early_changed_cards=early,vision_probe_sources=[dict(source=str(p.relative_to(PROJECT)),sha256=sha(p)) for p in probes],large_error_estimates=len(false_labels),original_decision=r['next_experiment'],exception='Whole visual capture replacement is not yet supported: new detectors still have false sphere identities. The admissible alternative replans the complete thumb posture using the registered visual cavity prior; current object identity and force remain unknown.',abandoned='No upward-offset retuning; no joint-reserve sweep; thumb2 reserve alone already failed under load')
 write(source,evidence)
 rules=[dict(when=obs,plan=chosen)];p=dict(**chosen,tools_lock=lock,mechanism_key='whole_thumb_grasp_geometry',abandon_if=dict(observable='batch_outcome',possible_values=['target_joint_failure_persists','joint_failure_replaced','compliant_but_no_capture','entry_not_reached'],alternative_method='rebuild_capture_observation_and_approach',alternative_mechanism_key='complete_capture_state_control'),evidence_source=str(source.relative_to(PROJECT)),evidence_sha256=sha(source),selection_rules=rules,selection_observation=obs,chosen_plan=chosen,target_joint='right_finger1_joint2',discrimination=dict(registered_before_observation=True,observable='batch_outcome',preferred_values=['joint_success_observed'],alternative_values=['target_joint_failure_persists','joint_failure_replaced','compliant_but_no_capture','upstream_failure_precedes_intervention','entry_not_reached'],preferred_method='independent_validation',alternative_method='rebuild_capture_observation_and_approach'),inherited_counterexamples=[dict(source=str(rp.relative_to(PROJECT)),sha256=sha(rp),reason='Failed capture approach and prior reference-margin failures remain inherited')]+b['plan'].get('inherited_counterexamples',[]),input_cutoff='current legal q/RGB/history and one existing ACT proposal; registered cavity prior',difference='same arm/nonthumb controls; replace four thumb angles with finite sphere-opposition posture, same80mrad interior reserve,60mrad/tick slew and full nominal path check',positive_prediction='timely whole-thumb physical response preserves golf capture and yields compliant joint-second',negative_prediction='capture loss or remaining relevant joint excursion rejects this whole-thumb posture; do not sweep its radius/offset/margin',abstention='no final command or motion lead, or early first-ball fault cannot reject this grasp mechanism',cost=dict(runs=len(chosen['slots']),policy_steps=1190*len(chosen['slots']),per_run_seconds=1800),assignment=dict(randomization_seed=assignment_seed,scope='allocation only, never policy input',order=[s['arm'] for s in chosen['slots']]),qualification='unchanged original Q1/M and full gates; design samples are not independent validation')
 write(dest,p);return dest
if __name__=='__main__':
 import sys
 p=build(sys.argv[1],sys.argv[2]);print(p)
 if '--register' in sys.argv[3:]:
  b=register_plan(p);print(b['id'],[(c['id'],c['arm'],c['episodes']) for c in b['cards']])
