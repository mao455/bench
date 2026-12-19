"""Generic object/hand progress anomalies, independent of controller phase names."""
import numpy as np
from b2d.lab.core import *
from .state import SP

def windows(mask):
 ids=np.flatnonzero(mask)
 if not len(ids):return []
 return [(int(x[0]),int(x[-1])) for x in np.split(ids,np.flatnonzero(np.diff(ids)>1)+1)]

def scan_arrays(centers,gaps,confirmations,window=40,entry_gap=.15,advance=.01,object_move=.01):
 centers=np.asarray(centers);gaps=np.asarray(gaps);n=len(centers);queue=[]
 for obj in range(centers.shape[1]):
  if obj and any(v is None for v in confirmations[:obj]):continue
  begin=0 if obj==0 else max(confirmations[:obj]);end=min(n-1,confirmations[obj] if confirmations[obj] is not None else n-1);near=np.min(gaps[:,obj],axis=1);mask=np.zeros(n,bool)
  for t in range(begin+window,end+1):
   start=t-window;d=near[start:t+1];c=centers[start:t+1,obj];stationary=float(np.max(np.linalg.norm(c-c[0],axis=1)))<object_move
   # The task has progressed to this object, a hand is nearby, but neither
   # closing distance nor object motion shows progress over the whole window.
   mask[t]=bool(stationary and np.min(d)<entry_gap and d[0]-np.min(d)<advance and d[-1]-np.min(d)<advance)
  for start,stop in windows(mask):
   if stop-start<10:continue
   queue.append(dict(kind='near_object_without_approach_or_object_progress',object_index=obj,first_detectable_tick=start,window_start_tick=start-window,end_tick=stop,duration_s=(stop-start+window)/20,min_gap_m=float(np.min(near[start-window:stop+1])),proxy_only=True,cause='unknown; this detects stalled approach, not a failed grip or contact force'))
 return queue

def scan(cid):
 c=read(SP/'cards'/f'{cid}.json');rp=SP/'records'/f'golf27_{cid}.json';r=read(rp);path=SP/'signals'/f'{c["run_id"]}_{c["episodes"][0]}.npz';x=np.load(path);base=scan_arrays(x['C'],x['gap'],r['confirmations']);sensitivity=[]
 for gap in (.12,.15,.18):
  for window in (30,40,50):
   q=scan_arrays(x['C'],x['gap'],r['confirmations'],window=window,entry_gap=gap);sensitivity.append(dict(entry_gap_m=gap,window_ticks=window,events=q))
 out=dict(card=cid,record_sha256=sha(rp),signals_sha256=sha(path),thresholds=dict(window_ticks=40,entry_gap_m=.15,required_advance_m=.01,object_move_m=.01),events=base,threshold_perturbations=sensitivity,scope='offline measured geometry; not policy input; no phase name/object label/run-specific trigger')
 dest=SP/'anomalies'/f'{cid}_physical_progress.json'
 if dest.exists() and read(dest)!=out:raise LabError('Physical-progress record drift; make an explicit revision')
 if not dest.exists():write(dest,out)
 return out
if __name__=='__main__':
 import sys
 for cid in sys.argv[1:]:print(cid,scan(cid)['events'])
