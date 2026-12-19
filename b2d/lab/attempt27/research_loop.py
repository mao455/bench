"""Keep every episode and feed completed physical batches back into selection."""
from collections import defaultdict
import re,time
from b2d.lab.core import LAB,read,write,lines,append,digest
from b2d.lab.reach27.geometry import events
from .state import SP,family,mutex

def mechanism_key(method):
 def normalize(value):
  if isinstance(value,str):return re.sub(r'(?<![a-zA-Z])[-+]?\d+(?:\.\d+)?','<numeric>',value.lower())
  if isinstance(value,list):return [normalize(v) for v in value]
  return value
 return digest({k:normalize(method[k]) for k in ['goal','first_failure','decision','inputs','freedoms','ownership','assumptions']})

def merge_records(*groups):
 by={}
 for group in groups:
  for row in group:
   key=(row['run'],row.get('layout'));old=by.get(key,{})
   oldevents=old.get('events',[])
   if row.get('physical_attribution') or row.get('attribution_source'):oldevents=[e for e in oldevents if e['kind']!='repeated_encirclement']
   ev={digest(e):e for e in oldevents+row.get('events',[])};by[key]=dict(old,**row);by[key]['events']=list(ev.values())
 return list(by.values())

def restore_episode_inventory():
 original=read(SP/'all_scan_radii_corrected.json');current=read(SP/'problem_evidence.json');merged=merge_records(original,current);write(SP/'problem_evidence.json',merged)
 receipt=dict(time=time.time(),original_records=len(original),active_before=len(current),active_after=len(merged),reason='run ID alone collapsed separate episodes in multi-episode archival runs; identity now uses run and layout; raw inventory and frozen old selections preserved')
 write(SP/'episode_identity_repair.json',receipt);return receipt

def intervention_modifications(reports):
 if any(e['skill_event']=='attempt27_phase_contract' for e in reports):return [e for e in reports if e['skill_event']=='attempt27_phase_contract' and e.get('changed') is True]
 changed=[e for e in reports if e.get('changed') is True and (('nominal_clearance_m' in e and 'final_clearance_m' in e) or e['skill_event']=='attempt27_joint_interior_contract')]
 # The new model-validity decision explicitly identifies its own prediction.
 # Fresh-model corrections remain inherited even though the child issued them.
 if any('static_model_prediction' in e for e in reports):return [e for e in changed if e.get('static_model_prediction') is True]
 return changed

