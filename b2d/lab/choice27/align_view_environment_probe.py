"""Offline check of the already selected legal active-view path against recorded box."""
import sys
import fcl,h5py,numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry
from .state import SP
from .owned_environment_probe import load_box_mesh


def probe(cid,outward=False):
 suffix='_outward' if outward else '';plan=read(SP/f'{cid}_align_view_path_probe{suffix}.json');chosen=plan['selected']
 if chosen is None:print(cid,'no selected view');return
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];source=next((run/'recordings').rglob('*.hdf5'));tick=plan['tick']
 with h5py.File(source) as f:q=f['robot/qpos'][tick].astype(float);bp=f['objects/obj_212_basket_1/pose_world'][tick]
 vertices,model,asset=load_box_mesh();box=fcl.CollisionObject(model,fcl.Transform(Rotation.from_quat(bp[3:7]).as_matrix(),bp[:3]));g=Geometry();R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75]);target=np.asarray(chosen['target']);steps=max(1,int(np.ceil(np.max(abs(target-q))/.02)));rows=[]
 for u in np.linspace(0,1,steps+1):
  poses=g.poses(dict(zip(names,q+u*(target-q))));gaps=[]
  for name,body in zip(g.names,g.models):
   if name.startswith(('left_','L_')):continue
   p=poses[name];obj=fcl.CollisionObject(body,fcl.Transform(R@p[:3,:3],R@p[:3,3]+T));res=fcl.CollisionResult();fcl.collide(obj,box,fcl.CollisionRequest(),res);gap=0 if res.is_collision else max(0,float(fcl.distance(obj,box,fcl.DistanceRequest(),fcl.DistanceResult())));gaps.append(dict(link=name,gap_mm=gap*1000,intersection=bool(res.is_collision)))
  nearest=min(gaps,key=lambda x:x['gap_mm']);rows.append(dict(fraction=float(u),nearest=nearest))
 result=dict(card=cid,tick=tick,minimum_box_gap_mm=min(r['nearest']['gap_mm'] for r in rows),any_model_intersection=any(r['nearest']['intersection'] for r in rows),rows=rows,selected_plan_sha256=sha(SP/f'{cid}_align_view_path_probe{suffix}.json'),asset_sha256=sha(asset),scope='Isolated evaluation of a previously selected path. Native recorded box pose is never returned to the selector/controller. Nominal joint-linear path samples, not force or physical contact evidence; mesh assembly/static scale limitations inherited.')
 write(SP/f'{cid}_align_view_environment_probe{suffix}.json',result);print(cid,result['minimum_box_gap_mm'],result['any_model_intersection'],flush=True)


if __name__=='__main__':
 for cid in [x for x in sys.argv[1:] if x!='outward']:probe(cid,'outward' in sys.argv)
