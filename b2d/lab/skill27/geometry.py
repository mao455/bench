"""Cached nominal URDF kinematics, no object models or runtime state files."""
import hashlib,xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
class Robot:
 def __init__(self,path):
  expected='14ba7ae6298a2e4fc0511345e0208050e53ec22c34c9aefa4f1bb8a5574ab47a'
  if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise ValueError('Robot model hash mismatch')
  root=ET.parse(path).getroot();self.joints={}
  for j in root.findall('joint'):
   if j.find('parent') is None:continue
   o=j.find('origin');a=j.find('axis');T=np.eye(4)
   if o is not None:T[:3,3]=np.fromstring(o.get('xyz','0 0 0'),sep=' ');T[:3,:3]=Rotation.from_euler('xyz',np.fromstring(o.get('rpy','0 0 0'),sep=' ')).as_matrix()
   self.joints[j.find('child').get('link')]=(j.find('parent').get('link'),j.get('name'),j.get('type'),T,np.array([1.,0,0]) if a is None else np.fromstring(a.get('xyz'),sep=' '))
 def pose(self,q,link='right_palm_link'):
  chain=[]
  while link in self.joints:
   node=self.joints[link];chain.append(node);link=node[0]
  T=np.eye(4)
  for _,name,kind,origin,axis in reversed(chain):
   T=T@origin
   if kind in ('revolute','continuous'):
    M=np.eye(4);M[:3,:3]=Rotation.from_rotvec(axis*q.get(name,0.)).as_matrix();T=T@M
   elif kind=='prismatic':T[:3,3]+=T[:3,:3]@axis*q.get(name,0.)
  return T

# Independent offline audit only. Conservative oriented mesh bounding boxes.
from pathlib import Path
import struct

def hand_bounds(urdf):
    root=ET.parse(urdf).getroot();result=[]
    for link in root.findall('link'):
        name=link.get('name')
        if not (name.startswith(('right_finger','left_finger')) or name in ('right_palm_link','left_palm_link')):continue
        for collision in link.findall('collision'):
            mesh=collision.find('geometry/mesh')
            if mesh is None:raise ValueError('Unimplemented collision geometry')
            path=(Path(urdf).parent/mesh.get('filename')).resolve();data=path.read_bytes();n=struct.unpack('<I',data[80:84])[0]
            if len(data)!=84+50*n:raise ValueError('Expected nominal binary STL')
            raw=np.frombuffer(data, dtype=np.dtype([('normal','<f4',(3,)),('vertices','<f4',(3,3)),('attr','<u2')]),offset=84,count=n)
            pts=raw['vertices'].reshape(-1,3).astype(float);pts*=np.fromstring(mesh.get('scale','1 1 1'),sep=' ')
            origin=collision.find('origin')
            if origin is not None:
                R=Rotation.from_euler('xyz',np.fromstring(origin.get('rpy','0 0 0'),sep=' ')).as_matrix();xyz=np.fromstring(origin.get('xyz','0 0 0'),sep=' ');pts=pts@R.T+xyz
            result.append((name,pts.min(axis=0),pts.max(axis=0)))
    return result

def clearances(robot,bounds,q,center,radius=.055,error=.015):
    by={'right':[],'left':[]}
    for name,lo,hi in bounds:
        T=robot.pose(q,name);C=T[:3,:3].T@(center-T[:3,3]);d=np.linalg.norm(np.maximum(np.maximum(lo-C,C-hi),0))-radius-error
        by[name.split('_')[0]].append(float(d))
    return {k:min(v) if v else None for k,v in by.items()}
