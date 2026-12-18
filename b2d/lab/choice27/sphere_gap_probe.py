"""Independent nominal hand-to-sphere gaps; neither native contact nor online input."""
import sys
import h5py,numpy as np,fcl
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP

def main(cid):
    sys.path.insert(0,str(PROJECT/'data/Bench2Dex'))
    from success.state_utils import quat_rotate_vector
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];ep=card['episodes'][0]
    names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names'];g=Geometry();ev=events(run,ep)
    entry=next(e for e in ev if e['skill_event'] in ['choice27_residual_brake_trigger','choice27_preshape_trigger','choice27_supported_takeover']);trigger=entry['input_cutoff_tick'];horizon=101 if entry['skill_event']=='choice27_supported_takeover' else 81 if entry['skill_event']=='choice27_preshape_trigger' else 56
    R=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);T=np.array([.5,-.43,.75]);rows=[]
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        for tick in range(trigger-5,min(trigger+horizon,len(f['robot/qpos'])),5):
            C=R.T@(quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][tick],[-.0065395,-.0304375,.0209435])-T)
            ball=fcl.CollisionObject(fcl.Sphere(.021),fcl.Transform(np.eye(3),C));states={}
            for kind,key in [('measured','robot/qpos'),('issued','action/commanded')]:
                poses=g.poses(dict(zip(names,map(float,f[key][tick]))));gaps=np.full(5,np.inf);closest=[None]*5
                for name,model in zip(g.names,g.models):
                    if not name.startswith('right_finger'):continue
                    j=int(name.split('_')[1].removeprefix('finger'))-1;P=poses[name]
                    obj=fcl.CollisionObject(model,fcl.Transform(P[:3,:3],P[:3,3]));result=fcl.CollisionResult()
                    fcl.collide(obj,ball,fcl.CollisionRequest(),result)
                    distance=0. if result.is_collision else max(0.,float(fcl.distance(obj,ball,fcl.DistanceRequest(),fcl.DistanceResult())))
                    if distance<gaps[j]:gaps[j]=distance;closest[j]=name
                states[kind]=dict(gap_mm=(gaps*1000).tolist(),closest_links=closest,palm_m=poses['right_palm_link'][:3,3].tolist())
            rows.append(dict(tick=tick,sphere_center_m=C.tolist(),states=states))
    result=dict(card=cid,trigger=trigger,rows=rows,scope='Independent offline truth-centered21mm sphere versus nominal collision mesh/FK. Zero gap is model intersection, NOT native contact/force evidence. Never fed to controller.')
    write(SP/f'{cid}_sphere_gap_probe.json',result)
    for row in rows:print(cid,row['tick'],'measured_mm',np.round(row['states']['measured']['gap_mm'],2),'issued_mm',np.round(row['states']['issued']['gap_mm'],2))

if __name__=='__main__':
    for cid in sys.argv[1:]:main(cid)
