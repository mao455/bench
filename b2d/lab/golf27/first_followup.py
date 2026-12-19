"""Build the concrete first post-H001 plan from its complete frozen evidence."""
import random
from b2d.lab.core import *
from .state import SP,CANDIDATES,candidate_hash
from .auto_state import choose_plan,register_plan

def build(lock):
 source=SP/'evidence/G001.json';e=read(source);review=read(SP/'batch_reviews/G001-audit-v2.json');replay=read(SP/'reference_replay.json')
 if not e['selection_observation']['audit_complete']:raise LabError('Complete H001 physical review required')
 if len(replay['records'])!=4:raise LabError('Replay must include all H001 allocations')
 order=['A','A','B','B'];random.Random(20261219).shuffle(order);slots=[dict(arm=a,layout_offset=i) for i,a in enumerate(order)]
 def candidates(child):return {a:dict(path=str(p.relative_to(PROJECT)),sha256=candidate_hash(p)) for a,p in [('A',CANDIDATES['A']),('B',child)]}
 options=[dict(method='act_entry_tracking_v1',candidates=candidates(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'),slots=slots,design='preregistered_balanced_randomized_new_layouts'),dict(method='shape_entry_ablation_v1_validation',candidates=candidates(CANDIDATES['B']),slots=slots,design='independent_new_layout_feasibility_validation')]
 rules=[dict(when={'challenger_joint_feasible':False,'audit_complete':True},plan=options[0]),dict(when={'challenger_joint_feasible':True,'audit_complete':True},plan=options[1])];selected=choose_plan(e['selection_observation'],rules)
 predecessor=PROJECT/'runs/lab/studies/attempt27/batch_reviews/S008.json'
 p=dict(**selected,tools_lock=lock,mechanism_key='bounded_finger_reference_reserve',abandon_if=dict(observable='batch_outcome',possible_values=['target_joint_failure_persists','compliant_but_no_capture','upstream_failure_precedes_intervention'],alternative_method='rebuild_earliest_approach_and_possession_handoff',alternative_mechanism_key='observed_grasp_and_possession_transition'),evidence_source=str(source.relative_to(PROJECT)),evidence_sha256=sha(source),selection_rules=rules,selection_observation=e['selection_observation'],chosen_plan=selected,target_joint='right_finger1_joint2',discrimination=dict(registered_before_observation=True,observable='batch_outcome',preferred_values=['joint_success_observed'],alternative_values=['target_joint_failure_persists','joint_failure_replaced','compliant_but_no_capture','upstream_failure_precedes_intervention','entry_not_reached'],preferred_method='independent_frozen_candidate_validation',alternative_method='rebuild_earliest_approach_and_possession_handoff'),inherited_counterexamples=[dict(source=str(predecessor.relative_to(PROJECT)),sha256=sha(predecessor),reason='S008 inset did not establish joint-compliant delivery; this bounded reference hypothesis cannot reset that failure by changing name or reserve'),dict(source=str((SP/'batch_reviews/G001-audit-v2.json').relative_to(PROJECT)),sha256=sha(SP/'batch_reviews/G001-audit-v2.json'),reason='H001 mismatched prefixes; nonthumb ablation does not isolate thumb causation; earlier first-ball failure remains outside this intervention')],input_cutoff='current legal RGB/q/history only; intervention at actual new ACT call and completed bridge, never a fixed policy tick',control_difference='retain A nonthumb preshape; change only right thumb joint2 final reference using current velocity and lag; retain original bounds/slew and recheck complete path',positive_prediction='pointwise joint-second feasibility exists in B; then independent frozen revalidation',negative_prediction='early thumb change with physical response but thumb failure persists, or capture lost: abandon this local reference fix, inspect approach/possession',abstention='incomplete recording, no final change, response too late, or unmapped mixture remains unknown; unmatched prefix never creates a causal paired counterfactual',motion_thresholds=dict(rad=.03,persistence_physics_steps=3,lead_physics_steps=6),cost=dict(allocations=4,charged_steps=4760,maximum_wall_s=7200),exit='original protections, native early stop and1190ticks',layout_assignment=dict(randomization_seed=20261219,scope='registration only, never sent to policy',order=order),research_rationale='H001 provided zero compliant challenger second-ball events; retain useful nonthumb shape while testing earlier thumb own reference. Historical S0098/14 thumb-first and replay shows intervention before risk on compliant entrance trajectories. Rival: external loads/approach geometry; strong G002 first-ball and G003 missing-golf counterexamples are retained, not explained away.')
 dest=SP/'plans/H002.json'
 if dest.exists() and read(dest)!=p:raise LabError('Plan already exists with different frozen inputs')
 if not dest.exists():write(dest,p)
 return dest
if __name__=='__main__':
 import sys
 p=build(sys.argv[1]);print(p)
 if '--register' in sys.argv[2:]:
  b=register_plan(p);print(b['id'],[(c['id'],c['arm'],c['episodes']) for c in b['cards']])
