"""RGB table homographies distinguish raised spheres from flat circle textures.

Plane correspondences and robot registration replace the nominal overhead
extrinsics. A known radius is used only in the precontact support model.
"""
import cv2,numpy as np
from calibrated_sphere import Observer as SurfaceObserver
from registration_transform import effective_translation
from stereo_circle import circles as luminance_circles
from chromatic_circles import circles as chromatic_circles
from stereo_surface import ORIGIN,ROT,F as LEFT_F
from vision import F as TOP_F
from vision import BASE_R,BASE_T,base
from b2d.lab.attempt27.support_consensus import register_consensus

def project(H,pixel):
 v=H@np.r_[pixel[:2],1.];return v[:2]/v[2]

def center(H,pixel,camera,z,radius):
 foot=project(H,pixel);scale=1-radius/(camera[2]-z);return np.r_[camera[:2]+scale*(foot-camera[:2]),z+radius]

class Observer(SurfaceObserver):
 def __init__(self,chromatic=True,warped=True):super().__init__();self.sift=cv2.SIFT_create(nfeatures=1600);self.chromatic=chromatic;self.warped=warped
 def observe(self,obs,geometry,names,tick,radius=.021):
  top=obs.rgb['cam_overhead'];left=obs.rgb['cam_stereo_left'];self.surface.detect(left,obs.rgb['cam_stereo_right']);surf=self.surface.last_surface
  if surf is None:return [],dict(domain='unknown',reason='no_stereo_plane')
  cal=register_consensus(geometry,names,obs.q,surf,BASE_R,BASE_T,ORIGIN)
  if not cal.get('available'):return [],dict(domain='unknown',reason='registration_not_admitted',calibration=cal)
  world,valid,height,hsv,plane=surf;R=np.array(cal['pooled']['rotation']);T=effective_translation(cal['pooled'],ORIGIN);plane=np.array(cal['plane_corrected']);W=world@R.T+T;P=(W-BASE_T)@BASE_R;h=W[:,:,2]-plane[2];z=float(plane[2]-BASE_T[2]);mask=valid&(abs(h)<.008)&(np.linalg.norm(P,axis=2)<1.1);mask=cv2.morphologyEx(np.uint8(mask)*255,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
  kl,dl=self.sift.detectAndCompute(cv2.cvtColor(left,cv2.COLOR_RGB2GRAY),mask);nominal_H=None
  if self.warped:
   corners=np.array([[0,0],[639,0],[639,479],[0,479]],np.float32);mapped=[]
   for u,v in corners:
    depth=1.8-plane[2];W0=np.array([(u-320)*depth/TOP_F,-(v-240)*depth/TOP_F,plane[2]]);C0=ROT.T@(W0-ORIGIN);mapped.append([320+LEFT_F*C0[0]/C0[2],240+LEFT_F*C0[1]/C0[2]])
   nominal_H=cv2.getPerspectiveTransform(corners,np.array(mapped,np.float32));warped=cv2.warpPerspective(top,nominal_H,(640,480));wm=cv2.warpPerspective(np.full((480,640),255,np.uint8),nominal_H,(640,480));kt,dt=self.sift.detectAndCompute(cv2.cvtColor(warped,cv2.COLOR_RGB2GRAY),cv2.bitwise_and(wm,mask));inverse=np.linalg.inv(nominal_H)
  else:kt,dt=self.sift.detectAndCompute(cv2.cvtColor(top,cv2.COLOR_RGB2GRAY),None)
  if dl is None or dt is None:return [],dict(domain='unknown',reason='no_plane_features')
  matches=cv2.BFMatcher().knnMatch(dl,dt,k=2);pairs=[m for m,n in matches if m.distance<.72*n.distance];tp=[];lp=[];xy=[]
  for m in pairs:
   u,v=kl[m.queryIdx].pt;x,y=int(round(u)),int(round(v))
   if not (1<=x<639 and 1<=y<479):continue
   good=mask[y-1:y+2,x-1:x+2]>0;pts=P[y-1:y+2,x-1:x+2,:2][good]
   if len(pts)<5:continue
   tp.append(project(inverse,kt[m.trainIdx].pt) if self.warped else kt[m.trainIdx].pt);lp.append([u,v]);xy.append(np.median(pts,axis=0))
  if len(tp)<12:return [],dict(domain='unknown',reason='insufficient_plane_correspondences',matches=len(tp))
  tp=np.array(tp,float);lp=np.array(lp,float);xy=np.array(xy,float);Ht,inliers=cv2.findHomography(tp,xy,cv2.RANSAC,.006,maxIters=5000,confidence=.999)
  if Ht is None or inliers.sum()<12:return [],dict(domain='unknown',reason='no_consistent_overhead_plane_map',matches=len(tp))
  keep=inliers.ravel().astype(bool);extent=np.ptp(xy[keep],axis=0)
  if min(extent)<.12:return [],dict(domain='unknown',reason='plane_map_too_local',extent_m=extent.tolist())
  yy,xx=np.where((mask>0)&((np.indices(mask.shape)[0]%12)==0)&((np.indices(mask.shape)[1]%12)==0));Hl,il=cv2.findHomography(np.c_[xx,yy].astype(float),P[yy,xx,:2],cv2.RANSAC,.004,maxIters=3000,confidence=.999)
  if Hl is None:return [],dict(domain='unknown',reason='no_left_plane_map')
  err=float(np.median([np.linalg.norm(project(Ht,p)-x) for p,x in zip(tp[keep],xy[keep]) ]));ct=base([0,0,1.8]);cl=base(R@ORIGIN+T);pixel_fn=chromatic_circles if self.chromatic else luminance_circles;A=pixel_fn(top);B=pixel_fn(left);poses=geometry.poses(dict(zip(names,map(float,obs.q))));out=[]
  def size(H,pix,cam):
   u,v,r=pix;C=center(H,[u,v],cam,z,radius);dx=np.linalg.norm(center(H,[u+r,v],cam,z,radius)-C);dy=np.linalg.norm(center(H,[u,v+r],cam,z,radius)-C);return np.sqrt(dx*dy)
  for a in A:
   ca=center(Ht,a['pixel'],ct,z,radius);ra=size(Ht,a['pixel'],ct)
   if not .013<ra<.030 or np.linalg.norm(ca)>1.1:continue
   for b in B:
    cb=center(Hl,b['pixel'],cl,z,radius);rb=size(Hl,b['pixel'],cl)
    if not .013<rb<.030:continue
    gap=float(np.linalg.norm(ca-cb));limit=.008+err
    if gap>limit:continue
    C=(ca+cb)/2;robot_gap=float('inf')
    for i,name in enumerate(geometry.names):
     tf=poses[name];local=tf[:3,:3].T@(C-tf[:3,3]);lo,hi=geometry.bounds[i];robot_gap=min(robot_gap,float(np.linalg.norm(np.maximum(np.maximum(lo-local,local-hi),0)))-radius)
    if robot_gap<.012:continue
    score=gap+abs(ra-radius)+abs(rb-radius);out.append(dict(center=C,radius=radius,pixels=[a['pixel'],b['pixel']],cross_view_gap_m=gap,visual_radii_m=[ra,rb],uncertainty_m=.005+err+gap/2,score_m=score,robot_gap_m=robot_gap,source='registered_plane_homography_supported_sphere',tick=tick))
  out.sort(key=lambda x:x['score_m']);unique=[]
  for x in out:
   if not any(np.linalg.norm(x['center']-v['center'])<.015 for v in unique):unique.append(x)
  return unique,dict(domain='hypotheses_only',matches=len(tp),inliers=int(inliers.sum()),plane_fit_median_m=err,top_plane_H=Ht.tolist(),left_plane_H=Hl.tolist(),top_candidates=len(A),left_candidates=len(B),candidates=len(unique),calibration=cal,warped_feature_match=self.warped,chromatic_proposals=self.chromatic,scope='actual planar RGB correspondences; nominal overhead center only for small height-parallax correction; no identity certification')
