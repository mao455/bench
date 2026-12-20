"""Privileged offline signals; never imported by an online controller."""
from pathlib import Path
import sys, json
import h5py, numpy as np, yaml
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT, LAB, read, write, sha
from .geometry import Geometry, events
from .state import SP
BR=np.array([[0.,-1,0],[1,0,0],[0,0,1]])
BT=np.array([.5,-.43,.75])
ORDER=['obj_144_table_tennis_5','obj_058_golf_ball_4','obj_053_mini_soccer_ball_2','obj_056_tennis_ball_3']
RADII=np.array([.047105,.02136,.076834,.033515])

def object_offsets():
 cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text())
 return {z['object']:z['object_center_offset'] for st in cfg['metrics']['stages'] for z in st['success_condition']['conditions'] if z['type']=='object_in_container_zone'}


def blocks(mask,min_length=1):
 a=np.r_[False,np.asarray(mask,bool),False];edges=np.flatnonzero(a[1:]!=a[:-1]);return [(int(x),int(y)) for x,y in zip(edges[::2],edges[1::2]) if y-x>=min_length]


def extract(run,ep,G=None):
 run=Path(run);dest=SP/'signals'/f'{run.name}_{ep}.npz';meta=dest.with_suffix('.json')
 if dest.exists() and meta.exists():
  old=read(meta);data={k:v.copy() for k,v in np.load(dest).items()};old_radii=np.array(old['radii_m']);data['gap']-= (RADII-old_radii)[None,:,None];old=dict(old,radii_m=RADII.tolist(),screen_radius_correction_m=(RADII-old_radii).tolist());return data,old
 G=G or Geometry();layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names'];p=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'))
 sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success.state_utils import quat_rotate_vector
 offsets=object_offsets()
 with h5py.File(p) as h:
  q=h['robot/qpos'][:];a=h['action/commanded'][:];n=len(q)
  C=np.array([[BR.T@(quat_rotate_vector(x,offsets[obj])-BT) for x in h[f'objects/{obj}/pose_world'][:]] for obj in ORDER]).transpose(1,0,2)
  bp=h['objects/obj_212_basket_1/pose_world'][:];sample=json.loads(h['meta/scene_generalization_sample'][()].decode())
 # Official state_utils uses xyzw; verify with the official rotate function rather than reinterpreting quaternion order.
 boxR=Rotation.from_quat(bp[:,3:]).as_matrix();box=np.einsum('ij,nj->ni',BR.T,bp[:,:3]-BT)
 boxrot=np.einsum('ij,njk->nik',BR.T,boxR)
 palm=np.empty((n,2,4,4));tips=np.empty((n,2,5,3));finger_min=np.empty((n,2,3));gap=np.empty((n,4,2))
 hand_links=[[i for i,k in enumerate(G.names) if k.startswith(side+'_finger')] for side in ['right','left']]
 corners=np.array([[x,y,z] for x in [0,1] for y in [0,1] for z in [0,1]])
 handcorners={i:G.bounds[i,0]+corners*(G.bounds[i,1]-G.bounds[i,0]) for ids in hand_links for i in ids}
 for t,v in enumerate(q):
  P=G.poses(dict(zip(names,map(float,v))))
  for s,side in enumerate(['right','left']):
   palm[t,s]=P[side+'_palm_link'];tips[t,s]=[P[f'{side}_finger{k}_tip_link'][:3,3] for k in range(1,6)]
   pts=np.concatenate([handcorners[i]@P[G.names[i]][:3,:3].T+P[G.names[i]][:3,3] for i in hand_links[s]])
   finger_min[t,s]=pts.min(0)
   # Closest point to each oriented collision-link AABB; a conservative lower distance bound.
   ds=[]
   for i in hand_links[s]:
    T=P[G.names[i]];local=(C[t]-T[:3,3])@T[:3,:3];nearest=np.clip(local,G.bounds[i,0],G.bounds[i,1]);ds.append(np.linalg.norm(local-nearest,axis=1)-RADII)
   gap[t,:,s]=np.min(ds,axis=0)
 ex=np.maximum(np.maximum(np.asarray(layout['lower'])-q,q-np.asarray(layout['upper'])),0)
 dest.parent.mkdir(exist_ok=True)
 np.savez_compressed(dest,q=q,a=a,C=C,box=box,boxrot=boxrot,boxpose=bp,palm=palm,tips=tips,finger_min=finger_min,gap=gap,ex=ex)
 m=dict(run=run.name,episode=ep,n=n,names=names,groups=layout['groups'],source=str(p.relative_to(PROJECT)),source_sha256=sha(p),sample=sample,object_order=ORDER,radii_m=RADII.tolist(),offsets=offsets,limitations=['20Hz pre-action signals; object truth offline only','AABB proximity is a lower bound; not native contact','camera exposure timestamps missing','radii are approximate; soccer collision mesh anisotropy unresolved'])
 write(meta,m);return np.load(dest),m



import io
from PIL import Image
from b2d.control import Obs
CAMS=["cam_overhead","cam_stereo_left","cam_stereo_right","cam_wrist_left","cam_wrist_right"]

def load_current(run,episode,tick,recording,expected_q=None):
    path=run/'audit/observations'/f'{episode}_{tick+1}.npz'
    if path.exists():
        raw=np.load(path);q=raw['q'];rgb={k:raw[k] for k in CAMS};kind='exact_saved_policy_packet'
    else:
        q=recording['robot/qpos'][tick]
        rgb={k:np.asarray(Image.open(io.BytesIO(np.asarray(recording[f'cameras/{k}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for k in CAMS}
        kind='same_tick_recorded_JPEG_not_bit_exact_RGB'
    reference=recording['robot/qpos'][tick] if expected_q is None else np.asarray(expected_q)
    error=float(np.max(abs(np.asarray(q)-reference)))
    if error>1e-6:raise ValueError(f'Input/recorded q mismatch at {tick}: {error}')
    return Obs(q=np.asarray(q).copy(),rgb=rgb,instruction=''),dict(input_tick=tick,recorded_frame=tick,q_reconstruction_error_rad=error,input_kind=kind,truth_label_frame=tick)
