"""Offline opposing-contact model checks on measured/issued states, never online truth."""
import sys
import numpy as np,h5py,fcl
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP

def analyze(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep);G=Geometry();layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names'];cmd={e['tick']:e for e in ev if e['skill_event']=='choice27_independent_command'};phases={r['next']:r['tick'] for r in ev if r['skill_event']=='choice27_capture_transition'};ticks=sorted(set([400]+[t for t in [phases.get('close',400)-1,phases.get('close',400),phases.get('trial_lift',400)-1,phases.get('trial_lift',400),max(cmd)] if t>=400]));path=next((run/'recordings').rglob('*.hdf5'));sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success.state_utils import quat_rotate_vector
 R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75]);rows=[]
 with h5py.File(path) as f:
  for tick in ticks:
   q=f['robot/qpos'][tick];a=f['action/commanded'][tick];P=G.poses(dict(zip(names,map(float,q))));C=R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][tick],[-.0065395,-.0304375,.0209435])-T);obs=cmd.get(tick,{}).get('sphere_m');cases={}
   for state,x in [('measured',q),('issued',a)]:
    poses=G.poses(dict(zip(names,map(float,x))));palm=poses['right_palm_link'];centers={'truth':C}
    if obs is not None:centers['observed']=np.array(obs)
    distances={}
    for kind,center in centers.items():
     ball=fcl.CollisionObject(fcl.Sphere(.021),fcl.Transform(np.eye(3),center));finger=[]
     for finger_id in range(1,6):
      gaps=[]
      for i,link in enumerate(G.names):
       if not link.startswith(f'right_finger{finger_id}_'):continue
       tf=poses[link];obj=fcl.CollisionObject(G.models[i],fcl.Transform(tf[:3,:3],tf[:3,3]));cr=fcl.CollisionResult();fcl.collide(obj,ball,fcl.CollisionRequest(),cr);gap=0. if cr.is_collision else max(0.,float(fcl.distance(obj,ball,fcl.DistanceRequest(),fcl.DistanceResult())));gaps.append((gap,link,bool(cr.is_collision)))
      best=min(gaps);finger.append(dict(finger=finger_id,gap_mm=best[0]*1000,nearest_link=best[1],nominal_intersection=best[2],tip_m=poses[f'right_finger{finger_id}_tip_link'][:3,3].tolist(),tip_center_distance_mm=float(np.linalg.norm(poses[f'right_finger{finger_id}_tip_link'][:3,3]-center)*1000)))
     distances[kind]=finger
    cases[state]=dict(palm_m=palm[:3,3].tolist(),fingers=distances,hand_q_rad={n:float(v) for n,v in zip(names,x) if n.startswith('right_finger')})
   rows.append(dict(tick=tick,phase=cmd.get(tick,{}).get('phase'),truth_center_m=C.tolist(),observed_center_m=obs,cases=cases))
 out=dict(card=cid,source_sha256=sha(path),phases=phases,rows=rows,scope='nominal triangle/sphere proximity using independent truth only offline; no native-force or penetration-cause claim')
 write(SP/f'{cid}_capture_geometry.json',out)
 for r in rows:print(cid,r['tick'],r['phase'],'true_gap_mm',[round(x['gap_mm'],2) for x in r['cases']['measured']['fingers']['truth']],'observed_gap_mm',[round(x['gap_mm'],2) for x in r['cases']['measured']['fingers'].get('observed',[])])
if __name__=='__main__':analyze(sys.argv[1])
