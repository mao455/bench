"""Legal box-direction yaw alternative, with privileged mesh evaluation kept offline."""
import sys
import h5py
import numpy as np
import fcl
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import events
from b2d.control import JointLayout
from .state import SP, CANDIDATES
from .owned_environment_probe import load_box_mesh


def inspect(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
    entry=next(e for e in ev if e['skill_event']=='choice27_supported_prediction' and e['eligible'])
    tick=entry['input_cutoff_tick'];old=next(e for e in reversed(ev) if e['tick']<=tick and e.get('box') is not None)
    B=np.array(old['box']);C=np.array(entry['observation']['center'])
    sys.path.insert(0,str(CANDIDATES/c['option']))
    from robot import Robot
    from routes import Routes
    from tracking_guard import checked
    robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf')
    routes=Routes(robot,PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf');g=routes.geometry
    layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));names=layout.names
    q=np.array(entry['predictor_inputs']['q_measured']);folded=np.array(entry['predictor_inputs']['folded'])
    P=robot.pose(dict(zip(names,map(float,q))));middle=np.array(entry['predictor_inputs']['folded_midpoint_m']);local=P[:3,:3].T@(middle-P[:3,3])
    offset=-P[:3,:3]@local;away=C[:2]-B[:2]
    angle=float(np.arctan2(away[1],away[0])-np.arctan2(offset[1],offset[0]));angle=float(np.arctan2(np.sin(angle),np.cos(angle)))
    arm=layout.groups['right_arm'];ai=[names.index(n) for n in arm]
    # Ground truth enters only below the fully specified legal yaw rule.
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:bp=f['objects/obj_212_basket_1/pose_world'][tick]
    _,box_model,asset=load_box_mesh();box=fcl.CollisionObject(box_model,fcl.Transform(Rotation.from_quat(bp[3:7]).as_matrix(),bp[:3]))
    BR=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);BT=np.array([.5,-.43,.75])
    def offline_box_gap(target):
        poses=g.poses(dict(zip(names,map(float,target))));nearest=[]
        for name,body in zip(g.names,g.models):
            if name.startswith(('left_','L_')):continue
            T=poses[name];o=fcl.CollisionObject(body,fcl.Transform(BR@T[:3,:3],BR@T[:3,3]+BT));r=fcl.CollisionResult()
            fcl.collide(o,box,fcl.CollisionRequest(),r)
            gap=0. if r.is_collision else max(0.,float(fcl.distance(o,box,fcl.DistanceRequest(),fcl.DistanceResult())))
            nearest.append((gap,name,bool(r.is_collision)))
        return min(nearest)
    cases=[]
    candidates=[('inherited_fixed_R',0.)]+[(f'partial_away_{degrees}',float(np.sign(angle)*np.deg2rad(degrees))) for degrees in [30,60,90,120]]+[('away_from_legal_box',angle)]
    for label,yaw in candidates:
        R=Rotation.from_euler('z',yaw).as_matrix()@P[:3,:3]
        goals=[('preshape_rotation',P[:3,3]),('pregrasp',C-R@local+[0,0,.07]),('descend',C-R@local)]
        previous=folded.copy();stages=[]
        for phase,goal in goals:
            endpoint=routes.solve(dict(zip(names,map(float,previous))),arm,previous[ai],goal,R,layout.lower[ai]+1e-5,layout.upper[ai]-1e-5)
            if endpoint is None:stages.append(dict(phase=phase,endpoint_found=False));break
            target=folded.copy();target[ai]=endpoint;valid,bad,n=checked(g,names,previous,target)
            samples=max(2,int(np.ceil(np.max(abs(target-previous))/.04))+1)
            gaps=[offline_box_gap(previous+u*(target-previous)) for u in np.linspace(0,1,samples)]
            minimum=min(gaps)
            stages.append(dict(phase=phase,endpoint_found=True,goal_m=np.asarray(goal).tolist(),target=target.tolist(),nominal_robot_path_valid=valid,blocking_pairs=bad,
                               offline_box_path_min_gap_mm=minimum[0]*1000,nearest_link=minimum[1],offline_box_intersection=any(x[2] for x in gaps),offline_box_path_samples=samples))
            previous=target
            if not valid:break
        cases.append(dict(case=label,yaw_rad=yaw,legal_palm_projection_away_from_sphere_mm=float(np.dot((-R@local)[:2],away/np.linalg.norm(away))*1000),stages=stages))
    result=dict(card=cid,tick=tick,legal_sphere=C.tolist(),legal_box=B.tolist(),box_source_tick=old['tick'],
                inherited_offset_xy_m=offset[:2].tolist(),sphere_away_from_box_xy_m=away.tolist(),away_yaw_rad=angle,cases=cases,
                source_sha256=sha(run/'policy.log'),box_asset_sha256=sha(asset),
                scope='Yaw determined solely from preaction legal sphere/box estimates and nominal hand geometry, before loading private box pose. Same named joint bounds/solver and full M path checks. Recorded box mesh evaluates a stationary counterfactual only; no physical execution, native contact-force, or online truth claim. Descent endpoint probes before the inherited support clamp.')
    destination=SP/f'{cid}_away_box_yaw_probe.json'
    if destination.exists():destination=SP/f'{cid}_away_box_yaw_family_probe.json'
    write(destination,result)
    print({k:v for k,v in result.items() if k!='cases'},flush=True)
    for case in cases:print(case['case'],case['yaw_rad'],[{k:v for k,v in s.items() if k!='target'} for s in case['stages']],flush=True)
    return result


if __name__=='__main__':inspect(sys.argv[1])