def completed_batches():
 scores={r['card_id']:r for r in lines(SP/'results.jsonl')};existing={(r.get('batch'),r.get('option')):r for r in lines(SP/'evidence.jsonl')};out=[]
 for selection in lines(SP/'selections.jsonl'):
  ids=selection['order']
  if not all(i in scores for i in ids):continue
  cards={i:read(SP/'cards'/f'{i}.json') for i in ids};details=[]
  for option in selection['options']:
   name=option['name'];selected=[i for i in ids if cards[i]['option']==name]
   if not selected:continue
   metrics=[]
   for cid in selected:
    c=cards[cid];run=LAB/'runs'/c['run_id'];ev=events(run,c['episodes'][0]) if (run/'policy.log').exists() else [];reports=[e for e in ev if e['skill_event'].startswith('attempt27_')];changed=[e for e in reports if e.get('changed') is True and (('nominal_clearance_m' in e and 'final_clearance_m' in e) or e['skill_event']=='attempt27_joint_interior_contract')];cycles=[e for e in reports if e.get('original_hand_motion_exit') is True];closed=[e for e in reports if e['skill_event']=='attempt27_close_contract'];source_reject=[e for e in reports if e.get('accepted') is False]
    inherited_changed=list(changed)
    changed=intervention_modifications(reports)
    preparation_requests=[e for e in reports if e['skill_event']=='attempt27_preparation_contract' and e.get('cancel')]
    if name=='preparation_exit_v1':
     changed=[];proof=SP/f'preparation_exit_v1_{cid}_divergence.json'
     if proof.exists():
      d=read(proof)
      if d.get('actual_offline_command_divergence') and d.get('maximum_candidate_reconstruction_error_rad',1)>-1 and d.get('maximum_candidate_reconstruction_error_rad',1)<1e-6:changed=[dict(tick=d['first_tick'])]
    if name=='phase_reference_v1':
     changed=[];proof=SP/f'{cid}_phase_actual_attribution.json'
     if proof.exists():
      d=read(proof);error=d.get('maximum_candidate_reconstruction_error_rad')
      if error is not None and error<=1e-6:changed=[dict(tick=t) for t in d.get('changed_ticks',[])]
    golf_proof=None
    if name=='golf_overlay_ablation_v1':
     changed=[];proof=SP/f'{cid}_golf_actual_attribution.json'
     if proof.exists():
      golf_proof=read(proof);error=golf_proof.get('maximum_candidate_reconstruction_error_rad')
      if error is not None and error<=1e-6:changed=[dict(tick=t) for t in golf_proof.get('changed_ticks',[])]
    if cycles:
     end=cycles[0]['tick']+15;changed += [e for e in ev if e['tick']>=end and e['skill_event']=='golf_lateral_prospective' and e.get('command_changed')]
    branch_arrival=sum(e.get('arrived') is True for e in reports if e['skill_event']=='attempt27_phase_contract') if any(e['skill_event']=='attempt27_phase_contract' for e in reports) else sum(e.get('static_model_prediction') is True for e in reports) if any('static_model_prediction' in e for e in reports) else len(preparation_requests) if any(e['skill_event']=='attempt27_preparation_contract' for e in reports) else len(reports)
    if name=='golf_overlay_ablation_v1':branch_arrival=0 if golf_proof is None else golf_proof.get('eligible_feedback_frames',0)
    metrics.append(dict(card=cid,attribution_revision=2,method_arrival_frames=branch_arrival,inherited_modified_command_frames=len(inherited_changed),preparation_relinquish_requests=len(preparation_requests),report_frames=len(reports),real_modified_command_frames=len(changed),first_modified_command=None if not changed else min(e['tick'] for e in changed),cycle_exit_conditions=len(cycles),close_admissions=len(closed),source_rejections=len(source_reject),observation_changes=sum(e['skill_event']=='attempt27_supported_source' and e.get('changed') is True for e in reports),observation_change_is_not_command_change=True,score=scores[cid]))
   received=sum(m['method_arrival_frames']>0 for m in metrics);effective=any(m['real_modified_command_frames'] for m in metrics);bad=any(m['score'].get('Jfull')=='fail' for m in metrics)
   entry=dict(attribution_revision=2,batch=selection['id'],option=name,family=family(option['method']),mechanism_key=mechanism_key(option['method']),method=option['method'],complete_batch=True,arrivals=received,effective=effective,new_discrimination=bool(received),handoff_progress=False,first_failure=option['method']['first_failure'],severe_unexplained_joint_anomaly=bad,qualification_revoked=bad,allocated=len(selected),metrics=metrics,interpretation='observed arrivals/changed commands and scored outcomes, no matched-prefix causal benefit inferred; references retained despite disqualification',time=time.time())
   details.append(entry)
   previous=existing.get((selection['id'],name))
   if previous is None or previous.get('attribution_revision',0)<2 or (name=='preparation_exit_v1' and previous.get('effective')!=entry['effective']):
    if previous is not None:entry['supersedes_evidence_sha256']=digest(previous)
    append(SP/'evidence.jsonl',entry);existing[(selection['id'],name)]=entry
  write(SP/'batch_reviews'/f"{selection['id']}.json",dict(selection=selection['id'],methods=details));out.append(selection['id'])
 return out
if __name__=='__main__':
 print(restore_episode_inventory());print('complete evidence batches',completed_batches())
