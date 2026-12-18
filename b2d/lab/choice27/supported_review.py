"""Conditional independent capture: actual ownership, alignment, capture, handoff."""
import time
import sys
from collections import Counter
import numpy as np
import h5py
from b2d.lab.core import PROJECT, LAB, read, write, lines, append, sha
from b2d.lab.reach27.geometry import events
from .state import SP, family
from .capture_batch_review import independent_result
from .warm_capture_cutoff import audit as cutoff
from .physics_audit import audit as physics
from .pairs import compare


def review(selection):
    s=read(SP/'selections'/f'{selection}.json');results={r['card_id']:r for r in lines(SP/'results.jsonl')}
    missing=[cid for cid in s['order'] if cid not in results]
    if missing:return dict(complete=False,missing=missing)
    dest=SP/'batch_reviews'/f'{selection}_supported.json'
    if dest.exists():return read(dest)
    rows=[]
    for cid in s['order']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
        predictions=[e for e in ev if e['skill_event']=='choice27_supported_prediction']
        gate=next((e for e in predictions if e['eligible']),None)
        trigger=next((e for e in ev if e['skill_event']=='choice27_supported_takeover'),None)
        commands=[e for e in ev if e['skill_event']=='choice27_independent_command']
        exit_event=next((e for e in ev if e['skill_event']=='choice27_capture_exit'),None)
        transitions=[e for e in ev if e['skill_event']=='choice27_capture_transition']
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
        start=None if trigger is None else trigger['input_cutoff_tick']
        end=None if start is None else exit_event['tick']+1 if exit_event else min(len(q),commands[-1]['tick']+1) if commands else start
        if start is None:
            owned=None;motion=None
        else:
            owned=independent_result(run,ep,start,end)
            after=min(start+15,len(q)-1)
            motion=dict(first_command_step_rad=float(np.max(abs(a[start]-a[start-1]))),
                        measured15_delta_rad=float(np.max(abs(q[after]-q[start]))),
                        executed_command_frames=len(commands),
                        actual_changed_command_frames=int(np.sum(np.max(abs(a[start:end]-a[np.arange(start,end)-1]),axis=1)>1e-6)),
                        ACT_proposal_events_while_owned=sum(e['skill_event']=='choice27_ACT_proposal' and start<=e['tick']<end for e in ev),
                        measured_ACT_calls_from_exit=None if exit_event is None else exit_event['ACT_calls_during_segment'])
        align=next((e['tick'] for e in transitions if e['next']=='align'),None)
        descend=next((e['tick'] for e in transitions if e['next']=='descend'),None)
        align_prediction=None if align is None else True if descend is not None and descend-align<=90 else False if exit_event is not None or len(q)>align+90 else None
        handoff=next((e for e in ev if e['skill_event']=='choice27_ACT_handoff'),None)
        post=None
        if end is not None and end<len(q):
            post=dict(tick=end,first_parent_target=a[end].tolist(),measured_q=q[end].tolist(),
                      command_step_rad=float(np.max(abs(a[end]-a[end-1]))),
                      first_ACT_proposal_tick=next((e['tick'] for e in ev if e['skill_event']=='choice27_ACT_proposal' and e['tick']>=end),None))
        pp=SP/'physics'/f'{run.name}_{ep}.json'
        if not pp.exists():physics(run,ep)
        phys=read(pp);complete=read(run/'status.json')['state']=='executed'
        rows.append(dict(results[cid],run_complete=complete,predictions=len(predictions),
                         predicate_exclusions=dict(Counter(e['reason'] for e in predictions if not e['eligible'])),
                         gate=gate,trigger=trigger,cutoff=cutoff(cid),owned_start=start,owned_end=end,owned_G=owned,motion=motion,
                         phase_transitions=transitions,align_prediction_result=align_prediction,
                         exit=exit_event,handoff=handoff,first_parent_action=post,
                         full_joint_peaks=phys['per_hand_peak_excess_rad'],
                         final_golf=results[cid]['retained_stages']>=2 if complete else None))
    pairs=[]
    for x,y in s['pairs']:
        rr=[next(r for r in rows if r['card_id']==cid) for cid in [x,y]]
        A=next(r for r in rr if r['role']=='frozen_reference');B=next(r for r in rr if r['role']=='intervention')
        fork=B['owned_start'];window=[]
        if fork is not None:
            for r in [A,B]:
                c=read(SP/'cards'/f'{r["card_id"]}.json');run=LAB/'runs'/c['run_id']
                window.append(independent_result(run,c['episodes'][0],fork,fork+220))
        prefix=dict(same_history_prefix=None,causal_scope='takeover unreached; not evaluated') if fork is None else compare(A['card_id'],B['card_id'],fork)
        pairs.append(dict(A=A['card_id'],B=B['card_id'],fork=fork,prefix=prefix,
                          common220tick_G_A_B=window,final_golf_A=A['final_golf'],final_golf_B=B['final_golf'],
                          retained_B_minus_A=B['retained_stages']-A['retained_stages'],
                          scope='Owned G excludes later ACT rescue. Common220tick G may include fallback and is reported separately. Prefix mismatch permits layout-level comparisons only.'))
    groups={}
    for method in sorted({r['version'] for r in rows}):
        rr=[r for r in rows if r['version']==method]
        groups[method]=dict(assigned=len(rr),independent_layouts=len({r['episode'] for r in rr}),
                           forecast_reached=sum(r['predictions']>0 for r in rr),gate_eligible=sum(r['gate'] is not None for r in rr),
                           actual_takeover=sum(r['trigger'] is not None for r in rr),
                           align_arrived=sum(any(e['next']=='align' for e in r['phase_transitions']) for r in rr),
                           close_arrived=sum(any(e['next']=='close' for e in r['phase_transitions']) for r in rr),
                           independent_G=sum(r['owned_G'] is not None and r['owned_G']['G_owned'] for r in rr),
                           exact_cutoff_verified=sum(r['cutoff']['status']=='verified' for r in rr),
                           align_forecast_hit=sum(r['align_prediction_result'] is True for r in rr),
                           align_forecast_miss=sum(r['align_prediction_result'] is False for r in rr),
                           align_unreached_or_unknown=sum(r['align_prediction_result'] is None for r in rr),
                           final_golf=sum(r['final_golf'] is True for r in rr),final_unknown=sum(r['final_golf'] is None for r in rr),
                           retained=[r['retained_stages'] for r in rr],native_strict=sum(r['native'] is True and r['strict_status']=='pass' for r in rr),
                           Jfull_pass=sum(r['Jfull']=='pass' for r in rr),exit_reasons=dict(Counter((r['exit'] or {}).get('reason','not_owned') for r in rr)))
    child=next(g for name,g in groups.items() if any(r['version']==name and r['role']=='intervention' for r in rows))
    decision=('trace_actual_legal_history_or_route_gate' if not child['actual_takeover'] else
              'trace_actual_early_owned_exit_before_capture' if not child['close_arrived'] else
              'change_support_or_capture_target_model_after_actual_closure' if not child['independent_G'] else
              'repeat_frozen_owned_capture_and_audit_handoff_joint_anomalies')
    out=dict(selection=selection,complete=True,rows=rows,pairs=pairs,groups=groups,selected_next=decision,time=time.time())
    write(dest,out)
    for option in s['options']:
        if option['role']!='intervention' or option['name'] not in groups:continue
        g=groups[option['name']]
        append(SP/'evidence.jsonl',dict(family=family(option['method']),batch=selection,complete_batch=True,
               arrivals=g['actual_takeover'],effective=bool(g['actual_takeover']),first_failure=decision,
               new_discrimination=bool(g['close_arrived']),handoff_progress=bool(g['independent_G']),
               severe_unexplained_joint_anomaly=g['Jfull_pass']<g['assigned'],evidence=str(dest.relative_to(PROJECT))))
    append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=s['without_new_evidence_next'],selected_next=decision,evidence_sha256=sha(dest),time=time.time()))
    return out


if __name__=='__main__':
    import json
    r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},ensure_ascii=False,indent=2))
