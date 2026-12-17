"""Nominal robot collision bounds only; no objects or audit data."""
from pathlib import Path
import struct,xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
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

def minimum_hand_z(robot,bounds,q):
 value=float("inf")
 for name,lo,hi in bounds:
  T=robot.pose(q,name);axis=T[2,:3];corner=np.where(axis>=0,lo,hi);value=min(value,float(axis@corner+T[2,3]))
 return value
