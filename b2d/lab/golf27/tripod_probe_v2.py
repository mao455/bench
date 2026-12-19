"""Three-finger search with bounded folding of inactive digits, independent of evaluated object truth.

This is an offline alternative to repeatedly increasing a two-finger preload.
Closed endpoints remain provisional until opening, approach and control checks.
"""
import sys,time,itertools
import numpy as np,trimesh
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import Geometry,URDF
from .grasp_wrench_probe import support
from .state import SP


def main():
    root=PROJECT/'research/work/golf27/B/rep1/mesh_preload_v1'
    sys.path.insert(0,str(root));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1'))
    from robot import Robot
    from mesh_contact import local_meshes,sphere_link,internal_intersections
    robot=Robot(URDF);geometry=Geometry();prior=read(root/'mesh_nominal_grasps.json')['plans'][0]
    c=read(SP/'cards/G038.json');run=LAB/'runs'/c['run_id'];layout=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')
    names=layout['active_joint_names'];base=dict(zip(names,lines(run/'audit/attempt27_layers.jsonl')[0]['q']))
    lower=dict(zip(names,layout['lower']));upper=dict(zip(names,layout['upper']));keys=[f'right_finger{k}_joint{j}' for k in [1,2,3] for j in range(1,5)]
    inverse=np.linalg.inv(robot.pose(base));meshes={}
    for k in [1,2,3]:
        i=geometry.names.index(f'right_finger{k}_tip_link');v,f=geometry.meshes[i];meshes[k]=trimesh.Trimesh(v,f,process=False)
    lo=np.r_[[lower[k]+.08 for k in keys],[.02,-.04,.07]];hi=np.r_[[upper[k]-.08 for k in keys],[.14,.10,.18]]
    normals=[]
    for i in range(512):
        z=1-2*(i+.5)/512;phi=i*np.pi*(3-np.sqrt(5));normals.append([np.sqrt(1-z*z)*np.cos(phi),np.sqrt(1-z*z)*np.sin(phi),z])
    normals=np.asarray(normals);rows=[];plans=[];begin=time.monotonic()
    for index,(closure,opposition,distal,fold) in enumerate(itertools.product([.65,.95,1.2],[.08,.35],[.15,.6],[.45,.8,1.1])):
        if time.monotonic()-begin>300:break
        fixed=dict(base,**prior['closed_hand'])
        for inactive in [4,5]:
            for joint in [1,3,4]:
                name=f'right_finger{inactive}_joint{joint}';fixed[name]=float(np.clip(fold,lower[name]+.08,upper[name]-.08))
        for k in [1,2,3]:
            fixed[f'right_finger{k}_joint1']=closure;fixed[f'right_finger{k}_joint3']=distal;fixed[f'right_finger{k}_joint4']=distal
        fixed['right_finger1_joint2']=opposition
        seed=np.clip(np.r_[[fixed[k] for k in keys],prior['center_local_m']],lo+1e-6,hi-1e-6)
        def unpack(x):return dict(fixed,**dict(zip(keys,x[:12]))),x[12:]
        def residual(x):
            q,C=unpack(x);directions=[];gaps=[]
            for k in [1,2,3]:
                T=inverse@robot.pose(q,f'right_finger{k}_tip_link');local=T[:3,:3].T@(C-T[:3,3]);near,distance,_=trimesh.proximity.closest_point_naive(meshes[k],local[None,:]);d=float(distance[0]);directions.append(T[:3,:3]@(near[0]-local)/max(d,1e-9));gaps.append(d-.0212)
            opposite=directions[1]+directions[2];opposite/=max(np.linalg.norm(opposite),1e-9)
            return np.r_[gaps,.02*(directions[0]+opposite),.01*max(0.,directions[1]@directions[2]-.8),.0001*(x-seed)]
        fit=least_squares(residual,seed,bounds=(lo,hi),max_nfev=100,ftol=1e-7,xtol=1e-7,gtol=1e-7)
        named,C=unpack(fit.x);links=local_meshes(geometry,robot,named);checks=[dict(link=n,**sphere_link(v,f,C,.021)) for n,v,f in links];penetrations=[x for x in checks if x['inner_collision']];contacts=[x for x in checks if not x['inner_collision'] and x['surface_gap_m']<=.0005];collisions=internal_intersections(geometry,links);row=dict(index=index,nfev=int(fit.nfev),seed=[closure,opposition,distal,fold],center_local_m=C.tolist(),closed_hand={k:float(named[k]) for k in layout['groups']['right_hand']},contact_error_m=float(np.max(abs(residual(fit.x)[:3]))),penetrations=penetrations,intersections=collisions,contacts=contacts,accepted=False)
        fingers={x['link'].split('_')[1] for x in contacts if 'finger' in x['link']}
        if not penetrations and not collisions and len(fingers)>=3:
            points=np.concatenate([v for _,v,_ in links]);gaps=((points-C)@normals.T).min(0)+.021
            row['maximum_table_clearance_m']=float(gaps.max())
            for i in np.argsort(-gaps):
                if gaps[i]<.010:break
                rot,_=Rotation.align_vectors([[0.,0.,1.]],[normals[i]]);R=rot.as_matrix();force=support([x['normal_local'] for x in contacts],R,.021,.3)
                if force['feasible'] and force['normal_force_per_unit_weight']<=20:
                    plan=dict(center_local_m=C.tolist(),radius_m=.021,closed_hand={k:float(named[k]) for k in layout['groups']['right_hand']},orientation=R.tolist(),nominal_table_clearance_m=float(gaps[i]),gravity_support=force,contact_links=[x['link'] for x in contacts]);plans.append(plan);row.update(accepted=True,plan=plan);break
        rows.append(row);print('tripod',index,'gap_error_mm',round(row['contact_error_m']*1000,3),'penetrations',len(penetrations),'self',len(collisions),'contacts',len(fingers),'best_table_mm',round(row.get('maximum_table_clearance_m',0)*1000,2),'accepted',row['accepted'],flush=True)
    write(SP/'tripod_probe_v2.json',dict(rows=rows,plans=plans,elapsed_s=time.monotonic()-begin,source_grasp_sha256=sha(root/'mesh_nominal_grasps.json'),simulation_calls=0,truth_used=False,scope='finite nominal three-finger surface fit and hypothetical gravity support; not a verified opening, uncertainty envelope, arm route, force realization or actual grasp'))

if __name__=='__main__':main()
