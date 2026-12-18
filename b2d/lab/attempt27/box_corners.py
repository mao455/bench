"""Original box collision mesh bottom-corner kinematics; offline truth only."""
import numpy as np
from pxr import Usd,UsdGeom
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,write,sha
from .signals import SP,card_source,extract,BR,BT,blocks

def main():
 asset=PROJECT/'data/dex2bench_dataset/Objects/154_wooden_box/usd_decomposition_linux/base0.usd';stage=Usd.Stage.Open(str(asset));cache=UsdGeom.XformCache();vertices=[]
 for prim in stage.Traverse():
  if prim.GetTypeName()=='Mesh' and prim.GetAttribute('physics:collisionEnabled').Get():
   v=np.array(UsdGeom.Mesh(prim).GetPointsAttr().Get(),float);M=np.array(cache.GetLocalToWorldTransform(prim));vertices.append((np.c_[v,np.ones(len(v))]@M)[:,:3]*.15)
 v=np.concatenate(vertices);c,r=card_source('C035');x,m=extract(r,c['episodes'][0]);pose=x['boxpose'];Rs=Rotation.from_quat(pose[:,3:]).as_matrix();world0=v@Rs[0].T+pose[0,:3]
 low=world0[:,2].min();ids=np.flatnonzero(world0[:,2]<low+.001);bottom=world0[ids];canonical=(bottom-pose[0,:3])@Rotation.from_euler('z',Rotation.from_matrix(Rs[0]).as_euler('xyz')[2]).as_matrix()
 # Four actual mesh extreme vertices, not an assumed upright box root.
 selected=[]
 for sx,sy in [(-1,-1),(-1,1),(1,-1),(1,1)]:selected.append(ids[int(np.argmax(sx*canonical[:,0]+sy*canonical[:,1]))])
 local=v[selected];corners=np.einsum('nij,kj->nki',Rs,local)+pose[:,None,:3];table=.75+m['sample']['spatial']['table_height']['height_offset_m'];gap=corners[:,:,2]-table
 initial_error=float(np.max(np.abs(gap[0])));delta=(pose[:,:3]-pose[0,:3])*1000;rel=np.einsum('nij,kj->nik',Rs,Rs[0]);tilt=np.degrees(np.arccos(np.clip(rel[:,2,2],-1,1)));events=[]
 for a,b in blocks(np.max(gap,axis=1)>.005,3):events.append(dict(start=a,end=b,peak_gap_mm=float(gap[a:b].max()*1000),minimum_gap_mm=float(gap[a:b].min()*1000),peak_tilt_deg=float(tilt[a:b].max())))
 out=dict(asset_sha256=sha(asset),mesh_bottom_vertices_local_m=local.tolist(),initial_bottom_corner_error_mm=initial_error*1000,table_height_m=table,corner_lift_events=events,peak_vertical_origin_mm=float(delta[:,2].max()),peak_horizontal_mm=float(np.linalg.norm(delta[:,:2],axis=1).max()),peak_tilt_deg=float(tilt.max()),rows=[dict(tick=t,corner_gaps_mm=(gap[t]*1000).tolist(),origin_delta_mm=delta[t].tolist(),tilt_deg=float(tilt[t])) for t in range(len(pose))],scope='original pose plus nominal USD mesh; no contact force or force direction inference; initial bottom agreement must validate asset-frame mapping')
 write(SP/'C035_box_bottom_corners.json',out);print({k:v for k,v in out.items() if k!='rows'})
if __name__=='__main__':main()
