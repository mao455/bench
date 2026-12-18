"""S012 cycle execution and retention, with physical pairs at the real fork."""
import sys
import time
from collections import Counter
import h5py
import numpy as np
from b2d.lab.core import PROJECT, LAB, read, write, lines, append, sha
from b2d.lab.reach27.geometry import events
from .state import SP, family
from .recurrent_cutoff import audit as cutoff
from .capture_batch_review import independent_result
from .pairs import compare


def audit_card(cid):
    c = read(SP/'cards'/f'{cid}.json'); run = LAB/'runs'/c['run_id']; ep = c['episodes'][0]
    result = next(r for r in lines(SP/'results.jsonl') if r['card_id'] == cid)
    ev = events(run, ep)
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        q = f['robot/qpos'][:]; a = f['action/commanded'][:]
    layout = read(run/f'audit/layout_episode_{ep:06d}.json'); names = layout['active_joint_names']
    trace = [r for r in lines(run/'audit/action_trace.jsonl') if r['episode'] == ep]
    steps = np.array([r['physics_step'] for r in trace]); q60 = np.array([r['qpos_post_step'] for r in trace])
    excess = np.maximum(np.maximum(np.array(layout['lower'])-q60, q60-np.array(layout['upper'])), 0)
    groups = dict(right_distal=[names.index(f'right_finger{k}_joint{j}') for k in range(2,6) for j in [3,4]],
                  right_thumb=[i for i,n in enumerate(names) if n.startswith('right_finger1_')],
                  left_hand=[i for i,n in enumerate(names) if n.startswith('left_finger')])
    def peaks(start, end):
        selected = np.flatnonzero((steps >= start*3) & (steps < end*3)); answer = {}
        for group, ids in groups.items():
            if not len(selected): answer[group] = None; continue
            ex = excess[np.ix_(selected, ids)]; ii,jj = np.unravel_index(ex.argmax(), ex.shape)
            j = ids[jj]; k = selected[ii]
            bad = np.flatnonzero(ex.max(1) > .005)
            answer[group] = dict(peak_excess_rad=float(ex[ii,jj]), peak_physics_step=int(steps[k]),
                                joint=names[j], first_over005_step=None if not len(bad) else int(steps[selected[bad[0]]]),
                                q_rad=float(q60[k,j]), target_rad=float(trace[k]['full_target'][j]),
                                lower_rad=layout['lower'][j], upper_rad=layout['upper'][j])
        return answer
    initial = next((e['tick'] for e in ev if e['skill_event']=='choice27_preshape_trigger'), None)
    initial_G = None if initial is None else independent_result(run, ep, initial, min(initial+100,len(q)))
    predictions = [e for e in ev if e['skill_event']=='choice27_recurrent_prediction']
    triggers = [e for e in ev if e['skill_event']=='choice27_recurrent_shape_trigger']
    commands = [e for e in ev if e['skill_event']=='choice27_recurrent_shape_command']
    cycles = []
    for trigger in triggers:
        t = trigger['input_cutoff_tick']; cycle = trigger['cycle']; cs = [e for e in commands if e['cycle']==cycle]
        pred = next(e for e in predictions if e['input_cutoff_tick']==t)
        release = next((e for e in ev if e['skill_event']=='choice27_recurrent_release_intent' and e['cycle']==cycle),None)
        finish = next((e for e in ev if e['skill_event']=='choice27_recurrent_release_finished' and e['cycle']==cycle),None)
        end = min(t+100,len(q)); after = min(t+15,len(q)-1); di = groups['right_distal']
        owned15 = any(e['input_cutoff_tick']==after and e['phase']=='active' and e['actually_applied'] for e in cs)
        actual_changes = [e for e in cs if e['actually_applied'] and e['actual_difference_rad']>1e-6]
        finish_tick = None if finish is None else finish['input_cutoff_tick']
        next_event = None if finish_tick is None else next((e for e in ev if e['tick']>finish_tick and e['skill_event'] in ('choice27_ACT_proposal','observed_golf_cycle_planned','observed_golf_cycle_started','observed_golf_cycle_finished','transition')),None)
        cycles.append(dict(cycle=cycle, tick=t, executed=bool(actual_changes), enabled=trigger['enabled'], prediction=pred,
                           changed_command_frames=len(actual_changes), accepted_frames=sum(e['accepted'] for e in cs),
                           rejected_frames=sum(not e['accepted'] for e in cs),
                           max_command_difference_rad=max((e['actual_difference_rad'] for e in cs), default=0),
                           max_distal_slew_rad=max((e['proposal_distal_step_rad'] for e in cs), default=0),
                           first_changed_tick=None if not actual_changes else actual_changes[0]['input_cutoff_tick'],
                           measured_delta15_rad=(q[after,di]-q[t,di]).tolist(), measured15_rad=q[after,di].tolist(),
                           target_before15_rad=a[max(0,after-1),di].tolist(),
                           tracking_after15_rad=float(np.max(abs(q[after,di]-a[max(0,after-1),di]))),
                           shape_error_after15_rad=float(np.max(abs(q[after,di]-np.array([.6,.5]*4)))),
                           still_owned_active_at15=owned15, within010_shape_at15_if_owned=None if not owned15 else bool(np.max(abs(q[after,di]-np.array([.6,.5]*4)))<=.10),
                           complete100=end==t+100, recovery_G100=independent_result(run,ep,t,end),
                           next100_joint_peaks=peaks(t,end), release_intent=release, release_finished=finish,
                           next_action_after_release=None if finish_tick is None or finish_tick+1>=len(a) else dict(tick=finish_tick+1,
                                distal_target_rad=a[finish_tick+1,di].tolist(), measured_distal_rad=q[finish_tick+1,di].tolist(),
                                target_step_rad=float(np.max(abs(a[finish_tick+1,di]-a[finish_tick,di])))),
                           next_controller_event=next_event))
    complete = read(run/'status.json')['state']=='executed'
    final = dict(result, cutoff=cutoff(cid), initial_G100=initial_G, cycles=cycles,
                 recurrent_arrived=bool(triggers), recurrent_executed=any(c['executed'] for c in cycles),
                 full_joint_peaks=peaks(0,len(q)), final_golf=result['retained_stages']>=2 if complete else None,
                 complete=complete, first_rearm_tick=None if not triggers else triggers[0]['input_cutoff_tick'])
    write(SP/f'{cid}_recurrent_review.json',final)
    return final


