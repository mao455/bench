"""Frozen component-domain screen on all prior allocations, never a child rollout."""
import sys,time,h5py,numpy as np
from types import SimpleNamespace
from collections import Counter
from b2d.lab.core import LAB,PROJECT,read,write,lines,sha
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,CANDIDATES,budget
from .phase_guard import select

def main():
 planpath=SP/'phase_coverage_plan.json'
 if not planpath.exists():
  cards=[c for c in lines(SP/'experiments.jsonl') if int(c['id'][1:])<=62]
  write(planpath,dict(cards=[c['id'] for c in cards],input_cutoff='allocationsA001-A062, before new S012 outcomes; all roles and faults retained',function_sha256=sha(PROJECT/'b2d/lab/attempt27/phase_guard.py'),matching_window_ticks=10,scope='component predictions on actual parent states at logged surface-guard boundaries; not child trajectories, no causal task success, unavailable boundary recorded separately'))
 plan=read(planpath);assert plan['function_sha256']==sha(PROJECT/'b2d/lab/attempt27/phase_guard.py');sys.path.insert(0,str(CANDIDATES/'consensus_surface_v1'));from surface_guard import SurfaceGuard
 g=Geometry();dest=SP/'phase_coverage';dest.mkdir(exist_ok=True);rows=[]
 for cid in plan['cards']:
  file=dest/f'{cid}.json'
  if file.exists():rows.append(read(file));continue
  if budget()['remaining_wall_s']<60:break
  c=read(SP/'cards'/f'{cid}.json');r=LAB/'runs'/c['run_id'];ep=c['episodes'][0];begin=time.monotonic();summary=dict(card=cid,run=r.name,layout=ep,method=c['option'],eligible_frames=0,arrivals=0,changed_frames=0,first_change=None,decision_counts={},rows=[])
  try:
   ev=events(r,ep) if (r/'policy.log').exists() else [];surface={e['tick']:e for e in ev if e['skill_event']=='attempt27_surface_contract'}
   if not surface:summary['status']='no_recorded_parent_boundary'
   else:
    layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{ep:06d}.json'));guard=SurfaceGuard();p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=g));decisions=Counter();complete=True
    with h5py.File(next((r/'recordings').rglob(f'episode_{ep:06d}.hdf5'))) as f:
     for t,e in surface.items():
      if t%50==0 and budget()['remaining_wall_s']<60:complete=False;break
      q=f['robot/qpos'][t].astype(float);last=f['action/commanded'][t-1].astype(float);nominal=f['action/commanded'][t].astype(float);check=None
      if e.get('observation_sufficient') and e.get('plane') is not None:
       plane=np.asarray(e['plane']);minimum=np.minimum(guard.clearance(p,nominal,plane),guard.margin);check=lambda trial:bool(np.all(np.asarray(guard.clearance(p,trial,plane))>=minimum-1e-6))
      target,pred=select(layout,g,q,last,nominal,check);difference=float(np.max(abs(target-nominal)));summary['eligible_frames']+=1;summary['arrivals']+=int(pred['arrived']);summary['changed_frames']+=int(difference>1e-7);decisions[pred['decision']]+=1
      if difference>1e-7 and summary['first_change'] is None:summary['first_change']=t
      if pred['arrived']:summary['rows'].append(dict(tick=t,difference_rad=difference,decision=pred['decision'],original_phase_failures=pred['original_phase_failures']))
    summary['status']='complete' if complete else 'censored_at_study_deadline';summary['decision_counts']=dict(decisions)
    gp=SP/'geometry'/f'{r.name}_{ep}.json';geom=read(gp) if gp.exists() else {};bad={v['tick'] for v in geom.get('frames',[]) if v['intersections']};onsets=[t for t in sorted(bad) if t-1 not in bad]
    summary['geometry_onsets']=onsets;summary['arrivals_with_original_onset_in10ticks']=sum(any(v['tick']<t<=v['tick']+10 for t in onsets) for v in summary['rows']);summary['observed_continuation_is_not_candidate_outcome']=True
  except Exception as e:summary.update(status='unknown',error=repr(e))
  summary['wall_seconds']=time.monotonic()-begin;write(file,summary);rows.append(summary);print(cid,summary['status'],summary['eligible_frames'],summary['arrivals'],summary['changed_frames'],round(summary['wall_seconds'],2),flush=True)
  write(SP/'phase_coverage_summary.json',dict(plan_sha256=sha(planpath),allocated=len(plan['cards']),processed=len(rows),complete=len(rows)==len(plan['cards']),records=rows,scope=plan['scope']))
 print('finished',len(rows),'of',len(plan['cards']),flush=True)
if __name__=='__main__':main()
