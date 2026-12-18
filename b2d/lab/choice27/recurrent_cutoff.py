"""Independently reconstruct recurrent eligibility, inputs, and issued commands."""
import copy
import sys
import h5py
import numpy as np
from b2d.lab.core import LAB, read, write, sha
from b2d.lab.reach27.geometry import Geometry, events
from .state import SP, CANDIDATES
from .recurrent_boundary import eligibility, shape_forecast


def close(a, b, tol=1e-8):
    if isinstance(a, dict):
        return set(a) <= set(b) and all(close(v, b[k], tol) for k, v in a.items())
    if isinstance(a, (str, bool)) or a is None:
        return a == b
    if isinstance(a, (list, tuple)) and a and isinstance(a[0], str):
        return list(a) == list(b)
    return bool(np.allclose(a, b, atol=tol, rtol=0))


def audit(cid):
    c = read(SP / 'cards' / f'{cid}.json')
    run = LAB / 'runs' / c['run_id']; ep = c['episodes'][0]
    ev = events(run, ep)
    act = [e for e in ev if e['skill_event'] == 'choice27_ACT_proposal']
    if not act:
        result = dict(card=cid, status='not_reached', ACT_proposals=0)
        write(SP / f'{cid}_recurrent_cutoff.json', result)
        return result
    sys.path.insert(0, str(CANDIDATES / c['option']))
    from tracking_guard import checked
    names = read(run / f'audit/layout_episode_{ep:06d}.json')['active_joint_names']
    with h5py.File(next((run / 'recordings').rglob('*.hdf5'))) as f:
        q = f['robot/qpos'][:]; a = f['action/commanded'][:]
    by = {(e['skill_event'], e.get('input_cutoff_tick', e['tick'])): e for e in ev}
    release = next((e['tick'] for e in ev if e['skill_event'] == 'choice27_preshape_release'), None)
    finish = next((e['tick'] for e in ev if e['skill_event'] == 'choice27_preshape_finished'), None)
    enabled = c['role'] == 'intervention'
    g = Geometry()
    di = [names.index(f'right_finger{k}_joint{j}') for k in range(2, 6) for j in [3, 4]]
    pi = [names.index(f'right_finger{k}_joint1') for k in range(2, 6)]
    other = [i for i in range(len(names)) if i not in di]
    ready = False; mode = 'original'; low = peak_z = opening_low = release_low = None
    history = []; initial = peak = None; closed = False; cycle = 0
    mismatches = []; alignment = []; command_errors = []; conditions = forecasts = applied = 0
    def require(ok, tick, field):
        if not ok: mismatches.append(dict(tick=tick, field=field))
    for row in act:
        t = row['input_cutoff_tick']; raw = np.array(row['raw_ACT_proposal'])
        nominal = np.array(row['preoverride_nominal']); last = a[t-1].astype(float)
        mean = float(raw[pi].mean())
        z = float(g.poses(dict(zip(names, map(float, q[t]))))['right_palm_link'][2, 3])
        require(row['extra_ACT_calls'] == 0, t, 'extra_ACT_calls')
        if finish is None or t < finish:
            if release is not None and t >= release:
                opening_low = mean if opening_low is None else min(opening_low, mean)
            require(close(a[t], nominal, 2e-7), t, 'original_cycle_identity')
            continue
        if not ready:
            ready = True; mode = 'released'; low = mean if opening_low is None else min(opening_low, mean)
            peak_z = z; history = [(t, z)]
            r = by.get(('choice27_recurrent_scope_ready', t), {})
            require(close(dict(enabled=enabled, released_minimum_rad=low, palm_z_m=z), r), t, 'scope_ready')
            require(close(a[t], nominal, 2e-7), t, 'ready_identity')
            continue
        if history and history[-1][0] != t-1: history = []
        history_ok = len(history) >= 2 and history[-2][0] == t-2
        previous = history[-1][1] if history else z
        earlier = history[-2][1] if history_ok else previous
        history.append((t, z)); history = history[-2:]
        if mode == 'released':
            low = min(low, mean); peak_z = max(peak_z, z)
            inputs = dict(proximal_mean_rad=mean, released_minimum_rad=low, palm_z_m=z,
                          released_peak_z_m=peak_z, previous_z_m=previous, earlier_z_m=earlier,
                          consecutive_history=history_ok)
            d = eligibility(inputs); e = by.get(('choice27_recurrent_eligibility', t), {})
            require(close(inputs, e.get('condition_inputs', {})), t, 'reconstructed_condition_history')
            require(close(d, e), t, 'eligibility_decision'); conditions += 1
            future = copy.deepcopy(inputs); future.update(future_objects=[999]*3, future_score=True, future_RGB='mutated')
            require(eligibility(future) == d, t, 'eligibility_future_invariance')
            if not d['eligible']:
                require(close(a[t], nominal, 2e-7), t, 'ineligible_identity')
                continue
            baseline = nominal.copy(); baseline[di] = raw[di]
            folded = baseline.copy(); folded[di] = [.6, .5]*4
            pred = by.get(('choice27_recurrent_prediction', t), {})
            require(close(dict(names=names, baseline=baseline.tolist(), folded=folded.tolist()), pred.get('predictor_inputs', {})), t, 'model_reference_vectors')
            require(close(inputs, pred.get('condition_inputs', {})), t, 'forecast_conditions')
            model = shape_forecast(g, names, baseline, folded)
            require(close(model, pred), t, 'shape_forecast')
            require(close(shape_forecast(g, names, baseline, baseline)['nominal_surface_rise_mm'], 0), t, 'model_current_control')
            mutated = dict(pred, future_score=False, future_objects=[-999]*3)
            v = mutated['predictor_inputs']
            require(shape_forecast(g, v['names'], v['baseline'], v['folded']) == model, t, 'model_future_invariance')
            err = max(float(np.max(abs(np.array(pred['q_measured'])-q[t]))),
                      float(np.max(abs(np.array(pred['last_issued'])-last))),
                      float(np.max(abs(np.array(pred['raw_ACT_proposal'])-raw))))
            alignment.append(err); require(err < 1e-8, t, 'q_previous_command_raw_alignment')
            require(pred.get('before_divergent_action') is True, t, 'forecast_before_action')
            forecasts += 1; cycle += 1; initial = low; peak = mean
            closed = mean-low >= .15; mode = 'active'
            trigger = by.get(('choice27_recurrent_shape_trigger', t), {})
            require(close(dict(enabled=enabled, cycle=cycle, closure_baseline_rad=initial, already_closed_excursion=bool(closed)), trigger), t, 'trigger')
        if mode == 'active':
            peak = max(peak, mean); closed = closed or peak >= initial+.15
            if closed and mean <= peak-.20:
                mode = 'releasing'; release_low = mean
                require(('choice27_recurrent_release_intent', t) in by, t, 'release_intent')
        if mode == 'releasing': release_low = min(release_low, mean)
        desired = raw[di] if mode == 'releasing' else np.array([.6, .5]*4)
        proposal = nominal.copy(); proposal[di] = last[di]+np.clip(desired-last[di], -.06, .06)
        valid, bad, samples = checked(g, names, q[t], proposal)
        target = proposal if enabled and valid else nominal
        e = by.get(('choice27_recurrent_shape_command', t), {})
        require(close(dict(enabled=enabled, accepted=bool(valid), actually_applied=bool(enabled and valid),
                           cycle=cycle, phase=mode, measured_distal_rad=q[t,di].tolist(),
                           issued_distal_rad=target[di].tolist(), raw_ACT_distal_rad=raw[di].tolist()), e, 2e-7), t, 'command_event')
        error = float(np.max(abs(a[t]-target))); command_errors.append(error)
        require(error < 2e-7 and close(a[t,other], nominal[other], 2e-7), t, 'actual_issued_command')
        applied += int(enabled and valid and np.max(abs(target-nominal)) > 1e-6)
        finished = mode == 'releasing' and np.max(abs(proposal[di]-raw[di])) < 1e-5 and valid
        require((('choice27_recurrent_release_finished', t) in by) == finished, t, 'release_completion')
        if finished:
            mode = 'released'; low = release_low; peak_z = z; history = [(t,z)]
    result = dict(card=cid, status='verified' if not mismatches else 'mismatch', ACT_proposals=len(act),
                  eligibility_predictions=conditions, shape_forecasts=forecasts, cycles=cycle,
                  executed_changed_commands=applied, mismatches=mismatches,
                  max_input_alignment_error_rad=max(alignment, default=None),
                  max_actual_command_error_rad=max(command_errors, default=None),
                  source_sha256=sha(run/'policy.log'),
                  scope='Independent state/history reconstruction from actual q, previous issued commands and recorded single ACT proposals; full nominal path and issued action checks. No raw RGB reconstruction or child-physics replay claim.')
    write(SP / f'{cid}_recurrent_cutoff.json', result)
    return result


if __name__ == '__main__':
    import json
    for cid in sys.argv[1:]: print(json.dumps(audit(cid), ensure_ascii=False))
