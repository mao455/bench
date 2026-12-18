"""Offline discriminate complete nominal yaw, RGB environment and actual box geometry."""
import sys
from types import SimpleNamespace
import fcl,h5py,numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP
from .active_view import envelope,environment_path
from .owned_environment_probe import load_box_mesh


def probe(cid):
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];ev=events(run,card['episodes'][0]);g=Geometry()
    e=next(e for e in ev if e['skill_event']=='choice27_yaw_rescue_prediction' and e['selected'] is not None);tick=e['tick'];v=e['original_prediction']['predictor_inputs'];names=v['names'];previous=np.asarray(v['folded']);samples=[x for x in ev if x['skill_event']=='choice27_initial_box_dimensions'][-3:];box=envelope(SimpleNamespace(stereo_box=SimpleNamespace(samples=samples),box_anchor=np.asarray(v['box_m'])))
    surface=next(x['support_z_m'] for x in ev if x['skill_event']=='choice27_independent_command' and x['tick']==tick)
    _,mesh,asset=load_box_mesh();source=next((run/'recordings').rglob('*.hdf5'))
    with h5py.File(source) as f:bp=f['objects/obj_212_basket_1/pose_world'][tick]
    actual_box=fcl.CollisionObject(mesh,fcl.Transform(Rotation.from_quat(bp[3:7]).as_matrix(),bp[:3]));BR=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);BT=np.array([.5,-.43,.75]);rows=[]
    for stage in e['stages']:
        target=np.asarray(stage['target']);p0,p1=[g.poses(dict(zip(names,q)))['right_palm_link'][:3,3] for q in [previous,target]];travel=float(np.linalg.norm(p1-p0));nj=int(np.ceil(np.max(abs(target-previous))/.04));nc=int(np.ceil(travel/.005));env=environment_path(g,names,previous,target,box,surface);nearest=(float('inf'),'');hits=[]
        for u in np.linspace(0,1,max(2,nj+1)):
            poses=g.poses(dict(zip(names,previous+u*(target-previous))))
            for name,model in zip(g.names,g.models):
                if name.startswith(('left_','L_')):continue
                P=poses[name];obj=fcl.CollisionObject(model,fcl.Transform(BR@P[:3,:3],BR@P[:3,3]+BT));res=fcl.CollisionResult();fcl.collide(obj,actual_box,fcl.CollisionRequest(),res);gap=0. if res.is_collision else max(0.,float(fcl.distance(obj,actual_box,fcl.DistanceRequest(),fcl.DistanceResult())));nearest=min(nearest,(gap,name))
                if res.is_collision:hits.append(dict(fraction=float(u),link=name))
        rows.append(dict(phase=stage['phase'],travel_mm=travel*1000,joint_ticks=nj,cartesian_ticks=nc,minimum_motion_ticks=nj if stage['phase']=='rotate' else max(nj,nc),legal_environment=env,offline_actual_box_minimum_mm=nearest[0]*1000,nearest_link=nearest[1],nominal_mesh_intersections=hits));previous=target
    total=sum(r['minimum_motion_ticks'] for r in rows)+70
    out=dict(card=cid,tick=tick,rows=rows,box=box,support_z_m=surface,remaining_ticks=v['remaining_owned_ticks'],required_lower_bound_ticks=total,rotation_settle_allowance_ticks=10,all_legal_environment_clear=all(r['legal_environment']['clear'] for r in rows),all_nominal_actual_box_clear=all(not r['nominal_mesh_intersections'] for r in rows),asset_sha256=sha(asset),scope='Previously fixed legal routes. Budget is a lower bound, not a guaranteed completion. Private recorded box geometry only independent offline explanation. No native contact forces observed.')
    write(SP/f'{cid}_route_feasibility_probe.json',out);print(out,flush=True)

if __name__=='__main__':probe(sys.argv[1])
