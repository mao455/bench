"""Search joint/center contact configurations instead of reusing a fixed hand.

Offline finite geometry optimization only. No candidate execution manifest,
object truth, simulator reset, training, or additional policy calls.
"""
import sys,time,itertools
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT,LAB,read,write,lines
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP
from .grasp_wrench_probe import support

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'))
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1'))
    from robot import Robot
    from mesh_contact import audit_pose,local_meshes,sphere_link,internal_intersections
    robot=Robot(URDF);g=Geometry();c=read(SP/'cards/G021.json');run=LAB/'runs'/c['run_id'];layout=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');names=layout['active_joint_names'];base=dict(zip(names,lines(run/'audit/attempt27_layers.jsonl')[0]['q']));lower=dict(zip(names,layout['lower']));upper=dict(zip(names,layout['upper']));hand=layout['groups']['right_hand'];P=robot.pose(base);inverse=np.linalg.inv(P);radius=.021;rows=[];accepted=[];begin=time.monotonic()
    keys=[f'right_finger{k}_joint{j}' for k in [1,2] for j in range(1,5)];lo=np.array([lower[k]+.08 for k in keys]+[.02,-.04,.07]);hi=np.array([upper[k]-.08 for k in keys]+[.14,.10,.18])
    orientations=[]
    for i in range(512):
        z=1-2*(i+.5)/512;phi=i*np.pi*(3-np.sqrt(5));orientations.append([np.sqrt(1-z*z)*np.cos(phi),np.sqrt(1-z*z)*np.sin(phi),z])
    orientations=np.array(orientations)
    prior=read(PROJECT/'research/work/reach27/B/rep1/golf_goalset_v6/golf_prior.json')
    def tip(q,k):return (inverse@robot.pose(q,f'right_finger{k}_tip_link'))[:3,3]
    for index,(closure,opposition,distal,offset) in enumerate(itertools.product([.55,.9,1.2],[.05,.35,.65],[.15,.65],[.005,.010])):
        q=base.copy();q.update(prior['closed_hand'])
        for key in hand:q[key]=float(np.clip(q[key],lower[key]+.08,upper[key]-.08))
        for k in range(1,6):
            q[f'right_finger{k}_joint1']=closure if k<=2 else .1
            q[f'right_finger{k}_joint3']=distal if k<=2 else .6
            q[f'right_finger{k}_joint4']=distal if k<=2 else .6
        q['right_finger1_joint2']=opposition
        C=(tip(q,1)+tip(q,2))/2;seed=np.clip(np.r_[[q[k] for k in keys],C],lo+1e-6,hi-1e-6);direction=tip(q,1)-tip(q,2);direction/=np.linalg.norm(direction)
        def unpack(x):
            named=q.copy();named.update(zip(keys,x[:8]));return named,x[8:]
        def residual(x):
            named,center=unpack(x);a=tip(named,1);b=tip(named,2)
            return np.r_[a-center-(radius+offset)*direction,b-center+(radius+offset)*direction,.0003*(x-seed)]
        fit=least_squares(residual,seed,bounds=(lo,hi),max_nfev=100,ftol=1e-7,xtol=1e-7,gtol=1e-7);named,C=unpack(fit.x);err=float(np.max(abs(residual(fit.x)[:6])));row=dict(index=index,seed=[closure,opposition,distal,offset],fit_error_m=err,nfev=fit.nfev,accepted=False)
        if err>.005:row['reason']='finite_tip_fit_missed';rows.append(row);continue
        meshes=local_meshes(g,robot,named);contacts=[];penetrations=[]
        for link,vertices,faces in meshes:
            check=sphere_link(vertices,faces,C,radius)
            if check['inner_collision']:penetrations.append(link)
            if not check['inner_collision'] and check['surface_gap_m']<=.0005:contacts.append(dict(link=link,**check))
        internal=internal_intersections(g,meshes);row.update(penetrations=penetrations,internal_intersections=internal,contact_links=[v['link'] for v in contacts])
        if penetrations or internal:row['reason']='nominal_intersection';rows.append(row);continue
        points=np.concatenate([v for _,v,_ in meshes]);gaps=((points-C)@orientations.T).min(0)+radius;order=np.argsort(-gaps);best=None
        for oi in order[:40]:
            if gaps[oi]<.005:break
            n=orientations[oi];rot,_=Rotation.align_vectors([[0.,0.,1.]],[n]);R=rot.as_matrix();force=support([x['normal_local'] for x in contacts],R,radius,.3)
            if force['feasible'] and force['normal_force_per_unit_weight']<=20:
                best=dict(center_local_m=C.tolist(),radius_m=radius,closed_hand={k:float(named[k]) for k in hand},orientation=R.tolist(),nominal_table_clearance_m=float(gaps[oi]),gravity_support=force);break
        if best is None:row['reason']='no_table_clear_low_friction_support';rows.append(row);continue
        row.update(accepted=True,reason='closed_endpoint_only',plan=best);accepted.append(best);rows.append(row)
        print(index,'closed_nominal',len(accepted),'clearance_mm',round(best['nominal_table_clearance_m']*1000,1),flush=True)
    write(SP/'joint_grasp_probe.json',dict(rows=rows,accepted_closed_endpoints=len(accepted),plans=accepted,elapsed_s=time.monotonic()-begin,simulation_calls=0,scope='72 finite coupled thumb/index joint-and-center fits; current mesh intersection checks, sampled orientations and hypothetical low-friction forces; no open sweep, arm route, observation robustness or dynamic success',truth_used=False))
    print('finished',len(rows),'closed_nominal',len(accepted),'seconds',time.monotonic()-begin,flush=True)

if __name__=='__main__':main()
