"""The real H010 rejection selects an independently checked approach redesign."""
import random
from pathlib import Path
from b2d.lab.core import PROJECT,read,write,sha,LabError
from .state import SP,candidate_hash,budget
from .auto_state import register_plan
from .stop_policy import admit_batch


def choose(observation):
    if observation.get('joint_success'):return 'independent_validation'
    if observation.get('preload_rejected') and observation.get('protected_command_opportunity') and observation.get('affected_approach_case'):return 'cartesian_approach_trial'
    return 'offline_capture_rebuild'


def admit(path):
    plan=read(path);source=PROJECT/plan['evidence_source'];evidence=read(source)
    if sha(source)!=plan['evidence_sha256'] or choose(evidence['selection_observation'])!='cartesian_approach_trial':raise LabError('Actual evidence selects another experiment')
    proof=PROJECT/plan['control_opportunity']['source']
    if sha(proof)!=plan['control_opportunity']['sha256']:raise LabError('Protected command evidence changed')
    if candidate_hash(PROJECT/plan['candidates']['B']['path'])!=read(proof)['candidate_sha256']:raise LabError('Candidate changed since replay')
    admit_batch(budget(),len(plan['slots']))
    return register_plan(Path(path))


def build(lock):
    dest=SP/'plans/H011.json'
    if dest.exists():return dest
    direct_path=SP/'preload_audits/G010_review_v2.json';direct=read(direct_path);proof_path=SP/'cartesian_probe.json';proof=read(proof_path);affected=read(SP/'segment_failures/G035.json');approach=next(x for x in affected['blocks'] if x['stage']=='approach')
    usable=[r for r in proof['rows'] if r['admission']['accepted'] and r['first_command'] and r['first_command']['candidate_report']['status']=='executing' and r['first_command']['difference_rad']>1e-7 and r['first_command']['parent_reconstruction_error_rad']<=.03]
    obs=dict(joint_success=any(r['joint_second'] is True for r in direct['rows']),preload_rejected=direct['discrimination']['verdict']=='reject_preferred',protected_command_opportunity=len(usable)>=2,affected_approach_case=approach['object_translation_m']>.005 and any(r['card']=='G035' for r in usable))
    if choose(obs)!='cartesian_approach_trial':raise LabError('Evidence requires '+choose(obs))
    candidates={a:dict(path='research/work/golf27/B/rep1/'+n,sha256=candidate_hash(PROJECT/'research/work/golf27/B/rep1'/n)) for a,n in [('A','mesh_preload_v1'),('B','mesh_cartesian_v1')]};seed=random.SystemRandom().getrandbits(64);order=['A','B'];random.Random(seed).shuffle(order);selected=dict(method='mesh_cartesian_v1',design='randomized_fresh_layouts_fixed_orientation_approach',candidates=candidates,slots=[dict(arm=a,layout_offset=i) for i,a in enumerate(order)]);counter=dict(obs,affected_approach_case=False);alternative=dict(method='offline_capture_rebuild',design='offline_only',candidates={},slots=[])
    paths=[direct_path,proof_path,SP/'segment_failures/G035.json',SP/'segment_failures/G038.json',SP/'segment_failures/G040.json',SP/'capture_refresh_probe.json',SP/'tripod_probe_v2.json',SP/'open_sweep_probe_v2.json',SP/'stop_before_midnight.json'];refs=[dict(source=str(p.relative_to(PROJECT)),sha256=sha(p)) for p in paths];evidence=SP/'evidence/H011_selection.json'
    write(evidence,dict(selection_observation=obs,sources=refs,selected=choose(obs),counterexample_test=dict(before=choose(obs),after=choose(counter),removed='G035 measured preclosure ball displacement with admitted approach alternative'),why='A verified timely preload still yielded an empty lift. Rebuild the approach path while retaining the exact capture and transport targets; nominal rotation/path checks can distinguish unintended sweep from residual capture failure.',strongest_alternative='localization and realized contact support dominate; G040 remained empty despite only2.27mm capture-reference error',rejected_options=['increase preload alpha after the observed null result','deploy current wrist-only refresh with observed50mm errors','deploy three-finger endpoint search with no10mm table-margin solution','relax the G038 box-envelope rejection'],limits='G038 remains rejected by original protection; this is not a repair proven for that case. First differences are7.6–16.4mrad, below the30mrad meaningful-motion threshold; actual later movement must be measured. Replayed commands do not establish candidate dynamics. Two fresh layouts only; no qualification.'))
    plan=dict(**selected,tools_lock=lock,causal_scope='layout_level_only',mechanism_key='complete_capture_visual_trial_lift',target_joint='right_finger1_joint2',evidence_source=str(evidence.relative_to(PROJECT)),evidence_sha256=sha(evidence),selection_observation=obs,selection_rules=[dict(when=obs,plan=selected),dict(when=counter,plan=alternative)],chosen_plan=selected,control_opportunity=dict(source=str(proof_path.relative_to(PROJECT)),sha256=sha(proof_path)),abandon_if=dict(observable='cartesian_outcome',possible_values=['controlled_descent_empty_lift'],alternative_method='rebuild_grasp_and_feedback',alternative_mechanism_key='capture_state_feedback_rebuild'),discrimination=dict(registered_before_observation=True,observable='cartesian_outcome',preferred_values=['joint_second_confirmed','compliant_ball_lift'],alternative_values=['controlled_descent_empty_lift'],preferred_method='freeze_and_validate_capture_or_holding',alternative_method='rebuild_grasp_and_feedback'),inherited_counterexamples=[dict(**r,reason='Prior failure and unknown evidence retained; no version reset') for r in refs],assignment=dict(seed=seed,order=order,scope='allocation only'),input_cutoff='current legal q, five RGB and own command history; no evaluation truth',positive_prediction='Admitted fixed-orientation descent avoids an early sweep and allows capture with the existing closure targets',negative_prediction='If direct changed commands and timely movement give a controlled descent but still an empty lift, stop changing descent parameters and rebuild grasp/contact feedback',abstention='no transformed route, unmatched prefix, motion below30mrad, late change or early fault leaves mechanism unknown; all allocations count',additional_observables=dict(command_equality_rad=1e-6,meaningful_motion_rad=.03,motion_persistence_steps=3,minimum_lead_steps=6,orientation_tolerance_rad=.08,object_lift_m=.025,empty_object_rise_m=.010),cost=dict(runs=2,policy_steps=2380,per_run_seconds=900),stop_source=dict(path=str((SP/'stop_before_midnight.json').relative_to(PROJECT)),sha256=sha(SP/'stop_before_midnight.json')),qualification='development only; independent validation not consumed',difference='Only admitted overhead branch and Cartesian descent; exact original close and downstream joint targets retained, all guards unchanged')
    write(dest,plan);return dest

if __name__=='__main__':
    import sys
    path=build(sys.argv[1]);print(path)
    if '--register' in sys.argv:print(admit(path)['id'])
