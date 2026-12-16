"""Nominal eye-in-hand geometry replaces poorly excited image-Jacobian fitting.
Only RGB, measured q, own commands, nominal wrist calibration and URDF are used.
Object depth is a declared hand-depth approximation, not a true-depth input.
"""
from pathlib import Path
import json,cv2,yaml,numpy as np
from scipy.optimize import least_squares,lsq_linear
from scipy.spatial.transform import Rotation
from b2d.lab.act_adapter import OfficialACT
from robot import Robot
class Policy(OfficialACT):
 def __init__(self,layout=None):
  super().__init__(layout)
  self.robot=Robot(Path.cwd().parent/'dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf')
  cfg=yaml.safe_load((Path.cwd()/'configs/collect/default.yaml').read_text());cam=next(x for x in cfg['camera_list'] if x['id']=='cam_wrist_left');mount=cfg['robot_wrist_camera_profiles']['multi_ur5_wuji_with_flange']['cam_wrist_left']
  self.mount=np.eye(4);self.mount[:3,:3]=Rotation.from_euler('xyz',mount['offset_rpy']).as_matrix();self.mount[:3,3]=mount['offset_xyz'];self.K=np.array(cam['fisheye_camera_matrix']);self.dist=np.array(cam['fisheye_distortion_coefficients'])
 def reset(self):
  super().reset();self.center=None;self.offset=np.zeros(2);self.missing=0;self.decisions=0;self.ready=0
 def project(self,pc):
  return cv2.fisheye.projectPoints(np.asarray(pc,float).reshape(1,-1,3),np.zeros(3),np.zeros(3),self.K,self.dist)[0].reshape(-1,2)
 def geometry_step(self,obs,reference):
  detection=self.detect(obs.rgb['cam_wrist_left']);qd=dict(zip(self.layout.names,obs.q));ref=dict(zip(self.layout.names,reference));target=reference.astype(float).copy();arm=self.layout.groups['left_arm'];ids=[self.layout.names.index(n) for n in arm]
  if detection is not None:
   center,radius=detection;self.center=center.copy();self.missing=0
   T=self.robot.pose(qd,'L_arm_wrist_3_link')@self.mount
   # The desired visual aperture comes from the current hand, including thumb.
   tips=np.array([self.robot.pose(qd,f'left_finger{i}_tip_link')[:3,3] for i in (1,2,3)])
   aperture=.5*tips[0]+.25*(tips[1]+tips[2]);pc=(aperture-T[:3,3])@T[:3,:3];goal=self.project(pc)[0]
   ray=cv2.fisheye.undistortPoints(center.reshape(1,1,2),self.K,self.dist)[0,0];depth=float(pc[2])
   close=np.mean([reference[self.layout.names.index(f'left_finger{i}_joint1')] for i in (2,3,4,5)])
   gate=.06<depth<.35 and 16<radius<55 and 15<np.linalg.norm(goal-center)<110 and close>.45
   self.ready=self.ready+1 if gate else 0
   if self.ready>=3:
    virtual=np.r_[ray,1.]*depth;J=np.zeros((2,2));eps=1e-4
    for k in range(2):
     d=np.zeros(3);d[k]=eps;J[:,k]=(self.project(virtual-d@T[:3,:3])[0]-center)/eps
    error=goal-center;delta=np.linalg.lstsq(J,error*.15,rcond=None)[0];delta*=min(1.,.003/(np.linalg.norm(delta)+1e-12))
    fit=lsq_linear(np.eye(2),self.offset+delta,bounds=(-np.ones(2)*.08,np.ones(2)*.08),method='bvls')
    if not fit.success:raise ValueError('Visual offset bound solve failed')
    self.offset=fit.x
    if self.decisions%5==0:print(json.dumps({'nominal_servo':self.decisions,'center':center.tolist(),'goal':goal.tolist(),'error_px':float(np.linalg.norm(error)),'depth_approx_m':depth,'offset_xy_m':self.offset.tolist(),'delta_xy_m':delta.tolist(),'calibration_uncertainty_px':10,'prediction':'reduce current visual aperture error within10decisions','before_action':True}),flush=True)
   else:self.offset*=.90
  else:
   self.ready=0;self.missing+=1
   if self.missing>=5:self.center=None;self.offset*=.97
  if np.linalg.norm(self.offset)>1e-5:
   desired=self.robot.pose(ref,'left_palm_link');desired[:2,3]+=self.offset;seed=reference[ids].astype(float)
   def err(x):
    q=ref.copy();q.update(zip(arm,x));T=self.robot.pose(q,'left_palm_link')
    return np.r_[T[:3,3]-desired[:3,3],.12*Rotation.from_matrix(desired[:3,:3].T@T[:3,:3]).as_rotvec(),.003*(x-seed)]
   fit=least_squares(err,seed,bounds=(self.layout.lower[ids]+1e-5,self.layout.upper[ids]-1e-5),max_nfev=12,ftol=1e-5,xtol=1e-5,gtol=1e-5);target[ids]=fit.x
  return target
 def act(self,obs):
  raw=super().act(obs)[0];self.decisions+=1
  if not np.isfinite(raw).all():raise ValueError('Nonfinite ACT reference')
  if self.decisions==1:return self.last_target[None,:].copy()
  reference=raw.copy();bad=np.flatnonzero((raw<self.layout.lower)|(raw>self.layout.upper))
  if len(bad):
   fit=lsq_linear(np.eye(len(raw)),raw,bounds=(self.layout.lower.astype(float)+1e-5,self.layout.upper.astype(float)-1e-5),method='bvls',tol=1e-10)
   if not fit.success:raise ValueError('Reference bounds solve failed')
   reference=fit.x.astype(np.float32);print(json.dumps({'bounded_reference':self.decisions,'joints':[self.layout.names[i] for i in bad],'max_correction_rad':float(np.max(np.abs(reference-raw)))}),flush=True)
  return self.layout.pack(self.layout.unpack(self.geometry_step(obs,reference)))[None,:]
 def detect(self,image):
  hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);mask=cv2.inRange(hsv,np.array([32,80,65]),np.array([85,255,255]));mask[:100]=0;mask[430:]=0
  n,labels,stats,centers=cv2.connectedComponentsWithStats(mask);candidates=[]
  for row,center in zip(stats[1:],centers[1:]):
   area=int(row[4]);radius=np.sqrt(area/np.pi)
   if not(180<area<16000 and 150<center[0]<450 and .4<row[2]/max(1,row[3])<2.2):continue
   score=area if self.center is None else -np.linalg.norm(center-self.center)
   if self.center is None or np.linalg.norm(center-self.center)<70:candidates.append((score,center.copy(),float(radius)))
  return max(candidates,key=lambda x:x[0])[1:] if candidates else None
