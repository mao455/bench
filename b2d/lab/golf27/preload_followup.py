"""H010: real empty-lift evidence selects a bounded closure experiment."""
import random
from pathlib import Path
from b2d.lab.core import PROJECT,read,write,sha,LabError
from .state import SP,candidate_hash
from .auto_state import register_plan


def choice(obs):
    if obs.get('joint_success'):return 'independent_validation'
    if obs.get('measured_empty_lifts',0)>=2 and obs.get('timely_closing_command') and obs.get('shared_route_contract_fixed'):return 'bounded_preload_trial'
    return 'rebuild_capture_localization_or_approach'


def timely(proof):
    row=proof.get('first_30mrad_command')
    return bool(proof.get('kind')=='same_input_candidate_pair_closing_boundary' and proof.get('admission',{}).get('accepted') is True and row and row['candidate_report'].get('status')=='executing' and proof.get('lead_to_trial_physics_steps',0)>=6 and proof.get('extra_ACT_calls')==0)


def admit(path):
    p=read(path);source=PROJECT/p['evidence_source'];evidence=read(source);proof_path=PROJECT/p['control_opportunity']['source'];proof=read(proof_path)
    if sha(source)!=p['evidence_sha256'] or sha(proof_path)!=p['control_opportunity']['sha256']:raise LabError('Evidence drift')
    if choice(evidence['selection_observation'])!='bounded_preload_trial' or not timely(proof):raise LabError('No timely protected closure opportunity')
    a=PROJECT/p['candidates']['A']['path'];b=PROJECT/p['candidates']['B']['path']
    if candidate_hash(b)!=proof['candidate_sha256']:raise LabError('Candidate changed after actual boundary proof')
    if (b/'controller.py').read_text()!=(a/'controller.py').read_text().replace('from mesh_arm_route import plan','from preload_route import plan'):raise LabError('Unexpected outer controller difference')
    for file in a.iterdir():
        if file.is_file() and file.suffix in ['.py','.json'] and file.name!='controller.py':
            if not (b/file.name).exists() or sha(file)!=sha(b/file.name):raise LabError('Unexpected common-prefix or protection difference: '+file.name)
    return register_plan(Path(path))


