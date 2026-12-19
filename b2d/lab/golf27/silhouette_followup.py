"""H009 selection binds corrected ownership, legal observer and two real suffixes."""
import random
from pathlib import Path
from b2d.lab.core import PROJECT,read,write,sha,LabError
from .state import SP,candidate_hash
from .auto_state import register_plan


def timely(proof):
    return [r for r in proof.get('rows',[]) if r.get('first_command',{} ) and r['first_command'].get('controller_active') is True and r['first_command'].get('maximum_difference_rad',0)>1e-7 and r.get('lead_physics_steps') is not None and r['lead_physics_steps']>=6 and r.get('extra_ACT_calls')==0]


def choose(obs):
    if obs.get('joint_success'):return 'independent_validation'
    if obs.get('outer_segment_arrivals')==0 and obs.get('new_current_view_hypotheses') and obs.get('novel_timely_suffix') and obs.get('known_large_identity_errors')==0:return 'stereo_silhouette_entry_trial'
    return 'offline_observation_or_route_rebuild'


def admit(path):
    p=read(path);proof_path=PROJECT/p['control_opportunity']['source'];proof=read(proof_path);evidence=read(PROJECT/p['evidence_source']);ownref=next(r for r in evidence['sources'] if r['source'].endswith('ownership_reviews/G008.json'))
    if sha(PROJECT/ownref['source'])!=ownref['sha256'] or sha(proof_path)!=p['control_opportunity']['sha256']:raise LabError('Evidence changed')
    if choose(evidence['selection_observation'])!='stereo_silhouette_entry_trial' or not timely(proof):raise LabError('No admitted novel observation/control opportunity')
    for arm,key in [('A','reference_candidate_sha256'),('B','candidate_sha256')]:
        if candidate_hash(PROJECT/p['candidates'][arm]['path'])!=proof[key] or proof[key]!=p['candidates'][arm]['sha256']:raise LabError('Candidate drift after actual pair suffix proof')
    a=PROJECT/p['candidates']['A']['path'];b=PROJECT/p['candidates']['B']['path']
    for source in a.iterdir():
        if source.is_file() and source.suffix in ['.py','.json'] and source.name!='controller.py':
            if not (b/source.name).exists() or sha(source)!=sha(b/source.name):raise LabError('Unexpected grasp/protection/prefix change: '+source.name)
    return register_plan(Path(path))


def build(lock):
    dest=SP/'plans/H009.json'
    if dest.exists():return dest
    ownership=SP/'ownership_reviews/G008.json';own=read(ownership);vision_path=SP/'silhouette_probe.json';vision=read(vision_path);proof_path=SP/'silhouette_pair_suffix_replay.json';proof=read(proof_path);review=read(SP/'batch_reviews/G008.json')
    novel=[r for r in timely(proof) if r['first_command'].get('reference_active') is False]
    obs=dict(joint_success=any(r['joint_second'] for r in review['groups'].values()),outer_segment_arrivals=own['entry']['arrivals'],new_current_view_hypotheses=vision['accepted']>0,known_large_identity_errors=vision['over18mm'],novel_timely_suffix=bool(novel))
    if choose(obs)!='stereo_silhouette_entry_trial':raise LabError('Evidence selects '+choose(obs))
    candidates={arm:dict(path='research/work/golf27/B/rep1/'+name,sha256=candidate_hash(PROJECT/'research/work/golf27/B/rep1'/name)) for arm,name in [('A','mesh_segment_v1'),('B','mesh_silhouette_v1')]};seed=random.SystemRandom().getrandbits(64);order=['A','A','B','B'];random.Random(seed).shuffle(order);chosen=dict(method='mesh_silhouette_v1',design='randomized_fresh_layouts_stereo_observation',candidates=candidates,slots=[dict(arm=a,layout_offset=i) for i,a in enumerate(order)]);counter=dict(obs,novel_timely_suffix=False);alternative=dict(method=choose(counter),design='offline_only',candidates={},slots=[])
    paths=[ownership,vision_path,proof_path,SP/'batch_reviews/G008.json',SP/'support_envelope_probe.json'];refs=[dict(source=str(p.relative_to(PROJECT)),sha256=sha(p)) for p in paths];evidence=SP/'evidence/H009_selection.json';write(evidence,dict(selection_observation=obs,sources=refs,selected=choose(obs),alternative_if_timely_command_removed=choose(counter),rejected_options=['blindly repeat no-takeover H008','relax 3mm support clearance using uncertified invariant-housing bound','infer grasp failure from inherited thumb commands'],why='H008 outer segment 0 entries/0 changes. Stereo-cap interpolation and wrist disagreement precede any new grasp. Current paired silhouettes create a new timely protected command opportunity while preserving grasp and protections. No response or holding is inferred from replay.',known_limitations='G032 remains unobserved; high-support G029 remains route-blocked. Development observer errors do not certify unseen layouts. Prefix mismatch remains layout-level only.'))
    negatives=['target_joint_failure_persists','joint_failure_replaced','compliant_but_no_capture']
    plan=dict(**chosen,causal_scope='layout_level_only',tools_lock=lock,mechanism_key='complete_capture_visual_trial_lift',target_joint='right_finger1_joint2',evidence_source=str(evidence.relative_to(PROJECT)),evidence_sha256=sha(evidence),selection_observation=obs,selection_rules=[dict(when=obs,plan=chosen),dict(when=counter,plan=alternative)],chosen_plan=chosen,control_opportunity=dict(source=str(proof_path.relative_to(PROJECT)),sha256=sha(proof_path)),abandon_if=dict(observable='batch_outcome',possible_values=negatives,alternative_method='rebuild_from_first_measured_segment_failure',alternative_mechanism_key='measured_segment_failure_rebuild'),discrimination=dict(registered_before_observation=True,observable='batch_outcome',preferred_values=['joint_success_observed'],alternative_values=negatives,preferred_method='freeze_and_independently_validate_compliant_golf',alternative_method='rebuild_from_first_measured_segment_failure'),inherited_counterexamples=[dict(**r,reason='Unreached segment, observation limitations and unchanged high-support exclusion remain inherited') for r in refs],input_cutoff='current RGB/q/commands/history, current-query ACT predictions and nominal priors; no truth/identity/layout/result inputs',difference='A and B have identical baseline, complete grasp, M/limits/slew/support checks; B changes stereo target evidence from dense cap disparity to paired silhouette disparity; target/route logging added without extra inference',positive_prediction='B creates verified current-target route entry, timely measured motion and retained-first-ball compliant strict golf',negative_prediction='timely segment motion with no holding or violation requires changing grasp/approach/execution; no takeover requires changing entry conditions rather than concluding grasp mechanism failure',abstention='no final changed command, late actual motion, ambiguous identity and unmatched prefix cannot settle physical mechanism',motion_thresholds=dict(rad=.03,persistence_physics_steps=3,lead_physics_steps=6),assignment=dict(seed=seed,order=order,scope='allocation only'),cost=dict(runs=4,policy_steps=4760,per_run_seconds=1800),qualification='development comparison, not independent validation; unchanged native/strict/Q1/M/J qualifications')
    write(dest,plan);return dest

if __name__=='__main__':
    import sys
    p=build(sys.argv[1]);print(p)
    if '--register' in sys.argv[2:]:
        batch=admit(p);print(batch['id'],[(c['id'],c['arm'],c['episodes']) for c in batch['cards']])
