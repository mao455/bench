"""Complete assigned denominators before changing eligibility or the next experiment."""
from collections import Counter
import time
from b2d.lab.core import *
from b2d.lab.reach27.geometry import events
from .state import SP,family
from .physics_audit import audit
from .pairs import compare

def review(selection):
    s=read(SP/'selections'/f'{selection}.json');results={r['card_id']:r for r in lines(SP/'results.jsonl')};missing=[c for c in s['order'] if c not in results]
    if missing:return dict(complete=False,missing=missing,reason='locked counterparts remain; do not change allocation from a half pair')
    dest=SP/'batch_reviews'/f'{selection}.json'
    if dest.exists():return read(dest)
    rows=[]
    for cid in s['order']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep);pred=lines(run/'audit/choice27_predictions.jsonl');changes=[x for x in ev if x['skill_event']=='choice27_independent_command'];exits=[x for x in ev if x['skill_event']=='choice27_capture_exit'];pp=SP/'physics'/f'{run.name}_{ep}.json'
        if not pp.exists():audit(run,ep)
        phys=read(pp);result=results[cid];first=changes[0]['tick'] if changes else None
        row=dict(result,prediction=pred[0] if pred else None,prediction_arrived=bool(pred),independent_commands=len(changes),actual_changed_commands=sum(x['command_delta_rad']>1e-6 for x in changes),first_owned_tick=first,exit=exits[-1] if exits else None,golf_max_lift_mm=phys['golf_max_lift_mm'],golf_first_hold_tick=phys['golf_first_sustained30mm_lift_tick'],joint_peak_rad=phys['peak_excess_rad'],joint_peaks_by_hand=phys['per_hand_peak_excess_rad'])
        row['G_proxy']=row['golf_first_hold_tick'] is not None and result['Q1']=='pass' and result['retained_stages']>=1
        row['G_delivered']=result['retained_stages']>=2
        row['prediction_lead_to_joint_excursion_ticks']=None if not pred or phys['first_excess_physics_step'] is None else phys['first_excess_physics_step']/3-pred[0]['input_cutoff_tick']
        rows.append(row)
    paired=[]
    for a,b in s.get('pairs',[]):
        aa=next(r for r in rows if r['card_id']==a);bb=next(r for r in rows if r['card_id']==b);child=bb if bb['role']=='intervention' else aa;parent=aa if aa['role']=='frozen_reference' else bb
        # Unreached interventions cannot have a zero-valued matching prefix placeholder.
        fork=child['first_owned_tick'];prefix=compare(parent['card_id'],child['card_id'],fork) if fork is not None else dict(same_history_prefix=None,causal_scope='not_evaluated_branch_not_reached',prefix_max_measured_rad=None)
        outcome='B_only' if child['G_delivered'] and not parent['G_delivered'] else 'A_only' if parent['G_delivered'] and not child['G_delivered'] else 'both' if child['G_delivered'] else 'neither'
        paired.append(dict(A=parent['card_id'],B=child['card_id'],outcome=outcome,prefix=prefix,retained_difference=child['retained_stages']-parent['retained_stages'],joint_peak_ratio=child['joint_peak_rad']/parent['joint_peak_rad'] if parent['joint_peak_rad'] else None))
    interventions=[r for r in rows if r['role']=='intervention'];failures=Counter((r['exit'] or {}).get('reason','not_reached') for r in interventions);first_failure=failures.most_common(1)[0][0] if failures else 'reference_only'
    choice='inspect_observation_before_approach' if 'sphere' in first_failure else 'inspect_actual_tracking_before_contact' if 'tracking' in first_failure else 'compare_opposition_geometry_and_handoff' if not any(r['G_delivered'] for r in interventions) else 'freeze_and_repeat_new_layouts'
    counts=dict(assigned=len(rows),independent_layouts=len({r['episode'] for r in rows}),valid_predictions=sum(r['prediction_arrived'] for r in rows),candidate_arrivals=sum(bool(r['independent_commands']) for r in interventions),candidate_command_changed=sum(bool(r['actual_changed_commands']) for r in interventions),outcomes=dict(Counter(x['outcome'] for x in paired)),unknown_predictions=sum(not r['prediction_arrived'] or r['prediction'].get('predicted_B_G')=='unknown' for r in rows))
    report=dict(selection=selection,complete=True,prior_next=s['without_new_evidence_next'],new_next=choice,first_failure=first_failure,counts=counts,rows=rows,pairs=paired,time=time.time())
    write(dest,report)
    for o in s['options']:
        if o['name'] not in s['chosen'] or o.get('role')!='intervention':continue
        append(SP/'evidence.jsonl',dict(family=family(o['method']),batch=selection,complete_batch=True,arrivals=counts['candidate_arrivals'],effective=counts['candidate_command_changed']>0,first_failure=first_failure,new_discrimination=counts['candidate_command_changed']>0 and not any(e.get('family')==family(o['method']) and e.get('first_failure')==first_failure for e in lines(SP/'evidence.jsonl')),handoff_progress=any(r['G_delivered'] for r in interventions),selection_change=choice,evidence=str(dest.relative_to(PROJECT))))
    append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=s['without_new_evidence_next'],selected_next=choice,evidence_sha256=sha(dest),time=time.time()))
    return report
if __name__=='__main__':
    import sys,json
    print(json.dumps(review(sys.argv[1]),ensure_ascii=False,indent=2))
