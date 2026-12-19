"""New image proposal probe, using identical support/ray functions and separate labels."""
import sys,io
import numpy as np,h5py
from PIL import Image,ImageDraw
from b2d.lab.core import *
from b2d.lab.reach27.geometry import URDF
from b2d.control import Obs
from .state import SP

def main():
 path=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';sys.path.insert(0,str(path));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/observation_repair_v1'))
 import golf_vision
 from small_sphere_pixels import circles,pixels
 from robot import Robot
 from support_sphere import SupportSphere
 golf_vision.circles=circles
 robot=Robot(URDF);cal=read(path/'calibration.json');local=np.array(read(path/'capture_prior.json')['held_center_local_m']);rows=[]
 for cid in ['G001','G003','G005','G007','G009','G010','G011','G013']:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];truth=np.load(SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz');names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];surface=SupportSphere()
  with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
   for t in [340,370,390,410,425,440]:
    rgb={cam:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][t],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_overhead','cam_stereo_left','cam_stereo_right','cam_wrist_left','cam_wrist_right']};q=f['robot/qpos'][t];named=dict(zip(names,q));P=robot.pose(named);anchor=P[:3,:3]@local+P[:3,3];obs=Obs(q=q,rgb=rgb,instruction='');out={};est={}
    for kind in ['support','ray','anchored_ray']:
     d=surface.locate(obs,circles,None) if kind=='support' else golf_vision.ray_locate(obs,named,robot,cal,anchor if kind=='anchored_ray' else None)
     out[kind]=None if d is None else float(np.linalg.norm(d['center']-truth['C'][t,1]));est[kind]=d
    if cid=='G013' and t==390:
     canvas=Image.new('RGB',(1280,480))
     for j,cam in enumerate(['cam_overhead','cam_stereo_left']):
      im=Image.fromarray(rgb[cam]);draw=ImageDraw.Draw(im)
      for k,p in enumerate(pixels(rgb[cam])):
       u,v,r=p['pixel'];draw.ellipse((u-r,v-r,u+r,v+r),outline='red');draw.text((u+r,v),str(k),fill='blue')
      canvas.paste(im,(640*j,0))
     canvas.save(SP/'plots/G013_contrast_candidates.png')
    rows.append(dict(card=cid,tick=t,estimates=est,offline_errors_m=out));print(cid,t,{k:None if v is None else round(v*1000,1) for k,v in out.items()},flush=True)
 def plain(x):
  if isinstance(x,np.ndarray):return x.tolist()
  if isinstance(x,(np.floating,np.integer)):return x.item()
  raise TypeError(type(x))
 import json
 write(SP/'contrast_vision_probe.json',json.loads(json.dumps(dict(rows=rows,input_scope='RGB/q/camera and radius priors; truth joined after selection',simulation_calls=0),default=plain)))
if __name__=='__main__':main()
