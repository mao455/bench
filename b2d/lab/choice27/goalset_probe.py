"""Frozen legal online state, fixed versus coupled sphere-goal IK; offline only."""
import sys,os,time
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,lines
from b2d.lab.reach27.geometry import events
from b2d.control import JointLayout
from .state import SP

def main(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));candidate=PROJECT/'research/work/choice27/B/rep1/geometric_capture_v1';sys.path.insert(0,str(candidate));from robot import Robot;from path_geometry import Geometry;from tracking_guard import checked
 robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf');geometry=Geometry(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf');ev=events(run,c['episodes'][0]);commands=[e for e in ev if e['skill_event']=='choice27_independent_command'];end=commands[-1];tick=end['tick'];qrows={e['query']-1:e for e in lines(run/'audit/decisions.jsonl') if e['command']=='get_action_chunk'};q=np.array(qrows[tick]['q']);d=dict(zip(layout.names,q));arm=layout.groups['right_arm'];ai=[layout.names.index(n) for n in arm];seed=q[ai];lo=layout.lower[ai]+1e-5;hi=layout.upper[ai]-1e-5
 entry=dict(zip(layout.names,qrows[commands[0]['tick']]['q']));R=robot.pose(entry)[:3,:3];start=next(e for e in commands if e['phase']=='align');dq=dict(zip(layout.names,qrows[start['tick']]['q']));P=robot.pose(dq);local=P[:3,:3].T@((robot.pose(dq,'right_finger1_tip_link')[:3,3]+robot.pose(dq,'right_finger2_tip_link')[:3,3])/2-P[:3,3]);C=np.array(end['sphere_m']);anchor_goal=C+[0,0,.07];palm_goal=np.array(end['goal_m']);rows=[]
 def pose(x):
  t=d.copy();t.update(zip(arm,x));return robot.pose(t)
 for mode in ['fixed_orientation','coupled_sphere_goal']:
  def residual(x):
   T=pose(x);pos=T[:3,3]-palm_goal if mode=='fixed_orientation' else T[:3,3]+T[:3,:3]@local-anchor_goal
   weight=.15 if mode=='fixed_orientation' else .025
   return np.r_[pos,weight*Rotation.from_matrix(R.T@T[:3,:3]).as_rotvec(),.0001*(x-seed)]
  fits=[]
  for shift in [np.zeros(6),np.array([0,.5,-.7,.2,0,0]),np.array([0,-.5,.7,-.2,0,0])]:
   fit=least_squares(residual,np.clip(seed+shift,lo+1e-6,hi-1e-6),bounds=(lo,hi),max_nfev=100,ftol=1e-10,gtol=1e-10,xtol=1e-10);T=pose(fit.x);target=q.copy();target[ai]=fit.x;valid,bad,samples=checked(geometry,layout.names,q,target);angle=float(np.linalg.norm(Rotation.from_matrix(R.T@T[:3,:3]).as_rotvec()));fits.append(dict(endpoint_error_mm=float(np.linalg.norm(residual(fit.x)[:3])*1000),orientation_change_rad=angle,joints=fit.x.tolist(),max_joint_move_rad=float(np.max(abs(fit.x-seed))),path_nominal_clear=valid,path_pairs=bad,path_samples=samples,goal_kind=mode,objective=float(np.linalg.norm(residual(fit.x)))))
  rows.append(min(fits,key=lambda r:r['objective']))
 out=dict(card=cid,tick=tick,input_channels='original preaction q and logged RGB-derived sphere, existing URDF; no objects truth',measured_arm_q_rad=seed.tolist(),distance_to_limit_rad=np.minimum(seed-lo,hi-seed).tolist(),local_midpoint_m=local.tolist(),sphere_m=C.tolist(),current_goal_error_mm=float(np.linalg.norm(robot.pose(d)[:3,3]-palm_goal)*1000),alternatives=rows,scope='numerical counterfactual only; no physical rescue or successful grasp asserted')
 write(SP/f'{cid}_goalset_probe.json',out);print(out)
if __name__=='__main__':main(sys.argv[1])
