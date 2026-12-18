"""Frozen three-method contrasts with separate arrival, ownership, prediction and task results."""
from collections import Counter
import sys,time
import numpy as np,h5py,yaml
from b2d.lab.core import PROJECT,LAB,read,write,lines,append,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,family
from .physics_audit import audit
from .pairs import compare

def independent_result(run,ep,start,end):
 path=next((run/'recordings').rglob('*.hdf5'));names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names'];G=Geometry();sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success import state_utils as su,condition_evaluator as ce
 cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text());cond=cfg['metrics']['stages'][0]['success_condition'];zone=next(c for c in cond['conditions'] if c['type']=='object_in_container_zone');ob,box=zone['object'],zone['container'];R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75])
 with h5py.File(path) as f:
  n=len(f['robot/qpos']);stop=min(end,n);first=max(0,start);poses=f['objects/obj_058_golf_ball_4/pose_world'][:];C=np.array([R.T@(su.quat_rotate_vector(p,[-.0065395,-.0304375,.0209435])-T) for p in poses]);palm=np.array([G.poses(dict(zip(names,map(float,q))))['right_palm_link'] for q in f['robot/qpos'][first:stop]]);local=np.einsum('nji,nj->ni',palm[:,:3,:3],C[first:stop]-palm[:,:3,3]);base=C[max(0,first-1),2];holds=[]
  for i in range(max(0,len(local)-9)):
   tick=first+i;lift=np.all(C[tick:tick+10,2]-base>=.03);spread=np.max(np.linalg.norm(local[i:i+10]-local[i:i+10].mean(0),axis=1))<=.015
   if not lift or not spread:continue
   good=[]
   for t in range(tick,tick+10):
    state={ob:dict(pose_world=f[f'objects/{ob}/pose_world'][t],lin_vel_world=f[f'objects/{ob}/lin_vel_world'][t]),box:dict(pose_world=f[f'objects/{box}/pose_world'][t])};good.append(bool(ce.evaluate_condition_tree(cond,state,{'dt':.05})))
   if all(good):holds.append(tick)
 return dict(G_owned=bool(holds),first_owned_G_tick=holds[0] if holds else None,owned_max_lift_mm=float((C[first:stop,2]-base).max()*1000) if stop>first else None,owned_frames=max(0,stop-first),first_ball_preserved_rule='original stage condition at each of the10 held frames; no future final score used')

