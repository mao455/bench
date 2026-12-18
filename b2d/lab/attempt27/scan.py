"""All available original task27 runs, including failures and censored records."""
import sys,time
from collections import Counter
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import Geometry
from .signals import SP,extract,blocks
from .attempts import audit
from .problems import select_problem

def analyze(run,ep,G):
 x,m=extract(run,ep,G);seg=audit(x,m);summary=read(run/'audit/summary.json') if (run/'audit/summary.json').exists() else {};score=next((e for e in summary.get('episodes',[]) if e['episode']==ep),{});evt=[]
 for side in ['right','left']:
  ids=[i for i,n in enumerate(m['names']) if n.startswith(side+'_finger')];ex=x['ex'][:,ids].max(1);bad=blocks(ex>.005)
  if bad:evt.append(dict(kind='joint_excursion',side=side,first_tick=bad[0][0],peak_tick=int(ex.argmax()),peak_rad=float(ex.max()),seconds=sum(b-a for a,b in bad)/20))
  elif np.any(ex>1e-4):
   numerical=blocks(ex>1e-4);evt.append(dict(kind='joint_numerical_excursion',side=side,first_tick=numerical[0][0],peak_tick=int(ex.argmax()),peak_rad=float(ex.max()),seconds=sum(b-a for a,b in numerical)/20,threshold_rad=1e-4,diagnostic_threshold_rad=.005,interpretation='formal J failure below historical diagnostic band, separately labelled'))
 n=m['n'];box=x['box'];shift=np.linalg.norm(box[:,:2]-box[0,:2],axis=1);relative_R=np.einsum('nij,kj->nik',x['boxrot'],x['boxrot'][0]);tilt=np.arccos(np.clip(relative_R[:,2,2],-1,1))*180/np.pi
 if shift.max()>.04 or tilt.max()>5:
  t=int(np.flatnonzero((shift>.04)|(tilt>5))[0]);evt.append(dict(kind='container_motion',first_tick=t,peak_horizontal_mm=float(shift.max()*1000),peak_tilt_deg=float(tilt.max()),interpretation='kinematic side effect, intent unknown'))
 stages=score.get('strict_audit',{}).get('events',[]);stage_rows=[]
 for obj in range(4):
  attempts=[a for a in seg['rows'] if a['object_index']==obj];rate=seg['count_intervals'][obj];stage=stages[obj] if len(stages)>obj else {};success=stage.get('first_stable_start');end=success if success is not None else n
  before=[a for a in attempts if a['start']<end]
  if len(before)>1:evt.append(dict(kind='repeated_encirclement',object=obj,count=len(before),first_tick=before[0]['start'],delivery_tick=success,lost_delivery=success is None,count_interval=rate))
  for a in attempts:
   if a['lost_after_lift_screen']:evt.append(dict(kind='lost_after_lift',object=obj,first_tick=a['start'],lost_delivery=success is None))
  outcome='not_attempted' if not attempts else 'unknown_count' if rate[0]!=rate[1] else 'one_attempt_success' if success is not None and len(before)==1 else 'multiple_attempt_success' if success is not None else 'always_failed' if n>=1190 else 'censored_unknown'
  stage_rows.append(dict(object=obj,available=True,reached=bool(attempts),attempt_count_before_delivery=len(before),count_interval_all_episode=rate,strict_delivery_tick=success,status=outcome,first_try_success=None if rate[0]!=rate[1] or not attempts else bool(success is not None and len(before)==1)))
 # A genuinely object-independent extra counterexample: lift and no delivery,
 # or movement of an already scored object while the next operation runs.
 for obj,st in enumerate(stages):
  if st.get('exits'):evt.append(dict(kind='lost_after_lift',object=obj,first_tick=st['exits'][0] if isinstance(st['exits'][0],int) else None,lost_delivery=True,source='independent strict delivered-object exit'))
 row=dict(analysis_version=4,run=run.name,layout=ep,study=read(run/'manifest.json').get('study'),version=read(run/'manifest.json').get('candidate'),n=n,complete=bool(n>=1190 or score.get('native_success')),native=score.get('native_success'),strict=score.get('strict_status','unknown'),stages=stage_rows,events=evt,segmentation=seg,source_sha256=m['source_sha256'])
 write(SP/'scan_radii_corrected'/f'{run.name}_{ep}.json',row);return row

def inventory():
 rows=[]
 for manifest in sorted((LAB/'runs').glob('*/manifest.json')):
  m=read(manifest)
  if str(m.get('task'))!='27' or m.get('study')=='attempt27':continue
  run=manifest.parent
  paths=sorted((run/'recordings').rglob('episode_*.hdf5'))
  if not paths:rows.append(dict(run=run.name,layout=m.get('plan',{}).get('start'),study=m.get('study'),status='missing_original_recording',events=[]));continue
  for p in paths:rows.append(dict(run=run.name,layout=int(p.stem.split('_')[-1]),study=m.get('study'),status='available',path=str(p)))
 return rows

def main():
 inv=inventory();write(SP/'inventory.json',inv);G=Geometry();rows=[]
 for i,r in enumerate(inv):
  dest=SP/'scan_radii_corrected'/f'{r["run"]}_{r["layout"]}.json'
  try:
   if r['status']!='available':row=r
   elif dest.exists() and read(dest).get('analysis_version')==3:row=read(dest)
   else:row=analyze(LAB/'runs'/r['run'],r['layout'],G)
  except Exception as e:row=dict(r,status='unknown',error=repr(e),events=[])
  rows.append(row)
  if i%10==0:print(i,len(inv),r['run'],row.get('error',''),flush=True)
 write(SP/'all_scan_radii_corrected.json',rows);write(SP/'problem_evidence.json',rows);write(SP/'problem_ranking_radii_corrected.json',select_problem(rows))
 print('complete',len(rows),'studies',dict(Counter(r.get('study') for r in rows)),flush=True)
if __name__=='__main__':main()
