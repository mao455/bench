"""Full locked-batch review and original first-ball qualification gate."""
import sys
import time

import h5py
import numpy as np

from b2d.lab.core import PROJECT, LAB, read, write, lines, append, sha
from b2d.lab.reach27.geometry import Geometry, events
from .state import SP, family
from .first_source_cutoff import audit as cutoff
from .pairs import compare


def choose_next(gate, verified, joint_problem, applied_runs):
    if not verified:
        return 'repair_independent_raw_input_audit'
    if joint_problem:
        return 'inspect_first400_joint_anomaly'
    if not gate['pass']:
        return 'not_qualified_trace_first_actual_failed_stage'
    if gate['stage'] == 'first5':
        return 'first5_passed_but_source_unreached_compare_qualification_with_actual_failure_path' if applied_runs == 0 else 'lock20_same_candidate_firstball_qualification'
    return 'firstball_qualified_continue_downstream_research'


def review(selection):
    s = read(SP / 'selections' / f'{selection}.json')
    scores = {r['card_id']: r for r in lines(SP / 'results.jsonl')}
    missing = [cid for cid in s['order'] if cid not in scores]
    if missing:
        return dict(complete=False, missing=missing)
    dest = SP / 'batch_reviews' / f'{selection}_first_source.json'
    if dest.exists():
        return read(dest)
    rows = []
    g = Geometry()
    for cid in s['order']:
        c = read(SP / 'cards' / f'{cid}.json')
        run = LAB / 'runs' / c['run_id']
        ev = events(run, c['episodes'][0])
        forecasts = [e for e in ev if e['skill_event'] == 'choice27_first_source_prediction']
        applied = [e for e in forecasts if e['enabled'] and e['choice'] != 'original']
        first = applied[0] if applied else None
        fork = None if first is None else first['input_cutoff_tick']
        phases = [e for e in ev if e['skill_event'] == 'transition']
        ds = {e['tick']: e for e in ev if e['skill_event'] == 'decision'}
        sols = {e['tick']: e for e in ev if e['skill_event'] == 'solver_diagnostics'}
        names = read(run / f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names']
        recordings = list((run / 'recordings').rglob('*.hdf5'))
        q = a = np.empty((0, len(names)))
        if recordings:
            with h5py.File(recordings[0]) as f:
                q = f['robot/qpos'][:]
                a = f['action/commanded'][:]
        motion = None
        if fork is not None and fork < len(q):
            end = min(fork + 15, len(q) - 1)
            before, after, old, issued = [g.poses(dict(zip(names, map(float, x))))['right_palm_link'] for x in [q[fork], q[end], a[fork - 1], a[fork]]]
            motion = dict(tick=fork, decision=ds.get(fork), solver=sols.get(fork),
                          nonhold_issued_step_rad=float(np.max(abs(a[fork] - a[fork - 1]))),
                          issued_palm_step_mm=((issued[:3, 3] - old[:3, 3]) * 1000).tolist(),
                          measured15_joint_delta_rad=float(np.max(abs(q[end] - q[fork]))),
                          measured15_palm_delta_mm=((after[:3, 3] - before[:3, 3]) * 1000).tolist(),
                          limitation='Actual response after source arbitration; a nonhold step alone is not a same-input parent counterfactual.')
        check = cutoff(cid)
        rows.append(dict(scores[cid], recording_available=bool(len(q)), source_forecasts=len(forecasts),
                         conflicts=sum(e['source_conflict'] for e in forecasts),
                         applied=len(applied), continuous_wrist_applied=sum(e['choice'] == 'monocular' for e in applied),
                         abstained=sum(e['choice'] == 'unknown' for e in applied),
                         first_applied=first, actual_source_fork=fork, motion=motion,
                         first_close=next((e['tick'] for e in phases if e['next_mode'] == 'close'), None),
                         first_trial=next((e['tick'] for e in phases if e['next_mode'] == 'test_lift'), None),
                         first_retain=next((e['tick'] for e in phases if e['next_mode'] == 'retain'), None),
                         retries=sum(e['next_mode'] == 'retry_open' for e in phases), cutoff=check))
    groups = {}
    for name in s['chosen']:
        rr = [r for r in rows if r['version'] == name]
        groups[name] = dict(assigned=len(rr), source_arrival=sum(bool(r['source_forecasts']) for r in rr),
                            conflicts=sum(bool(r['conflicts']) for r in rr), source_applied=sum(bool(r['applied']) for r in rr),
                            close=sum(r['first_close'] is not None for r in rr),
                            Q1_M=sum(r['Q1'] == 'pass' and r['M'] == 'pass' for r in rr),
                            Q1_M_J400=sum(r['Q1_M_J400'] for r in rr),
                            retained=[r['retained_stages'] if r['recording_available'] else None for r in rr],
                            native_strict=sum(r['native'] is True and r['strict_status'] == 'pass' for r in rr),
                            J400_pass=sum(r['J400'] == 'pass' for r in rr),
                            Jfull_pass=sum(r['Jfull'] == 'pass' for r in rr),
                            verified=sum(r['cutoff']['status'] == 'verified' for r in rr))
    pairs = []
    for aid, bid in s.get('pairs', []):
        A = next(r for r in rows if r['card_id'] == aid)
        B = next(r for r in rows if r['card_id'] == bid)
        fork = B['actual_source_fork']
        comparable = A['recording_available'] and B['recording_available']
        prefix = dict(same_history_prefix=None, causal_scope='original recording missing; physical pair not evaluable') if not comparable else dict(same_history_prefix=None, causal_scope='no source intervention; prefix not evaluated') if fork is None else compare(aid, bid, fork)
        pairs.append(dict(A=aid, B=bid, fork=fork, prefix=prefix,
                          Q1_M_B_minus_A=None if not comparable or any(r[k] == 'unknown' for r in (A, B) for k in ('Q1', 'M')) else int(B['Q1'] == 'pass' and B['M'] == 'pass') - int(A['Q1'] == 'pass' and A['M'] == 'pass'),
                          retained_B_minus_A=None if not comparable else B['retained_stages'] - A['retained_stages']))
    eligible = [next(r for r in rows if r['card_id'] == cid) for cid in s['assessment_cards']]
    hashes = {read(SP / 'cards' / f'{r["card_id"]}.json')['candidate_hash'] for r in eligible}
    assert len(hashes) == 1
    n = len(eligible)
    k = sum(r['Q1'] == 'pass' and r['M'] == 'pass' for r in eligible)
    gate = dict(stage=s['qualification']['stage'], version=s['qualification']['version'],
                cards=s['assessment_cards'], denominator=n, Q1_M=k,
                Q1_M_J400=sum(r['Q1_M_J400'] for r in eligible), candidate_hash=next(iter(hashes)))
    if gate['stage'] == 'first5':
        assert n == 5
        gate['pass'] = k >= 4
    else:
        assert n == 20
        gate['blocks'] = [sum(r['Q1'] == 'pass' and r['M'] == 'pass' for r in eligible[i:i + 10]) for i in (0, 10)]
        gate['pass'] = all(k >= 8 for k in gate['blocks'])
    verified = all(r['cutoff']['status'] in ('verified', 'not_reached') or r['launch_failure'] and r['cutoff']['status'] == 'unknown_no_recording' for r in rows)
    joint_problem = any(r['J400'] == 'fail' for r in eligible)
    decision = choose_next(gate, verified, joint_problem, sum(bool(r['applied']) for r in eligible))
    result = dict(selection=selection, complete=True, rows=rows, groups=groups, pairs=pairs,
                  qualification=gate, selected_next=decision, time=time.time(),
                  deployment_qualified=False, scope='Matched layout-level comparisons unless actual prefix agrees. First-ball five/twenty qualification never includes reference or prior-version results. Full joint anomalies still prohibit deployment claims.')
    write(dest, result)
    method = next(o['method'] for o in s['options'] if o['name'] == s['qualification']['version'])
    append(SP / 'evidence.jsonl', dict(family=family(method), batch=selection, complete_batch=True,
                                     arrivals=sum(bool(r['applied']) for r in eligible),
                                     effective=any(r['applied'] for r in eligible), first_failure=decision,
                                     new_discrimination=any(r['applied'] and r['first_close'] is not None for r in eligible),
                                     handoff_progress=any(r['applied'] and r['Q1'] == 'pass' and r['M'] == 'pass' for r in eligible), severe_unexplained_joint_anomaly=joint_problem,
                                     full_joint_anomaly_outside_firstball=any(r['Jfull'] != 'pass' for r in eligible),
                                     evidence=str(dest.relative_to(PROJECT))))
    append(SP / 'choices_after_evidence.jsonl', dict(batch=selection, previous=s['without_new_evidence_next'],
                                                  selected_next=decision, evidence_sha256=sha(dest), time=time.time()))
    return result


if __name__ == '__main__':
    import json
    r = review(sys.argv[1])
    print(json.dumps({k: v for k, v in r.items() if k != 'rows'}, ensure_ascii=False, indent=2))
