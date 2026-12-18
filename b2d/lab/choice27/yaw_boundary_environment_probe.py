"""Isolated evaluation of already fixed legal yaw paths against recorded box geometry."""
import sys
import numpy as np,h5py,fcl
from scipy.spatial.transform import Rotation
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP
from .owned_environment_probe import load_box_mesh


def main(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
    planned=read(SP/f'{cid}_yaw_boundary_probe.json');tick=planned['input_cutoff_tick']
    original=next(e for e in events(run,ep) if e['skill_event']=='choice27_away_prediction' and e['tick']==tick)
    names=original['predictor_inputs']['names'];start=np.asarray(original['predictor_inputs']['folded']);g=Geometry();_,model,asset=load_box_mesh()
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:bp=f['objects/obj_212_basket_1/pose_world'][tick]
    box=fcl.CollisionObject(model,fcl.Transform(Rotation.from_quat(bp[3:7]).as_matrix(),bp[:3]));R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75]);rows=[]
    for case in planned['cases']:
        if not case['complete_nominal_path']:continue
        previous=start.copy();stages=[]
        for stage in case['stages']:
            target=np.asarray(stage['target']);n=max(2,int(np.ceil(np.max(abs(target-previous))/.04))+1);best=(float('inf'),'unknown');collisions=[]
            for u in np.linspace(0,1,n):
                poses=g.poses(dict(zip(names,map(float,previous+u*(target-previous)))))
                for name,model in zip(g.names,g.models):
                    if name.startswith(('left_','L_')):continue
                    p=poses[name];obj=fcl.CollisionObject(model,fcl.Transform(R@p[:3,:3],R@p[:3,3]+T));res=fcl.CollisionResult();fcl.collide(obj,box,fcl.CollisionRequest(),res)
                    gap=0. if res.is_collision else max(0.,float(fcl.distance(obj,box,fcl.DistanceRequest(),fcl.DistanceResult())))
                    best=min(best,(gap,name))
                    if res.is_collision:collisions.append(dict(fraction=float(u),link=name))
            stages.append(dict(phase=stage['phase'],minimum_box_gap_mm=best[0]*1000,nearest_link=best[1],samples=n,model_intersections=collisions));previous=target
        rows.append(dict(yaw_rad=case['yaw_rad'],stages=stages,minimum_box_gap_mm=min(s['minimum_box_gap_mm'] for s in stages)))
    result=dict(card=cid,legal_path_source_sha256=sha(SP/f'{cid}_yaw_boundary_probe.json'),box_asset_sha256=sha(asset),tick=tick,rows=rows,scope='Candidate construction finished before native box pose was opened. Evaluates a stationary recorded-box counterfactual only; does not provide private geometry to controller, prove native contacts, or establish actual physics improvement.')
    write(SP/f'{cid}_yaw_boundary_environment_probe.json',result);print(result,flush=True)


if __name__=='__main__':
    for cid in sys.argv[1:]:main(cid)
