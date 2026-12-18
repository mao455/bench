"""Locate each physical episode/subsegment and preserve controller attribution.
The segment labels are kinematic screens. No claim of native contact or intent.
"""
import sys,json,numpy as np
from collections import Counter
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .signals import SP,extract
from .attempt_attribution import audit

def phase_labels(x,m,row):
 a,b=row['start'],row['end'];o=row['object_index'];s=0 if row['side']=='right' else 1;C=x['C'][:,o];gap=x['gap'][:,o,s];P=x['palm'][:,s,:3,3];relative=np.einsum('nji,nj->ni',x['palm'][:,s,:3,:3],C-P)
 names=m['names'];ids=[names.index(f'{row["side"]}_finger{k}_joint1') for k in range(2,6)];close=np.mean(x['q'][:,ids],axis=1);labels=[]
 for t in range(a,b):
  lo=max(a,t-3);duration=max(1,t-lo);dz=float(C[t,2]-C[lo,2]);dr=float(np.linalg.norm(relative[t]-relative[lo]));dc=float(close[t]-close[lo]);dg=float(gap[t]-gap[lo]);height=float(C[t,2]-C[a,2]);horizontal=float(np.linalg.norm(C[t,:2]-C[lo,:2]));speed=float(np.linalg.norm(C[t]-C[lo])*20/duration)
  if t in row['controlled_relative_lift_ticks']:label='relative_hold_and_lift'
  elif height>.03 and dr<.02 and horizontal>.004:label='transport_screen'
  elif dz<-.008 and dr>.025:label='slip_or_release_unknown'
  elif dc<-.04 and gap[t]>.02:label='opening_or_recovery'
  elif dg>.012 and gap[t]>.02:label='withdrawal'
  elif dc>.03:label='continuous_closure'
  elif dz>.005:label='test_lift_or_object_rise'
  elif dg<-.008:label='approach'
  elif speed>.03:label='object_motion_or_sweep'
  else:label='near_object_or_hold_unknown'
  labels.append(label)
 # A short kinematic fluctuation is not a new attempt or a distinct method.
 smoothed=[Counter(labels[max(0,i-1):i+2]).most_common(1)[0][0] for i in range(len(labels))];spans=[]
 for i,label in enumerate(smoothed):
  if not spans or spans[-1][2]!=label:spans.append([a+i,a+i+1,label])
  else:spans[-1][1]=a+i+1
 return spans

