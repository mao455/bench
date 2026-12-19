"""Versioned method-specific telemetry over immutable batch reviews.

Inherited thumb protection is not evidence that an outer segment took control.
Source and final-command agreement must both be present. Missing source remains
unknown, and this report does not rewrite the original review/history ledger.
"""
from collections import Counter
import copy
import numpy as np
from b2d.lab.core import PROJECT, LAB, read, write, lines, sha, LabError
from b2d.lab.reach27.geometry import events
from b2d.lab.handoff27.research_loop import decide
from .state import SP


def segment_telemetry(event_rows, layer_rows):
    layers = {e['tick']: e for e in layer_rows}
    domains = [e for e in event_rows if e.get('skill_event') == 'mesh27_domain']
    control = [e for e in event_rows if e.get('skill_event') == 'mesh27_control']
    owned, changed, unknown = [], [], []
    for e in control:
        if e.get('status') not in ['executing', 'finished']:
            continue
        final = layers.get(e['tick'], {}).get('issued')
        command = e.get('candidate_command')
        if command is None or final is None:
            unknown.append(e['tick'])
            continue
        if np.max(abs(np.asarray(command) - final)) > 1e-6:
            continue
        owned.append(e['tick'])
        parent = e.get('parent_command')
        if parent is not None and np.max(abs(np.asarray(command)-parent)) > 1e-7:
            changed.append(e['tick'])
    rejection = Counter()
    for e in domains:
        report = e.get('route_report', {})
        for attempt in report.get('records', []):
            for stage in attempt.get('stages', []):
                for path in stage.get('path_attempts', []):
                    p = path['path']
                    if p.get('reason'):
                        rejection[(p['reason'], p.get('link', ''))] += 1
    return dict(arrivals=sum(e.get('status') == 'nominal_route_available' for e in domains),
                changed_commands=len(changed), first_command_tick=min(changed) if changed else None,
                owned_command_ticks=owned, unverified_control_ticks=unknown,
                domain_status=dict(Counter(e.get('status') for e in domains)),
                route_rejections=[dict(reason=k[0], link=k[1], count=n) for k,n in rejection.items()],
                scope='only verified outer-segment commands; inherited safety changes excluded')


def review(bid):
    source = SP/'batch_reviews'/f'{bid}.json'
    original = read(source); batch = read(SP/'batches'/f'{bid}.json')
    rows, sources = [], []
    for c in batch['cards']:
        run = LAB/'runs'/c['run_id']; log = run/'audit/attempt27_layers.jsonl'
        rows.append(dict(card=c['id'], arm=c['arm'], **segment_telemetry(events(run,c['episodes'][0]),lines(log))))
        sources.append(dict(card=c['id'], layers_sha256=sha(log), policy_sha256=sha(run/'policy.log')))
    corrected = copy.deepcopy(original['entry'])
    corrected['arrivals'] = sum(x['arrivals'] for x in rows if x['arm']=='B')
    corrected['changed_commands'] = sum(x['changed_commands'] for x in rows if x['arm']=='B')
    if not corrected['arrivals']:
        corrected['discrimination'] = dict(value=None, reason='intended segment never took control; physical grasp hypothesis untested')
        corrected['handoff'] = dict(value=None, reason='no segment handoff')
    result = dict(batch=bid, version=1, source=str(source.relative_to(PROJECT)),source_sha256=sha(source),
                  original_entry=original['entry'], entry=corrected, rows=rows, sources=sources,
                  difference={k:dict(original=original['entry'].get(k),corrected=corrected[k]) for k in ['arrivals','changed_commands']},
                  original_decision=decide([original['entry']]), effective_decision=decide([corrected]),
                  research_direction='repair_observation_or_route_entry' if not corrected['arrivals'] else original['next_experiment']['action'],
                  mechanism_verdict='unknown' if not corrected['arrivals'] else 'retain original comparability limits')
    dest=SP/'ownership_reviews'/f'{bid}.json'
    if dest.exists() and read(dest)!=result:raise LabError('Ownership review drift; explicit new version required')
    if not dest.exists():write(dest,result)
    return result

if __name__=='__main__':
    import sys
    r=review(sys.argv[1]);print(r['difference'],r['research_direction'])
