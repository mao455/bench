"""RGB-only two-wrist triangulation and finger contact optimization.
Sphere scale is inferred from multiview RGB; no fixed object size or truth.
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
  self.calibration={}
  for side,link in [('left','L_arm_wrist_3_link'),('right','wrist_3_link')]:
   c=next(v for v in cfg['camera_list'] if v['id']=='cam_wrist_'+side);m=cfg['robot_wrist_camera_profiles']['multi_ur5_wuji_with_flange']['cam_wrist_'+side];M=np.eye(4);M[:3,:3]=Rotation.from_euler('xyz',m['offset_rpy']).as_matrix();M[:3,3]=m['offset_xyz'];self.calibration[side]=(link,M,np.array(c['fisheye_camera_matrix']),np.array(c['fisheye_distortion_coefficients']))
 def reset(self):
  super().reset();self.assoc_center=None;self.assoc_radius=None;self.assoc_missed=0;self.scale_history=[];self.mono_uncertainty=None;self.sphere_local=None;self.lost=100;self.correction=None;self.active_count=0;self.radius=None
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
 def locate(self,obs,q):
  dets=[]
  for side in ('right','left'):
   link,M,self.K,self.dist=self.calibration[side];d=self.detect(obs.rgb['cam_wrist_'+side])
   if d is None:return None
   uv,pc,fill=d;T=self.robot.pose(q,link)@M;ray=T[:3,:3]@(pc/np.linalg.norm(pc));alpha=np.arcsin(.02/np.linalg.norm(pc));dets.append((T[:3,3],ray,alpha,uv))
  o1,d1,a1,p1=dets[0];o2,d2,a2,p2=dets[1];parallax=float(np.linalg.norm(np.cross(d1,d2)))
  if parallax<.1:return None
  z=np.linalg.lstsq(np.c_[d1,-d2],o2-o1,rcond=None)[0];c1=o1+z[0]*d1;c2=o2+z[1]*d2;gap=float(np.linalg.norm(c1-c2));center=(c1+c2)/2
  if min(z)<.03 or gap>.025:return None
  radii=np.array([z[0]*np.sin(a1),z[1]*np.sin(a2)]);radius=float(np.mean(radii));uncertainty=float(np.abs(radii[0]-radii[1])/2+gap/2)
  if not(.008<radius<.09 and uncertainty<.025):return None
  return center,radius,p1,gap,uncertainty
 def modify(self,obs,reference):
  q=dict(zip(self.layout.names,obs.q));ref=dict(zip(self.layout.names,reference));palm=self.robot.pose(q);d=self.locate(obs,q);target=reference.copy()
  if d is not None:
   center,self.radius,pixel,gap,uncertainty=d;self.sphere_local=palm[:3,:3].T@(center-palm[:3,3]);self.lost=0
  else:self.lost+=1
  if self.sphere_local is None or self.lost>8:return target
  center=palm[:3,:3]@self.sphere_local+palm[:3,3]
  tips=np.array([self.robot.pose(q,f'right_finger{i}_tip_link')[:3,3] for i in (1,2,3)])
  dist=np.linalg.norm(tips-center,axis=1);closing=float(np.mean([ref[f'right_finger{i}_joint1'] for i in (2,3,4)]))
  gate=closing>.42 and np.min(dist)<self.radius+.045 and np.max(dist)<self.radius+.12
  if not gate:self.correction=None;return target
  self.active_count+=1
  names=[f'right_finger{i}_joint{j}' for i in (1,2,3) for j in (1,3)];ids=[self.layout.names.index(n) for n in names]
  if self.active_count%3==1 or self.correction is None:
   # Distinct radial contact points preserve opposition, instead of collapsing
   # all fingertips onto a single point or copying a memorized grasp posture.
   directions=tips-center;directions/=np.maximum(1e-6,np.linalg.norm(directions,axis=1))[:,None];goals=center+directions*(self.radius+.004)
   seed=reference[ids].astype(float);lo=np.maximum(self.layout.lower[ids]+1e-5,seed-.40);hi=np.minimum(self.layout.upper[ids]-1e-5,seed+.40)
   def error(x):
    trial=ref.copy();trial.update(zip(names,x));now=np.array([self.robot.pose(trial,f'right_finger{i}_tip_link')[:3,3] for i in (1,2,3)])
    return np.r_[(now-goals).ravel(),.012*(x-seed)]
   fit=least_squares(error,seed,bounds=(lo,hi),max_nfev=12,ftol=1e-4,xtol=1e-4,gtol=1e-4)
   self.correction=fit.x-seed
   print(json.dumps({'sphere_enclosure':self.t,'rgb_visible':d is not None,'camera_detection':None if d is None else pixel.tolist(),'sphere_palm_m':self.sphere_local.tolist(),'tip_distance_m':dist.tolist(),'estimated_radius_m':self.radius,'ray_gap_m':None if d is None else gap,'radius_uncertainty_m':None if d is None else uncertainty,'before_error_m':float(np.linalg.norm(error(seed)[:9])),'after_error_m':float(np.linalg.norm(error(fit.x)[:9])),'delta_rad':self.correction.tolist(),'before_action':True}),flush=True)
  proposed=reference[ids]+self.correction
  fit=lsq_linear(np.eye(len(ids)),proposed,bounds=(self.layout.lower[ids]+1e-5,self.layout.upper[ids]-1e-5),method='bvls')
  if not fit.success:raise ValueError('Contact target bounds failed')
  target[ids]=fit.x
  return target
 def act(self,obs):
  raw=super().act(obs)[0];self.raw_proposal=raw.copy()
  if not np.isfinite(raw).all():raise ValueError('Nonfinite ACT proposal')
  if self.t==1:return self.last_target[None,:].copy()
  bad=np.flatnonzero((raw<self.layout.lower)|(raw>self.layout.upper))
  if len(bad):
   fit=lsq_linear(np.eye(len(raw)),raw,bounds=(self.layout.lower.astype(float)+1e-5,self.layout.upper.astype(float)-1e-5),method='bvls')
   if not fit.success:raise ValueError('ACT bound solve failed')
   raw=fit.x.astype(np.float32);print(json.dumps({'bounded_reference':self.t,'joints':[self.layout.names[i] for i in bad]}),flush=True)
  return self.layout.pack(self.layout.unpack(self.modify(obs,raw)))[None,:]

 def detections(self,image,K,dist):
  hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);mask=cv2.inRange(hsv,np.array([4,135,100]),np.array([32,255,255]));contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);out=[]
  for c in contours:
   area=cv2.contourArea(c)
   if not 80<area<16000:continue
   (x,y),r=cv2.minEnclosingCircle(c);fill=area/(np.pi*r*r)
   if not(6<r<72 and fill>.55):continue
   pix=np.array([[x,y],[x-r,y],[x+r,y],[x,y-r],[x,y+r]],float);rays=cv2.fisheye.undistortPoints(pix.reshape(1,-1,2),K,dist).reshape(-1,2);rays=np.c_[rays,np.ones(5)];rays/=np.linalg.norm(rays,axis=1)[:,None];alpha=float(np.median(np.arccos(np.maximum(-1.,np.minimum(1.,rays[1:]@rays[0])))))
   if .015<alpha<.7:out.append((area*fill,np.array([x,y,r]),rays[0],alpha,float(fill)))
  return sorted(out,key=lambda v:-v[0])[:8]
 def locate(self,obs,q):
  views=[]
  for side in ('right','left'):
   link,M,K,dist=self.calibration[side];T=self.robot.pose(q,link)@M;vv=[]
   for area,pix,ray,alpha,fill in self.detections(obs.rgb['cam_wrist_'+side],K,dist):vv.append((T[:3,3],T[:3,:3]@ray,alpha,pix,fill))
   views.append(vv)
  candidates=[]
  for o1,d1,a1,p1,f1 in views[0]:
   for o2,d2,a2,p2,f2 in views[1]:
    if np.linalg.norm(np.cross(d1,d2))<.1:continue
    z=np.linalg.lstsq(np.c_[d1,-d2],o2-o1,rcond=None)[0];c1=o1+z[0]*d1;c2=o2+z[1]*d2;gap=float(np.linalg.norm(c1-c2));center=(c1+c2)/2
    if min(z)<.03 or gap>.025:continue
    radii=np.array([z[0]*np.sin(a1),z[1]*np.sin(a2)]);radius=float(np.mean(radii));u=float(abs(radii[0]-radii[1])/2+gap/2)
    if not(.008<radius<.09 and u<.025):continue
    motion=0. if self.assoc_center is None else float(np.linalg.norm(center-self.assoc_center));scale=0. if self.assoc_radius is None else abs(radius-self.assoc_radius)
    if self.assoc_center is not None and motion>.08+.01*min(self.assoc_missed,12):continue
    score=gap+abs(radii[0]-radii[1])+.25*motion+.5*scale-.003*(f1+f2)
    candidates.append((score,center,radius,p1,gap,u,p2))
  if not candidates:
   self.assoc_missed+=1
   if getattr(self,'mode','common')=='common':return None
   if self.assoc_center is None or len(self.scale_history)<5 or self.assoc_missed>12:return None
   radius=float(np.median(self.scale_history[-12:]));scale_u=float(np.std(self.scale_history[-12:]));mono=[]
   for view in views:
    for origin,ray,alpha,pixel,fill in view:
     if fill<.72:continue
     depth=radius/np.sin(alpha);center=origin+ray*depth
     motion=float(np.linalg.norm(center-self.assoc_center));u=.012+scale_u*depth/max(radius,1e-5)+.003*self.assoc_missed
     if motion<.025+.006*self.assoc_missed and u<.045:mono.append((motion+u,center,pixel,u))
   if not mono:return None
   _,center,pixel,u=min(mono,key=lambda v:v[0]);self.mono_uncertainty=u
   # Fresh RGB angular extent, not palm propagation; no carry truth inferred.
   return center,radius,pixel,0.,u
  best=min(candidates,key=lambda v:v[0]);_,center,radius,pix,gap,u,leftpix=best;self.assoc_center=center.copy();self.assoc_radius=radius;self.assoc_missed=0;self.mono_uncertainty=None;self.scale_history.append(radius);self.scale_history=self.scale_history[-20:]
  if self.t%10==0:print(json.dumps({'multiview_association':self.t,'regions_per_view':[len(v) for v in views],'valid_pairs':len(candidates),'right_pixel':pix.tolist(),'left_pixel':leftpix.tolist(),'ray_gap_m':gap,'radius_m':radius,'before_action':True}),flush=True)
  return center,radius,pix,gap,u