def review(selection):
 s=read(SP/'selections'/f'{selection}.json');results={r['card_id']:r for r in lines(SP/'results.jsonl')};missing=[cid for cid in s['order'] if cid not in results]
 if missing:return dict(complete=False,missing=missing)
 dest=SP/'batch_reviews'/f'{selection}.json'
 if dest.exists():return read(dest)
 rows=[]
 for cid in s['order']:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep);cmd=[e for e in ev if e['skill_event']=='choice27_independent_command'];exits=[e for e in ev if e['skill_event']=='choice27_capture_exit'];phase=[e for e in ev if e['skill_event']=='choice27_capture_transition'];pred=[e for e in ev if e['skill_event']=='choice27_cavity_prediction'];forks={name:next((e['tick'] for e in ev if e['skill_event']==name),None) for name in ['choice27_reference_integrator_enabled','choice27_cavity_correction_enabled']};status=read(run/'status.json');start=cmd[0]['tick'] if cmd else 0;end=exits[0]['tick'] if exits else cmd[-1]['tick']+1 if cmd else 0
  pp=SP/'physics'/f'{run.name}_{ep}.json'
  if not pp.exists():audit(run,ep)
  phys=read(pp);owned=independent_result(run,ep,start,end) if cmd else dict(G_owned=None,owned_frames=0)
  with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
   q=f['robot/qpos'][:];a=f['action/commanded'][:];new={}
   for name,tick in forks.items():
    stop=min(len(q)-1,tick+10) if tick is not None else None
    new[name]=None if tick is None else dict(tick=tick,issued_delta_rad=float(np.max(abs(a[tick]-a[max(0,tick-1)]))),measured_10tick_delta_rad=float(np.max(abs(q[stop]-q[tick]))),horizon_owned=stop<end)
  rows.append(dict(results[cid],run_complete=status['state']=='executed',runtime_error=status.get('error'),phase_arrivals={e['next']:e['tick'] for e in phase},exit=exits[0] if exits else None,first_owned_tick=start if cmd else None,ownership_end_tick=end,new_branches=new,cavity_prediction=pred[0] if pred else None,prediction_arrived=bool(pred),joint_peak_rad=phys['peak_excess_rad'],golf_max_lift_full_window_mm=phys['golf_max_lift_mm'],**owned))
 contrasts=[]
 for aid,bid,kind in s['analysis_contrasts']:
  A=next(r for r in rows if r['card_id']==aid);B=next(r for r in rows if r['card_id']==bid);name='choice27_reference_integrator_enabled' if kind=='reference' else 'choice27_cavity_correction_enabled';branch=B['new_branches'][name];fork=None if branch is None else branch['tick'];prefix=compare(aid,bid,fork) if fork is not None else dict(same_history_prefix=None,causal_scope='not_evaluated_branch_not_reached',prefix_max_measured_rad=None)
  owned_outcome='unknown_incomplete' if not A['run_complete'] or not B['run_complete'] else 'B_only' if B['G_owned'] and not A['G_owned'] else 'A_only' if A['G_owned'] and not B['G_owned'] else 'both' if A['G_owned'] else 'neither'
  contrasts.append(dict(A=aid,B=bid,kind=kind,fork_tick=fork,prefix=prefix,owned_G_outcome=owned_outcome,final_retained_difference=B['retained_stages']-A['retained_stages'],cavity_regions=[None if x['cavity_prediction'] is None else x['cavity_prediction']['zone'] for x in [A,B]]))
 groups={}
 for version in sorted({r['version'] for r in rows}):
  rs=[r for r in rows if r['version']==version];preds=[r for r in rs if r['prediction_arrived']];C=version=='coordinated_capture_v4';groups[version]=dict(assigned=len(rs),layouts=len({r['episode'] for r in rs}),independent_arrived=sum(r['first_owned_tick'] is not None for r in rs),align=sum('align' in r['phase_arrivals'] for r in rs),close=sum('close' in r['phase_arrivals'] for r in rs),prediction_arrived=len(preds),positive_predictions=sum(r['cavity_prediction']['forecast_C_G'] is True for r in preds),owned_G=sum(r['G_owned'] is True for r in rs),native_strict=sum(r['native'] is True and r['strict'] is True for r in rs),Jfull_pass=sum(r['Jfull']=='pass' for r in rs),first_failures=dict(Counter((r['exit'] or {}).get('reason','runtime_failure') for r in rs)))
  if C:
   groups[version]['C_G_confusion']=dict(hit=sum(r['cavity_prediction']['forecast_C_G'] is True and r['G_owned'] is True for r in preds),false_positive=sum(r['cavity_prediction']['forecast_C_G'] is True and r['G_owned'] is False and r['run_complete'] for r in preds),false_negative=None,true_negative=None,incomplete=sum(not r['run_complete'] for r in preds),abstained=sum(r['cavity_prediction']['forecast_C_G'] is None for r in preds),not_reached=len(rs)-len(preds),note='No negative G prediction is defined; false-negative/true-negative counts are structurally absent, not established specificity')
 out=dict(selection=selection,complete=True,assigned=len(rows),independent_layouts=len({r['episode'] for r in rows}),rows=rows,contrasts=contrasts,groups=groups,time=time.time());write(dest,out)
 for o in s['options']:
  if o['role']!='intervention':continue
  g=groups[o['name']];key='choice27_cavity_correction_enabled' if 'coordinated' in o['name'] else 'choice27_reference_integrator_enabled';rs=[r for r in rows if r['version']==o['name']];trig=sum(r['new_branches'][key] is not None for r in rs);failure=Counter((r['exit'] or {}).get('reason','runtime_failure') for r in rs).most_common(1)[0][0];previous=[e for e in lines(SP/'evidence.jsonl') if e.get('family')==family(o['method']) and e.get('first_failure')==failure];advance=bool(g['owned_G'] or any('close' in r['phase_arrivals'] for r in rs))
  append(SP/'evidence.jsonl',dict(family=family(o['method']),batch=selection,complete_batch=True,arrivals=trig,effective=any(r['new_branches'][key] is not None and r['new_branches'][key]['issued_delta_rad']>1e-6 for r in rs),first_failure=failure,new_discrimination=bool(trig) and not previous,handoff_progress=bool(g['owned_G']),close_progress=advance,evidence=str(dest.relative_to(PROJECT))))
 recommendation='backtrack_to_perception_and_observation_arrival' if all(g['align']==0 for n,g in groups.items() if n!='geometric_capture_v1r') else 'inspect_contact_or_observation_after_compensated_closure' if not any(g['owned_G'] for g in groups.values()) else 'audit_owned_success_handoff_and_repeat_new_layouts'
 append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=s['without_new_evidence_next'],selected_next=recommendation,evidence_sha256=sha(dest),time=time.time()))
 return out
if __name__=='__main__':
 import json
 r=review(sys.argv[1]);print(json.dumps({k:v for k,v in r.items() if k!='rows'},ensure_ascii=False,indent=2))
