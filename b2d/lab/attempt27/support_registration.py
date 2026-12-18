"""Rigid-robot calibration using current RGB stereo and measured joint positions.
No object identity, episode, simulator state or future observation is accepted.
The robot geometry and nominal camera transform are declared static priors.
"""
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

def register_surface(G,names,q,surface,base_R,base_T,camera_origin):
 world,valid,height,hsv,plane=surface
 # Rigid arms provide known, measured-q calibration geometry. Exclude fingers,
 # objects, and points near the estimated support where membership is ambiguous.
 poses=G.poses(dict(zip(names,map(float,q))));cloud=[]
 for name,(v,_) in zip(G.names,G.meshes):
  if name.startswith(('right_finger','left_finger','right_palm','left_palm')):continue
  T=poses[name];v=v[::max(1,len(v)//700)];w=(v@T[:3,:3].T+T[:3,3])@base_R.T+base_T
  z=w[:,2]-w[:,:2]@plane[:2]-plane[2];cloud.append(w[z>.07])
 model=np.concatenate(cloud);tree=cKDTree(model)
 mask=valid&(height>.07)&(hsv[:,:,1]<150);pts=world[mask][::3]
 if len(pts)<100:return dict(available=False,reason='insufficient_rigid_robot_depth')
 distance,_=tree.query(pts);pts=pts[distance<.065]
 if len(pts)<100:return dict(available=False,reason='insufficient_geometric_correspondence')
 # Horizontal tabletop is an existing scene prior, not a per-layout constant.
 normal=np.r_[-plane[:2],1.];normal/=np.linalg.norm(normal);axis=np.cross(normal,[0,0,1]);angle=np.arctan2(np.linalg.norm(axis),normal[2]);R=Rotation.from_rotvec(axis/max(np.linalg.norm(axis),1e-12)*angle).as_matrix()
 origin=np.asarray(camera_origin,float);aligned=(pts-origin)@R.T+origin;translation=np.zeros(3);counts=[]
 for iteration in range(20):
  transformed=aligned+translation;distance,idx=tree.query(transformed);threshold=min(.04,float(np.quantile(distance,.7)));keep=distance<=threshold
  if keep.sum()<80:break
  residual=model[idx[keep]]-transformed[keep];delta=np.median(residual,axis=0);translation+=np.clip(delta,-.01,.01);counts.append(int(keep.sum()))
  if np.linalg.norm(delta)<.0001:break
 table_samples=world[valid&(np.abs(height)<.008)][::20];corrected=(table_samples-origin)@R.T+origin+translation;z=float(np.median(corrected[:,2]));d,_=tree.query(aligned+translation)
 return dict(available=bool(len(counts) and np.max(np.abs(translation))<.06),plane_corrected=[0.,0.,z],plane_original=plane.tolist(),rotation=R.tolist(),translation_m=translation.tolist(),points=len(pts),inliers=counts[-1] if counts else 0,median_robot_fit_mm=float(np.median(d)*1000),table_scatter_mm=float(np.median(np.abs(corrected[:,2]-z))*1000),limitation='nearest-arm-surface registration can be ambiguous; fit residual is not calibration accuracy')


def usable_registration(report):
    reasons=[]
    if not report.get('available'):reasons.append(report.get('reason','registration_unavailable'))
    if report.get('median_robot_fit_mm',float('inf'))>13.:reasons.append('robot_fit_residual_above_screen')
    if report.get('table_scatter_mm',float('inf'))>4.:reasons.append('support_scatter_above_screen')
    return dict(usable=not reasons,reasons=reasons,uncertainty_m=.008,clearance_m=.002,scope='engineering screen frozen after 20 development layouts; not a worst-case accuracy bound')
