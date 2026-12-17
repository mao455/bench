"""Validate a single fresh-monocular inference change from legal recorded inputs."""
from .history import estimator
from b2d.lab.core import *
from b2d.control import JointLayout,Obs
import h5py,cv2,numpy as np,sys,yaml
SP=study_path('domain27')
p=estimator(PROJECT/'research/work/domain27/B/rep1/verification_B');run=LAB/'runs/20261217_142449_835b6629';p.layout=JointLayout.from_dict(read(run/'audit/layout_episode_001621.json'));p.reset();p.mode='close';rec=next((run/'recordings').rglob('*.hdf5'));rows=[]
with h5py.File(rec) as f:
 for t in range(30,130):
  q=f['robot/qpos'][t];rgb={c:cv2.cvtColor(cv2.imdecode(f['cameras/'+c+'/rgb'][t],1),cv2.COLOR_BGR2RGB) for c in ('cam_wrist_left','cam_wrist_right')};p.t=t+1;d=p.locate(Obs(q,rgb,''),dict(zip(p.layout.names,q)))
  rows.append({'tick':t,'visible':d is not None,'mono':p.mono_uncertainty is not None,'center':None if d is None else d[0].tolist(),'radius':None if d is None else d[1],'u':None if d is None else d[4]})
 # Truth only afterwards in independent researcher process.
 sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success import state_utils as su
 cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text());z=next(v for v in cfg['metrics']['stages'][0]['success_condition']['conditions'] if v['type']=='object_in_container_zone');R=np.array([[0,-1,0],[1,0,0],[0,0,1]])
 for r in rows:
  if r['center'] is not None:
   truth=su.quat_rotate_vector(f['objects/'+z['object']+'/pose_world'][r['tick']],z['object_center_offset']);r['offline_error_m']=float(np.linalg.norm(R@np.array(r['center'])+np.array([.5,-.43,.75])-truth))
write(SP/'mono_offline.json',{'rows':rows,'source':'recorded JPEG/q only for features; true pose read afterwards for labels; no exact ACT reconstruction','candidate':str(PROJECT/'research/work/domain27/B/rep1/verification_B')})
print(json.dumps({'mono_rows':sum(r['mono'] and r['visible'] for r in rows),'binocular_rows':sum(not r['mono'] and r['visible'] for r in rows),'mono_median_error_m':float(np.median([r['offline_error_m'] for r in rows if r['mono'] and r['visible']])) if any(r['mono'] and r['visible'] for r in rows) else None}))
