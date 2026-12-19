"""One evidence-driven comparison after H005; not a prefilled run queue."""
import random
from b2d.lab.core import *
from .state import SP,candidate_hash
from .auto_state import choose_plan,register_plan

def kind(observation):
 if observation['any_joint_second']:return 'validation'
 if observation['history_requires_entry_repair']:
  if observation['source_repair_prefix_verified']:return 'source'
  raise LabError('Entry must be repaired; no admissible candidate supplied')
 if observation['current_posture_reentry_prefix_verified']:return 'composition'
 if observation['source_repair_prefix_verified']:return 'source'
 raise LabError('Need another discriminating design')

def build(bid,lock):
 if bid!='G005':raise LabError('This comparison uses H005 evidence; later evidence requires a new research choice')
 dest=SP/'plans'/f'composition_after_{bid}.json'
 if dest.exists():return dest
 batch=read(SP/'batches'/f'{bid}.json');rp=SP/'batch_reviews'/f'{bid}.json';r=read(rp);records=[read(SP/'records'/f'golf27_{c["id"]}.json') for c in batch['cards']]
 if any(v.get('status')!='complete' for v in records):raise LabError('Incomplete physical audit')
 wins=[c['candidate'] for c,v in zip(batch['cards'],records) if v.get('joint_event_success') is True];suffix_path=SP/'composed_suffix_replay.json';suffix=read(suffix_path);source_path=SP/'replays/G018_source_hypotheses.json';source=read(source_path);hist=r.get('history_decision') or read(SP/'choices_after_evidence'/f'{bid}.json')['history']['decision'];shared_path=SP/'composed_reentry_replay.json';shared=read(shared_path)['records'];timely=[v['card'] for v in shared if v['first_command'] is not None and v['lead_physics_steps'] is not None and v['lead_physics_steps']>=6 and v['parent_reconstruction_max_rad']<=1e-6]
 obs=dict(any_joint_second=bool(wins),history_requires_entry_repair=hist.get('research_action')=='backtrack_entry',current_posture_reentry_prefix_verified=suffix['first_command'] is not None and suffix['parent_reconstruction_max_rad']<=1e-6 and suffix['lead_physics_steps']>=6,source_repair_prefix_verified=source['first_command'] is not None and source['maximum_parent_reconstruction_error_rad']<=1e-6)
 seed=random.SystemRandom().getrandbits(64);order=['A','A','B','B'];random.Random(seed).shuffle(order)
 root=PROJECT/'research/work/golf27/B/rep1'
 def option(method,base,child,design):
  paths={'A':root/base,'B':root/child};return dict(method=method,design=design,candidates={a:dict(path=str(p.relative_to(PROJECT)),sha256=candidate_hash(p)) for a,p in paths.items()},slots=[dict(arm=a,layout_offset=i) for i,a in enumerate(order)])
 options=dict(composition=option('thumb_reentry_v1','thumb_opposition_v1','thumb_reentry_v1','randomized_new_layouts_same_initial_posture_new_reentry'),source=option('precontact_source_v1','act_entry_tracking_v1','precontact_source_v1','randomized_new_layouts_precontact_source_domain'))
 if wins:
  p=Path(wins[0]);options['validation']=dict(method=p.name+'_independent_validation',design='five_fresh_layouts_frozen_candidate',candidates={'B':dict(path=str(p.relative_to(PROJECT)),sha256=candidate_hash(p))},slots=[dict(arm='B',layout_offset=i) for i in range(5)])
 selected_kind=kind(obs);chosen=options[selected_kind];counter=dict(obs,current_posture_reentry_prefix_verified=False);counter_kind=kind(counter)
 evidence_path=SP/'evidence'/f'{bid}_composition_choice.json';ev=dict(batch=bid,selection_observation=obs,selected_kind=selected_kind,history_decision=hist,review_source=str(rp.relative_to(PROJECT)),review_sha256=sha(rp),suffix_source=str(suffix_path.relative_to(PROJECT)),suffix_sha256=sha(suffix_path),source_repair_source=str(source_path.relative_to(PROJECT)),source_repair_sha256=sha(source_path),shared_reentry_source=str(shared_path.relative_to(PROJECT)),shared_reentry_sha256=sha(shared_path),timely_reentry_cards=timely,independent_layouts=len({read(SP/'cards'/f'{cid}.json')['episodes'][0] for cid in timely}),strongest_alternative=options['source'],priority_exception='The source contradiction destroys one current-layout entry. Five independent layouts have a timely reentry command before a hard joint failure; the complete current thumb-posture suffix now reproduces exactly and differs90physical steps before G020 fault. Test this compliance bottleneck first; keep the implemented source repair and its failed JPEG replay.',counterexample_test=dict(removed='current-posture G020 reentry witness, older witnesses retained',before_method=chosen['method'],after_method=options[counter_kind]['method'],candidate_changes=chosen['candidates']!=options[counter_kind]['candidates']),limitations='Different layouts; no matched physical counterfactual. G018 had no thumb intervention and cannot falsify the posture. Reentry H003 nonarrival remains inherited.')
 write(evidence_path,ev)
 rules=[dict(when=obs,plan=chosen)]
 if counter!=obs:rules.append(dict(when=counter,plan=options[counter_kind]))
 source_chosen=selected_kind=='source';mechanism='precontact_source_admission' if source_chosen else 'renewed_approach_preshape_ownership';positive=['joint_success_observed']+(['entry_repaired_observed'] if source_chosen else []);negative=['source_domain_unreached','source_intervention_did_not_repair_entry'] if source_chosen else ['target_joint_failure_persists','joint_failure_replaced','compliant_but_no_capture','upstream_failure_precedes_intervention','entry_not_reached']
 p=dict(**chosen,tools_lock=lock,mechanism_key=mechanism,target_joint='right_finger2_joint3',abandon_if=dict(observable='batch_outcome',possible_values=negative,alternative_method='replace_capture_observation_and_sequencing',alternative_mechanism_key='complete_capture_state_control'),evidence_source=str(evidence_path.relative_to(PROJECT)),evidence_sha256=sha(evidence_path),selection_rules=rules,selection_observation=obs,chosen_plan=chosen,discrimination=dict(registered_before_observation=True,observable='batch_outcome',preferred_values=positive,alternative_values=negative,preferred_method='independent_validation',alternative_method='replace_capture_observation_and_sequencing'),inherited_counterexamples=[dict(source=str(p.relative_to(PROJECT)),sha256=sha(p),reason='Inherited whole-thumb negative result and same-mechanism H003 nonarrival') for p in [rp,SP/'batch_reviews/G003.json']]+batch['plan'].get('inherited_counterexamples',[]),input_cutoff='current legal q/RGB/history and one existing ACT proposal, no new query',positive_prediction='restored protected posture has timely physical response and preserves compliant retained-first-ball/golf delivery',negative_prediction='continued failure after actual reentry rejects this ACT capture-sequencing repair; no threshold sweep',abstention='unreached, no final command or insufficient motion lead is unknown; two inherited unreachable batches force entry repair',difference='A frozen whole-thumb posture; B only readmits its existing complete posture on the unchanged measured reentry rule',assignment=dict(seed=seed,order=order,scope='allocation only, never policy input'),cost=dict(runs=len(chosen['slots']),policy_steps=1190*len(chosen['slots']),per_run_seconds=1800),qualification='original Q1/M/J and new-layout gates retained; these are design trials, not independent validation')
 write(dest,p);return dest
if __name__=='__main__':
 import sys
 p=build(sys.argv[1],sys.argv[2]);print(p)
 if '--register' in sys.argv[3:]:
  b=register_plan(p);print(b['id'],[(c['id'],c['arm'],c['episodes']) for c in b['cards']])
