"""Complete fixed-batch review: actual source, command, delivery and full task."""
import sys,time
import h5py,numpy as np,yaml
from b2d.lab.core import PROJECT,LAB,read,write,lines,append,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,family
from .late_box_cutoff import audit
from .late_box_command_audit import audit as command_audit
from .pairs import compare


def original_firstball_after(root,fork):
 if fork is None:return None
 sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success import condition_evaluator as ce
 cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text());cond=cfg['metrics']['stages'][0]['success_condition'];zone=next(x for x in cond['conditions'] if x['type']=='object_in_container_zone');ob,box=zone['object'],zone['container'];consecutive=0;first=None
 with h5py.File(next((root/'recordings').rglob('*.hdf5'))) as f:
  for t in range(fork,len(f['robot/qpos'])):
   state={ob:dict(pose_world=f[f'objects/{ob}/pose_world'][t],lin_vel_world=f[f'objects/{ob}/lin_vel_world'][t]),box:dict(pose_world=f[f'objects/{box}/pose_world'][t])};good=bool(ce.evaluate_condition_tree(cond,state,{'dt':.05}));consecutive=consecutive+1 if good else 0
   if consecutive>=10:first=t-9;break
 return dict(first_original_condition10_tick=first,condition_met=first is not None,scope='Original stage0 condition on10recordedframes; extra event timing, not a replacement for original full native/strict scoring.')


def review(sid):
 s=read(SP/'selections'/f'{sid}.json');scores={r['card_id']:r for r in lines(SP/'results.jsonl')};missing=[c for c in s['order'] if c not in scores]
 if missing:return dict(complete=False,missing=missing)
 dest=SP/'batch_reviews'/f'{sid}_late_box.json'
 if dest.exists():return read(dest)
 g=Geometry();rows=[]
 for cid in s['order']:
  c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];ev=events(root,c['episodes'][0]);pred=[e for e in ev if e['skill_event']=='choice27_late_box_prediction'];commands=command_audit(cid);first=commands['rows'][0] if commands['rows'] else None;fork=first['tick'] if first and first['enabled'] and first['max_same_input_command_difference_rad']>1e-4 else None;motion=None
  if fork is not None:
   with h5py.File(next((root/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:]
   names=read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];stop=min(fork+15,len(q)-1);P0,P1=[g.poses(dict(zip(names,map(float,q[t]))))['right_palm_link'] for t in [fork,stop]];motion=dict(measured15_displacement_mm=((P1[:3,3]-P0[:3,3])*1000).tolist(),measured15_palm_mm=float(np.linalg.norm(P1[:3,3]-P0[:3,3])*1000))
  rows.append(dict(scores[cid],forecasts=len(pred),activation=pred[0] if pred else None,current_updates=sum(e['current_stereo_updated'] for e in pred),usable_model_ticks=sum(e['status']['usable'] for e in pred),model_first_usable=next((e['tick'] for e in pred if e['status']['usable']),None),actual_fork=fork,motion=motion,command=commands,cutoff=audit(cid),postfork_delivery=original_firstball_after(root,fork)))
 pairs=[]
 for a,b in s['pairs']:
  A=next(r for r in rows if r['card_id']==a);B=next(r for r in rows if r['card_id']==b);fork=B['actual_fork'];pairs.append(dict(A=a,B=b,fork=fork,prefix=compare(a,b,fork) if fork is not None else dict(same_history_prefix=None,causal_scope='not attributed; branch not reached or no immediate changed command'),retained_B_minus_A=None if A['retained_stages'] is None or B['retained_stages'] is None else B['retained_stages']-A['retained_stages']))
 groups={}
 for name in s['chosen']:
  rr=[r for r in rows if r['version']==name];groups[name]=dict(assigned=len(rr),arrived=sum(r['forecasts']>0 for r in rr),usable_runs=sum(r['usable_model_ticks']>0 for r in rr),actual_command_runs=sum(r['actual_fork'] is not None for r in rr),postfork_firstball_delivery=sum(bool(r['postfork_delivery'] and r['postfork_delivery']['condition_met']) for r in rr),firstball_final_retained=sum(r['retained_stages'] is not None and r['retained_stages']>=1 for r in rr),retained=[r['retained_stages'] for r in rr],native_strict=sum(r['native'] is True and r['strict_status']=='pass' for r in rr),Jfull_pass=sum(r['Jfull']=='pass' for r in rr),verified=sum(r['cutoff']['status']=='verified' for r in rr))
 B=groups[s['chosen'][1]];decision='trace_actual_arrival_or_preregister_specific_counterexample_reproduction' if not B['arrived'] else 'trace_current_stereo_or_footprint_model' if not B['usable_runs'] else 'trace_first_permission_to_command' if not B['actual_command_runs'] else 'trace_actual_held_ball_release_and_remaining_path' if not B['postfork_firstball_delivery'] else 'audit_downstream_and_repeat_current_model_delivery'
 out=dict(selection=sid,complete=True,groups=groups,rows=rows,pairs=pairs,selected_next=decision,time=time.time(),scope='All fixed allocations retained. Existing firstball segment was already ACT-free; this is source/recovery repair, not another ACT removal. Native/strict/J and matchedprefix attribution stay separate.');write(dest,out);option=next(o for o in s['options'] if o['name']==s['chosen'][1]);append(SP/'evidence.jsonl',dict(family=family(option['method']),batch=sid,complete_batch=True,arrivals=B['arrived'],effective=bool(B['actual_command_runs']),first_failure=decision,new_discrimination=bool(B['usable_runs']),handoff_progress=bool(B['postfork_firstball_delivery']),severe_unexplained_joint_anomaly=B['Jfull_pass']<B['assigned'],evidence=str(dest.relative_to(PROJECT))));append(SP/'choices_after_evidence.jsonl',dict(batch=sid,previous=s['without_new_evidence_next'],selected_next=decision,evidence_sha256=sha(dest),time=time.time()));return out
if __name__=='__main__':
 r=review(sys.argv[1]);print({k:v for k,v in r.items() if k!='rows'})
