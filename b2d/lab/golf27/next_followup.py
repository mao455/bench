"""Turn a completed batch into a concrete validation or upstream experiment plan."""
import random
from b2d.lab.core import *
from .state import SP,candidate_hash
from .auto_state import choose_plan,register_plan
from b2d.lab.reach27.geometry import events

def evidence(bid):
 review_path=SP/'batch_reviews'/f'{bid}.json';r=read(review_path);b=read(SP/'batches'/f'{bid}.json');rr=[read(SP/'records'/f'golf27_{c["id"]}.json') for c in b['cards'] if c['arm']=='B'];tt=[t for t,c in zip(r['telemetry'],b['cards']) if c['arm']=='B']
 late=[]
 for row in rr:
  ev=events(LAB/'runs'/row['run'],row['layout']);finish=next((x['tick'] for x in ev if x['skill_event']=='choice27_preshape_finished'),None);f=row.get('joint60_data',{}).get('first_formal');confirm=row.get('confirmations',[None,None])[1]
  if f and finish is not None and f['issued_policy_tick']>finish and (confirm is None or f['physics_step']<=3*confirm-1) and f['joint'] in {f'right_finger{k}_joint{j}' for k in range(2,6) for j in (3,4)}:late.append(dict(card=row['card'],finished_tick=finish,first_failure=f))
 upstream=bool(tt) and all(t['lead_physics_steps'] is not None and t['lead_physics_steps']<0 for t in tt)
 obs=dict(joint_feasible=any(v.get('joint_event_success') is True for v in rr),all_candidate_audits_complete=all(v.get('status')=='complete' for v in rr),changed=any(t['changed_commands']>0 for t in tt),upstream_failure_dominant=upstream,late_unshaped_failure=bool(late))
 out=dict(batch=bid,late_unshaped_evidence=late,selection_observation=obs,review_sha256=sha(review_path),review_source=str(review_path.relative_to(PROJECT)),original_decision=read(SP/'choices_after_evidence'/f'{bid}.json'),scope='completed batch, original review/history retained; no simulated or inferred missing counterfactuals')
 dest=SP/'evidence'/f'{bid}_next.json'
 if dest.exists() and read(dest)!=out:raise LabError('Explicit evidence revision required')
 if not dest.exists():write(dest,out)
 return dest,out

def build(bid,lock):
 source,e=evidence(bid);b=read(SP/'batches'/f'{bid}.json');current=PROJECT/b['plan']['candidates']['B']['path'];offset=PROJECT/'research/work/golf27/B/rep1/capture_offset_v1'
 def cand(paths):return {arm:dict(path=str(path.relative_to(PROJECT)),sha256=candidate_hash(path)) for arm,path in paths.items()}
 validation=dict(method=current.name+'_independent_validation',design='five_new_layouts_frozen_candidate_validation',candidates=cand({'B':current}),slots=[dict(arm='B',layout_offset=i) for i in range(5)])
 order=['A','B','B','A'];random.Random(270003).shuffle(order)
 alternative=dict(method='capture_offset_v1',design='randomized_new_layout_capture_path_comparison',candidates=cand({'A':current,'B':offset}),slots=[dict(arm=arm,layout_offset=i) for i,arm in enumerate(order)])
 reentry=dict(method='reentry_shape_v1',design='randomized_new_layout_reentry_ownership_comparison',candidates=cand({'A':current,'B':PROJECT/'research/work/golf27/B/rep1/reentry_shape_v1'}),slots=[dict(arm=arm,layout_offset=i) for i,arm in enumerate(order)])
 rules=[dict(when={'joint_feasible':True,'all_candidate_audits_complete':True},plan=validation),dict(when={'joint_feasible':False,'all_candidate_audits_complete':True,'changed':True,'upstream_failure_dominant':False,'late_unshaped_failure':False},plan=alternative),dict(when={'joint_feasible':False,'all_candidate_audits_complete':True,'changed':True,'upstream_failure_dominant':False,'late_unshaped_failure':True},plan=reentry)]
 chosen=choose_plan(e['selection_observation'],rules)
 p=dict(**chosen,tools_lock=lock,mechanism_key=b['plan']['mechanism_key'] if chosen==validation else 'renewed_approach_preshape_ownership' if chosen==reentry else 'capture_approach_translation',abandon_if=dict(observable='batch_outcome',possible_values=['compliant_but_no_capture','target_joint_failure_persists','entry_not_reached'],alternative_method='reconstruct_capture_pose_and_possession',alternative_mechanism_key='capture_pose_and_observed_possession'),evidence_source=str(source.relative_to(PROJECT)),evidence_sha256=sha(source),selection_rules=rules,selection_observation=e['selection_observation'],chosen_plan=chosen,target_joint='right_finger1_joint2',discrimination=dict(registered_before_observation=True,observable='batch_outcome',preferred_values=['joint_success_observed'],alternative_values=['target_joint_failure_persists','joint_failure_replaced','compliant_but_no_capture','upstream_failure_precedes_intervention','entry_not_reached'],preferred_method='validate_and_advance_actual_bottleneck',alternative_method='reconstruct_capture_pose_and_possession'),inherited_counterexamples=[dict(source=str((SP/'batch_reviews'/f'{bid}.json').relative_to(PROJECT)),sha256=sha(SP/'batch_reviews'/f'{bid}.json'),reason='Full previous-batch failure and unknowns are inherited, not reset by new source version')]+b['plan'].get('inherited_counterexamples',[]),input_cutoff='current permitted images/q and command history; pre-action only',positive_prediction='frozen joint-second feasibility reproduces on unseen layout, with no previous ball loss',negative_prediction='missing capture or continued joint anomaly rejects present local correction; move to complete pose/possession method',abstention='no timely final command, no measured response, missing audit or prefix mismatch remains unknown',qualification='five fresh validation layouts >=4Q1 and M required; joint-second coverage separately reported; no official qualification or mixed-version claim',scope='normal Full original scoring60/20Hz1190ticks K1; all failures charged',assignment_randomization_seed=270003 if chosen==alternative else None,cost=dict(runs=len(chosen['slots']),steps=1190*len(chosen['slots']),per_run_max_seconds=1800))
 path=SP/'plans'/f'after_{bid}.json'
 if path.exists() and read(path)!=p:raise LabError('Existing next plan differs; explicit replacement needed')
 if not path.exists():write(path,p)
 return path
if __name__=='__main__':
 import sys
 p=build(sys.argv[1],sys.argv[2]);print(p)
 if '--register' in sys.argv[3:]:
  b=register_plan(p);print(b['id'],[(c['id'],c['arm'],c['episodes']) for c in b['cards']])
