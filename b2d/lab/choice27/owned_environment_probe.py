"""Offline recorded box and robot mesh context; no native-force inference."""
import sys
import h5py
import numpy as np
import fcl
from pxr import Usd, UsdGeom
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import Geometry
from .state import SP


def load_box_mesh():
    asset=PROJECT/'data/dex2bench_dataset/Objects/154_wooden_box/usd_decomposition_linux/base0.usd'
    stage=Usd.Stage.Open(str(asset));cache=UsdGeom.XformCache();vertices=[];faces=[];count=0
    for prim in stage.Traverse():
        if prim.GetTypeName()!='Mesh' or not prim.GetAttribute('physics:collisionEnabled').Get():continue
        mesh=UsdGeom.Mesh(prim);v=np.array(mesh.GetPointsAttr().Get(),float);M=np.array(cache.GetLocalToWorldTransform(prim))
        v=(np.c_[v,np.ones(len(v))]@M)[:,:3]*.15
        counts=list(mesh.GetFaceVertexCountsAttr().Get());indices=list(mesh.GetFaceVertexIndicesAttr().Get());offset=0
        for n in counts:
            face=indices[offset:offset+n];offset+=n
            for j in range(1,n-1):faces.append([count+face[0],count+face[j],count+face[j+1]])
        vertices.append(v);count+=len(v)
    v=np.vstack(vertices);model=fcl.BVHModel();model.beginModel(len(v),len(faces));model.addSubModel(v,np.array(faces,dtype=np.int32));model.endModel()
    return v,model,asset


def inspect(cid):
    v,model,asset=load_box_mesh()
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names']
    g=Geometry();BR=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);BT=np.array([.5,-.43,.75]);rows=[]
    sys.path.insert(0,str(PROJECT/'data/Bench2Dex'))
    from success.state_utils import quat_rotate_vector
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        for tick in [400,440,450,451,455,460,470,480]:
            bp=f['objects/obj_212_basket_1/pose_world'][tick];R=Rotation.from_quat(bp[3:7]).as_matrix()
            test=np.array([.03,.04,.05]);raw_error=float(np.max(abs(R@test-(quat_rotate_vector(bp,test)-bp[:3]))))
            normalized=bp.astype(float);norm=float(np.linalg.norm(normalized[3:7]));normalized[3:7]/=norm
            err=float(np.max(abs(R@test-(quat_rotate_vector(normalized,test)-normalized[:3]))));assert err<1e-10
            box=fcl.CollisionObject(model,fcl.Transform(R,bp[:3]));cases=[]
            world_v=v@R.T+bp[:3]
            for kind,key in [('measured','robot/qpos'),('commanded','action/commanded')]:
                poses=g.poses(dict(zip(names,map(float,f[key][tick]))));nearest=[]
                for name,body in zip(g.names,g.models):
                    if name.startswith(('left_','L_')):continue
                    P=poses[name];obj=fcl.CollisionObject(body,fcl.Transform(BR@P[:3,:3],BR@P[:3,3]+BT));res=fcl.CollisionResult()
                    fcl.collide(obj,box,fcl.CollisionRequest(num_max_contacts=1),res)
                    distance=0. if res.is_collision else float(fcl.distance(obj,box,fcl.DistanceRequest(),fcl.DistanceResult()))
                    nearest.append(dict(link=name,distance_mm=distance*1000,model_intersection=bool(res.is_collision)))
                nearest.sort(key=lambda x:x['distance_mm']);cases.append(dict(kind=kind,nearest=nearest[:8]))
            rows.append(dict(tick=tick,box_pose_xyzw=bp.tolist(),box_world_aabb_m=[world_v.min(0).tolist(),world_v.max(0).tolist()],quaternion_reference_max_error=err,raw_float32_quaternion_norm=norm,raw_reference_error_m=raw_error,cases=cases))
    result=dict(card=cid,rows=rows,asset_sha256=sha(asset),asset_scale=.15,
                scope='Independent offline nominal collision meshes with recorded actual robot/box poses. Quaternion xyzw checked against official utility. Static scene scale used; unrecorded geometry randomization remains a limitation. Model intersection is not a native contact-force observation. No privileged information returned to policy.')
    write(SP/f'{cid}_owned_environment_probe.json',result)
    for r in rows:print(cid,r['tick'],[(x['kind'],x['nearest'][:3]) for x in r['cases']],flush=True)
    return result


if __name__=='__main__':inspect(sys.argv[1])
