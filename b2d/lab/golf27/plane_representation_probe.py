"""Two-by-two representation check on identical exact historical inputs."""
import sys,json,time,numpy as np
from b2d.lab.core import *
from b2d.control import Obs
from b2d.lab.reach27.geometry import Geometry
from .state import SP

def main():
 sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1'));from plane_homography_v2 import Observer
 g=Geometry();rows=[]
 for cid in ['G001','G005','G007','G010','G013','G015','G017','G018']:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];truth=np.load(SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz')
  for suffix in [1,20,40]:
   file=run/'audit/observations'/f'{c["episodes"][0]}_{suffix}.npz';x=np.load(file);obs=Obs(q=x['q'],rgb={k:x[k] for k in x.files if k!='q'},instruction='')
   for chromatic,warped in [(False,False),(True,False),(False,True),(True,True)]:
    observer=Observer(chromatic,warped);start=time.monotonic();out,report=observer.observe(obs,g,names,suffix-1);elapsed=time.monotonic()-start;labels=truth['C'][max(0,suffix-2),1];errors=[float(np.linalg.norm(v['center']-labels)) for v in out];rows.append(dict(card=cid,tick=suffix-1,chromatic=chromatic,warped=warped,input_sha256=sha(file),candidates=out,report=report,offline_errors_m=errors,elapsed_s=elapsed));print(cid,suffix-1,int(chromatic),int(warped),report.get('reason',report['domain']),report.get('inliers'),[round(v*1000,1) for v in errors[:8]],flush=True)
 def plain(x):
  if isinstance(x,np.ndarray):return x.tolist()
  if isinstance(x,np.generic):return x.item()
  raise TypeError(type(x))
 write(SP/'plane_representation_probe.json',json.loads(json.dumps(dict(rows=rows,simulation_calls=0,labels_joined_after_estimation=True,training=0,predictions='Chromatic silhouettes address neutral balls merged with low-saturation masks; nominal view warp increases valid plane correspondences; neither establishes identity without geometric and temporal evidence.'),default=plain)))
if __name__=='__main__':main()