def review(selection):
    s = read(SP/'selections'/f'{selection}.json'); done = {r['card_id'] for r in lines(SP/'results.jsonl')}
    if any(c not in done for c in s['order']): return dict(complete=False, missing=[c for c in s['order'] if c not in done])
    dest = SP/'batch_reviews'/f'{selection}_recurrent.json'
    if dest.exists(): return read(dest)
    rows = [audit_card(cid) for cid in s['order']]; pairs = []
    for x,y in s['pairs']:
        rr = [next(r for r in rows if r['card_id']==cid) for cid in (x,y)]
        A = next(r for r in rr if r['role']=='frozen_reference'); B = next(r for r in rr if r['role']=='intervention')
        fork = B['first_rearm_tick']
        prefix = dict(same_history_prefix=None,causal_scope='unreached; not evaluated') if fork is None else compare(A['card_id'],B['card_id'],fork)
        pa = A['cycles'][0] if A['cycles'] else None; pb = B['cycles'][0] if B['cycles'] else None
        pairs.append(dict(A=A['card_id'],B=B['card_id'],layout=A['episode'],actual_B_fork=fork,prefix=prefix,
                          first_rearm_zones=[None if p is None else p['prediction']['zone'] for p in (pa,pb)],
                          first_rearm_distal_peak_rad=[None if p is None else p['next100_joint_peaks']['right_distal']['peak_excess_rad'] for p in (pa,pb)],
                          G100=[None if p is None else p['recovery_G100']['G_owned'] for p in (pa,pb)],
                          final_golf_A=A['final_golf'],final_golf_B=B['final_golf'],retained_B_minus_A=B['retained_stages']-A['retained_stages'],
                          scope='First actual B rearm is fork; per-method first-cycle windows may start at different states. Prefix mismatch permits layout-level results only.'))
    groups = {}
    for method in sorted({r['version'] for r in rows}):
        rr=[r for r in rows if r['version']==method]; first=[r['cycles'][0] for r in rr if r['cycles']]
        groups[method]=dict(assigned=len(rr),independent_layouts=len({r['episode'] for r in rr}),
                           initial_arrived=sum(r['initial_G100'] is not None for r in rr),initial_G100=sum(bool(r['initial_G100'] and r['initial_G100']['G_owned']) for r in rr),
                           recurrent_arrived=sum(r['recurrent_arrived'] for r in rr),recurrent_executed=sum(r['recurrent_executed'] for r in rr),
                           cutoff_verified=sum(r['cutoff']['status']=='verified' for r in rr),
                           first_rearm_prediction_zones=dict(Counter(c['prediction']['zone'] for c in first)),
                           first_rearm_G100=sum(c['recovery_G100']['G_owned'] for c in first),
                           final_golf=sum(r['final_golf'] is True for r in rr),unknown_final=sum(r['final_golf'] is None for r in rr),
                           retained_stages=[r['retained_stages'] for r in rr],native_strict=sum(r['native'] is True and r['strict_status']=='pass' for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr),
                           scope='Each run counted once; repeated cycle rows are dependent within-run mechanism evidence. G forecast abstains for every layout; shape forecast concerns nominal loading only.')
    child=[r for r in rows if r['role']=='intervention']
    if not any(r['recurrent_executed'] for r in child): decision='trace_actual_rearm_predicates_or_earlier_arrival'
    elif any(p['retained_B_minus_A']<0 for p in pairs): decision='inspect_actual_release_handoff_and_support_before_repeating'
    elif all(r['full_joint_peaks']['right_distal']['peak_excess_rad']>.005 for r in child): decision='trace_uncovered_or_unfollowed_distal_commands_then_change_support_if_shape_followed'
    else: decision='repeat_supported_recurrence_and_audit_remaining_thumb_left_scope'
    out=dict(selection=selection,complete=True,rows=rows,pairs=pairs,groups=groups,selected_next=decision,time=time.time(),
             limitations='G100 requires a new 30mm golf lift from each window start; if golf was already delivered or held, G100 false is not itself loss. Inspect final retention and actual stage at rearm. No eligible cycle or nominal forecast certifies object state.')
    write(dest,out)
    for option in s['options']:
        if option['name'] not in groups or option['role']!='intervention': continue
        group=groups[option['name']]
        append(SP/'evidence.jsonl',dict(family=family(option['method']),batch=selection,complete_batch=True,
               arrivals=group['recurrent_arrived'],effective=bool(group['recurrent_executed']),first_failure=decision,
               new_discrimination=bool(group['recurrent_executed']),handoff_progress=bool(group['final_golf']),
               severe_unexplained_joint_anomaly=group['Jfull_pass']<group['assigned'],evidence=str(dest.relative_to(PROJECT))))
    append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=s['without_new_evidence_next'],selected_next=decision,evidence_sha256=sha(dest),time=time.time()))
    return out


if __name__=='__main__':
    import json
    r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},ensure_ascii=False,indent=2))
