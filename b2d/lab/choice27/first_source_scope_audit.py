"""Append a scope correction without changing preregistered policy snapshots."""
import ast
import sys
import yaml

from b2d.lab.core import PROJECT, LAB, read, write, sha
from .state import SP


def audit(selection='S019'):
    s = read(SP / 'selections' / f'{selection}.json')
    rows = []
    for cid in s['order']:
        c = read(SP / 'cards' / f'{cid}.json')
        snapshot = __import__('pathlib').Path(c['snapshot'])
        candidate = snapshot / __import__('pathlib').Path(c['candidate']).relative_to(PROJECT)
        spec = yaml.safe_load((candidate / 'candidate.yaml').read_text())
        component = read(candidate / 'act_component.json')
        enabled = ast.literal_eval(ast.parse((candidate / 'first_source_mode.py').read_text()).body[0].value)
        source_hash = sha(candidate / 'first_ball.py')
        assert source_hash == component['first_ball_source_sha256']
        assert enabled == c['first400_behavior_changed']
        proof = read(PROJECT / c['prefix_evidence'])
        assert proof['candidate_hash'] == c['candidate_hash']
        assert proof['first400_behavior_changed'] == enabled
        run = LAB / 'runs' / c['run_id']
        loaded = read(run / 'loaded_policy.json') if (run / 'loaded_policy.json').exists() else None
        if loaded is not None:
            assert loaded['snapshot'] == snapshot.name
            assert loaded['source']['sha256'] == sha(candidate / 'controller.py')
        rows.append(dict(card=cid, run=c['run_id'], snapshot=snapshot.name,
                         legacy_candidate_yaml_first400_changed=spec.get('first400_changed'),
                         registered_first400_behavior_changed=c['first400_behavior_changed'],
                         actual_source_mode_enabled=enabled, first_ball_sha256=source_hash,
                         component_source_guard_verified=True, live_loaded_snapshot_verified=loaded is not None))
    out = dict(selection=selection, rows=rows,
               correction='The copied candidate.yaml first400_changed:false is stale descriptive metadata for B. The immutable S019 selection, per-card registration, component revision and actual divergence proof correctly declare B first400 changed. Never use the legacy flag to inherit v22 qualification.',
               consumption='Original service.py reads entry and input_fields for execution; other candidate_spec fields are recorded metadata. Runtime first_ball source SHA guard remains active. No command/source/snapshot is changed by this audit.',
               qualification='Original five plus twenty required; no physical qualification inferred from metadata or replay.')
    dest = SP / f'{selection}_first_source_scope_addendum.json'
    if dest.exists():
        old = read(dest)
        # Preserve the first receipt; later live-load checks are separate artifacts.
        dest = SP / f'{selection}_first_source_scope_live_checks.json'
    write(dest, out)
    return out


if __name__ == '__main__':
    print(audit(sys.argv[1] if len(sys.argv) > 1 else 'S019'))
