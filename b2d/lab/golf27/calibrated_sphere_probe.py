"""New observer evaluated before labels are joined, using exact saved legal RGB/q."""
import sys,time,numpy as np
from b2d.lab.core import *
from b2d.control import Obs
from b2d.lab.reach27.geometry import Geometry
from .state import SP

def main():
 sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1'));from calibrated_sphere import Observer
 g=Geometry();rows=[]
 for cid in ['G001','G005','G007','G010','G013','G015','G017','G018']:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];spec=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');labels=np.load(SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz');observer=Observer()
  for suffix in [1,20,40]:
   p=run/'audit/observations'/f'{c["episodes"][0]}_{suffix}.npz'
   if not p.exists():continue
   x=np.load(p);obs=Obs(q=x['q'],rgb={k:x[k] for k in x.files if k!='q'},instruction='');start=time.monotonic();candidates,report=observer.observe(obs,g,spec['active_joint_names'],suffix-1);elapsed=time.monotonic()-start
   actual=labels['C'][max(0,suffix-2),1];errors=[float(np.linalg.norm(v['center']-actual)) for v in candidates];row=dict(card=cid,tick=suffix-1,input_sha256=sha(p),candidates=candidates,report=report,offline_errors_m=errors,elapsed_s=elapsed);rows.append(row);print(cid,suffix-1,report['domain'],len(candidates),[round(v*1000,1) for v in errors],round(elapsed,3),flush=True)
 import json
 def plain(x):
  if isinstance(x,np.ndarray):return x.tolist()
  if isinstance(x,np.generic):return x.item()
  raise TypeError(type(x))
 write(SP/'calibrated_sphere_probe.json',json.loads(json.dumps(dict(rows=rows,simulation_calls=0,labels_joined_after_estimation=True,training=0),default=plain)))
if __name__=='__main__':main()
