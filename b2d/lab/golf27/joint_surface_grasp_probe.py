"""Actual-surface grasp fitting with separate collision and table/force checks."""
import sys,time
import numpy as np
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,lines
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP
from .grasp_wrench_probe import support

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1'))
    from robot import Robot
    from contact_search import fit_contacts
    from mesh_contact import local_meshes,sphere_link,internal_intersections
    robot=Robot(URDF);g=Geometry();c=read(SP/'cards/G021.json');run=LAB/'runs'/c['run_id'];layout=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');base=dict(zip(layout['active_joint_names'],lines(run/'audit/attempt27_layers.jsonl')[0]['q']));prior=read(PROJECT/'research/work/reach27/B/rep1/golf_goalset_v6/golf_prior.json');begin=time.monotonic();fits=fit_contacts(robot,g,layout,base,prior);rows=[];plans=[];normals=[]
    for i in range(1024):
        z=1-2*(i+.5)/1024;phi=i*np.pi*(3-np.sqrt(5));normals.append([np.sqrt(1-z*z)*np.cos(phi),np.sqrt(1-z*z)*np.sin(phi),z])
    normals=np.array(normals)
    for row in fits:
        named=row.pop('named');meshes=local_meshes(g,robot,named);C=np.array(row['center_local_m']);radius=row['radius_m'];contacts=[];penetrations=[]
        for link,vertices,faces in meshes:
            check=sphere_link(vertices,faces,C,radius)
            if check['inner_collision']:penetrations.append(dict(link=link,**check))
            if not check['inner_collision'] and check['surface_gap_m']<=.0005:contacts.append(dict(link=link,**check))
        collisions=internal_intersections(g,meshes);row.update(penetrations=penetrations,internal_intersections=collisions,contacts=contacts,accepted=False)
        if penetrations or collisions:row['reason']='nominal_intersection';rows.append(row);continue
        points=np.concatenate([v for _,v,_ in meshes]);gaps=((points-C)@normals.T).min(0)+radius;order=np.argsort(-gaps);row['maximum_table_clearance_m']=float(gaps.max())
        for oi in order[:80]:
            if gaps[oi]<.005:break
            rot,_=Rotation.align_vectors([[0.,0.,1.]],[normals[oi]]);R=rot.as_matrix();force=support([x['normal_local'] for x in contacts],R,radius,.3)
            if force['feasible'] and force['normal_force_per_unit_weight']<=20:
                plan=dict(center_local_m=C.tolist(),radius_m=radius,closed_hand={k:float(named[k]) for k in layout['groups']['right_hand']},orientation=R.tolist(),nominal_table_clearance_m=float(gaps[oi]),gravity_support=force);plans.append(plan);row.update(accepted=True,reason='closed_endpoint_only',plan=plan);break
        if not row['accepted']:row['reason']='no_table_clear_low_friction_support'
        rows.append(row);print(row['index'],row['reason'],round(row['maximum_table_clearance_m']*1000,1),flush=True)
    write(SP/'joint_surface_grasp_probe.json',dict(rows=rows,plans=plans,searches=len(fits),accepted_closed_endpoints=len(plans),elapsed_s=time.monotonic()-begin,simulation_calls=0,truth_used=False,scope='finite actual-surface thumb/index fit, explicit collision and table orientation; no approach, open sweep, observation admission or force-control realization'))
    print('finished',len(fits),'closed_nominal',len(plans),'seconds',time.monotonic()-begin,flush=True)

if __name__=='__main__':main()
