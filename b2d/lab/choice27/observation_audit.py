"""Evaluate legal RGB alternatives before opening independent truth for each frame."""
import sys,io
import numpy as np,h5py
from PIL import Image
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.control import Obs
from b2d.lab.reach27.geometry import events
from .state import SP

def main(cid):
 candidate=PROJECT/'research/work/choice27/B/rep1/frozen_v31';sys.path.insert(0,str(candidate))
 from robot import Robot
 from golf_plane import PlaneGolf
 from golf_vision import ray_locate,circles
 from support_sphere import SupportSphere
 robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf');cal=read(candidate/'calibration.json');prior=np.array(read(candidate/'capture_prior.json')['held_center_local_m'])
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];layout=read(run/f'audit/layout_episode_{ep:06d}.json');path=next((run/'recordings').rglob('*.hdf5'));plane=PlaneGolf();support=SupportSphere();rows=[];ev=events(run,ep);commands={e['tick']:e for e in ev if e['skill_event']=='choice27_independent_command'}
 with h5py.File(path) as f:
  for tick in range(400,min(len(f['robot/qpos']),max(commands)+1),5):
   q=dict(zip(layout['active_joint_names'],map(float,f['robot/qpos'][tick])));P=robot.pose(q);anchor=P[:3,:3]@prior+P[:3,3];rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']};obs=Obs(q=f['robot/qpos'][tick],rgb=rgb,instruction='')
   preds=dict(plane_history=plane.update(tick,rgb,anchor),cross_ray=ray_locate(obs,q,robot,cal,anchor),support_pair=support.locate(obs,circles,anchor));rec=commands.get(tick)
   truth=f['objects/obj_058_golf_ball_4/pose_world'][tick];rot=Rotation.from_quat(truth[3:7]);R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);C=R.T@(truth[:3]+rot.apply([-.0065395,-.0304375,.0209435])-np.array([.5,-.43,.75]))
   out={}
   for name,d in preds.items():
    out[name]=None if d is None else dict(center=np.array(d['center']).tolist(),error_mm=float(np.linalg.norm(d['center']-C)*1000),views=d.get('views'),ray_gap_mm=None if 'ray_gap' not in d else d['ray_gap']*1000,source_age_ticks=d.get('age_ticks'),uncertainty_m=d.get('uncertainty_m'))
   rows.append(dict(tick=tick,phase=None if rec is None else rec['phase'],truth_center_m=C.tolist(),recorded_center_m=None if rec is None else rec['sphere_m'],predictions=out))
 summary={}
 for name in preds:
  valid=[r['predictions'][name] for r in rows if r['predictions'][name] is not None];summary[name]=dict(assigned_frames=len(rows),available_frames=len(valid),median_error_mm=None if not valid else float(np.median([d['error_mm'] for d in valid])),maximum_error_mm=None if not valid else max(d['error_mm'] for d in valid))
 out=dict(card=cid,source_sha256=sha(path),scope='development raw RGB-only estimates; truth opened after estimates solely for independent audit; no new physical run',summary=summary,rows=rows)
 write(SP/f'{cid}_observation_audit.json',out);print(cid,summary)
if __name__=='__main__':main(sys.argv[1])
