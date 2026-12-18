"""Offline only: original box pose and actual robot meshes, no controller access."""
import numpy as np,h5py,fcl
from pxr import Usd,UsdGeom
from scipy.spatial.transform import Rotation
from b2d.lab.core import *
from b2d.lab.reach27.geometry import Geometry
from .state import SP

def main():
    asset=PROJECT/'data/dex2bench_dataset/Objects/154_wooden_box/usd_decomposition_linux/base0.usd';stage=Usd.Stage.Open(str(asset));cache=UsdGeom.XformCache();vs=[];fs=[]
    for prim in stage.Traverse():
        if prim.GetTypeName()!='Mesh' or not prim.GetAttribute('physics:collisionEnabled').Get():continue
        mesh=UsdGeom.Mesh(prim);v=np.array(mesh.GetPointsAttr().Get(),float);M=np.array(cache.GetLocalToWorldTransform(prim));v=(np.c_[v,np.ones(len(v))]@M)[:,:3]*.15;counts=list(mesh.GetFaceVertexCountsAttr().Get());indices=list(mesh.GetFaceVertexIndicesAttr().Get());off=0;tri=[]
        for count in counts:
            face=indices[off:off+count];off+=count
            for k in range(1,count-1):tri.append([face[0],face[k],face[k+1]])
        fs.extend((np.array(tri)+sum(len(x) for x in vs)).tolist());vs.append(v)
    if not vs:raise ValueError('No collision mesh')
    v=np.vstack(vs);model=fcl.BVHModel();model.beginModel(len(v),len(fs));model.addSubModel(v,np.array(fs,dtype=np.int32));model.endModel();G=Geometry();BR=np.array([[0,-1,0],[1,0,0],[0,0,1]]);BT=np.array([.5,-.43,.75]);out=[]
    for cid,ticks in [('C004',[420,470,480,490,509]),('C005',[425,460,480,490,520,570])]:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];l=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
            for tick in ticks:
                bp=f['objects/obj_212_basket_1/pose_world'][tick];R=Rotation.from_quat(bp[[4,5,6,3]]).as_matrix();box=fcl.CollisionObject(model,fcl.Transform(R,bp[:3]));cases=[]
                for typ,key in [('measured','robot/qpos'),('commanded','action/commanded')]:
                    poses=G.poses(dict(zip(l['active_joint_names'],map(float,f[key][tick]))));near=[]
                    for i,name in enumerate(G.names):
                        if name.startswith(('left_','L_')):continue
                        T=poses[name];obj=fcl.CollisionObject(G.models[i],fcl.Transform(BR@T[:3,:3],BR@T[:3,3]+BT));res=fcl.CollisionResult();fcl.collide(obj,box,fcl.CollisionRequest(num_max_contacts=1),res);dist=float(fcl.distance(obj,box,fcl.DistanceRequest(),fcl.DistanceResult()));near.append(dict(link=name,distance_mm=1000*dist,intersects=res.is_collision))
                    near.sort(key=lambda x:x['distance_mm']);cases.append(dict(kind=typ,nearest=near[:4]))
                out.append(dict(card=cid,tick=tick,box_pose=bp.tolist(),cases=cases))
    write(SP/'box_actual_geometry_probe.json',dict(rows=out,asset_sha256=sha(asset),scale=.15,scope='offline original actual q and box truth, nominal mesh distance; not contact force'))
    for r in out:print(r['card'],r['tick'],[(c['kind'],c['nearest'][:2]) for c in r['cases']])
if __name__=='__main__':main()
