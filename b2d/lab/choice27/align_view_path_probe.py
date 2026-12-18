"""Numerical active-view candidates from legal stale alignment state only."""
import sys
import cv2,h5py,numpy as np
from b2d.control import JointLayout
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from .identity_boundary import robot_mask


def projected_clear(geometry,poses,center):
 R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);W=R@center+[.5,-.43,.75];depth=1.8-W[2];F=640*15/20.955;pixel=np.array([320+F*W[0]/depth,240-F*W[1]/depth]);rad=F*(.021+.015)/depth;yy,xx=np.ogrid[:480,:640];area=(xx-pixel[0])**2+(yy-pixel[1])**2<=rad**2;mask=robot_mask(geometry,poses,(480,640,3));return dict(uncovered_fraction=float(np.mean(mask[area]==0)),pixel=pixel.tolist(),radius_px=float(rad),region_pixels=int(area.sum()))


def probe(cid,outward=False):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];sys.path.insert(0,str(CANDIDATES/c['option']));from robot import Robot;from routes import Routes;from tracking_guard import checked
 r=read(SP/f'{cid}_align_observation_probe.json');first=next((x for x in r['rows'] if x['measured_goal_error_mm']<10 and not x['fresh']),None)
 if first is None:print(cid,'no stale alignment');return
 t=first['tick'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));names=layout.names;ai=[names.index(n) for n in layout.groups['right_arm']];urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf);g=routes.geometry;source=next((run/'recordings').rglob('*.hdf5'))
 with h5py.File(source) as f:qv=f['robot/qpos'][t].astype(float);last=f['action/commanded'][t-1].astype(float)
 q=dict(zip(names,qv));P=robot.pose(q);C=np.asarray(first['sphere_m']);before=projected_clear(g,g.poses(q),C);e=next(e for e in events(run,c['episodes'][0]) if e['skill_event']=='choice27_independent_command' and e['tick']==t);rows=[]
 for theta in np.arange(8)*np.pi/4:
  offset=.04*np.array([np.cos(theta),np.sin(theta),0.]);goal=P[:3,3]+offset;target=last.copy();fit=routes.solve(q,layout.groups['right_arm'],qv[ai],goal,P[:3,:3],layout.lower[ai]+1e-5,layout.upper[ai]-1e-5)
  if fit is None:rows.append(dict(offset_m=offset.tolist(),endpoint=False));continue
  target[ai]=fit;valid,bad,samples=checked(g,names,qv,target);poses=g.poses(dict(zip(names,target)));visibility=projected_clear(g,poses,C);steps=max(1,int(np.ceil(np.max(abs(target-qv))/.02)));lowest=100.
  for u in np.linspace(0,1,steps+1):
   poses=g.poses(dict(zip(names,qv+u*(target-qv))));low=min(float((v@poses[n][:3,:3].T+poses[n][:3,3])[:,2].min()) for n,(v,_) in zip(g.names,g.meshes) if n.startswith('right_finger'));lowest=min(lowest,low)
  floor_margin=None if e['support_z_m'] is None else lowest-e['support_z_m'];delta=target[ai]-last[ai];first_target=last.copy();first_target[ai]+=delta*min(1.,.04/max(1e-9,float(abs(delta).max())));tracking=float(np.max(abs(first_target[ai]-qv[ai])));clear=valid and floor_margin is not None and floor_margin>=.005 and tracking<=.08
  rows.append(dict(offset_m=offset.tolist(),endpoint=True,path_valid=bool(valid),blocking_pairs=bad,floor_margin_mm=None if floor_margin is None else floor_margin*1000,initial_tracking_rad=tracking,visibility=visibility,view_gain=visibility['uncovered_fraction']-before['uncovered_fraction'],target=target.tolist(),first_target=first_target.tolist(),nominal_ticks=max(int(np.ceil(abs(target[ai]-last[ai]).max()/.04)),8),original_constraints=bool(clear)))
 away_event=next(e for e in events(run,c['episodes'][0]) if e['skill_event']=='choice27_away_prediction');box=np.asarray(away_event['predictor_inputs']['box_m']);away=C[:2]-box[:2];away/=max(np.linalg.norm(away),1e-9)
 for x in rows:x['outward_progress_mm']=float(np.dot(x['offset_m'][:2],away)*1000)
 valid=[x for x in rows if x.get('original_constraints') and x['view_gain']>0 and (not outward or x['outward_progress_mm']>=0)];chosen=max(valid,key=lambda x:(x['view_gain'],-x['nominal_ticks'])) if valid else None
 result=dict(card=cid,tick=t,outward_constraint=outward,legal_box_m=box.tolist(),before=before,rows=rows,selected=chosen,source_sha256=sha(source),scope='Numerical diagnostic only: same measured q and historical model with21mm sphere/15mm positional region, nominal overhead camera and robot silhouette.40mm is inherited lateral correction range. OriginalM,5mm floor margin,.04rad/.08rad limits. No actual future image, native object state or physics; predicted visibility is not detection or capture.')
 write(SP/f'{cid}_align_view_path_probe{"_outward" if outward else ""}.json',result);print(cid,t,'before',before,'chosen',None if chosen is None else {k:chosen[k] for k in ['offset_m','visibility','view_gain','nominal_ticks','floor_margin_mm','initial_tracking_rad']},flush=True)


if __name__=='__main__':probe(sys.argv[1],len(sys.argv)>2 and sys.argv[2]=='outward')
