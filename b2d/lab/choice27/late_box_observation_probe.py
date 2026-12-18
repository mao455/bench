"""Offline current stereo box sources and independently held firstball evidence."""
import io,sys
import h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,CANDIDATES


def probe(cid):
 c=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/c['run_id'];sys.path.insert(0,str(CANDIDATES/c['option']));from stereo_surface import StereoSurface
 from box_belief import MaskedBox
 ev=events(root,c['episodes'][0]);print('initial box anchors',[e for e in ev if e['skill_event']=='initial_box_stationarity_hypothesis']);names=read(root/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];g=Geometry();rows=[];source=next((root/'recordings').rglob('*.hdf5'))
 with h5py.File(source) as f:
  for t in [1,2,3,4,5,6,390,400,405,410,415,420,430,450,500]:
   rgb={cam:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][t],np.uint8).tobytes())).convert('RGB')) for cam in ['cam_stereo_left','cam_stereo_right']};q=dict(zip(names,map(float,f['robot/qpos'][t])));plain,info=StereoSurface().box(rgb['cam_stereo_left'],rgb['cam_stereo_right']);masked,mi=MaskedBox().box(rgb['cam_stereo_left'],rgb['cam_stereo_right'],q,g);row=dict(tick=t,plain=None if plain is None else dict(center=np.asarray(plain['center']).tolist(),dimensions_m=plain['dimensions_m'],rim_m=plain['rim_above_support_m']),masked=None if masked is None else dict(center=np.asarray(masked['center']).tolist(),dimensions_m=masked['dimensions_m'],rim_m=masked['rim_above_support_m']),plain_reason=info,masked_reason=mi);rows.append(row);print(row,flush=True)
 sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success.state_utils import quat_rotate_vector
 BR=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);BT=np.array([.5,-.43,.75]);motion=[]
 with h5py.File(source) as f:
  for t in [130,147,171,182,224,390,400,410,450,500,600,1189]:
   C=BR.T@(quat_rotate_vector(f['objects/obj_144_table_tennis_5/pose_world'][t],[0.,.0466254,0.])-BT);P=g.poses(dict(zip(names,map(float,f['robot/qpos'][t]))))['right_palm_link'];motion.append(dict(tick=t,firstball_center_m=C.tolist(),palm_m=P[:3,3].tolist(),palm_local_m=(P[:3,:3].T@(C-P[:3,3])).tolist()))
 out=dict(card=cid,rows=rows,offline_firstball_motion=motion,scope='Existing plain and nominal-robot-masked stereo box modules evaluated on current recorded JPEG frames/q before any native interpretation. No chosen source or controller change; JPEG fidelity caveat. Firstball native center uses original metricoffset and official quaternion function, separate offline evidence.');write(SP/f'{cid}_late_box_observation_probe.json',out);print('FIRSTBALL',motion,flush=True)
if __name__=='__main__':probe(sys.argv[1])
