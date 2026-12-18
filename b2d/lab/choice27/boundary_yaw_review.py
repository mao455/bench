"""Complete-batch physical review of the conditional yaw-search rescue."""
import sys,time
import numpy as np,h5py
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,lines,append,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,family
from .boundary_yaw_cutoff import audit as cutoff
from .capture_batch_review import independent_result
from .physics_audit import audit as physics_audit
from .pairs import compare


def review(selection):
    s=read(SP/'selections'/f'{selection}.json');scores={r['card_id']:r for r in lines(SP/'results.jsonl')};missing=[c for c in s['order'] if c not in scores]
    if missing:return dict(complete=False,missing=missing)
    dest=SP/'batch_reviews'/f'{selection}_boundary_yaw.json'
    if dest.exists():return read(dest)
    rows=[];g=Geometry()
    for cid in s['order']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
        forecasts=[e for e in ev if e['skill_event']=='choice27_yaw_rescue_prediction'];rescue=next((e for e in forecasts if e['enabled'] and e['selected'] is not None),None)
        trigger=next((e for e in ev if e['skill_event']=='choice27_away_trigger'),None);arrived=next((e for e in ev if e['skill_event']=='choice27_away_arrived'),None)
        owned=next((e for e in ev if e['skill_event']=='choice27_supported_takeover'),None);exited=next((e for e in ev if e['skill_event']=='choice27_capture_exit'),None)
        phases=[e for e in ev if e['skill_event']=='choice27_capture_transition'];motion=None
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
        names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names'];fork=None if rescue is None else rescue['input_cutoff_tick']
        if fork is not None:
            end=min(fork+15,len(q)-1);p0,p1=[g.poses(dict(zip(names,map(float,q[t]))))['right_palm_link'] for t in [fork,end]]
            motion=dict(first_command_step_rad=float(np.max(abs(a[fork]-a[fork-1]))),measured15_joint_delta_rad=float(np.max(abs(q[end]-q[fork]))),measured15_palm_mm=float(np.linalg.norm(p1[:3,3]-p0[:3,3])*1000),measured15_orientation_rad=float(np.linalg.norm(Rotation.from_matrix(p0[:3,:3].T@p1[:3,:3]).as_rotvec())),extra_ACT_during_rotation=sum(e['skill_event']=='choice27_ACT_proposal' and fork<=e['tick']<(arrived['tick'] if arrived else exited['tick'] if exited else len(q)) for e in ev))
        pp=SP/'physics'/f'{run.name}_{ep}.json'
        if not pp.exists():physics_audit(run,ep)
        phys=read(pp)
        rows.append(dict(scores[cid],forecasts=forecasts,rescue=rescue,trigger=trigger,arrival=arrived,phases=phases,exit=exited,actual_rescue_fork=fork,motion=motion,cutoff=cutoff(cid),
                         owned_G=None if owned is None else independent_result(run,ep,owned['tick'],exited['tick'] if exited else len(q)),
                         G220=None if fork is None else independent_result(run,ep,fork,min(len(q),fork+220)),full_joint_peaks=phys['per_hand_peak_excess_rad']))
    pairs=[]
    for aid,bid in s['pairs']:
        A=next(r for r in rows if r['card_id']==aid);B=next(r for r in rows if r['card_id']==bid);fork=B['actual_rescue_fork']
        prefix=dict(same_history_prefix=None,causal_scope='rescue unreached; not evaluated') if fork is None else compare(aid,bid,fork)
        pairs.append(dict(A=aid,B=bid,fork=fork,prefix=prefix,retained_B_minus_A=B['retained_stages']-A['retained_stages']))
    groups={}
    for method in s['chosen']:
        rr=[r for r in rows if r['version']==method]
        groups[method]=dict(assigned=len(rr),forecast_arrivals=sum(bool(r['forecasts']) for r in rr),feasible_rescue=sum(any(e['selected'] is not None for e in r['forecasts']) for r in rr),actual_rescue=sum(r['rescue'] is not None for r in rr),all_yaw=sum(r['trigger'] is not None for r in rr),yaw_arrived=sum(r['arrival'] is not None for r in rr),descend=sum(any(e['next']=='descend' for e in r['phases']) for r in rr),close=sum(any(e['next']=='close' for e in r['phases']) for r in rr),owned_G=sum(r['owned_G'] is not None and r['owned_G']['G_owned'] for r in rr),G220=sum(r['G220'] is not None and r['G220']['G_owned'] for r in rr),final_golf=sum(r['retained_stages']>=2 for r in rr),retained=[r['retained_stages'] for r in rr],native_strict=sum(r['native'] and r['strict_status']=='pass' for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr),cutoff_verified=sum(r['cutoff']['status']=='verified' for r in rr))
    B=groups['boundary_yaw_v20'];expiry=any(r['rescue'] is not None and r['exit'] is not None and 'expired' in r['exit']['reason'] for r in rows)
    decision='trace_original_gate_before_more_rescue_runs' if not B['actual_rescue'] else 'investigate_visibility_and_model_persistence' if expiry else 'repeat_loaded_capture_and_audit_joints' if B['owned_G'] else 'trace_first_new_capture_or_handoff_block'
    result=dict(selection=selection,complete=True,rows=rows,pairs=pairs,groups=groups,selected_next=decision,time=time.time());write(dest,result)
    o=next(o for o in s['options'] if o['name']=='boundary_yaw_v20')
    append(SP/'evidence.jsonl',dict(family=family(o['method']),batch=selection,complete_batch=True,arrivals=B['actual_rescue'],effective=bool(B['actual_rescue']),first_failure=decision,new_discrimination=bool(B['yaw_arrived'] or B['descend']),handoff_progress=bool(B['owned_G']),severe_unexplained_joint_anomaly=B['Jfull_pass']<B['assigned'],evidence=str(dest.relative_to(PROJECT))))
    append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=s['without_new_evidence_next'],selected_next=decision,evidence_sha256=sha(dest),time=time.time()))
    return result


if __name__=='__main__':
    import json
    r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},ensure_ascii=False,indent=2))
