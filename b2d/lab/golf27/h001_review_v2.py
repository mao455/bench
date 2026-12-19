"""Original H001 judgment on repaired audit; preserve original review separately."""
from .decisions import *
def update_batch(batch_id):
    batch=read(SP/'batches'/f'{batch_id}.json');cards=batch['cards'];scores={r['card_id']:r for r in lines(SP/'results.jsonl')}
    if any(c['id'] not in scores or not (SP/'records'/f'golf27_{c["id"]}.json').exists() for c in cards):return dict(state='awaiting_complete_batch')
    pairs=[]
    for layout in batch['layouts']:
        a=next(c for c in cards if c['episodes']==[layout] and c['arm']=='A');b=next(c for c in cards if c['episodes']==[layout] and c['arm']=='B')
        obs,ra,rb=compare_pair(a,b,batch['plan']['preregistration']);pairs.append(decision_chain(batch['plan']['H001'],obs,handoff(ra),handoff(rb)))
    outcomes={p['H001_outcome'] for p in pairs};common=next(iter(outcomes)) if len(outcomes)==1 else None
    # A pair is not a batch. Pass exactly one aggregate entry for the four-run batch.
    d=discrimination(batch['plan']['H001']['discrimination'],{'paired_observed_mechanism_outcome':common})
    hvalues=[p['handoff']['value'] for p in pairs];h=dict(value=None if None in hvalues else any(hvalues))
    entry=dict(batch=batch_id,complete_batch=True,arrivals=sum(p['observation']['arrivals'] for p in pairs),changed_commands=sum(p['observation']['changed_commands'] for p in pairs),first_failure=next((p['entry']['first_failure'] for p in pairs if p['entry']['first_failure']),None),joint_failure=any(p['entry']['joint_failure'] is True for p in pairs),discrimination=d,handoff=h)
    decision=decide([entry]);mismatch=any(p['observation']['comparable'] is False for p in pairs)
    if mismatch:decision=dict(decision,research_action='redesign_comparison',next_method='randomized_layout_effect_with_within_run_motion_audit',reason='prefix mismatch; no mechanistic counterfactual claimed')
    records=[read(SP/'records'/f'golf27_{c["id"]}.json') for c in cards]
    legal=[r for r in records if len(r.get('stage_exposure',[]))>1 and r['stage_exposure'][1].get('entered_compliant') is True]
    result=dict(batch=batch_id,pairs=pairs,entry=entry,next_experiment=decision,denominators=dict(allocated=len(cards),joint_success=sum(r.get('joint_event_success') is True for r in records),joint_unknown=sum(r.get('joint_event_success') is None for r in records),compliant_golf_arrivals=len(legal),joint_success_after_legal_arrival=sum(r.get('joint_event_success') is True for r in legal)),four_run_table=[dict(card=c['id'],arm=c['arm'],layout=c['episodes'][0],**scores[c['id']],joint_event=records[i].get('joint_event_success')) for i,c in enumerate(cards)],input_hashes={str(SP/'records'/f'golf27_{c["id"]}.json'):sha(SP/'records'/f'golf27_{c["id"]}.json') for c in cards})
    with mutex():
        dest=SP/'batch_reviews'/f'{batch_id}-audit-v2.json'
        if dest.exists():
            if read(dest)!=result:raise ValueError('Immutable batch review changed; explicit new revision required')
        else:write(dest,result)
    return result
