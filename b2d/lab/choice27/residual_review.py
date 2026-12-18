"""Near-event encoder prediction and complete-task outcomes are scored separately."""
from collections import Counter
import time
import h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,append,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,family
from .physics_audit import audit
from .pairs import compare
from .residual_boundary import ResidualWatch

def review(selection):
 s=read(SP/'selections'/f'{selection}.json');results={r['card_id']:r for r in lines(SP/'results.jsonl')};missing=[x for x in s['order'] if x not in results]
 if missing:return dict(complete=False,missing=missing)
 dest=SP/'batch_reviews'/f'{selection}.json'
 if dest.exists():return read(dest)
 rows=[];G=Geometry()
 for cid in s['order']:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep);pred=lines(run/'audit/choice27_residual_predictions.jsonl');warning=next((r for r in pred if r['eligible']),None);triggers=[r for r in ev if r['skill_event']==c['intervention_event']];commands=[r for r in ev if r['skill_event']=='choice27_residual_brake_command'];releases=[r for r in ev if r['skill_event']=='choice27_residual_brake_release'];l=read(run/f'audit/layout_episode_{ep:06d}.json');names=l['active_joint_names'];ids=[i for i,n in enumerate(names) if n.startswith('right_finger')];lo=np.array(l['lower']);hi=np.array(l['upper'])
  with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
  e=np.maximum(np.maximum(lo-q,q-hi),0);bad=np.flatnonzero(e[:,ids].max(1)>.005);first_bad=next((int(t) for t in bad if t>=400),None);tick=None if warning is None else warning['input_cutoff_tick'];window=None
  if tick is not None:
   stop=min(len(q)-1,tick+10);j=names.index(warning['joint']);err=np.array([abs(q[t,j]-a[max(0,t-1),j]) for t in range(tick,stop+1)]);recovery=next((tick+i for i,v in enumerate(err) if i>0 and v<.03),None);full=stop==tick+10;maxex=float(e[tick:stop+1,ids].max());P0=G.poses(dict(zip(names,map(float,q[tick]))))['right_palm_link'];P1=G.poses(dict(zip(names,map(float,q[stop]))))['right_palm_link']
   window=dict(start=tick,end=stop,complete_horizon=full,flagged_joint=names[j],initial_tracking_rad=float(err[0]),final_tracking_rad=float(err[-1]),residual_recovery_tick=recovery,max_right_joint_excess_rad=maxex,A_risk_prediction_met=(maxex>.005) if full else None,B_recovery_prediction_met=(recovery is not None and maxex<=1e-4) if full else None,palm_delta_mm=((P1[:3,3]-P0[:3,3])*1000).tolist(),first_joint_bad_already_seen=first_bad is not None and first_bad<tick)
  # Replay exactly the legal inputs passed to each sidecar. No objects or future fields.
  watch=ResidualWatch();matches=0;mismatch=[]
  for expected in pred:
   t=expected['input_cutoff_tick'];P=G.poses(dict(zip(names,map(float,q[t]))))['right_palm_link'];A=G.poses(dict(zip(names,map(float,a[t-1]))))['right_palm_link'];got=watch.update(t,names,q[t],a[t-1],P[:3,3],A[:3,3]);different=[]
   for key in ['eligible','joint','tracking_error_rad','error_growth_rad','issued_hand_step_rad','palm_tracking_gap_mm']:
    x,y=got[key],expected[key];equal=x==y if x is None or y is None or isinstance(x,(bool,str)) else abs(x-y)<1e-5
    if not equal:different.append(key)
   if different:mismatch.append(dict(tick=t,fields=different))
   else:matches+=1
  pp=SP/'physics'/f'{run.name}_{ep}.json'
  if not pp.exists():audit(run,ep)
  phys=read(pp);status=read(run/'status.json');row=dict(results[cid],run_complete=status['state']=='executed',runtime_error=status.get('error'),prediction_frames=len(pred),warning=warning,first_actual_trigger=triggers[0] if triggers else None,changed_command_count=sum(r['accepted'] and r['command_difference_from_parent_rad']>1e-6 for r in commands),first_brake_command=commands[0] if commands else None,release=releases[0] if releases else None,window=window,first_diagnostic_excess_tick=first_bad,prediction_lead_ticks=None if tick is None or first_bad is None else first_bad-tick,prediction_replay=dict(frames=len(pred),matches=matches,mismatches=mismatch),joint_peak_rad=phys['peak_excess_rad'],joint_peak_by_hand=phys['per_hand_peak_excess_rad'],G_delivered=(results[cid]['retained_stages']>=2) if status['state']=='executed' else None);rows.append(row)
 pairs=[]
 for a,b in s['pairs']:
  rr=[next(r for r in rows if r['card_id']==cid) for cid in [a,b]];A=next(r for r in rr if r['role']=='frozen_reference');B=next(r for r in rr if r['role']=='intervention');fork=None if B['first_actual_trigger'] is None else B['first_actual_trigger']['tick'];prefix=compare(A['card_id'],B['card_id'],fork) if fork is not None else dict(same_history_prefix=None,causal_scope='not_evaluated_branch_not_reached',prefix_max_measured_rad=None);outcome='unknown_incomplete' if A['G_delivered'] is None or B['G_delivered'] is None else 'B_only' if B['G_delivered'] and not A['G_delivered'] else 'A_only' if A['G_delivered'] and not B['G_delivered'] else 'both' if A['G_delivered'] else 'neither';pairs.append(dict(A=A['card_id'],B=B['card_id'],prefix=prefix,outcome=outcome,retained_difference=B['retained_stages']-A['retained_stages'],right_peak_excess_rad=[A['joint_peak_by_hand']['right'],B['joint_peak_by_hand']['right']]))
 children=[r for r in rows if r['role']=='intervention'];parents=[r for r in rows if r['role']=='frozen_reference'];triggered=[r for r in children if r['first_actual_trigger'] is not None];recovered=[r for r in triggered if r['window'] and r['window']['B_recovery_prediction_met']];counts=dict(assigned=len(rows),layouts=len({r['episode'] for r in rows}),predictor_arrived=sum(r['prediction_frames']>0 for r in rows),warning=sum(r['warning'] is not None for r in rows),candidate_triggered=len(triggered),candidate_changed=sum(r['changed_command_count']>0 for r in children),candidate_recovery_hits=len(recovered),candidate_recovery_false_positive=sum(r['window'] is not None and r['window']['B_recovery_prediction_met'] is False for r in triggered),parent_risk_hits=sum(r['window'] is not None and r['window']['A_risk_prediction_met'] is True for r in parents),parent_risk_false_positive=sum(r['window'] is not None and r['window']['A_risk_prediction_met'] is False for r in parents),G_success_predictions=0,G_abstentions=len(rows),outcomes=dict(Counter(p['outcome'] for p in pairs)),replay_mismatches=sum(len(r['prediction_replay']['mismatches']) for r in rows))
 next_choice='inspect_warning_arrival' if not triggered else 'inspect_command_or_earlier_contact_before_residual_warning' if not recovered else 'inspect_capture_and_handoff_after_recovered_tracking' if not any(r['G_delivered'] for r in children) else 'freeze_and_repeat_brake_preserving_delivery'
 report=dict(selection=selection,complete=True,rows=rows,pairs=pairs,counts=counts,new_next=next_choice,time=time.time());write(dest,report)
 for o in s['options']:
  if o['name'] not in s['chosen'] or o['role']!='intervention':continue
  previous=[r for r in lines(SP/'evidence.jsonl') if r.get('family')==family(o['method']) and r.get('first_failure')==next_choice]
  append(SP/'evidence.jsonl',dict(family=family(o['method']),batch=selection,complete_batch=True,arrivals=len(triggered),effective=counts['candidate_changed']>0,first_failure=next_choice,new_discrimination=bool(triggered) and not previous,handoff_progress=any(r['G_delivered'] for r in children),selection_change=next_choice,evidence=str(dest.relative_to(PROJECT))))
 append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=s['without_new_evidence_next'],selected_next=next_choice,evidence_sha256=sha(dest),time=time.time()))
 return report
if __name__=='__main__':
 import sys,json
 r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},ensure_ascii=False,indent=2))
