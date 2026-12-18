"""Freeze source-arbitration behavior before fresh first-ball qualification."""
import json

import numpy as np

from b2d.lab.core import PROJECT, read, write, sha
from .state import SP, CANDIDATES, candidate_hash
from .identity_proof import events
from .identity_cutoff import equivalent
from .first_source_boundary import choose


def build():
    cases = ['C069', 'C070', 'C053', 'C065']
    result = []
    for name in ['issued_gate_v16t', 'source_consistency_v21']:
        checks = []
        for cid in cases:
            stem = SP / f'{name}_{cid}_actual_policy'
            ref = SP / f'issued_gate_v16t_{cid}_actual_policy'
            old = SP / f'issued_gate_v16s_{cid}_actual_policy'
            a = np.load(str(stem) + '.npz')['actions']
            b = np.load(str(ref) + '.npz')['actions']
            parent = np.load(str(old) + '.npz')['actions']
            data = read(str(stem) + '.json')
            refdata = read(str(ref) + '.json')
            assert np.array_equal(b, parent)
            assert refdata['states'] == read(str(old) + '.json')['states']
            ev = events(stem.with_suffix('.log'))
            predictions = [e for e in ev if e['skill_event'] == 'choice27_first_source_prediction']
            for e in predictions:
                r = choose(e['monocular'], e['triangulated'], e['previous_center'], e['phase'])
                assert equivalent(r, e)
                mutant = dict(e['triangulated'], future_score=True, future_native_center=[999] * 3)
                assert choose(e['monocular'], mutant, e['previous_center'], e['phase']) == r
                assert np.array_equal(a[e['input_cutoff_tick'] - 1], e['previous_target'])
            delta = np.max(abs(a - b), axis=1)
            changed = np.flatnonzero(delta > 1e-7)
            if cid == 'C053':
                assert np.array_equal(a, b) and data['states'] == refdata['states']
            if cid == 'C065':
                assert data['states'] == refdata['states']
                assert data['states'][-1]['downstream']
            first = None if not len(changed) else int(changed[0])
            if first is not None:
                assert np.array_equal(a[:first], b[:first])
                assert data['states'][:first] == refdata['states'][:first]
            checks.append(dict(card=cid, frames=len(a), first_actual_command_difference=first,
                               maximum_across_method_difference_rad=float(delta.max()),
                               predictions_verified=len(predictions),
                               source_conflicts=sum(e['source_conflict'] for e in predictions),
                               applied=sum(e['enabled'] and e['choice'] != 'original' for e in predictions),
                               normal_success_commands_equal=bool(np.array_equal(a, b)) if cid == 'C053' else None,
                               replay_last_mode=data['states'][-1]['mode'],
                               replay_reached_downstream=data['states'][-1]['downstream'],
                               first400_commands_equal=bool(np.array_equal(a[:400], b[:400])),
                               ACT_calls=data['states'][-1]['act_queries'],
                               source_sha256=data['source_sha256']))
        out = dict(candidate_hash=candidate_hash(CANDIDATES / name), legal_inputs_only=True,
                   actual_offline_command_divergence=any(r['first_actual_command_difference'] is not None for r in checks),
                   first400_behavior_changed=name == 'source_consistency_v21',
                   qualification='required original5plus20; not inherited from v22' if name == 'source_consistency_v21' else 'same tested actions as frozen parent',
                   prediction_source_sha256=sha(PROJECT / 'b2d/lab/choice27/first_source_boundary.py'),
                   parent_logging_identity=True, checks=checks,
                   scope='Actual Policy.act with the same archived legal JPEG RGB/q; parent shadow actions exactly match old parent. C053 JPEG replay remains in approach, so equal actions do not prove preservation of its original success. C065 reaches the downstream handoff on both recorded histories with identical phase sequence. After the first changed command, recorded parent feedback is not child physics. Across-method differences are not single-step speeds. No physical qualification is inferred.')
        write(SP / f'{name}_first_source_divergence.json', out)
        result.append(dict(method=name, checks=checks))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    build()
