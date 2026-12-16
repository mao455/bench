"""Multiple RGB hypotheses + cross-wrist geometric association.
No fixed central image crop and no largest-region-only association. The contact
controller is kept identical to coordinated_contact_v1 to isolate perception.
"""
import cv2,numpy as np,json
from contact import Policy as Contact
class Policy(Contact):
 def reset(self):
  super().reset();self.track_center=None;self.track_radius=None;self.track_missed=0;self.scale_samples=[]
 def detections(self,image,K,dist):
  hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV);mask=cv2.inRange(hsv,np.array([32,80,65]),np.array([85,255,255]));contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);out=[]
  for c in contours:
   area=cv2.contourArea(c)
   if not 80<area<16000:continue
   (x,y),r=cv2.minEnclosingCircle(c);fill=area/(np.pi*r*r)
   if not(6<r<72 and fill>.55):continue
   pix=np.array([[x,y],[x-r,y],[x+r,y],[x,y-r],[x,y+r]],float);rays=cv2.fisheye.undistortPoints(pix.reshape(1,-1,2),K,dist).reshape(-1,2);rays=np.c_[rays,np.ones(5)];rays/=np.linalg.norm(rays,axis=1)[:,None];alpha=float(np.median(np.arccos(np.maximum(-1.,np.minimum(1.,rays[1:]@rays[0])))))
   if .015<alpha<.7:out.append((area*fill,np.array([x,y,r]),rays[0],alpha,float(fill)))
  return sorted(out,key=lambda v:-v[0])[:8]
 def locate_dual(self,obs,q):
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
    motion=0. if self.track_center is None else float(np.linalg.norm(center-self.track_center));scale=0. if self.track_radius is None else abs(radius-self.track_radius)
    if self.track_center is not None and motion>.08+.01*min(self.track_missed,12):continue
    score=gap+abs(radii[0]-radii[1])+.25*motion+.5*scale-.003*(f1+f2)
    candidates.append((score,center,radius,p1,gap,u,p2))
  if not candidates:self.track_missed+=1;return None
  best=min(candidates,key=lambda v:v[0]);_,center,radius,pix,gap,u,leftpix=best;self.track_center=center.copy();self.track_radius=radius;self.track_missed=0
  if self.t%10==0:print(json.dumps({'green_association':self.t,'regions_per_view':[len(v) for v in views],'valid_pairs':len(candidates),'right_pixel':pix.tolist(),'left_pixel':leftpix.tolist(),'ray_gap_m':gap,'radius_m':radius,'before_action':True}),flush=True)
  return center,radius,pix,gap,u

 def locate(self,obs,q):
  dual=self.locate_dual(obs,q)
  if dual is not None:
   if dual[4]<.015:self.scale_samples.append(float(dual[1]));self.scale_samples=self.scale_samples[-24:]
   return dual
  if len(self.scale_samples)<3 or self.track_center is None:return None
  radius=float(np.median(self.scale_samples));radius_u=float(np.percentile(np.abs(np.asarray(self.scale_samples)-radius),90));link,M,K,dist=self.calibration['left'];T=self.robot.pose(q,link)@M;options=[]
  for area,pix,ray,alpha,fill in self.detections(obs.rgb['cam_wrist_left'],K,dist):
   if fill<.7:continue
   depth=radius/np.sin(alpha)
   if not .05<depth<1.2:continue
   center=T[:3,:3]@(ray*depth)+T[:3,3];move=float(np.linalg.norm(center-self.track_center))
   if move>.10+.01*min(self.track_missed,12):continue
   u=.008+depth*radius_u/radius+depth/(float(K[0,0])*max(.03,alpha))
   options.append((move,center,pix,u))
  if not options:return None
  _,center,pix,u=min(options,key=lambda x:x[0]);self.track_center=center.copy();self.track_radius=radius;self.track_missed=0
  if self.t%10==0:print(json.dumps({'green_monocular':self.t,'radius_from_prior_dual_RGB_m':radius,'radius_uncertainty_m':radius_u,'center_uncertainty_m':float(u),'left_pixel':pix.tolist(),'before_action':True}),flush=True)
  return center,radius,pix,None,float(u)
