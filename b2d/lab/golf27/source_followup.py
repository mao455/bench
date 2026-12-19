"""H006 backtracking: admit an executable source trial, not another posture retry."""
import random
from b2d.lab.core import PROJECT,read,write,sha,LabError
from .state import SP,candidate_hash
from .auto_state import register_plan

def kind(observation):
    if observation['joint_second']:return 'independent_validation'
    if not observation['capture_repair_failed']:return 'reassess_capture_evidence'
    if observation['capture_observer_admitted']:return 'replace_capture_sequence'
    if observation['source_command_verified'] and not observation['well_localized_rejections']:return 'precontact_source_trial'
    return 'offline_observation_rebuild'

def build(lock):
    dest=SP/'plans/H007.json'
    if dest.exists():return dest
    rp=SP/'batch_reviews/G006.json';review=read(rp)
    qp=SP/'source_quality_audit.json';quality=read(qp)
    sp=SP/'replays/G018_source_hypotheses.json';replay=read(sp)
    pp=SP/'plane_representation_probe.json';probe=read(pp)
    if review['outcome']!='target_joint_failure_persists' or sum(x['allocated'] for x in review['groups'].values())!=4:raise LabError('H006 evidence changed; reassess')
    if {x['card'] for x in quality['rows']}!={f'G{i:03d}' for i in range(1,25)}:raise LabError('Source audit must cover every completed allocation')
    # An observer hypothesis without identity/uncertainty admission is not an executable controller.
    admitted=any(r['report'].get('domain')=='admitted' for r in probe['rows'])
    obs=dict(joint_second=any(x['joint_second'] for x in review['groups'].values()),capture_repair_failed=True,
             capture_observer_admitted=admitted,source_command_verified=bool(replay['first_command'] and replay['maximum_parent_reconstruction_error_rad']<=1e-6),
             well_localized_rejections=sum(x['rejected_within_18mm'] for x in quality['rows']))
    selected=kind(obs)
    if selected!='precontact_source_trial':raise LabError('Evidence does not admit the source trial: '+selected)
    root=PROJECT/'research/work/golf27/B/rep1';seed=random.SystemRandom().getrandbits(64);order=['A','A','B','B'];random.Random(seed).shuffle(order)
    candidates={a:dict(path=str((root/name).relative_to(PROJECT)),sha256=candidate_hash(root/name)) for a,name in [('A','act_entry_tracking_v1'),('B','precontact_source_v1')]}
    chosen=dict(method='precontact_source_v1',design='randomized_fresh_layouts_source_admission_only',candidates=candidates,slots=[dict(arm=a,layout_offset=i) for i,a in enumerate(order)])
    counter=dict(obs,source_command_verified=False);alternate=dict(method=kind(counter),design='offline_only_no_admissible_command',candidates={},slots=[])
    ep=SP/'evidence/G006_source_choice.json'
    refs=[dict(source=str(p.relative_to(PROJECT)),sha256=sha(p)) for p in [rp,qp,sp,pp]]
    evidence=dict(selection_observation=obs,selected=selected,sources=refs,
                  rejected_options=['increase_reentry_count','retune_same_posture_threshold','unadmitted_complete_capture_observer'],
                  source_alarm_layouts=len({read(SP/'cards'/f'{r["card"]}.json')['episodes'][0] for r in quality['rows'] if r['alarms']}),
                  source_alarm_count=sum(len(r['alarms']) for r in quality['rows']),
                  priority_exception='H006 timely whole-posture readmission failed to capture in both B runs. Full capture replacement remains the main branch, but the RGB observer has only ambiguous hypotheses and cannot be admitted. Test the already implemented upstream source repair while rebuilding capture observation offline; this is not a claimed cure for H006 capture failure.',
                  earliest_source_witness=dict(card='G018',source_tick=replay['first_source_change'],first_command=replay['first_command']),
                  counterexample_test=dict(removed='G018 verified production suffix command opportunity',before=selected,after=kind(counter),actual_registration_changes=True),
                  limitations='18mm/50mm audit bands measure localization, not guaranteed capture. No alternate was available at historical alarms. Withholding a source may retain stale state and fail. New randomized layouts test net strategy results, not matched causal dynamics.')
    write(ep,evidence)
    negative=['source_domain_unreached','source_intervention_did_not_repair_entry']
    p=dict(**chosen,tools_lock=lock,mechanism_key='precontact_source_admission',target_joint='right_finger1_joint2',
           evidence_source=str(ep.relative_to(PROJECT)),evidence_sha256=sha(ep),selection_observation=obs,
           selection_rules=[dict(when=obs,plan=chosen),dict(when=counter,plan=alternate)],chosen_plan=chosen,
           abandon_if=dict(observable='batch_outcome',possible_values=negative,alternative_method='complete_capture_observation_and_sequencing',alternative_mechanism_key='complete_capture_state_control'),
           discrimination=dict(registered_before_observation=True,observable='batch_outcome',preferred_values=['joint_success_observed','entry_repaired_observed'],alternative_values=negative,preferred_method='independent_validation_or_capture_rebuild_after_verified_entry',alternative_method='complete_capture_observation_and_sequencing'),
           inherited_counterexamples=[dict(**r,reason='H006 negative result and source/observer limitations remain inherited') for r in refs]+[dict(source=str((SP/'batch_reviews/G003.json').relative_to(PROJECT)),sha256=sha(SP/'batch_reviews/G003.json'),reason='posture reentry nonarrival is not erased')],
           input_cutoff='current five RGB, measured q, previously accepted center, existing support fit, original detector proposals; no extra ACT/detector/calibration query',
           positive_prediction='source withheld before wrong goal; changed final command with subsequent first-ball Q1/M and legal handoff. Compliant joint-second triggers independent validation.',
           negative_prediction='if source changes but no issued change, or fresh source fails to restore entry, reject source-only repair as a sufficient remedy and rebuild observation/sequencing',
           abstention='unreached is not a mechanism refutation; failed same-input production reconstruction means command unknown; no matched-prefix causal inference',
           difference='A act_entry_tracking_v1; B changes only precontact upper-support source admission. Original lower-support rule and all motion protections retained.',
           motion_thresholds=dict(rad=.03,persistence_physics_steps=3,lead_physics_steps=6),
           assignment=dict(seed=seed,order=order,scope='allocation only; never policy input'),
           cost=dict(runs=4,policy_steps=4760,per_run_seconds=1800),qualification='design trials; not independent validation; original qualification gates unchanged')
    write(dest,p);return dest

if __name__=='__main__':
    import sys
    p=build(sys.argv[1]);print(p)
    if '--register' in sys.argv[2:]:
        batch=register_plan(p);print(batch['id'],[(c['id'],c['arm'],c['episodes']) for c in batch['cards']])
