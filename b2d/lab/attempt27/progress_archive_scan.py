"""Extend no-progress and source-switch screening to every available old record."""
import numpy as np
from collections import Counter
from b2d.lab.core import LAB,read,write,digest,sha
from b2d.lab.reach27.geometry import events
from .signals import SP,extract
from .stall import detect,ineffective_motion
from .problems import select_problem

def main():
 path=SP/'problem_evidence.json';records=read(path);before=sha(path);frozen=SP/'evidence_snapshots'/f'{before}.json'
 if not frozen.exists():write(frozen,records)
 out=[]
 cached={(r['run'],r['layout']):r['events'] for r in read(SP/'progress_archive_scan.json')} if (SP/'progress_archive_scan.json').exists() else {}
 for i,row in enumerate(records):
  if not row.get('stages'):continue
  if (row['run'],row['layout']) in cached:
   found=cached[(row['run'],row['layout'])];old={digest(e):e for e in row.get('events',[])+found};row['events']=list(old.values());out.append(dict(run=row['run'],layout=row['layout'],events=found));continue
  run=LAB/'runs'/row['run'];x,m=extract(run,row['layout']);remaining=np.ones((m['n'],4),bool)
  for st in row['stages']:
   if st['strict_delivery_tick'] is not None:remaining[st['strict_delivery_tick']:,st['object']]=False
  found=detect(x['q'],x['C'],remaining.any(1))+ineffective_motion(x['q'],x['C'],x['palm'][:,:,:3,3],remaining)
  if found:
   ev=events(run,row['layout']);d=[e for e in ev if e['skill_event']=='decision' and e.get('visible') and e.get('center') is not None and e.get('vision_source')]
   bytick={e['tick']:e for e in d}
   for stall in list(found):
    a,b=stall['first_tick'],stall['end'];window=[bytick[t] for t in sorted(bytick) if a<=t<b];switches=[]
    for left,right in zip(window,window[1:]):
     if right['tick']-left['tick']>2 or left['vision_source']==right['vision_source']:continue
     distance=float(np.linalg.norm(np.asarray(right['center'])-left['center']))
     if distance>.015:switches.append(dict(tick=right['tick'],distance_m=distance,old_source=left['vision_source'],new_source=right['vision_source']))
    if len(switches)>=6:found.append(dict(kind='source_discontinuity',first_tick=switches[0]['tick'],decision='source selection before target integration',source_switches=len(switches),median_source_jump_m=float(np.median([s['distance_m'] for s in switches])),first_six=switches[:6],scope='association of alternating current sources with measured no-progress; does not establish which source is accurate',lost_delivery=bool(remaining[-1].any())))
    # The new source event is explanatory evidence; do not scan it as a stall.
    if len(found)>100:break
  old={digest(e):e for e in row.get('events',[])}
  for event in found:old[digest(event)]=event
  row['events']=list(old.values());out.append(dict(run=row['run'],layout=row['layout'],events=found))
  if i%25==0:print(i,len(records),flush=True)
 write(SP/'progress_archive_scan.json',out);write(path,records);write(SP/'latest_problem_ranking.json',select_problem(records));print('done',len(out),Counter(e['kind'] for r in out for e in r['events']),flush=True)
if __name__=='__main__':main()
