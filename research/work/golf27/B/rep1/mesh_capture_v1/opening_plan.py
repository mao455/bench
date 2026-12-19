"""Fit an opening and check the entire sampled closure of a nominal grasp."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from mesh_contact import local_meshes,sphere_link,internal_intersections


def opening(robot,geometry,layout,base,plan,support):
    names=layout['active_joint_names'];lower=dict(zip(names,layout['lower']));upper=dict(zip(names,layout['upper']));closed=dict(base,**plan['closed_hand']);opened=closed.copy();C=np.array(plan['center_local_m']);radius=plan['radius_m'];inverse=np.linalg.inv(robot.pose(closed));records=[]
    closed_meshes={n:(v,f) for n,v,f in local_meshes(geometry,robot,closed)}
    for finger in [1,2]:
        link=f'right_finger{finger}_tip_link';v,f=closed_meshes[link];normal=np.array(sphere_link(v,f,C,radius)['normal_local']);tip=(inverse@robot.pose(closed,link))[:3,3];target=tip+.020*normal;keys=[f'right_finger{finger}_joint{j}' for j in range(1,5)];seed=np.array([closed[k] for k in keys]);lo=np.array([lower[k]+.08 for k in keys]);hi=np.array([upper[k]-.08 for k in keys])
        def residual(x):
            q=opened.copy();q.update(zip(keys,x));position=(inverse@robot.pose(q,link))[:3,3];return np.r_[position-target,.0001*(x-seed)]
        fit=least_squares(residual,seed,bounds=(lo,hi),max_nfev=100);error=float(np.linalg.norm(residual(fit.x)[:3]));opened.update(zip(keys,fit.x));records.append(dict(finger=finger,tip_error_m=error,nfev=fit.nfev))
    if any(x['tip_error_m']>.004 for x in records):return None,dict(reason='finite_opening_fit_missed',fits=records)
    sweep=[];cloud=[];closed_contacts=[]
    for alpha in np.linspace(0,1,21):
        q=base.copy();q.update({k:float((1-alpha)*opened[k]+alpha*closed[k]) for k in plan['closed_hand']});meshes=local_meshes(geometry,robot,q);penetrations=[];contacts=[];minimum=float('inf')
        for link,v,f in meshes:
            check=sphere_link(v,f,C,radius);minimum=min(minimum,check['surface_gap_m'])
            if check['inner_collision']:penetrations.append(link)
            if not check['inner_collision'] and check['surface_gap_m']<=.0005:contacts.append(check['normal_local'])
        pairs=internal_intersections(geometry,meshes);sweep.append(dict(alpha=float(alpha),minimum_sphere_gap_m=minimum,penetrations=penetrations,internal_intersections=pairs));cloud.extend(v for _,v,_ in meshes)
        if alpha==1:closed_contacts=contacts
    if any(x['penetrations'] or x['internal_intersections'] for x in sweep):return None,dict(reason='sampled_closure_intersection',fits=records,sweep=sweep)
    if sweep[0]['minimum_sphere_gap_m']<.005:return None,dict(reason='opening_sphere_gap_too_small',fits=records,sweep=sweep)
    normals=[]
    for k in range(1024):
        z=1-2*(k+.5)/1024;phi=k*np.pi*(3-np.sqrt(5));normals.append([np.sqrt(1-z*z)*np.cos(phi),np.sqrt(1-z*z)*np.sin(phi),z])
    normals=np.array(normals);points=np.concatenate(cloud);gaps=((points-C)@normals.T).min(0)+radius;selected=None
    for i in np.argsort(-gaps):
        if gaps[i]<.005:break
        rotation,_=Rotation.align_vectors([[0.,0.,1.]],[normals[i]]);R=rotation.as_matrix();force=support(closed_contacts,R,radius,.3)
        if force['feasible'] and force['normal_force_per_unit_weight']<=20:
            selected=dict(plan,open_hand={k:float(opened[k]) for k in plan['closed_hand']},orientation=R.tolist(),sampled_table_clearance_m=float(gaps[i]),gravity_support=force);break
    report=dict(reason='sampled_open_close_geometry' if selected else 'no_common_open_close_table_orientation',fits=records,sweep=sweep,maximum_common_table_gap_m=float(gaps.max()),scope='21 closure samples, current nominal meshes; not continuous collision freedom or dynamic capture robustness')
    return selected,report
