"""Visual sphere enclosure, using RGB, q and nominal wrist-camera geometry.
The 20 mm radius is a declared standard table-tennis prior with +/-25% error,
not read from an object model. The official ACT remains the arm/phase prior.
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
  super().reset();self.sphere_local=None;self.lost=100;self.correction=None;self.active_count=0
 def detect(self,image):
  hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);mask=cv2.inRange(hsv,np.array([4,135,100]),np.array([32,255,255]));mask[:70]=0;mask[450:]=0
  contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);out=[]
  for c in contours:
   area=cv2.contourArea(c)
   if not 100<area<14000:continue
   (x,y),r=cv2.minEnclosingCircle(c);fill=area/(np.pi*r*r)
   if not(130<x<500 and 100<y<440 and 7<r<65 and fill>.6):continue
   pix=np.array([[x,y],[x-r,y],[x+r,y],[x,y-r],[x,y+r]],float)
   rays=cv2.fisheye.undistortPoints(pix.reshape(1,-1,2),self.K,self.dist).reshape(-1,2);rays=np.c_[rays,np.ones(5)];rays/=np.linalg.norm(rays,axis=1)[:,None]
   angles=np.arccos(np.maximum(-1.,np.minimum(1.,rays[1:]@rays[0])));alpha=np.median(angles)
   if .015<alpha<.7:out.append((area*fill,np.array([x,y,r]),rays[0]*(.020/np.sin(alpha)),float(fill)))
  return max(out,key=lambda v:v[0])[1:] if out else None
 def modify(self,obs,reference):
  q=dict(zip(self.layout.names,obs.q));ref=dict(zip(self.layout.names,reference));palm=self.robot.pose(q);d=self.detect(obs.rgb['cam_wrist_right']);target=reference.copy()
  if d is not None:
   pixel,pc,fill=d;T=self.robot.pose(q,'wrist_3_link')@self.mount;center=T[:3,:3]@pc+T[:3,3];self.sphere_local=palm[:3,:3].T@(center-palm[:3,3]);self.lost=0
  else:self.lost+=1
  if self.sphere_local is None or self.lost>8:return target
  center=palm[:3,:3]@self.sphere_local+palm[:3,3]
  tips=np.array([self.robot.pose(q,f'right_finger{i}_tip_link')[:3,3] for i in (1,2,3)])
  dist=np.linalg.norm(tips-center,axis=1);closing=float(np.mean([ref[f'right_finger{i}_joint1'] for i in (2,3,4)]))
  gate=closing>.42 and np.min(dist)<.065 and np.max(dist)<.15
  if not gate:self.correction=None;return target
  self.active_count+=1
  names=[f'right_finger{i}_joint{j}' for i in (1,2,3) for j in (1,3)];ids=[self.layout.names.index(n) for n in names]
  if self.active_count%3==1 or self.correction is None:
   # Distinct radial contact points preserve opposition, instead of collapsing
   # all fingertips onto a single point or copying a memorized grasp posture.
   directions=tips-center;directions/=np.maximum(1e-6,np.linalg.norm(directions,axis=1))[:,None];goals=center+directions*.024
   seed=reference[ids].astype(float);lo=np.maximum(self.layout.lower[ids]+1e-5,seed-.40);hi=np.minimum(self.layout.upper[ids]-1e-5,seed+.40)
   def error(x):
    trial=ref.copy();trial.update(zip(names,x));now=np.array([self.robot.pose(trial,f'right_finger{i}_tip_link')[:3,3] for i in (1,2,3)])
    return np.r_[(now-goals).ravel(),.012*(x-seed)]
   fit=least_squares(error,seed,bounds=(lo,hi),max_nfev=12,ftol=1e-4,xtol=1e-4,gtol=1e-4)
   self.correction=fit.x-seed
   print(json.dumps({'sphere_enclosure':self.t,'rgb_visible':d is not None,'camera_detection':None if d is None else pixel.tolist(),'sphere_palm_m':self.sphere_local.tolist(),'tip_distance_m':dist.tolist(),'radius_prior_m':.020,'radius_uncertainty_m':.005,'before_error_m':float(np.linalg.norm(error(seed)[:9])),'after_error_m':float(np.linalg.norm(error(fit.x)[:9])),'delta_rad':self.correction.tolist(),'before_action':True}),flush=True)
  proposed=reference[ids]+self.correction
  fit=lsq_linear(np.eye(len(ids)),proposed,bounds=(self.layout.lower[ids]+1e-5,self.layout.upper[ids]-1e-5),method='bvls')
  if not fit.success:raise ValueError('Contact target bounds failed')
  target[ids]=fit.x
  return target
 def act(self,obs):
  raw=super().act(obs)[0]
  if not np.isfinite(raw).all():raise ValueError('Nonfinite ACT proposal')
  if self.t==1:return self.last_target[None,:].copy()
  bad=np.flatnonzero((raw<self.layout.lower)|(raw>self.layout.upper))
  if len(bad):
   fit=lsq_linear(np.eye(len(raw)),raw,bounds=(self.layout.lower.astype(float)+1e-5,self.layout.upper.astype(float)-1e-5),method='bvls')
   if not fit.success:raise ValueError('ACT bound solve failed')
   raw=fit.x.astype(np.float32);print(json.dumps({'bounded_reference':self.t,'joints':[self.layout.names[i] for i in bad]}),flush=True)
  return self.layout.pack(self.layout.unpack(self.modify(obs,raw)))[None,:]
