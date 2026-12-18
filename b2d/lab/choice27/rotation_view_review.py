"""Sealed complete-batch active-view review; feasibility is separate from G."""
import sys,time
import h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,append,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,family
from .rotation_view_cutoff import audit
from .capture_batch_review import independent_result
from .pairs import compare
from .post_view_wrist_cutoff import audit as wrist_audit
from .rotation_view_command_audit import audit as command_audit


def review(sid):
    s=read(SP/'selections'/f'{sid}.json');scores={r['card_id']:r for r in lines(SP/'results.jsonl')};missing=[c for c in s['order'] if c not in scores]
    if missing:return dict(complete=False,missing=missing)
    dest=SP/'batch_reviews'/f'{sid}_rotation_view.json'
    if dest.exists():return read(dest)
    rows=[];g=Geometry()
    for cid in s['order']:
        c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];ev=events(root,c['episodes'][0]);r=scores[cid]
        predictions=[e for e in ev if e['skill_event']=='choice27_rotation_view_prediction'];prediction=predictions[0] if predictions else None
        triggers=[e for e in ev if e['skill_event']=='choice27_rotation_view_trigger'];arrivals=[e for e in ev if e['skill_event']=='choice27_active_view_arrived'];reacq=[e for e in ev if e['skill_event']=='choice27_active_view_reacquired'];commands=[e for e in ev if e['skill_event']=='choice27_active_view_command']
        arrivals=[e for e in arrivals if triggers and e['tick']>=triggers[0]['tick']];reacq=[e for e in reacq if triggers and e['tick']>=triggers[0]['tick']]
        owned=next((e for e in ev if e['skill_event']=='choice27_supported_takeover'),None);exited=next((e for e in ev if e['skill_event']=='choice27_capture_exit'),None);phases=[e for e in ev if e['skill_event']=='choice27_capture_transition']
        source=next((root/'recordings').rglob('*.hdf5'),None);motion=None;cutoff=dict(status='unknown_no_recording');G=None
        command_check=command_audit(cid) if source is not None else dict(status='unknown_no_recording',rows=[])
        attributed=next((x for x in command_check['rows'] if x['enabled'] and x['max_same_input_command_difference_rad']>1e-4),None)
        fork=None if attributed is None else attributed['tick']
        if source is not None:
            with h5py.File(source) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
            names=read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names']
            if fork is not None:
                end=min(fork+15,len(q)-1);P0,P1=[g.poses(dict(zip(names,map(float,q[t]))))['right_palm_link'] for t in [fork,end]]
                motion=dict(first_command_step_rad=float(np.max(abs(a[fork]-a[fork-1]))),measured15_palm_mm=float(np.linalg.norm(P1[:3,3]-P0[:3,3])*1000),measured15_displacement_mm=((P1[:3,3]-P0[:3,3])*1000).tolist(),actual_view_commands=len(commands))
            cutoff=audit(cid);cutoff['post_view_wrist']=wrist_audit(cid)
            if owned is not None:G=independent_result(root,c['episodes'][0],owned['tick'],exited['tick'] if exited else len(q))
        rows.append(dict(r,prediction=prediction,trigger=triggers[0] if triggers else None,arrival=arrivals[0] if arrivals else None,reacquisition=reacq[0] if reacq else None,actual_fork=fork,command_audit=command_check,motion=motion,cutoff=cutoff,owned_G=G,exit=exited,phases=phases))
    pairs=[]
    for aid,bid in s['pairs']:
        A=next(r for r in rows if r['card_id']==aid);B=next(r for r in rows if r['card_id']==bid);fork=B['actual_fork']
        prefix=dict(same_history_prefix=None,causal_scope='branch unreached; not assessed') if fork is None else compare(aid,bid,fork)
        delta=None if A['retained_stages'] is None or B['retained_stages'] is None else B['retained_stages']-A['retained_stages']
        pairs.append(dict(A=aid,B=bid,fork=fork,prefix=prefix,retained_B_minus_A=delta))
    groups={}
    for method in s['chosen']:
        rr=[r for r in rows if r['version']==method]
        groups[method]=dict(assigned=len(rr),branch_arrived=sum(r['prediction'] is not None for r in rr),model_feasible=sum(r['prediction'] is not None and r['prediction']['selected'] is not None for r in rr),view_triggered=sum(r['trigger'] is not None for r in rr),view_arrived=sum(r['arrival'] is not None for r in rr),fresh_reacquired=sum(r['reacquisition'] is not None for r in rr),owned_G=sum(r['owned_G'] is not None and bool(r['owned_G']['G_owned']) for r in rr),retained=[r['retained_stages'] for r in rr],native_strict=sum(r['native'] is True and r['strict_status']=='pass' for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr),verified=sum(r['cutoff']['status']=='verified' for r in rr))
    B=groups[s['chosen'][1]]
    decision='trace_actual_arrival_not_more_blind_views' if not B['branch_arrived'] else 'trace_model_path_or_observer_before_view_sufficiency_claim' if not B['view_arrived'] else 'reject_visibility_sufficiency_trace_current_identity' if not B['fresh_reacquired'] else 'trace_actual_descent_contact_handoff' if not B['owned_G'] else 'repeat_fresh_layout_and_audit_loaded_joints'
    result=dict(selection=sid,complete=True,rows=rows,pairs=pairs,groups=groups,selected_next=decision,time=time.time(),prediction_scope='Only positive feasible-view forecasts predict reacquisition; no negative G forecast. A shadow is not B execution. Views/frames are not independent layouts. Missing recordings unknown.')
    write(dest,result)
    o=next(o for o in s['options'] if o['name']==s['chosen'][1])
    append(SP/'evidence.jsonl',dict(family=family(o['method']),batch=sid,complete_batch=True,arrivals=B['branch_arrived'],effective=bool(B['view_triggered']),first_failure=decision,new_discrimination=bool(B['view_arrived']),handoff_progress=bool(B['owned_G']),severe_unexplained_joint_anomaly=B['Jfull_pass']<B['assigned'],evidence=str(dest.relative_to(PROJECT))))
    append(SP/'choices_after_evidence.jsonl',dict(batch=sid,previous=s['without_new_evidence_next'],selected_next=decision,evidence_sha256=sha(dest),time=time.time()))
    return result

if __name__=='__main__':
    import json
    r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
