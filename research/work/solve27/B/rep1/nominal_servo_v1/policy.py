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
  cfg=yaml.safe_load((Path.cwd()/'configs/collect/default.yaml').read_text());cam=next(x for x in cfg['camera_list'] if x['id']=='cam_wrist_right');mount=cfg['robot_wrist_camera_profiles']['multi_ur5_wuji_with_flange']['cam_wrist_right']
  self.mount=np.eye(4);self.mount[:3,:3]=Rotation.from_euler('xyz',mount['offset_rpy']).as_matrix();self.mount[:3,3]=mount['offset_xyz'];self.K=np.array(cam['fisheye_camera_matrix']);self.dist=np.array(cam['fisheye_distortion_coefficients'])
 def reset(self):
  super().reset();self.center=None;self.offset=np.zeros(2);self.missing=0;self.decisions=0
 def project(self,pc):
  return cv2.fisheye.projectPoints(np.asarray(pc,float).reshape(1,-1,3),np.zeros(3),np.zeros(3),self.K,self.dist)[0].reshape(-1,2)
 def geometry_step(self,obs,reference):
  detection=self.detect(obs.rgb['cam_wrist_right']);qd=dict(zip(self.layout.names,obs.q));ref=dict(zip(self.layout.names,reference));target=reference.astype(float).copy();arm=self.layout.groups['right_arm'];ids=[self.layout.names.index(n) for n in arm]
  if detection is not None:
   center,radius=detection;self.center=center.copy();self.missing=0
   T=self.robot.pose(qd,'wrist_3_link')@self.mount
   # The desired visual aperture comes from the current hand, including thumb.
   tips=np.array([self.robot.pose(qd,f'right_finger{i}_tip_link')[:3,3] for i in (1,2,3)])
   aperture=.5*tips[0]+.25*(tips[1]+tips[2]);pc=(aperture-T[:3,3])@T[:3,:3];goal=self.project(pc)[0]
   ray=cv2.fisheye.undistortPoints(center.reshape(1,1,2),self.K,self.dist)[0,0];depth=float(pc[2])
   if .06<depth<.35 and 16<radius<55 and np.linalg.norm(goal-center)>15:
    virtual=np.r_[ray,1.]*depth;J=np.zeros((2,2));eps=1e-4
    for k in range(2):
     d=np.zeros(3);d[k]=eps;J[:,k]=(self.project(virtual-d@T[:3,:3])[0]-center)/eps
    error=goal-center;delta=np.linalg.lstsq(J,error*.15,rcond=None)[0];delta*=min(1.,.003/(np.linalg.norm(delta)+1e-12))
    fit=lsq_linear(np.eye(2),self.offset+delta,bounds=(-np.ones(2)*.08,np.ones(2)*.08),method='bvls')
    if not fit.success:raise ValueError('Visual offset bound solve failed')
    self.offset=fit.x
    if self.decisions%5==0:print(json.dumps({'nominal_servo':self.decisions,'center':center.tolist(),'goal':goal.tolist(),'error_px':float(np.linalg.norm(error)),'depth_approx_m':depth,'offset_xy_m':self.offset.tolist(),'delta_xy_m':delta.tolist(),'calibration_uncertainty_px':10,'prediction':'reduce current visual aperture error within10decisions','before_action':True}),flush=True)
  else:
   self.missing+=1
   if self.missing>=5:self.center=None;self.offset*=.97
  if np.linalg.norm(self.offset)>1e-5:
   desired=self.robot.pose(ref);desired[:2,3]+=self.offset;seed=reference[ids].astype(float)
   def err(x):
    q=ref.copy();q.update(zip(arm,x));T=self.robot.pose(q)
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
  hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV)
  # Orange target near the grasp region vetoes this pale-target correction.
  orange=cv2.inRange(hsv,np.array([8,125,90]),np.array([38,255,255]))
  if np.count_nonzero(orange[160:420,180:430])>1300:return None
  gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);circles=cv2.HoughCircles(cv2.GaussianBlur(gray,(7,7),1.2),cv2.HOUGH_GRADIENT,1.2,45,param1=90,param2=24,minRadius=12,maxRadius=60)
  candidates=[]
  if circles is not None:
   for x,y,r in circles[0]:
    if not(160<x<460 and 200<y<430):continue
    crop=hsv[int(y-r*.4):int(y+r*.4),int(x-r*.4):int(x+r*.4)]
    if not crop.size or np.median(crop[:,:,1])>=90 or np.median(crop[:,:,2])<=60:continue
    c=np.array([x,y],float);score=y if self.center is None else -np.linalg.norm(c-self.center)
    if self.center is None or np.linalg.norm(c-self.center)<70:candidates.append((score,c,float(r)))
  return max(candidates,key=lambda x:x[0])[1:] if candidates else None
