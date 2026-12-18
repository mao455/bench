"""Actual preopen verdict, ownership alternatives, motion and full-task outcomes."""
import sys
import time
from collections import Counter
import numpy as np
import h5py
from b2d.lab.core import LAB,PROJECT,read,write,lines,append,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,family
from .preopen_cutoff import audit as cutoff
from .capture_batch_review import independent_result
from .pairs import compare
from .physics_audit import audit as physics_audit


def review(selection):
 s=read(SP/'selections'/f'{selection}.json');results={r['card_id']:r for r in lines(SP/'results.jsonl')}
 missing=[cid for cid in s['order'] if cid not in results]
 if missing:return dict(complete=False,missing=missing)
 dest=SP/'batch_reviews'/f'{selection}_preopen.json'
 if dest.exists():return read(dest)
 rows=[];g=Geometry()
 for cid in s['order']:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
  pred=[e for e in ev if e['skill_event']=='choice27_preopen_prediction'];old_clear=sum(e['old_eligible'] for e in pred)
  contradiction=[e for e in pred if e['eligible'] and not e['old_eligible']]
  old_count=0;first_gate_divergence=None
  for e in pred:
   old_count=old_count+1 if e['old_eligible'] else 0
   if first_gate_divergence is None and (old_count>=3)!=e['next_align']:first_gate_divergence=e['tick']
  transition=next((e for e in ev if e['skill_event']=='choice27_issued_gate_transition'),None)
  returned=next((e for e in ev if e['skill_event']=='choice27_preopen_ACT_return'),None)
  owner=next((e for e in ev if e['skill_event']=='tennis_action_owner_changed'),None)
  phases=[e for e in ev if e['skill_event']=='tennis_skill_transition']
  fork=None;marker=returned if c['option']=='preopen_return_v17' else transition if c['option']=='issued_gate_v16' else None
  if returned:fork=returned['tick']+1
  elif c['option']=='issued_gate_v16' and first_gate_divergence is not None:fork=first_gate_divergence+1
  with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
  decision_fork=fork
  if fork is not None and fork<len(a):
   changed=[t for t in range(fork,len(a)) if float(np.max(abs(a[t]-a[fork-1])))>1e-6]
   fork=changed[0] if changed else None
  motion=None;golf=None;names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names']
  if fork is not None and fork<len(q):
   t=min(fork+15,len(q)-1);p0=g.poses(dict(zip(names,map(float,q[fork]))));p1=g.poses(dict(zip(names,map(float,q[t]))))
   motion=dict(first_command_delta_rad=float(np.max(abs(a[fork]-a[fork-1]))),measured15_delta_rad=float(np.max(abs(q[t]-q[fork]))),
               right_palm15_mm=float(np.linalg.norm(p1['right_palm_link'][:3,3]-p0['right_palm_link'][:3,3])*1000),
               left_palm15_mm=float(np.linalg.norm(p1['left_palm_link'][:3,3]-p0['left_palm_link'][:3,3])*1000),
               actual_changed_command_frames=int(np.sum(np.max(abs(np.diff(a[fork-1:min(len(a),fork+100)],axis=0)),axis=1)>1e-6)))
   golf=independent_result(run,ep,fork,min(len(q),fork+220))
  subsequent_ACT=[] if returned is None else [e['tick'] for e in ev if e['skill_event']=='choice27_ACT_proposal' and e['tick']>returned['tick']]
  physics_path=SP/'physics'/f'{run.name}_{ep}.json'
  if not physics_path.exists():physics_audit(run,ep)
  raw_physical=read(physics_path)
  rows.append(dict(results[cid],predictions=len(pred),cutoff=cutoff(cid),preopen_arrived=owner,old_clear_frames=old_clear,
                   contradicted_frames=len(contradiction),first_contradiction=None if not contradiction else contradiction[0]['tick'],
                   issued_transition=transition,first_gate_divergence=first_gate_divergence,ACT_return=returned,decision_fork=decision_fork,first_changed_phase_action_tick=fork,motion=motion,
                   subsequent_ACT_calls=len(subsequent_ACT),first_subsequent_ACT=None if not subsequent_ACT else subsequent_ACT[0],
                   phases=phases,trial_lift_observed=[e for e in ev if e['skill_event']=='tennis_trial_lift_observed'],
                   golf220=golf,full_joint_peaks=raw_physical['per_hand_peak_excess_rad'],
                   blocked_reasons=[e for e in ev if e['skill_event']=='tennis_skill_choice_revoked']))
 pairs=[]
 for aid,bid in s['pairs']:
  A=next(r for r in rows if r['card_id']==aid);B=next(r for r in rows if r['card_id']==bid);fork=B['first_changed_phase_action_tick']
  prefix=dict(same_history_prefix=None,causal_scope='branch unreached; not evaluated') if fork is None else compare(aid,bid,fork)
  pairs.append(dict(A=aid,B=bid,fork=fork,prefix=prefix,retained_B_minus_A=B['retained_stages']-A['retained_stages'],
                    scope='Tennis corridor/capture progress does not certify missing golf or ordered full-task completion.'))
 groups={}
 for name in sorted({r['version'] for r in rows}):
  rr=[r for r in rows if r['version']==name]
  groups[name]=dict(assigned=len(rr),preopen=sum(r['preopen_arrived'] is not None for r in rr),
       contradictory_gate=sum(r['contradicted_frames']>0 for r in rr),issued_transition=sum(r['issued_transition'] is not None for r in rr),gate_changed_decision=sum(r['first_gate_divergence'] is not None for r in rr),
       ACT_return=sum(r['ACT_return'] is not None for r in rr),resumed_ACT=sum(r['subsequent_ACT_calls']>0 for r in rr),
       align=sum(any(e['to_phase']=='align' for e in r['phases']) for r in rr),close=sum(any(e['to_phase']=='close' for e in r['phases']) for r in rr),
       observed_trial=sum(bool(r['trial_lift_observed']) for r in rr),golf220=sum(r['golf220'] is not None and r['golf220']['G_owned'] for r in rr),
       final_golf=sum(r['retained_stages']>=2 for r in rr),retained=[r['retained_stages'] for r in rr],
       native_strict=sum(r['native'] is True and r['strict_status']=='pass' for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr),
       cutoff_verified=sum(r['cutoff']['status']=='verified' for r in rr))
 B=groups['issued_gate_v16'];C=groups['preopen_return_v17']
 decision='trace_actual_failure_before_preopen' if not B['gate_changed_decision'] and not C['ACT_return'] else 'compare_post_gate_capture_and_resumed_ACT_first_failure'
 out=dict(selection=selection,complete=True,rows=rows,pairs=pairs,groups=groups,selected_next=decision,time=time.time())
 write(dest,out)
 for option in s['options']:
  if option['role']!='intervention':continue
  v=groups[option['name']];changed=v['gate_changed_decision']+v['ACT_return']
  append(SP/'evidence.jsonl',dict(family=family(option['method']),batch=selection,complete_batch=True,arrivals=changed,effective=bool(changed),first_failure=decision,new_discrimination=bool(v['align'] or v['resumed_ACT']),handoff_progress=bool(v['golf220']),severe_unexplained_joint_anomaly=v['Jfull_pass']<v['assigned'],evidence=str(dest.relative_to(PROJECT))))
 append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=s['without_new_evidence_next'],selected_next=decision,evidence_sha256=sha(dest),time=time.time()))
 return out


if __name__=='__main__':
 import json
 r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},ensure_ascii=False,indent=2))
