"""Offline test of current wrist reacquisition at a stale aligned target.

This is a diagnostic, not a selected or deployed controller. Prior model center
is a correspondence hypothesis, never a current object pose measurement.
"""
import io,sys
from PIL import Image
import h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,CANDIDATES
from .yaw_static_model_probe import nearest


def probe(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];directory=CANDIDATES/c['option'];sys.path.insert(0,str(directory))
 from robot import Robot
 from golf_vision import circles
 from golf_memory import SphereMemory
 from vision import world
 robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf');geometry=Geometry();cal=read(directory/'calibration.json');names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];hist=SphereMemory()
 ev=events(run,c['episodes'][0]);commands=[e for e in ev if e['skill_event']=='choice27_independent_command' and e['phase']=='align'];source=next((run/'recordings').rglob('*.hdf5'));rows=[]
 with h5py.File(source) as f:
  for e in commands:
   tick=e['tick'];qv=f['robot/qpos'][tick];q=dict(zip(names,map(float,qv)));old=np.asarray(e['sphere_m']);P=robot.pose(q);gap=float(np.linalg.norm(P[:3,3]-np.asarray(e['goal_m'])));candidates=[];rejected={}
   if gap<.01 and e['observation_age_ticks']>10:
    for side,link in [('right','wrist_3_link'),('left','L_arm_wrist_3_link')]:
     rgb=np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/cam_wrist_{side}/rgb'][tick],np.uint8).tobytes())).convert('RGB'));cc=cal[side];T=robot.pose(q,link)@np.asarray(cc['mount'])
     for pix,ray,alpha,fill in circles(rgb,np.asarray(cc['K']),np.asarray(cc['dist'])):
      if not .015<alpha<.9:continue
      C=T[:3,3]+T[:3,:3]@ray*.021/np.sin(alpha);innovation=float(np.linalg.norm(C-old));reason=None
      if not -.10<C[2]<.65 or np.linalg.norm(C)>1.1:reason='original_workspace'
      elif innovation>.035:reason='prior_correspondence35mm'
      elif e['support_z_m'] is not None and abs(C[2]-(e['support_z_m']+.021))>.035:reason='supported_height35mm'
      elif nearest(geometry,names,qv,C)['intersects_uncertainty_region']:reason='robot_intersects_proposed_sphere_uncertainty'
      if reason:rejected[reason]=rejected.get(reason,0)+1;continue
      if any(np.linalg.norm(C-np.asarray(x['center']))<.012 for x in candidates):continue
      candidates.append(dict(center=C.tolist(),pixel=pix,radius_m=.021,fill=fill,view=side,innovation_mm=innovation*1000))
    d=hist.update(tick,candidates,old)
   else:d=None;hist.tracks=[]
   rows.append(dict(tick=tick,original_model_age=e['observation_age_ticks'],measured_goal_error_mm=gap*1000,prior_model_m=old.tolist(),proposals=candidates,rejected=rejected,selected=None if d is None else dict(center=d['center'].tolist(),observed_tick=d['observed_tick'],age_ticks=d['age_ticks'],spread_m=d['spread_m'])))
 sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success.state_utils import quat_rotate_vector
 R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75])
 with h5py.File(source) as f:
  for row in rows:
   truth=R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][row['tick']],[-.0065395,-.0304375,.0209435])-T);d=row['selected'];row['offline_native_center_m']=truth.tolist();row['offline_selected_error_mm']=None if d is None else float(np.linalg.norm(np.asarray(d['center'])-truth)*1000)
 result=dict(card=cid,rows=rows,source_sha256=sha(source),scope='Diagnostic on current archived JPEG wrists and measured q.3-observation15mm spread/original memory;35mm inherited correspondence scale;21mm sphere+15mm provisional uncertainty must not intersect nominal robot. Neither35nor15mm is a guarantee. Native labels evaluated only afterwards. No controller or physics changed.')
 write(SP/f'{cid}_wrist_reobserve_probe.json',result);valid=[r for r in rows if r['selected'] is not None];print(cid,'aligned_stale',sum(r['original_model_age']>10 and r['measured_goal_error_mm']<10 for r in rows),'selected',len(valid),'first',valid[:1],'max_error',max((r['offline_selected_error_mm'] for r in valid),default=None),flush=True)


if __name__=='__main__':probe(sys.argv[1])
