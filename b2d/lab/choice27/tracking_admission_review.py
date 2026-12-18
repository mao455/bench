"""Independent fixed-batch timing, command, motion, ownership and outcome audit."""
import sys,time
from collections import Counter
import h5py,numpy as np
from b2d.control import JointLayout
from b2d.lab.core import PROJECT,LAB,read,write,lines,append,sha
from b2d.lab.reach27.geometry import events,Geometry
from .state import SP,CANDIDATES,family
from .warm_capture_cutoff import recompute,resources
from .capture_batch_review import independent_result
from .pairs import compare


def review(sid='S026'):
 s=read(SP/'selections'/f'{sid}.json');scores={r['card_id']:r for r in lines(SP/'results.jsonl')}
 missing=[c for c in s['order'] if c not in scores]
 if missing:return dict(complete=False,missing=missing)
 dest=SP/'batch_reviews'/f'{sid}_tracking_admission.json'
 if dest.exists():return read(dest)
 rows=[];geom=Geometry()
 for cid in s['order']:
  c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(root,ep);layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{ep:06d}.json'));ai=[layout.names.index(n) for n in layout.groups['right_arm']]
  predictions={e['tick']:e for e in ev if e['skill_event']=='choice27_supported_prediction'};ad=[e for e in ev if e['skill_event']=='choice27_tracking_admission'];waits=[e for e in ad if e['wait']]
  with h5py.File(next((root/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
  conflict=[t for t,e in predictions.items() if e['eligible'] and float(np.max(abs(q[t,ai]-a[t-1,ai])))>.12]
  errors=[];checked_rows=[]
  for e in ad:
   t=e['input_cutoff_tick'];err=float(np.max(abs(q[t,ai]-a[t-1,ai])));inputerr=max(float(np.max(abs(q[t]-e['q_measured']))),float(np.max(abs(a[t-1]-e['previous_target']))))
   cut=recompute(predictions[t],layout,CANDIDATES/c['option']);targeterr=float(np.max(abs(a[t]-a[t-1])))
   ok=inputerr<1e-8 and abs(err-e['previous_error_rad'])<1e-8 and e['intersection_possible']==(err<=.12) and all(cut[k] for k in ['matches','history_read_only','future_mutation_invariant','timestamps_causal'])
   if e['wait']:ok=ok and targeterr==0 and e['path_valid'] and 0<=e['source_age_ticks']<=10 and t<=e['deadline_tick'] and not any(v['skill_event']=='choice27_ACT_proposal' and v['tick']==t for v in ev)
   checked_rows.append(dict(tick=t,verified=bool(ok),input_error_rad=inputerr,target_delta_rad=targeterr,outcome=e['outcome'],error_rad=err,source_age=e['source_age_ticks']))
   if not ok:errors.append(t)
  trigger=next((e for e in ev if e['skill_event']=='choice27_supported_takeover'),None);ex=next((e for e in ev if e['skill_event']=='choice27_capture_exit'),None);start=None if trigger is None else trigger['tick'];end=None if start is None else ex['tick']+1 if ex else len(q)
  owned=None if start is None else independent_result(root,ep,start,end)
  first=None if not waits else waits[0]['tick'];motion=None
  if first is not None:
   stop=min(first+15,len(q)-1);pp=[geom.poses(dict(zip(layout.names,map(float,q[t]))))['right_palm_link'] for t in [first,stop]]
   motion=dict(start=first,end=stop,palm_mm=float(np.linalg.norm(pp[1][:3,3]-pp[0][:3,3])*1000),measured_joint_max_delta_rad=float(np.max(abs(q[stop]-q[first]))),scope='Own physical response over15ticks, possibly includes later capture; no parent-counterfactual response borrowed')
  rows.append(dict(scores[cid],predicate_conflicts=conflict,wait_events=ad,wait_ticks=len(waits),first_wait=first,admitted_after_wait=bool(waits and any(e['outcome']=='admit' for e in ad)),audit=dict(status='verified' if ad and not errors else 'not_reached' if not ad else 'mismatch',errors=errors,rows=checked_rows),actual_takeover=start,exit=ex,owned_G=owned,motion=motion,owned_ACT_calls=None if ex is None else ex['ACT_calls_during_segment']))
 groups={}
 for name in s['chosen']:
  rr=[r for r in rows if r['version']==name];groups[name]=dict(assigned=len(rr),conflict_runs=sum(bool(r['predicate_conflicts']) for r in rr),wait_runs=sum(r['wait_ticks']>0 for r in rr),admitted_after_wait=sum(r['admitted_after_wait'] for r in rr),takeover_runs=sum(r['actual_takeover'] is not None for r in rr),owned_G=sum(bool(r['owned_G'] and r['owned_G']['G_owned']) for r in rr),retained=[r['retained_stages'] for r in rr],native_strict=sum(r['native'] is True and r['strict_status']=='pass' for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr),audit_errors=sum(len(r['audit']['errors']) for r in rr))
 pairs=[]
 for a,b in s['pairs']:
  A=next(r for r in rows if r['card_id']==a);B=next(r for r in rows if r['card_id']==b);t=B['first_wait'];pairs.append(dict(A=a,B=b,intervention_decision_tick=t,prefix=compare(a,b,t) if t is not None else dict(same_history_prefix=None,causal_scope='wait not reached; prefix not assessed'),retained_B_minus_A=B['retained_stages']-A['retained_stages']))
 B=groups[s['chosen'][1]];next_choice='trace_actual_failure_no_more_blind_wait_trials' if not B['wait_runs'] else 'waiting_did_not_restore_admission' if not B['admitted_after_wait'] else 'admission_recovered_but_capture_still_requires_evidence' if not B['owned_G'] else 'repeat_owned_capture_and_full_joint_compliance'
 out=dict(selection=sid,complete=True,groups=groups,rows=rows,pairs=pairs,selected_next=next_choice,time=time.time(),scope='G only within independently owned segment; source audit verifies logged legal history/q, not a fresh raw RGB detector certification. Waiting physically issued previous target, so zero successive command delta is expected; same-input parent fork established separately on C118. All allocations retained.')
 write(dest,out);option=next(o for o in s['options'] if o['name']==s['chosen'][1]);append(SP/'evidence.jsonl',dict(family=family(option['method']),batch=sid,complete_batch=True,arrivals=B['wait_runs'],effective=bool(B['wait_runs']),first_failure=next_choice,new_discrimination=bool(B['admitted_after_wait']),handoff_progress=bool(B['owned_G']),severe_unexplained_joint_anomaly=B['Jfull_pass']<B['assigned'],evidence=str(dest.relative_to(PROJECT))));append(SP/'choices_after_evidence.jsonl',dict(batch=sid,previous=s['without_new_evidence_next'],selected_next=next_choice,evidence_sha256=sha(dest),time=time.time()));return out

if __name__=='__main__':
 r=review(sys.argv[1] if len(sys.argv)>1 else 'S026');print({k:v for k,v in r.items() if k!='rows'})
