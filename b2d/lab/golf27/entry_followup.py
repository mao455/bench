"""Explicit upstream redesign after complete-batch evidence, including reference wins."""
from collections import defaultdict
from b2d.lab.core import *
from .state import SP,candidate_hash
from .auto_state import choose_plan,register_plan

def build(bid,lock):
 b=read(SP/'batches'/f'{bid}.json');review_path=SP/'batch_reviews'/f'{bid}.json';r=read(review_path);by_candidate=defaultdict(list)
 for c in b['cards']:by_candidate[c['candidate']].append(read(SP/'records'/f'golf27_{c["id"]}.json'))
 feasible=[(sum(v.get('joint_event_success') is True for v in rr),path) for path,rr in by_candidate.items() if any(v.get('joint_event_success') is True for v in rr)];winner=None if not feasible else sorted(feasible,reverse=True)[0][1]
 obs=dict(any_frozen_candidate_joint_feasible=winner is not None,all_audits_complete=all(v.get('status')=='complete' for rr in by_candidate.values() for v in rr),current_branch_has_final_change=any(t['changed_commands']>0 for t,c in zip(r['telemetry'],b['cards']) if c['arm']=='B'))
 source=SP/'evidence'/f'{bid}_entry_choice.json';ev=dict(batch=bid,selection_observation=obs,winner=winner,review_source=str(review_path.relative_to(PROJECT)),review_sha256=sha(review_path),groups=r['groups'],original_decision=read(SP/'choices_after_evidence'/f'{bid}.json'),explanation='Reference feasibility also triggers frozen validation. Otherwise move the decision before first capture; changing reentry thresholds cannot repair a missing or already failed entry.')
 if source.exists() and read(source)!=ev:raise LabError('Explicit evidence revision required')
 if not source.exists():write(source,ev)
 def candidates(paths):return {a:dict(path=str(p.relative_to(PROJECT)),sha256=candidate_hash(p)) for a,p in paths.items()}
 baseline=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';child=PROJECT/'research/work/golf27/B/rep1/capture_offset_v1';order=['B','A','A','B']
 alternative=dict(method='capture_offset_v1',design='new_layout_early_capture_translation_BAAB',candidates=candidates({'A':baseline,'B':child}),slots=[dict(arm=a,layout_offset=i) for i,a in enumerate(order)])
 rules=[dict(when={'any_frozen_candidate_joint_feasible':False,'all_audits_complete':True},plan=alternative)]
 if winner:
  validation=dict(method=Path(winner).name+'_independent_validation',design='five_fresh_layouts_frozen_candidate',candidates=candidates({'B':Path(winner)}),slots=[dict(arm='B',layout_offset=i) for i in range(5)]);rules.append(dict(when={'any_frozen_candidate_joint_feasible':True,'all_audits_complete':True},plan=validation))
 chosen=choose_plan(obs,rules);p=dict(**chosen,tools_lock=lock,mechanism_key='capture_approach_translation' if not winner else b['plan']['mechanism_key'],abandon_if=dict(observable='batch_outcome',possible_values=['target_joint_failure_persists','compliant_but_no_capture','joint_failure_replaced'],alternative_method='replace_golf_capture_controller_after_observation_repair',alternative_mechanism_key='complete_capture_state_control'),evidence_source=str(source.relative_to(PROJECT)),evidence_sha256=sha(source),selection_rules=rules,selection_observation=obs,chosen_plan=chosen,target_joint='right_finger1_joint2',discrimination=dict(registered_before_observation=True,observable='batch_outcome',preferred_values=['joint_success_observed'],alternative_values=['target_joint_failure_persists','joint_failure_replaced','compliant_but_no_capture','upstream_failure_precedes_intervention','entry_not_reached'],preferred_method='independent_validation',alternative_method='replace_golf_capture_controller_after_observation_repair'),inherited_counterexamples=[dict(source=str(review_path.relative_to(PROJECT)),sha256=sha(review_path),reason='Complete failed/unknown reentry trial inherited; moving to earlier capture geometry, not changing the reentry trigger')]+b['plan'].get('inherited_counterexamples',[]),input_cutoff='current legal input through production parent action; no future frame or truth',difference='right wrist12mm base-z translation ramp1mm/tick through first shape cycle, bounded IK and final whole path check; same thumb/nonthumb finger commands',positive_prediction='timely translated physical approach preserves capture and yields joint-second feasibility',negative_prediction='failed capture or remaining first approach fault rejects local translation; no offset sweep',abstention='no issued difference or insufficient physical lead cannot reject geometric mechanism',cost=dict(runs=len(chosen['slots']),policy_steps=1190*len(chosen['slots']),per_run_seconds=1800),assignment='predeclared BAAB on four fresh consecutive layouts; layout-level comparison only',qualification='original Q1/M and full-task gates retained; design layouts never reused as independent validation')
 dest=SP/'plans'/f'entry_after_{bid}.json'
 if dest.exists() and read(dest)!=p:raise LabError('Plan drift')
 if not dest.exists():write(dest,p)
 return dest
if __name__=='__main__':
 import sys
 p=build(sys.argv[1],sys.argv[2]);print(p)
 if '--register' in sys.argv[3:]:
  b=register_plan(p);print(b['id'],[(c['id'],c['arm'],c['episodes']) for c in b['cards']])
