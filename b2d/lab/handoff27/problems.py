"""Open event-based problem discovery and snapshot-bound priority exceptions."""
from collections import defaultdict
from b2d.lab.core import digest


def discover(records):
    groups=defaultdict(list)
    for record in records:
        for event in record.get('events',[]):
            key=(event.get('earliest_decision','inspect_unclassified_event'),event.get('kind','unclassified'),event.get('phase','unknown'))
            groups[key].append(dict(record_id=record['id'],layout=record.get('layout'),event=event))
    rows=[]
    for (decision,kind,phase),evidence in groups.items():
        severe=any(e['event'].get('constraint_violation') is True for e in evidence)
        losses=sum(e['event'].get('spatial_delivery_loss') is True for e in evidence)
        rows.append(dict(problem=f'{kind}:{phase}',decision=decision,priority=0 if severe else 1 if losses else 2,layouts=len(set(e['layout'] for e in evidence)),losses=losses,evidence=evidence,alternatives=['cancel','change_predecessor_output','replace_mechanism','observe_or_rebuild','researcher_proposed_alternative']))
    return sorted(rows,key=lambda r:(r['priority'],-r['layouts'],-r['losses'],r['problem']))


def validate_override(override,records):
    if not isinstance(override,dict) or override.get('snapshot_digest')!=digest(records):raise ValueError('Priority exception must name the current evidence snapshot')
    if not override.get('reason') or not override.get('claims'):raise ValueError('Exception needs a verifiable reason and evidence')
    index={r['id']:r for r in records}
    for claim in override['claims']:
        ids=claim.get('record_ids',[])
        if not ids or len(set(ids))!=len(ids) or any(i not in index for i in ids):raise ValueError('Missing, duplicate or foreign evidence record')
        field=claim.get('field')
        if field not in ['arrived','changed_command','spatial_delivery_loss','successor_accepted']:raise ValueError('Unsupported count claim')
        observed=[]
        for identity in ids:
            row=index[identity]
            if claim.get('record_hashes',{}).get(identity)!=digest(row):raise ValueError('Referenced record does not match the frozen evidence')
            values=[e[field] for e in row.get('events',[]) if field in e]
            if not values or any(v is None for v in values):raise ValueError('Missing/unknown evidence cannot support a numerical coverage claim')
            observed.append(any(v is True for v in values))
        if sum(observed)!=claim.get('count'):raise ValueError('Claimed arrival/loss count disagrees with referenced records')
    return dict(valid=True,reason=override['reason'],exploratory_exception=bool(override.get('exploratory_exception')))


def validate_selection(spec,records):
    choices=discover(records)
    if not choices:raise ValueError('No measured problem; supply an auditable exploratory observation')
    if not any(r['problem']==spec.get('problem') for r in choices):
        if not spec.get('new_problem_evidence'):raise ValueError('Open candidate needs evidence, not a closed hardcoded menu')
        validate_override(spec['new_problem_evidence'],records)
    proof=None
    if spec['problem']!=choices[0]['problem']:proof=validate_override(spec.get('priority_override'),records)
    return dict(candidates=choices,chosen_problem=spec['problem'],priority_exception=proof,snapshot_digest=digest(records))
