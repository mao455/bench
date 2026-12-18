"""Offline physical signals. Privileged object poses never enter a controller."""
from pathlib import Path
import sys,json
import h5py,numpy as np,yaml
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,sha,lines
from b2d.lab.reach27.geometry import Geometry,events
SP=LAB/'studies/attempt27'
BR=np.array([[0.,-1,0],[1,0,0],[0,0,1]])
BT=np.array([.5,-.43,.75])
ORDER=['obj_144_table_tennis_5','obj_058_golf_ball_4','obj_053_mini_soccer_ball_2','obj_056_tennis_ball_3']
RADII=np.array([.047105,.02136,.076834,.033515])
# Radii are nominal screening scales, not measured PhysX contact shapes.

def card_source(cid,study='choice27'):
 c=read(LAB/'studies'/study/'cards'/f'{cid}.json');return c,LAB/'runs'/c['run_id']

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

def detailed(cid,study='choice27'):
 c,r=card_source(cid,study);x,m=extract(r,c['episodes'][0]);ev=events(r,c['episodes'][0]);trace=lines(r/'audit/action_trace.jsonl');names=m['names'];layout=read(r/f'audit/layout_episode_{m["episode"]:06d}.json')
 q60=np.array([t['qpos_post_step'] for t in trace]);a60=np.array([t['full_target'] for t in trace]);ex=np.maximum(np.maximum(np.array(layout['lower'])-q60,q60-np.array(layout['upper'])),0);joints=[]
 for j,name in enumerate(names):
  spans=blocks(ex[:,j]>.005)
  if spans:
   k=int(ex[:,j].argmax());joints.append(dict(joint=name,peak_step=k,peak_tick=k//3,next_observed_frame=k//3+1,peak_excess=float(ex[k,j]),q=float(q60[k,j]),command=float(a60[k,j]),lower=layout['lower'][j],upper=layout['upper'][j],over005_spans=spans,total_seconds=sum(b-a for a,b in spans)/60))
 camera=lines(r/'audit/camera_trace.jsonl');align=float(np.max(np.abs(x['q'][1:]-q60[2:3*(len(x['q'])-1):3])))
 selected=[e for e in ev if e['skill_event'] in ['transition','route_selected','prepare_ACT_handoff','bridge_measured_arrival','choice27_preshape_trigger','choice27_preshape_release','choice27_preshape_finished','ACT_choice_revoked']]
 out=dict(card=cid,run=r.name,episode=m['episode'],n=m['n'],alignment_max_rad=align,frame_t_is_pre_action_q='physics poststep 3*t-1 for t>0; command[t] applies physics 3*t..3*t+2',camera_timestamp_available=any(v.get('timestamp') not in (None,'None') for e in camera for v in e['source_frames'].values()),joints=joints,events=selected)
 write(SP/f'{cid}_alignment_joints.json',out)
 rows=[]
 for t in range(0,m['n'],10):
  rows.append(dict(tick=t,objects=x['C'][t].tolist(),palm=x['palm'][t,:,:3,3].tolist(),gap_mm=(x['gap'][t]*1000).tolist(),box=x['box'][t].tolist()))
 write(SP/f'{cid}_motion_10tick.json',rows)
 print(cid,'n',m['n'],'alignment',align,'joints',[(j['joint'],j['peak_step'],round(j['peak_excess'],4)) for j in joints])
 if cid=='C035':
  for t in [400,421,438,489,500,540,550,557,568,580,600,620,640,660,678,684,700,720,760,800,840,880,920,960]:
   print(t,'sphereGap',np.round(x['gap'][t,2]*1000,1).tolist(),'golfGap',np.round(x['gap'][t,1]*1000,1).tolist(),'soccerXYZ',np.round(x['C'][t,2]*1000,1).tolist(),'fingerZ',np.round(x['finger_min'][t,:,2]*1000,1).tolist())
 return out

if __name__=='__main__':
 for cid in sys.argv[1:]:detailed(cid)
