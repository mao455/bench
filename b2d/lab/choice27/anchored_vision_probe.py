"""Distinguish false identity from calibration using the same legal prior for each detector."""
import sys,io
import numpy as np,h5py
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.control import Obs
from b2d.lab.reach27.geometry import events
from .state import SP

def main(cid):
 candidate=PROJECT/'research/work/choice27/B/rep1/frozen_v31';sys.path.insert(0,str(candidate));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'))
 from robot import Robot
 from golf_vision import ray_locate,wrist_ball
 from success.state_utils import quat_rotate_vector
 robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf');cal=read(candidate/'calibration.json');c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names'];ev=events(run,ep);commands=[r for r in ev if r['skill_event']=='choice27_independent_command' and r.get('sphere_m') is not None];rows=[];path=next((run/'recordings').rglob('*.hdf5'));R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75])
 with h5py.File(path) as f:
  for row in commands[::10]:
   tick=row['tick'];q=dict(zip(names,map(float,f['robot/qpos'][tick])));rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']};obs=Obs(q=f['robot/qpos'][tick],rgb=rgb,instruction='');C=np.asarray(row['sphere_m']);pred={'cross_ray':ray_locate(obs,q,robot,cal,C),'recorded':dict(center=C)}
   for side,link in [('right','wrist_3_link'),('left','L_arm_wrist_3_link')]:
    cc=cal[side];W=robot.pose(q,link)@np.asarray(cc['mount']);pred[side]=wrist_ball(rgb['cam_wrist_'+side],W,np.asarray(cc['K']),np.asarray(cc['dist']),.021,C)
   truth=R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][tick],[-.0065395,-.0304375,.0209435])-T)
   vals={name:None if d is None else dict(center=np.asarray(d['center']).tolist(),error_mm=float(np.linalg.norm(np.asarray(d['center'])-truth)*1000)) for name,d in pred.items()};rows.append(dict(tick=tick,phase=row['phase'],predictions=vals))
 summary={}
 for name in pred:
  valid=[row['predictions'][name]['error_mm'] for row in rows if row['predictions'][name] is not None];summary[name]=dict(available=len(valid),total=len(rows),median_error_mm=None if not valid else float(np.median(valid)),max_error_mm=None if not valid else max(valid))
 write(SP/f'{cid}_anchored_vision_probe.json',dict(rows=rows,summary=summary,source_sha256=sha(path),scope='each detector receives original RGB-derived sphere hypothesis, not elevated palm prior; truth only after predictions'))
 print(cid,summary)
if __name__=='__main__':main(sys.argv[1])
