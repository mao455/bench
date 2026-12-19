"""Conditional gravity-support feasibility of mesh grasps; not measured forces."""
import sys,itertools
import numpy as np,fcl
from scipy.optimize import linprog
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP

def support(normal_directions,rotation,radius,mu):
    columns=[]
    for local in normal_directions:
        n=np.asarray(rotation)@np.asarray(local);axis=np.array([1.,0.,0.]) if abs(n[0])<.8 else np.array([0.,1.,0.]);u=np.cross(n,axis);u/=np.linalg.norm(u);v=np.cross(n,u)
        for angle in np.linspace(0,2*np.pi,8,endpoint=False):
            force=-n+mu*(np.cos(angle)*u+np.sin(angle)*v);torque=np.cross(radius*n,force)/radius;columns.append(np.r_[force,torque])
    if not columns:return dict(feasible=False,reason='no_nominal_contacts')
    A=np.array(columns).T;fit=linprog(np.ones(A.shape[1]),A_eq=A,b_eq=[0,0,1,0,0,0],bounds=(0,None),method='highs')
    return dict(feasible=bool(fit.success),normal_force_per_unit_weight=None if not fit.success else float(fit.fun),status=int(fit.status),scope='existence of hypothetical friction-cone forces at nominal contacts; position controller has not been shown to realize them')

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'));from robot import Robot
    G=Geometry();robot=Robot(URDF);c=read(SP/'cards/G021.json');run=LAB/'runs'/c['run_id'];names=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json')['active_joint_names'];base=dict(zip(names,lines(run/'audit/attempt27_layers.jsonl')[0]['q']));source=SP/'mesh_grasp_probe.json';rows=[];request=fcl.DistanceRequest(enable_nearest_points=True)
    for group in read(source)['rows']:
        for index,plan in enumerate(group['plans']):
            q=dict(base,**plan['closed_hand']);opened=dict(base,**plan['open_hand']);self_collisions=G.check(q)['intersections']+G.check(opened)['intersections'];P=robot.pose(q);inverse=np.linalg.inv(P);poses=G.poses(q);C=np.array(plan['center_local_m']);radius=plan['radius_m'];sphere=fcl.CollisionObject(fcl.Sphere(radius-.001),fcl.Transform(np.eye(3),C));contacts=[]
            for i,name in enumerate(G.names):
                if not name.startswith(('right_finger','right_palm')):continue
                T=inverse@poses[name];obj=fcl.CollisionObject(G.models[i],fcl.Transform(T[:3,:3],T[:3,3]));result=fcl.DistanceResult();distance=fcl.distance(sphere,obj,request,result)
                if 0<=distance<=.005:
                    direction=np.array(result.nearest_points[1])-C;length=np.linalg.norm(direction)
                    if length>1e-8:contacts.append(dict(link=name,normal_local=(direction/length).tolist(),outer_sphere_gap_m=float(distance-.001)))
            strict=[x['normal_local'] for x in contacts if x['outer_sphere_gap_m']<=.0005];potential=[x['normal_local'] for x in contacts];forces={str(mu):support(strict,plan['orientation'],radius,mu) for mu in [.3,.5,.8]};potential_forces={str(mu):support(potential,plan['orientation'],radius,mu) for mu in [.3,.5,.8]}
            rows.append(dict(style=group['style'],blend=group['blend'],plan_index=index,contacts=contacts,self_collision_pairs=self_collisions,table_clearance_m=plan['nominal_table_clearance_m'],strict_contact_count=len(strict),gravity_support=forces,potential_after_gap_closure=potential_forces,plan=plan))
    write(SP/'grasp_wrench_probe.json',dict(source_sha256=sha(source),rows=rows,simulation_calls=0,force_truth_used=False,scope='8-ray Coulomb cone sensitivity atmu0.3/0.5/0.8; static nominal feasibility, not inferred contact force, actual friction, or dynamic success'))
    for mu in ['0.3','0.5','0.8']:
        usable=[r for r in rows if not r['self_collision_pairs'] and r['table_clearance_m']>=.010 and r['gravity_support'][mu]['feasible']];potential=[r for r in rows if not r['self_collision_pairs'] and r['table_clearance_m']>=.010 and r['potential_after_gap_closure'][mu]['feasible']]
        print('mu',mu,'strict',len(usable),'potential_needs_gap_closure',len(potential),'total',len(rows),flush=True)

if __name__=='__main__':main()
