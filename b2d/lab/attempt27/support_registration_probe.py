"""Offline probe: calibrate RGB stereo support against the observed robot itself.
No object truth is used in registration; true table height labels error afterward.
"""
import sys,cv2,h5py,numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,write
from b2d.lab.reach27.geometry import Geometry
from .signals import SP,card_source,extract,BR,BT

def register_surface(G,names,q,surface):
 world,valid,height,hsv,plane=surface
 # Rigid arms provide known, measured-q calibration geometry. Exclude fingers,
 # objects, and points near the estimated support where membership is ambiguous.
 poses=G.poses(dict(zip(names,map(float,q))));cloud=[]
 for name,(v,_) in zip(G.names,G.meshes):
  if name.startswith(('right_finger','left_finger','right_palm','left_palm')):continue
  T=poses[name];v=v[::max(1,len(v)//700)];w=(v@T[:3,:3].T+T[:3,3])@BR.T+BT
  z=w[:,2]-w[:,:2]@plane[:2]-plane[2];cloud.append(w[z>.07])
 model=np.concatenate(cloud);tree=cKDTree(model)
 mask=valid&(height>.07)&(hsv[:,:,1]<150);pts=world[mask][::3]
 if len(pts)<100:return dict(available=False,reason='insufficient_rigid_robot_depth')
 distance,_=tree.query(pts);pts=pts[distance<.065]
 if len(pts)<100:return dict(available=False,reason='insufficient_geometric_correspondence')
 # Horizontal tabletop is an existing scene prior, not a per-layout constant.
 normal=np.r_[-plane[:2],1.];normal/=np.linalg.norm(normal);axis=np.cross(normal,[0,0,1]);angle=np.arctan2(np.linalg.norm(axis),normal[2]);R=Rotation.from_rotvec(axis/max(np.linalg.norm(axis),1e-12)*angle).as_matrix()
 origin=np.array([-.06,-.3,1.5]);aligned=(pts-origin)@R.T+origin;translation=np.zeros(3);counts=[]
 for iteration in range(20):
  transformed=aligned+translation;distance,idx=tree.query(transformed);threshold=min(.04,float(np.quantile(distance,.7)));keep=distance<=threshold
  if keep.sum()<80:break
  residual=model[idx[keep]]-transformed[keep];delta=np.median(residual,axis=0);translation+=np.clip(delta,-.01,.01);counts.append(int(keep.sum()))
  if np.linalg.norm(delta)<.0001:break
 table_samples=world[valid&(np.abs(height)<.008)][::20];corrected=(table_samples-origin)@R.T+origin+translation;z=float(np.median(corrected[:,2]));d,_=tree.query(aligned+translation)
 return dict(available=bool(len(counts) and np.max(np.abs(translation))<.06),plane_corrected=[0.,0.,z],plane_original=plane.tolist(),rotation=R.tolist(),translation_m=translation.tolist(),points=len(pts),inliers=counts[-1] if counts else 0,median_robot_fit_mm=float(np.median(d)*1000),table_scatter_mm=float(np.median(np.abs(corrected[:,2]-z))*1000),limitation='nearest-arm-surface registration can be ambiguous; fit residual is not calibration accuracy')

def main():
 sys.path.insert(0,str(PROJECT/'research/work/attempt27/B/rep1/distal_preshape_v8r'));from stereo_surface import StereoSurface
 G=Geometry();rows=[]
 for cid,study,ticks in [('C035','choice27',[400,410,420,550,675]),('C036','choice27',[400,420]),('A006','attempt27',[400,540,550,570])]:
  c,r=card_source(cid,study);x,m=extract(r,c['episodes'][0]);s=StereoSurface()
  with h5py.File(PROJECT/m['source']) as f:
   for tick in ticks:
    rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][tick],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in ['cam_stereo_left','cam_stereo_right']};s.detect(rgb['cam_stereo_left'],rgb['cam_stereo_right'])
    if s.last_surface is None:continue
    out=register_surface(G,m['names'],x['q'][tick],s.last_surface);true=.75+m['sample']['spatial']['table_height']['height_offset_m'];out.update(card=cid,tick=tick,true_height_offline_m=true,error_after_mm=None if not out.get('available') else (out['plane_corrected'][2]-true)*1000)
    rows.append(out);print(cid,tick,out.get('error_after_mm'),out.get('median_robot_fit_mm'),out.get('translation_m'),flush=True)
 write(SP/'support_self_registration_probe.json',dict(rows=rows,scope='legal q+RGB and known URDF only in registration; truth added only after result for offline error; unvalidated model, not control'))
if __name__=='__main__':main()