def build(record):
 run=LAB/'runs'/record['run'];ep=record['layout'];x,m=extract(run,ep);ev=events(run,ep);att=audit(x,m,[v['strict_delivery_tick'] for v in record['stages']]);rows=[];bytick={}
 for e in ev:bytick.setdefault(e['tick'],[]).append(e)
 decisions=[e for e in ev if e['skill_event']=='decision'];layers=run/'audit/attempt27_layers.jsonl'
 for k,r in enumerate(att['rows']):
  o=r['object_index'];s=0 if r['side']=='right' else 1
  for a,b,label in phase_labels(x,m,r):
   recent=[e for e in decisions if e['tick']<=a];owner=recent[-1] if recent else {};inside=[e for t in range(a,b) for e in bytick.get(t,[])];at_entry=bytick.get(a,[]);predictions=[{key:e[key] for key in ('skill_event','tick','prediction','intent','reason','decision','condition') if key in e} for e in at_entry if any(key in e for key in ('prediction','intent','condition'))]
   modifications=[dict(tick=e['tick'],layer=e['skill_event'],selected=e.get('selected'),reason=e.get('reason')) for e in inside if e.get('changed') is True or e.get('command_changed') is True or e['skill_event'] in ('choice27_preshape_trigger','choice27_preshape_release','ACT_tracking_brake','ACT_choice_revoked')]
   C=x['C'][a:b,o];before=max(0,a-1);after=min(m['n']-1,b);v=(x['C'][after,o]-x['C'][max(a,after-2),o])*10
   box_shift=np.linalg.norm(x['box'][a:b,:2]-x['box'][a,:2],axis=1);others=[dict(object=j,max_displacement_m=float(np.max(np.linalg.norm(x['C'][a:b,j]-x['C'][a,j],axis=1)))) for j in range(4) if j!=o]
   rows.append(dict(episode=ep,object=r['object'],object_index=o,physical_entry=k,start_tick=a,end_tick_exclusive=b,kinematic_phase=label,entry_countability=r['attribution'],entry_state=dict(center_m=x['C'][before,o].tolist(),palm_m=x['palm'][before,:,:3,3].tolist(),nominal_gap_m=x['gap'][before,o].tolist()),controller_source=dict(actor=owner.get('actor','first_ball_controller' if owner.get('mode') not in ('act_downstream',None) else 'unknown'),logged_mode=owner.get('mode'),decision_tick=owner.get('tick'),modifications=modifications),prediction=predictions or None,prediction_missing=not bool(predictions),command_motion=dict(max_issued_joint_change_rad=float(np.max(abs(x['a'][a:b]-x['a'][max(0,a-1)]))),measured_palm_delta_m=(x['palm'][b-1,:,:3,3]-x['palm'][a,:,:3,3]).tolist(),max_tracking_error_rad=float(np.max(abs(x['q'][a:b]-x['a'][a:b])))),object_change=dict(delta_m=(C[-1]-C[0]).tolist(),max_height_gain_m=float(C[:,2].max()-C[0,2])),side_effects=dict(box_horizontal_max_m=float(box_shift.max()),other_objects=others,joint_peak_excess_rad=float(x['ex'][a:b].max())),successor_entry=dict(center_m=x['C'][after,o].tolist(),velocity_m_s=v.tolist(),nominal_gap_m=x['gap'][after,o].tolist(),verified_possession='unknown; see relative-lift screen',remaining_ticks=1190-after),remaining_ticks_at_start=1190-a,recording=str(PROJECT/m['source']),clip=f'{m["source"]}#policy_ticks={a}:{b};seconds={a/20:.3f}:{b/20:.3f}',action_layers=str(layers.relative_to(PROJECT)) if layers.exists() else None,unavailable_old_network_layers=not layers.exists(),evidence_classes=dict(measured='q, issued command, recorded object poses offline',inferred='nominal geometry, kinematic phase, relative hold screen',visual='requires multiview review',unknown='native force/contact, unlogged intent, camera exposure timestamp')))
 out=dict(run=record['run'],layout=ep,version=record.get('version'),rows=rows,stages=att['stages'],threshold_perturbation=att['count_sensitivity'],source_sha256=m['source_sha256'],scope='subsegments never create a new attempt; original phase labels do not define boundaries; ambiguous release/slip and obscured contact remain unknown')
 write(SP/'event_ledgers'/f'{record["run"]}_{ep}.json',out);return out

def main(ids=None):
 original=read(SP/'all_scan_radii_corrected.json');chosen=[r for r in original if r.get('stages') and (r.get('strict')=='pass' or any(e['kind']=='container_motion' for e in r.get('events',[])) or any(s['object']>=2 and s.get('reached') for s in r['stages']))]
 if ids:chosen=[r for r in original if r['run'] in ids]
 outcomes=[]
 for i,r in enumerate(chosen):
  try:out=build(r);outcomes.append(dict(run=r['run'],layout=r['layout'],status='available',rows=len(out['rows'])))
  except Exception as exc:outcomes.append(dict(run=r['run'],layout=r['layout'],status='unknown',error=repr(exc)))
  if i%10==0:print(i,len(chosen),outcomes[-1],flush=True)
 write(SP/'event_ledger_inventory.json',dict(records=len(chosen),outcomes=outcomes,scope='all historical strict successes, physical late-object entries and box-motion screens; different versions/repeats remain separate; no first-try rate certified'))
if __name__=='__main__':main(sys.argv[1:] or None)
