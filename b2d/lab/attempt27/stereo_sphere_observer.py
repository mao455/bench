"""Current RGB stereo, measured rigid-arm calibration, known sphere radius.
This is a hypothesis generator, with explicit abstention; no object truth input.
"""
import cv2,numpy as np
from scipy.optimize import least_squares

def hypotheses(surface,registration,circle_candidates,base_R,base_T,camera_origin,radius=.02136):
 if surface is None or not registration.get('available'):return [],dict(available=False,reason='no_accepted_registration')
 world,valid,_,hsv,_=surface;cal=registration['pooled'];R=np.asarray(cal['rotation']);trans=np.asarray(cal['translation_m']);origin=np.asarray(camera_origin);points=(world-origin)@R.T+origin+trans;plane=np.asarray(registration['plane_corrected']);yy,xx=np.indices(valid.shape);rows=[];rejected=[]
 for pix,*_ in circle_candidates:
  u,v,r=pix
  if not 2.5<r<20:continue
  mask=valid&((xx-u)**2+(yy-v)**2<(.8*r)**2);P=points[mask]
  if len(P)<8:rejected.append(dict(pixel=pix,reason='insufficient_stereo_points'));continue
  P=P[np.all(np.isfinite(P),axis=1)];height=P[:,2]-P[:,:2]@plane[:2]-plane[2];P=P[(height>-.006)&(height<.065)]
  if len(P)<8:rejected.append(dict(pixel=pix,reason='not_supported_sphere_height'));continue
  center0=np.median(P,axis=0);xy0=center0[:2]
  def center(xy):return np.r_[xy,xy@plane[:2]+plane[2]+radius]
  def residual(xy):return np.linalg.norm(P-center(xy),axis=1)-radius
  fit=least_squares(residual,xy0,bounds=(xy0-.04,xy0+.04),loss='soft_l1',f_scale=.004,max_nfev=30);C=center(fit.x);errors=np.abs(residual(fit.x));plane_errors=np.abs(P[:,2]-P[:,:2]@plane[:2]-plane[2]);median=float(np.median(errors));inlier=float(np.mean(errors<.006));spread=float(np.quantile(np.linalg.norm(P-np.median(P,axis=0),axis=1),.9));depth=float(np.linalg.norm(C-(origin+trans)));image_radius=float(r*depth/(640*7.34/20.955));elevation=float(np.median(plane_errors));reason=[]
  if median>.006 or inlier<.7:reason.append('sphere_fit_residual')
  if not .010<image_radius<.034:reason.append('projected_scale')
  if elevation<.008:reason.append('flat_surface_not_resolved')
  if spread>.05:reason.append('depth_spread')
  row=dict(center=(base_R.T@(C-base_T)).tolist(),pixel=list(map(float,pix)),radius_m=radius,sphere_residual_m=median,inlier_fraction=inlier,stereo_pixels=len(P),patch_height_m=elevation,projected_radius_m=image_radius,depth_spread_m=spread,source='current_RGB_stereo_registered_supported_sphere',uncertainty_m=.015,identity='small_white_supported_sphere_hypothesis',reasons=reason)
  if reason:rejected.append(row)
  else:rows.append(row)
 return rows,dict(available=True,accepted=len(rows),rejected=rejected,scope='support and sphere-fit checks are approximate; identity and dynamics unproved; current points transformed consistently with registered support')
