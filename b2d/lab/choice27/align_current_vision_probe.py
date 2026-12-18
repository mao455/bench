"""Current multiview sphere diagnostic at recorded independent alignment holds."""
import io,sys
from types import SimpleNamespace
import h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from .first_source_boundary import serial


def probe(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];directory=CANDIDATES/c['option'];sys.path.insert(0,str(directory))
 from robot import Robot
 from golf_vision import ray_locate, wrist_ball
 robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf');cal=read(directory/'calibration.json');names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names']
 commands=[e for e in events(run,c['episodes'][0]) if e['skill_event']=='choice27_independent_command' and e['phase']=='align'];source=next((run/'recordings').rglob('*.hdf5'));rows=[]
 with h5py.File(source) as f:
  for e in commands[::5]:
   tick=e['tick'];q=dict(zip(names,map(float,f['robot/qpos'][tick])));rgb={camera:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{camera}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for camera in f['cameras']};obs=SimpleNamespace(rgb=rgb);previous=np.asarray(e['sphere_m']);ray=ray_locate(obs,q,robot,cal,previous);wrists={}
   for side,link in [('right','wrist_3_link'),('left','L_arm_wrist_3_link')]:
    cc=cal[side];T=robot.pose(q,link)@np.asarray(cc['mount']);wrists[side]=serial(wrist_ball(rgb['cam_wrist_'+side],T,np.asarray(cc['K']),np.asarray(cc['dist']),.021,previous))
   rows.append(dict(tick=tick,previous=previous.tolist(),ray=serial(ray),wrists=wrists))
 sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success.state_utils import quat_rotate_vector
 R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75])
 with h5py.File(source) as f:
  for row in rows:
   truth=R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][row['tick']],[-.0065395,-.0304375,.0209435])-T);row['offline_native_center_m']=truth.tolist()
   row['offline_errors_mm']={key:None if d is None else float(np.linalg.norm(np.asarray(d['center'])-truth)*1000) for key,d in dict(ray=row['ray'],**row['wrists']).items()}
 result=dict(card=cid,rows=rows,source_sha256=sha(source),scope='Current archived RGB/q existing detectors. Native labels added afterwards, never policy inputs. JPEG replay only. No intervention selected.')
 write(SP/f'{cid}_align_current_vision_probe.json',result)
 for row in rows:print(cid,row['tick'],row['offline_errors_mm'],flush=True)


if __name__=='__main__':probe(sys.argv[1])
