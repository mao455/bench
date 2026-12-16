"""Offline trajectory/command diagnostics; output remains in solve27 study."""
import io,json,sys,time
from pathlib import Path
import h5py,numpy as np,yaml
from PIL import Image,ImageDraw
from b2d.lab.core import *
from b2d.lab.geometry import fk
from .triage27 import triage

def analyze(run_id,episode):
 run=LAB/'runs'/run_id;out=study_path('solve27')/'diagnostics'/f'{run_id}_{episode}';out.mkdir(parents=True,exist_ok=True)
 rec=next((run/'recordings').rglob(f'episode_{episode:06d}.hdf5'));layout=read(run/f'audit/layout_episode_{episode:06d}.json');names=layout['active_joint_names'];events=triage(PROJECT/'data/Bench2Dex',rec)
 from success import state_utils as su
 cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text())
 trace=[x for x in lines(run/'audit/action_trace.jsonl') if x['episode']==episode];a=np.array([x['raw_action'] for x in trace]);post=np.array([x['qpos_post_step'] for x in trace]);R=np.array([[0,-1,0],[1,0,0],[0,0,1]])
 with h5py.File(rec,'r') as f:
  n=int(f['meta/frame_count'][()]);q=f['robot/qpos'][:];palm=[];tips=[]
  for row in q:
   T=fk(layout['urdf'],dict(zip(names,row)))['transforms'];palm.append([R@np.array(T[side+'_palm_link'])[:3,3] for side in ('left','right')]);tips.append([R@np.array(T['right_finger'+str(i)+'_tip_link'])[:3,3] for i in range(1,6)])
  palm=np.array(palm);tips=np.array(tips);balls=[]
  for stage in cfg['metrics']['stages']:
   z=next(c for c in stage['success_condition']['conditions'] if c['type']=='object_in_container_zone');balls.append(np.array([su.quat_rotate_vector(p,z['object_center_offset']) for p in f['objects/'+z['object']+'/pose_world'][:]]))
  balls=np.array(balls);proxy=[]
  for i,b in enumerate(balls):
   dz=b[:,2]-b[0,2];found=None;windows=[]
   for t in range(n-9):
    rel=b[t:t+10]-palm[t:t+10,1];spread=float(np.max(np.linalg.norm(rel-rel.mean(0),axis=1)));moved=float(np.linalg.norm(palm[t+9,1]-palm[t,1]));good=bool(np.all(dz[t:t+10]>.02) and spread<.015 and moved>.01)
    if good:windows.append(t)
   proxy.append({'ball':i,'first_controlled_transport_proxy':windows[0] if windows else None,'matching_window_count':len(windows),'definition':'10 elevated (>20mm) frames; ball-minus-right-palm spread <15mm; palm displacement >10mm','uncertainty':'URDF kinematic proxy only; no force/contact confirmation; threshold not calibrated'})
  cameras={}
  for name in f['cameras']:
   ds=f['cameras/'+name+'/rgb'];cameras[name]={'frames':len(ds),'empty':sum(not len(x) for x in ds),'sampled_shapes':list({Image.open(io.BytesIO(ds[t].tobytes())).size for t in range(0,n,20) if len(ds[t])})}
  ticks=sorted(set([0,min(n-1,40),min(n-1,80),min(n-1,120),min(n-1,160),min(n-1,240)]+[min(n-1,max(0,events['events'][0]['peak_tick']+x)) for x in [-20,-10,0,10,20]]))
  canvas=Image.new('RGB',(1280,384*len(ticks)))
  for j,t in enumerate(ticks):
   for k,cam in enumerate(['cam_overhead','cam_stereo_left','cam_wrist_left','cam_wrist_right']):
    im=Image.open(io.BytesIO(f['cameras/'+cam+'/rgb'][t].tobytes())).convert('RGB');im.thumbnail((320,352));canvas.paste(im,(k*320,j*384+25));ImageDraw.Draw(canvas).text((k*320+5,j*384+4),f'{cam} tick{t} {t/20:.2f}s',fill='white')
  canvas.save(out/'timeline.jpg')
 groups={}
 for group,js in layout['groups'].items():
  inds=[names.index(x) for x in js];err=np.abs(a[:,inds]-post[:,inds]);vel=np.diff(post[:,inds],axis=0)*60;limits=1 if 'arm' in group else 4
  groups[group]={'mae_rad':float(err.mean()),'p95_rad':float(np.percentile(err,95)),'per_joint_mae':dict(zip(js,err.mean(0).tolist())),'over_velocity_limit_fraction':float(np.mean(np.abs(vel)>limits+.01)),'velocity_limit_rad_s':limits,'contact_and_free_mixed':True}
 align=float(np.max(np.abs(q[1:]-post[2:3*(n-1):3]))) if len(post)>=3*(n-1) else None
 result={'run':run_id,'episode':episode,'recording':str(rec),'sha256':sha(rec),'triage':events,'transport_proxy':proxy,'tracking':groups,'camera_recordings':cameras,'preaction_vs_previous_poststep_max_rad':align,'no_exact_ACT_reconstruction':'HDF5 images JPEG compressed; ACT raw full observation history not recorded','native':next(r for p in (run/'metrics').rglob('per_episode.jsonl') for r in lines(p) if r['episode_index']==episode)}
 write(out/'diagnostic.json',result);np.savez_compressed(out/'trajectories.npz',balls=balls,palm=palm,fingertips=tips,q=q,actions=a[::3]);return result
if __name__=='__main__':
 r=analyze(sys.argv[1],int(sys.argv[2]));print(json.dumps({k:r[k] for k in ['run','episode','transport_proxy','preaction_vs_previous_poststep_max_rad']}))
