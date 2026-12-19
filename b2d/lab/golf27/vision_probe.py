"""Recorded legal image/q probes; truth is joined only after each detector returns."""
import sys,io,json
import numpy as np,h5py
from PIL import Image
from b2d.lab.core import *
from b2d.control import Obs
from b2d.lab.reach27.geometry import URDF
from .state import SP

def main():
 path=PROJECT/'research/work/attempt27/B/rep1/support_source_v1';sys.path.insert(0,str(path));from golf_plane import PlaneGolf
 from golf_vision import ray_locate,circles
 from robot import Robot
 robot=Robot(URDF);cal=read(path/'calibration.json');local=np.array(read(path/'capture_prior.json')['held_center_local_m']);allrows=[]
 for cid in ['G001','G002','G003','G004']:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');src=next((run/'recordings').rglob('*.hdf5'));observer=PlaneGolf();audit=np.load(SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz');rows=[]
  with h5py.File(src) as f:
   for t in range(365,456,5):
    rgb={cam:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][t],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_overhead','cam_stereo_left','cam_stereo_right','cam_wrist_left','cam_wrist_right']};q=f['robot/qpos'][t];named=dict(zip(layout['active_joint_names'],q));P=robot.pose(named);anchor=P[:3,:3]@local+P[:3,3];obs=Obs(q=q,rgb=rgb,instruction='');d=observer.update(t,rgb,anchor);tri=ray_locate(obs,named,robot,cal,None)
    # These fields are offline labels; neither detector receives them.
    actual=audit['C'][t,1];tracks=[dict(center_m=v['center'],consistent=v['consistent'],age=t-v['tick'],error_mm=float(np.linalg.norm(np.array(v['center'])-actual)*1000)) for v in observer.memory.tracks]
    rows.append(dict(tick=t,anchor_m=anchor.tolist(),plane=None if observer.plane is None else observer.plane.tolist(),tracks=tracks,supported_selected=None if d is None else dict(center_m=d['center'].tolist(),age=d['age_ticks'],error_mm=float(np.linalg.norm(d['center']-actual)*1000)),triangulated=None if tri is None else dict(center_m=tri['center'].tolist(),views=tri['views'],ray_gap_m=tri['ray_gap'],error_mm=float(np.linalg.norm(tri['center']-actual)*1000))))
  allrows.append(dict(card=cid,rows=rows,scope='legal inputs only for detection; independent privileged labels appended afterward'))
 write(SP/'vision_probe.json',dict(records=allrows,selection_not_frozen=True,simulation_calls=0))
 for r in allrows:print(r['card'],[(e['tick'],None if e['supported_selected'] is None else round(e['supported_selected']['error_mm'],1),None if e['triangulated'] is None else round(e['triangulated']['error_mm'],1)) for e in r['rows']],flush=True)
if __name__=='__main__':main()