def build(lock):
    dest=SP/'plans/H010.json'
    if dest.exists():return dest
    review_path=SP/'batch_reviews/G009.json';review=read(review_path);proof_path=SP/'preload_segment_replay_v2.json';proof=read(proof_path);failures=[read(SP/'segment_failures'/f'{c}.json') for c in ['G033','G035']];route_path=SP/'short_route_probe.json';routes=read(route_path)
    fixed=all(any(x['method']=='equivalent_time_checked' and x['route'] is not None and all(w['minimum_ticks']+8<=100 for w in x['stage_times']) for x in r['comparisons']) for r in routes['rows'])
    obs=dict(joint_success=any(r['joint_second'] for r in review['groups'].values()),measured_empty_lifts=sum(r['signature']=='palm_lift_without_object_lift' for r in failures),timely_closing_command=timely(proof),shared_route_contract_fixed=fixed)
    if choice(obs)!='bounded_preload_trial':raise LabError('Evidence requires '+choice(obs))
    candidates={arm:dict(path='research/work/golf27/B/rep1/'+name,sha256=candidate_hash(PROJECT/'research/work/golf27/B/rep1'/name)) for arm,name in [('A','mesh_short_route_v1'),('B','mesh_preload_v1')]};seed=random.SystemRandom().getrandbits(64);order=['A','A','B','B'];random.Random(seed).shuffle(order);chosen=dict(method='mesh_preload_v1',design='randomized_fresh_layouts_bounded_closure',candidates=candidates,slots=[dict(arm=a,layout_offset=i) for i,a in enumerate(order)]);counter=dict(obs,timely_closing_command=False);alternative=dict(method=choice(counter),design='offline_only',candidates={},slots=[])
    paths=[review_path,proof_path,route_path,SP/'closure_margin_probe.json',SP/'segment_failures/G033.json',SP/'segment_failures/G035.json',SP/'ownership_reviews/G008.json'];refs=[dict(source=str(p.relative_to(PROJECT)),sha256=sha(p)) for p in paths];evidence=SP/'evidence/H010_selection.json';write(evidence,dict(selection_observation=obs,sources=refs,selected=choice(obs),counterexample_test=dict(before=choice(obs),after=choice(counter),removed='timely meaningful final closure command'),why='Two actual palm lifts left the ball on the table. Both methods correct inconsistent phase-time and path-following contracts. B alone adds checked bounded thumb/index motor preload; all guards and planned arm motions are shared.',strongest_alternative='capture-point error and pre-closure ball displacement dominate; extra closure still yields no object lift',rejected_options=['repeat stereo-observation changes after true segment entry','increase phase timeout','skip holding witness','increase preload repeatedly after one null result'],limitations='geometric grid coverage remains3/27; intervention is a bounded probe with uncertain capture domain, not a guaranteed error-tolerant grasp; layout-level randomized comparison only'))
    negatives=['target_joint_failure_persists','joint_failure_replaced','compliant_but_no_capture']
    plan=dict(**chosen,tools_lock=lock,causal_scope='layout_level_only',mechanism_key='complete_capture_visual_trial_lift',target_joint='right_finger1_joint2',evidence_source=str(evidence.relative_to(PROJECT)),evidence_sha256=sha(evidence),selection_observation=obs,selection_rules=[dict(when=obs,plan=chosen),dict(when=counter,plan=alternative)],chosen_plan=chosen,control_opportunity=dict(source=str(proof_path.relative_to(PROJECT)),sha256=sha(proof_path)),abandon_if=dict(observable='batch_outcome',possible_values=negatives,alternative_method='relocalize_or_rebuild_capture_after_measured_failure',alternative_mechanism_key='capture_state_feedback_rebuild'),discrimination=dict(registered_before_observation=True,observable='batch_outcome',preferred_values=['joint_success_observed'],alternative_values=negatives,preferred_method='freeze_and_independently_validate_compliant_golf',alternative_method='relocalize_or_rebuild_capture_after_measured_failure'),inherited_counterexamples=[dict(**r,reason='Prior empty lift, nonarrival, support and observation counterexamples remain inherited') for r in refs],input_cutoff='current legal five RGB/q, own commands/history and existing ACT query; nominal robot priors only; no privileged object/contact/run identity',difference='same perception, original qualified routes retained, infeasible phase routes reselected within same compute budget, checked joint-line tracking for both arms; B changes only closed-hand motor references on the same selected route after checking complete modified route',positive_prediction='verified preload command and actual finger response before trial lift enable ball/palm lift and retained-first-ball compliant golf delivery',negative_prediction='timely extra closing with no object lift rejects increasing preload; return to capture-point/approach/feedback. Lift without online holding witness requires observer work, not stronger closure.',abstention='no transformed route, no final preload change, no timely physical response or unmatched prefix leave the physical cause unknown; count all allocations',domain_prediction='bounded probe, geometric coverage uncertain; exact nominal endpoint alone is not sufficient capture evidence',additional_observables=dict(whole_segment='existing source-specific telemetry',direct_preload='compare recorded preload_reference_route and actual selected route at same measured closing inputs; do not count common segment takeover as direct preload',object_lift_m=.025,empty_lift_object_max_m=.010,minimum_palm_lift_m=.025,meaningful_command_rad=.03,minimum_lead_physics_steps=6),assignment=dict(seed=seed,order=order,scope='allocation only'),cost=dict(runs=4,policy_steps=4760,per_run_seconds=1800),qualification='development batch only; independent validation still reserved; original scoring retained')
    write(dest,plan);return dest

if __name__=='__main__':
    import sys
    p=build(sys.argv[1]);print(p)
    if '--register' in sys.argv[2:]:
        r=admit(p);print(r['id'],[(c['id'],c['arm'],c['episodes']) for c in r['cards']])
