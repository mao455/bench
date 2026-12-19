"""Nominal overhead robot projection from current legal q; no object state."""
import cv2,numpy as np
BASE_R=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
BASE_T=np.array([.5,-.43,.75])

def overhead_mask(geometry,names,q,focal,shape=(480,640),dilation=3):
 mask=np.zeros(shape,np.uint8);poses=geometry.poses(dict(zip(names,map(float,q))))
 for name,(vertices,faces) in zip(geometry.names,geometry.meshes):
  T=poses[name];points=np.asarray(vertices)@T[:3,:3].T+T[:3,3];W=points@BASE_R.T+BASE_T;depth=1.8-W[:,2]
  if np.min(depth)<=.04:continue
  uv=np.c_[320+focal*W[:,0]/depth,240-focal*W[:,1]/depth]
  if uv[:,0].max()<0 or uv[:,0].min()>shape[1] or uv[:,1].max()<0 or uv[:,1].min()>shape[0]:continue
  hull=cv2.convexHull(np.clip(np.round(uv),-2000,2000).astype(np.int32));cv2.fillConvexPoly(mask,hull,255)
 if dilation:mask=cv2.dilate(mask,np.ones((2*dilation+1,2*dilation+1),np.uint8))
 return mask>0

def filter_candidates(candidates,mask,maximum_overlap=.8):
 accepted=[];reports=[]
 for candidate in candidates:
  u,v,r=candidate['pixel'];x0=max(0,int(u-r));x1=min(mask.shape[1],int(u+r+1));y0=max(0,int(v-r));y1=min(mask.shape[0],int(v+r+1));yy,xx=np.ogrid[y0:y1,x0:x1];disk=(xx-u)**2+(yy-v)**2<(.65*r)**2;n=int(disk.sum());overlap=None if not n else float(mask[y0:y1,x0:x1][disk].mean());allow=overlap is not None and overlap<=maximum_overlap
  if allow:accepted.append(candidate)
  reports.append(dict(center=np.asarray(candidate['center']).tolist(),pixel=list(candidate['pixel']),overlap=overlap,allowed=allow,reason='visible_outside_nominal_robot' if allow else 'nominal_robot_occludes_circle',scope='nominal geometry and camera prior; neither identity nor worst-case calibration proof'))
 return accepted,reports
