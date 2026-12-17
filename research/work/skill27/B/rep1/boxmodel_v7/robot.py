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
