"""Compare current RGB hypotheses anchored only by current legal robot state."""
import sys,io
import numpy as np,h5py
from PIL import Image
from b2d.lab.core import *
from b2d.lab.reach27.geometry import URDF
from b2d.control import Obs
from .state import SP

def main():
 path=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';sys.path.insert(0,str(path));from robot import Robot
 from golf_vision import wrist_ball,ray_locate
 robot=Robot(URDF);cal=read(path/'calibration.json');local=np.array(read(path/'capture_prior.json')['held_center_local_m']);rows=[]
 for cid in ['G001','G003','G005','G007','G009','G010','G011','G013']:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];truth=np.load(SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz');names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names']
  with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
   for t in [390,410,425,440,455,470]:
    rgb={cam:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][t],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_overhead','cam_wrist_left','cam_wrist_right']};q=f['robot/qpos'][t];named=dict(zip(names,q));P=robot.pose(named);anchor=P[:3,:3]@local+P[:3,3];out={}
    for side,link in [('right','wrist_3_link'),('left','L_arm_wrist_3_link')]:
     spec=cal[side];T=robot.pose(named,link)@np.array(spec['mount']);d=wrist_ball(rgb['cam_wrist_'+side],T,np.array(spec['K']),np.array(spec['dist']),.021,anchor);out[side]=None if d is None else dict(center_m=d['center'].tolist(),source=d['source'],pixel=d['pixel'])
    d=ray_locate(Obs(q=q,rgb=rgb,instruction=''),named,robot,cal,anchor);out['multi']=None if d is None else dict(center_m=d['center'].tolist(),views=d['views'],ray_gap=d['ray_gap'])
    errors={k:None if v is None else float(np.linalg.norm(np.array(v['center_m'])-truth['C'][t,1])) for k,v in out.items()};rows.append(dict(card=cid,tick=t,anchor_m=anchor.tolist(),estimates=out,offline_errors_m=errors));print(cid,t,{k:None if v is None else round(v*1000,1) for k,v in errors.items()},flush=True)
 write(SP/'anchored_vision_probe.json',dict(rows=rows,simulation_calls=0,input_scope='current RGB,q,kinematic cavity prior; labels joined only afterward'))
if __name__=='__main__':main()
