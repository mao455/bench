"""Review explicit supported capture versus continuing current ACT/preshape."""
import sys,time
import numpy as np
import h5py
from b2d.lab.core import PROJECT,LAB,read,write,lines,append,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,family
from .identity_cutoff import audit as identity_audit
from .warm_capture_cutoff import audit as gate_audit
from .capture_batch_review import independent_result
from .physics_audit import audit as physics_audit
from .pairs import compare


def review(selection):
    s=read(SP/'selections'/f'{selection}.json');scores={r['card_id']:r for r in lines(SP/'results.jsonl')}
    missing=[cid for cid in s['order'] if cid not in scores]
    if missing:return dict(complete=False,missing=missing)
    dest=SP/'batch_reviews'/f'{selection}_ownership.json'
    if dest.exists():return read(dest)
    rows=[];g=Geometry()
    for cid in s['order']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
        gate=next((e for e in ev if e['skill_event']=='choice27_supported_gate'),None)
        owned=next((e for e in ev if e['skill_event']=='choice27_supported_takeover'),None)
        exited=next((e for e in ev if e['skill_event']=='choice27_capture_exit'),None)
        preds=[e for e in ev if e['skill_event']=='choice27_identity_prediction']
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
        names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names'];motion=None;window=None;start=None if gate is None else gate['tick']
        if start is not None:
            end=min(len(q)-1,start+15);P=[g.poses(dict(zip(names,map(float,q[t]))))['right_palm_link'] for t in [start,end]]
            changed=[t for t in range(start,min(len(a),start+20)) if np.max(abs(a[t]-a[t-1]))>1e-6]
            motion=dict(first_nonhold_command=None if not changed else changed[0],first_command_step_rad=float(np.max(abs(a[start]-a[start-1]))),right_palm15_mm=float(np.linalg.norm(P[1][:3,3]-P[0][:3,3])*1000),measured15_max_joint_delta_rad=float(np.max(abs(q[end]-q[start]))),ACT_calls_next15=sum(e['skill_event']=='choice27_ACT_proposal' and start<=e['tick']<start+15 for e in ev))
            window=independent_result(run,ep,start,min(len(q),start+220))
        pp=SP/'physics'/f'{run.name}_{ep}.json'
        if not pp.exists():physics_audit(run,ep)
        phys=read(pp);pred=next((e for e in preds if e['tick']==start),None)
        rows.append(dict(scores[cid],gate=gate,owned=owned,exit=exited,start=start,prediction_at_gate=pred,motion=motion,G220=window,
                         suppressed_ownership=bool(gate is not None and not gate['enabled'] and owned is None),
                         actual_owned_G=None if owned is None else independent_result(run,ep,owned['tick'],exited['tick'] if exited else len(q)),
                         identity_cutoff=identity_audit(cid),gate_cutoff=gate_audit(cid),full_joint_peaks=phys['per_hand_peak_excess_rad']))
    pairs=[]
    for aid,bid in s['pairs']:
        A=next(r for r in rows if r['card_id']==aid);B=next(r for r in rows if r['card_id']==bid);fork=B['start']
        prefix=dict(same_history_prefix=None,causal_scope='suppression unreached; not evaluated') if fork is None else compare(aid,bid,fork)
        pairs.append(dict(A=aid,B=bid,actual_suppression_tick=fork,prefix=prefix,retained_B_minus_A=B['retained_stages']-A['retained_stages'],G_A=None if A['G220'] is None else A['G220']['G_owned'],G_B=None if B['G220'] is None else B['G220']['G_owned']))
    groups={}
    for method in s['chosen']:
        rr=[r for r in rows if r['version']==method]
        groups[method]=dict(assigned=len(rr),gate_arrivals=sum(r['gate'] is not None for r in rr),takeovers=sum(r['owned'] is not None for r in rr),suppressed=sum(r['suppressed_ownership'] for r in rr),G220=sum(r['G220'] is not None and r['G220']['G_owned'] for r in rr),final_golf=sum(r['retained_stages']>=2 for r in rr),retained=[r['retained_stages'] for r in rr],native_strict=sum(r['native'] and r['strict_status']=='pass' for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr),identity_verified=sum(r['identity_cutoff']['status']=='verified' for r in rr),gate_verified=sum(r['gate_cutoff']['status']=='verified' for r in rr))
    B=groups['act_capture_v8x'];A=groups['issued_gate_v16r']
    decision='trace_actual_arrival_failure' if not B['suppressed'] else 'repeat_ACT_capture_and_audit_loading' if B['final_golf']>A['final_golf'] else 'trace_earliest_capture_or_handoff_loss_before_more_ownership_changes'
    result=dict(selection=selection,complete=True,rows=rows,pairs=pairs,groups=groups,selected_next=decision,time=time.time())
    write(dest,result)
    option=next(o for o in s['options'] if o['name']=='act_capture_v8x')
    append(SP/'evidence.jsonl',dict(family=family(option['method']),batch=selection,complete_batch=True,arrivals=B['suppressed'],effective=bool(B['suppressed']),first_failure=decision,new_discrimination=bool(B['suppressed']),handoff_progress=bool(B['G220']),severe_unexplained_joint_anomaly=B['Jfull_pass']<B['assigned'],evidence=str(dest.relative_to(PROJECT))))
    append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=s['without_new_evidence_next'],selected_next=decision,evidence_sha256=sha(dest),time=time.time()))
    return result


if __name__=='__main__':
    import json
    r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},ensure_ascii=False,indent=2))
