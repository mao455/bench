"""Offline whole-robot and carried-sphere context for first-box motion."""
import sys
import fcl,h5py,numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry
from .state import SP,CANDIDATES
from .owned_environment_probe import load_box_mesh


def audit(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];source=next((run/'recordings').rglob('*.hdf5'))
    names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];g=Geometry();_,model,asset=load_box_mesh();R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75]);rows=[]
    radius=read(CANDIDATES/c['option']/'prior.json')['physical_radius_prior_m']
    sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success.state_utils import quat_rotate_vector
    with h5py.File(source) as f:
        for tick in range(195,250):
            bp=f['objects/obj_212_basket_1/pose_world'][tick];box=fcl.CollisionObject(model,fcl.Transform(Rotation.from_quat(bp[3:7]).as_matrix(),bp[:3]));cases={}
            for kind,key in [('measured','robot/qpos'),('issued','action/commanded')]:
                poses=g.poses(dict(zip(names,map(float,f[key][tick]))));sides={'left':[],'right':[]}
                for name,body in zip(g.names,g.models):
                    side='left' if name.startswith(('left_','L_')) else 'right';p=poses[name];obj=fcl.CollisionObject(body,fcl.Transform(R@p[:3,:3],R@p[:3,3]+T));res=fcl.CollisionResult();fcl.collide(obj,box,fcl.CollisionRequest(),res)
                    gap=0. if res.is_collision else max(0.,float(fcl.distance(obj,box,fcl.DistanceRequest(),fcl.DistanceResult())))
                    sides[side].append(dict(link=name,gap_mm=gap*1000,intersection=bool(res.is_collision)))
                cases[kind]={side:sorted(values,key=lambda x:x['gap_mm'])[:3] for side,values in sides.items()}
            C=quat_rotate_vector(f['objects/obj_144_table_tennis_5/pose_world'][tick],[0,.0466254,0]);ball=fcl.CollisionObject(fcl.Sphere(radius),fcl.Transform(np.eye(3),C));res=fcl.CollisionResult();fcl.collide(ball,box,fcl.CollisionRequest(),res);gap=0. if res.is_collision else max(0.,float(fcl.distance(ball,box,fcl.DistanceRequest(),fcl.DistanceResult())))
            rows.append(dict(tick=tick,box_root_move_mm=float(np.linalg.norm(bp[:3]-f['objects/obj_212_basket_1/pose_world'][195][:3])*1000),ball_box_gap_mm=gap*1000,ball_box_intersection=bool(res.is_collision),cases=cases))
        inventory=dict(hdf_root=list(f),objects=list(f['objects']))
    out=dict(card=cid,rows=rows,inventory=inventory,source_sha256=sha(source),asset_sha256=sha(asset),scope='Offline actual box pose xyzw, both nominal robot arms/hands and carried sphere. Nominal intersection is not native contact-force evidence; other scene objects/native colliders not yet audited. No private inputs go to controller.')
    write(SP/f'{cid}_transport_box_full_context.json',out)
    for r in rows:
        if r['tick'] in [195,210,214,215,220,229,249]:print(r,flush=True)
    print('any_model_intersection',any(r['ball_box_intersection'] or any(x['intersection'] for side in r['cases']['measured'].values() for x in side) for r in rows),flush=True)

if __name__=='__main__':audit(sys.argv[1])
