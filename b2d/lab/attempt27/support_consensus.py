"""Require independently fitted rigid arms to agree on the RGB support height."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from .support_registration import register_surface

def register_consensus(G,names,q,surface,base_R,base_T,camera_origin):
 pooled=register_surface(G,names,q,surface,base_R,base_T,camera_origin)
 if not pooled.get('available'):return dict(available=False,reason='pooled_registration_unavailable',pooled=pooled)
 world,valid,height,hsv,plane=surface;poses=G.poses(dict(zip(names,map(float,q))));clouds={s:[] for s in ['R_arm','L_arm']}
 for name,(vertices,_) in zip(G.names,G.meshes):
  side='L_arm' if name.startswith('L_arm') else 'R_arm' if name in {'base_link_inertia','shoulder_link','upper_arm_link','forearm_link','wrist_1_link','wrist_2_link','wrist_3_link','r_arm_flange'} else None
  if side is None:continue
  T=poses[name];v=vertices[::max(1,len(vertices)//700)];v=(v@T[:3,:3].T+T[:3,3])@base_R.T+base_T;z=v[:,2]-v[:,:2]@plane[:2]-plane[2];clouds[side].append(v[z>.10])
 R=np.asarray(pooled['rotation']);origin=np.asarray(camera_origin);pts=world[valid&(height>.10)&(hsv[:,:,1]<150)][::3];aligned=(pts-origin)@R.T+origin;table=world[valid&(abs(height)<.008)][::20];leveled=(table-origin)@R.T+origin;fits=[]
 for side,pieces in clouds.items():
  model=np.concatenate(pieces) if pieces else np.zeros((0,3))
  if len(model)<100:continue
  tree=cKDTree(model);distance,_=tree.query(pts);observed=aligned[distance<.065]
  if len(observed)<200:continue
  translation=np.zeros(3);inliers=0
  for _ in range(25):
   transformed=observed+translation;distance,index=tree.query(transformed);keep=distance<=min(.04,float(np.quantile(distance,.65)))
   if keep.sum()<100:break
   delta=np.median(model[index[keep]]-transformed[keep],axis=0);translation+=np.clip(delta,-.01,.01);inliers=int(keep.sum())
   if np.linalg.norm(delta)<.0001:break
  dist,_=tree.query(observed+translation);z=float(np.median(leveled[:,2])+translation[2]);fits.append(dict(side=side,height_m=z,translation_m=translation.tolist(),inliers=inliers,median_fit_mm=float(np.median(dist)*1000)))
 heights=[f['height_m'] for f in fits]+[pooled['plane_corrected'][2]];spread=float(np.ptp(heights));reasons=[]
 if len(fits)<2:reasons.append('both_rigid_arms_not_observed')
 if any(f['median_fit_mm']>13 or f['inliers']<100 for f in fits):reasons.append('independent_robot_fit_insufficient')
 if pooled['median_robot_fit_mm']>13 or pooled['table_scatter_mm']>4:reasons.append('pooled_fit_or_plane_scatter_insufficient')
 if spread>.008:reasons.append('independent_calibration_disagreement')
 return dict(available=not reasons,reason='independent_arms_agree' if not reasons else 'calibration_abstain',reasons=reasons,plane_corrected=[0.,0.,float(np.median(heights))],spread_m=spread,arm_fits=fits,pooled=pooled,uncertainty_m=.008,clearance_m=.002,scope='multiple fits test model consistency; still an empirical error screen, not a certified bound')
