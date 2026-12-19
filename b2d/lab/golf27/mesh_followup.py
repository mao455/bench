"""H008: execute a complete golf segment after actual suffix command proof."""
import random
from b2d.lab.core import PROJECT,read,write,sha,LabError
from .state import SP,candidate_hash
from .scoped_suffix_admission import timely_rows


def choice(observation):
    if observation.get('joint_success'):return 'independent_validation'
    if observation.get('timely_active_suffix') and observation.get('complete_nominal_routes') and observation.get('current_cross_view_hypotheses'):return 'complete_golf_segment_trial'
    return 'offline_entry_or_control_rebuild'


def build(lock):
    destination=SP/'plans/H008.json'
    if destination.exists():return destination
    proof_path=SP/'mesh_suffix_replay.json';proof=read(proof_path);route_path=SP/'mesh_route_v3_probe.json';routes=read(route_path);vision_path=SP/'multi_view_probe.json';vision=read(vision_path);scope_path=SP/'decision_scopes_v2/G007.json';scope=read(scope_path);review=read(SP/'batch_reviews/G007.json')
    observation=dict(joint_success=any(x['joint_second'] for x in review['groups'].values()),timely_active_suffix=bool(timely_rows(proof)),complete_nominal_routes=bool(routes['nominal_routes']),current_cross_view_hypotheses=bool(vision['observed_rows']) and vision['over18mm']==0)
    if choice(observation)!='complete_golf_segment_trial':raise LabError('Evidence requires '+choice(observation))
    parent=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';child=PROJECT/'research/work/golf27/B/rep1/mesh_segment_v1';candidates={a:dict(path=str(p.relative_to(PROJECT)),sha256=candidate_hash(p)) for a,p in [('A',parent),('B',child)]}
    seed=random.SystemRandom().getrandbits(64);order=['A','A','B','B'];random.Random(seed).shuffle(order);chosen=dict(method='mesh_segment_v1',design='randomized_fresh_layouts_complete_golf_segment',candidates=candidates,slots=[dict(arm=a,layout_offset=i) for i,a in enumerate(order)])
    counter=dict(observation,timely_active_suffix=False);alternative=dict(method=choice(counter),design='offline_only_no_timely_control',candidates={},slots=[])
    refs=[dict(source=str(p.relative_to(PROJECT)),sha256=sha(p)) for p in [proof_path,route_path,vision_path,scope_path,SP/'batch_reviews/G006.json',SP/'batch_reviews/G007.json']];evidence=SP/'evidence/H008_selection.json';write(evidence,dict(selection_observation=observation,selected=choice(observation),sources=refs,rejected_options=['another_same_posture_reentry','deploy_single_view_hough_identity','use_closed_hand_geometry_as_complete_route'],why='H006 timely posture changes failed to capture; H007 never changed source. Current complete segment has cross-view entry and genuine production suffix commands before historical first failures. Normal Full must now test actual finger/arm movement, visual trial lift and compliant delivery.',scope='all prior data are development; zero observed errors in selected cross-view hypotheses is not a certified bound or independent validation',counterexample_test=dict(removed='timely active production suffix command',before=choice(observation),after=choice(counter),registration_changes='4 new allocations versus no allocation')))
    negative=['target_joint_failure_persists','joint_failure_replaced','compliant_but_no_capture']
    plan=dict(**chosen,causal_scope='layout_level_only',tools_lock=lock,mechanism_key='complete_capture_visual_trial_lift',target_joint='right_finger1_joint2',evidence_source=str(evidence.relative_to(PROJECT)),evidence_sha256=sha(evidence),selection_observation=observation,selection_rules=[dict(when=observation,plan=chosen),dict(when=counter,plan=alternative)],chosen_plan=chosen,decision_scope=dict(source=str(scope_path.relative_to(PROJECT)),sha256=sha(scope_path)),control_opportunity=dict(source=str(proof_path.relative_to(PROJECT)),sha256=sha(proof_path)),abandon_if=dict(observable='batch_outcome',possible_values=negative,alternative_method='rebuild_from_first_measured_capture_or_execution_failure',alternative_mechanism_key='measured_failure_specific_rebuild'),discrimination=dict(registered_before_observation=True,observable='batch_outcome',preferred_values=['joint_success_observed'],alternative_values=negative,preferred_method='freeze_and_independently_validate_compliant_golf',alternative_method='rebuild_from_first_measured_capture_or_execution_failure'),inherited_counterexamples=[dict(**r,reason='Posture failure, source nonarrival and geometry/observer limitations remain inherited') for r in refs],input_cutoff='current five RGB, measured q, old commands, nominal public robot/camera priors and the existing current-query ACT chunk; actual camera perturbations, object truth and result labels excluded',positive_prediction='current cross-view entry permits early protected final command; new open/close geometry and a short measured trial lift enable retained-first-ball compliant strict golf delivery',negative_prediction='timely motion without holding or compliance rejects this complete segment as sufficient; diagnose first actual event rather than increase an old posture threshold',abstention='unreached, late real motion, ambiguous identity and prefix mismatch remain unknown mechanisms; all allocations count for net delivery',difference='B replaces one complete golf motion segment, preserves parent first-ball prefix and all final-command protections; A remains act_entry_tracking_v1',motion_thresholds=dict(rad=.03,persistence_physics_steps=3,lead_physics_steps=6),assignment=dict(seed=seed,order=order,scope='allocation only, never policy input'),cost=dict(runs=4,policy_steps=4760,per_run_seconds=1800),qualification='development design batch, not independent validation; original strict/native/Q1/M/J qualification unchanged')
    write(destination,plan);return destination

if __name__=='__main__':
    import sys
    path=build(sys.argv[1]);print(path)
    if '--register' in sys.argv[2:]:
        from .scoped_suffix_admission import admit
        batch=admit(path);print(batch['id'],[(c['id'],c['arm'],c['episodes']) for c in batch['cards']])
