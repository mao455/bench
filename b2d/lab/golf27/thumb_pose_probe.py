"""Finite thumb posture search on historical legal commands, not simulation."""
import sys,numpy as np
from scipy.optimize import least_squares
from b2d.lab.core import *
from b2d.lab.reach27.geometry import URDF
from .state import SP

def main():
 path=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';sys.path.insert(0,str(path));from robot import Robot
 robot=Robot(URDF);local=np.array(read(path/'capture_prior.json')['held_center_local_m']);rows=[]
 for cid in ('G005','G007','G010','G013','G015'):
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');names=layout['active_joint_names'];print('layout keys',list(layout)[:12]) if cid=='G005' else None
  lo=np.array(layout['lower']);hi=np.array(layout['upper']);idx=[names.index(f'right_finger1_joint{j}') for j in range(1,5)]
  ls={x['tick']:x for x in lines(run/'audit/attempt27_layers.jsonl')}
  for t in (400,420,440):
   d=ls[t];q=np.array(d['issued']);named=dict(zip(names,q));P=robot.pose(named);C=P[:3,:3]@local+P[:3,3];base=robot.pose(named,'right_finger1_link1')[:3,3] if 'right_finger1_link1' in robot.joints else robot.pose(named,'right_finger1_tip_link')[:3,3];direction=base-C;direction/=np.linalg.norm(direction);goal=C+direction*.021
   def err(x):
    trial=named.copy();trial.update(zip([names[i] for i in idx],x));tip=robot.pose(trial,'right_finger1_tip_link')[:3,3];return np.r_[tip-goal,.001*(x-q[idx])]
   fit=least_squares(err,np.clip(q[idx],lo[idx]+.121,hi[idx]-.121),bounds=(lo[idx]+.12,hi[idx]-.12),max_nfev=60)
   trial=named.copy();trial.update(zip([names[i] for i in idx],fit.x));res=float(np.linalg.norm(robot.pose(trial,'right_finger1_tip_link')[:3,3]-goal));row=dict(card=cid,tick=t,nominal=q[idx].tolist(),planned=fit.x.tolist(),residual_m=res,nominal_tip_local_m=(P[:3,:3].T@(robot.pose(named,'right_finger1_tip_link')[:3,3]-P[:3,3])).tolist(),goal_local_m=(P[:3,:3].T@(goal-P[:3,3])).tolist());rows.append(row);print(row,flush=True)
 write(SP/'thumb_pose_probe.json',dict(rows=rows,simulation_calls=0,scope='current legal command and historical visual cavity prior; no force certification'))
if __name__=='__main__':main()
