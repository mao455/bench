"""Complete-batch review of independent wrist permission after actual view."""
import sys,time
import h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,append,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,family
from .post_view_wrist_cutoff import audit
from .active_view_cutoff import audit as view_audit
from .capture_batch_review import independent_result
from .pairs import compare


def review(sid):
    s=read(SP/'selections'/f'{sid}.json');scores={r['card_id']:r for r in lines(SP/'results.jsonl')};missing=[c for c in s['order'] if c not in scores]
    if missing:return dict(complete=False,missing=missing)
    dest=SP/'batch_reviews'/f'{sid}_post_view_wrist.json'
    if dest.exists():return read(dest)
    rows=[];g=Geometry()
    for cid in s['order']:
        c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(root,ep);forecasts=[e for e in ev if e['skill_event']=='choice27_post_view_wrist_prediction'];eligible=[e for e in forecasts if e['eligible']];applied=[e for e in eligible if e['enabled']];phases=[e for e in ev if e['skill_event']=='choice27_capture_transition'];owned=next((e for e in ev if e['skill_event']=='choice27_supported_takeover'),None);end=next((e for e in ev if e['skill_event']=='choice27_capture_exit'),None);check=audit(cid);cmd=check['command'];fork=cmd['tick'] if cmd and cmd['enabled'] and cmd['max_same_input_command_difference_rad']>1e-4 else None;motion=None;G=None;sources=list((root/'recordings').rglob('*.hdf5'))
        if sources:
            with h5py.File(sources[0]) as f:q=f['robot/qpos'][:]
            names=read(root/f'audit/layout_episode_{ep:06d}.json')['active_joint_names']
            if fork is not None:
                stop=min(fork+15,len(q)-1);P0,P1=[g.poses(dict(zip(names,map(float,q[t]))))['right_palm_link'] for t in [fork,stop]];motion=dict(measured15_palm_mm=float(np.linalg.norm(P1[:3,3]-P0[:3,3])*1000),measured15_displacement_mm=((P1[:3,3]-P0[:3,3])*1000).tolist())
            if owned:G=independent_result(root,ep,owned['tick'],end['tick'] if end else len(q))
        rows.append(dict(scores[cid],forecasts=len(forecasts),eligible=eligible,applied=applied,actual_fork=fork,command=cmd,motion=motion,phases=phases,exit=end,owned_G=G,cutoff=check,view_cutoff=view_audit(cid) if sources else dict(status='unknown_no_recording')))
    pairs=[]
    for aid,bid in s['pairs']:
        A=next(r for r in rows if r['card_id']==aid);B=next(r for r in rows if r['card_id']==bid);fork=B['actual_fork'];prefix=dict(same_history_prefix=None,causal_scope='source command not attributed; not assessed') if fork is None else compare(aid,bid,fork);delta=None if A['retained_stages'] is None or B['retained_stages'] is None else B['retained_stages']-A['retained_stages'];pairs.append(dict(A=aid,B=bid,fork=fork,prefix=prefix,retained_B_minus_A=delta))
    groups={}
    for name in s['chosen']:
        rr=[r for r in rows if r['version']==name];groups[name]=dict(assigned=len(rr),source_stage_arrivals=sum(r['forecasts']>0 for r in rr),eligible_runs=sum(bool(r['eligible']) for r in rr),applied_runs=sum(bool(r['applied']) for r in rr),command_changed_runs=sum(r['actual_fork'] is not None for r in rr),descend=sum(any(e['next']=='descend' for e in r['phases']) for r in rr),close=sum(any(e['next']=='close' for e in r['phases']) for r in rr),owned_G=sum(r['owned_G'] is not None and bool(r['owned_G']['G_owned']) for r in rr),retained=[r['retained_stages'] for r in rr],native_strict=sum(r['native'] is True and r['strict_status']=='pass' for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr),verified=sum(r['cutoff']['status']=='verified' for r in rr))
    B=groups[s['chosen'][1]];decision='trace_actual_view_arrival_before_more_source_runs' if not B['source_stage_arrivals'] else 'reject_source_availability_trace_current_images' if not B['eligible_runs'] else 'trace_actual_source_to_command' if not B['command_changed_runs'] else 'trace_first_capture_or_support_model_failure' if not B['owned_G'] else 'repeat_new_layout_and_audit_loaded_grasp'
    out=dict(selection=sid,complete=True,groups=groups,rows=rows,pairs=pairs,selected_next=decision,time=time.time(),scope='All fixed allocations included. Only first actual source-command fork attributed; raw consistency is not G. Whole original scores and joint anomalies remain separate; mismatched prefixes only layout-level comparisons.');write(dest,out);o=next(o for o in s['options'] if o['name']==s['chosen'][1]);append(SP/'evidence.jsonl',dict(family=family(o['method']),batch=sid,complete_batch=True,arrivals=B['source_stage_arrivals'],effective=bool(B['command_changed_runs']),first_failure=decision,new_discrimination=bool(B['eligible_runs']),handoff_progress=bool(B['owned_G']),severe_unexplained_joint_anomaly=B['Jfull_pass']<B['assigned'],evidence=str(dest.relative_to(PROJECT))));append(SP/'choices_after_evidence.jsonl',dict(batch=sid,previous=s['without_new_evidence_next'],selected_next=decision,evidence_sha256=sha(dest),time=time.time()));return out

if __name__=='__main__':
    import json
    r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
