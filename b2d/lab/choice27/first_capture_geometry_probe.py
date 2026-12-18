"""Isolated offline geometry of the first ping-pong closure and trial lift."""
import sys
import fcl,h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,CANDIDATES


def probe(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep);ds={e['tick']:e for e in ev if e['skill_event']=='decision'};trans=[e for e in ev if e['skill_event']=='transition'];close=next(e['tick'] for e in trans if e['next_mode']=='close');lift=next(e['tick'] for e in trans if e['next_mode']=='test_lift' and e['tick']>close);end=next(e['tick'] for e in trans if e['tick']>lift);names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names'];prior=read(CANDIDATES/c['option']/'prior.json');radius=float(prior['physical_radius_prior_m']);geometry=Geometry();source=next((run/'recordings').rglob('*.hdf5'));rows=[]
 sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success.state_utils import quat_rotate_vector
 R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75])
 with h5py.File(source) as f:
  centers=np.array([R.T@(quat_rotate_vector(f['objects/obj_144_table_tennis_5/pose_world'][t],[0,.0466254,0])-T) for t in range(close,end+1)])
  for t in sorted(set([close-1,close,close+10,lift-1,lift,lift+10,end-1])):
   C=R.T@(quat_rotate_vector(f['objects/obj_144_table_tennis_5/pose_world'][t],[0,.0466254,0])-T);q=f['robot/qpos'][t];target=f['action/commanded'][t];observed=ds[t].get('center');states={}
   for kind,values in [('measured',q),('issued',target)]:
    poses=geometry.poses(dict(zip(names,map(float,values))));palm=poses['right_palm_link'];ball=fcl.CollisionObject(fcl.Sphere(radius),fcl.Transform(np.eye(3),C));fingers=[]
    for finger in range(1,6):
     gaps=[]
     for link,model in zip(geometry.names,geometry.models):
      if not link.startswith(f'right_finger{finger}_'):continue
      tf=poses[link];body=fcl.CollisionObject(model,fcl.Transform(tf[:3,:3],tf[:3,3]));r=fcl.CollisionResult();fcl.collide(body,ball,fcl.CollisionRequest(),r);gap=0 if r.is_collision else max(0,float(fcl.distance(body,ball,fcl.DistanceRequest(),fcl.DistanceResult())));gaps.append((gap,link,bool(r.is_collision)))
     x=min(gaps);fingers.append(dict(finger=finger,gap_mm=x[0]*1000,link=x[1],model_intersection=x[2]))
    states[kind]=dict(palm_m=palm[:3,3].tolist(),actual_ball_palm_local_m=(palm[:3,:3].T@(C-palm[:3,3])).tolist(),fingers=fingers)
   rows.append(dict(tick=t,phase=ds[t]['mode'],native_center_m=C.tolist(),observed_center_m=observed,observation_error_mm=None if observed is None else float(np.linalg.norm(np.asarray(observed)-C)*1000),states=states,max_following_rad=float(np.max(abs(target-q)))))
 result=dict(card=cid,close=close,lift=lift,exit_tick=end,radius_m=radius,native_peak_rise_from_close_mm=float((centers[:,2]-centers[0,2]).max()*1000),native_final_rise_from_close_mm=float((centers[-1,2]-centers[0,2])*1000),rows=rows,source_sha256=sha(source),scope='Offline native center with original root offset; nominal robot triangles and radius prior are not native contact force. No privileged information goes to policy.')
 write(SP/f'{cid}_first_capture_geometry_probe.json',result);print(cid,close,lift,end,'rise_mm',result['native_peak_rise_from_close_mm'],flush=True)
 for row in rows:print(row['tick'],'obs_error',row['observation_error_mm'],'measured_gaps',[r['gap_mm'] for r in row['states']['measured']['fingers']],flush=True)


if __name__=='__main__':
 for cid in sys.argv[1:]:probe(cid)
