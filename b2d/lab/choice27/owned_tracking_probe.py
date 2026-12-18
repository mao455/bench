"""Reconstruct the first independent-arm tracking rejection from logged legal goals."""
import sys
import h5py
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.reach27.geometry import events
from b2d.control import JointLayout
from .state import SP, CANDIDATES


def inspect(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0]
    ev=events(run,ep)
    trigger=next((e for e in ev if e['skill_event']=='choice27_supported_takeover'),None)
    failure=next((e for e in ev if e['skill_event']=='choice27_capture_exit' and e['reason']=='arm_tracking_requires_parent_recovery'),None)
    if failure is None:return dict(card=cid,status='no_tracking_exit')
    tick=failure['tick'];start=trigger['tick'];row=next(e for e in ev if e['skill_event']=='choice27_independent_command' and e['tick']==tick)
    if row['phase'] not in ('preshape_observe','align','descend'):return dict(card=cid,status='different_phase_requires_state_reconstruction',phase=row['phase'])
    sys.path.insert(0,str(CANDIDATES/c['option']))
    from robot import Robot
    from path_geometry import Geometry
    from tracking_guard import checked
    urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf'
    robot=Robot(urdf);geometry=Geometry(urdf)
    layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));names=layout.names;arm=layout.groups['right_arm'];ai=[names.index(n) for n in arm]
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        qs=f['robot/qpos'][:];a=f['action/commanded'][:]
    q=qs[tick];last=a[tick-1].astype(float);initial=qs[start];R=robot.pose(dict(zip(names,map(float,initial))))[:3,:3]
    hand={n:float(initial[names.index(n)]) for n in layout.groups['right_hand']}
    for finger in range(2,6):hand[f'right_finger{finger}_joint3']=.6;hand[f'right_finger{finger}_joint4']=.5
    base=last.copy()
    for n,v in hand.items():
        i=names.index(n);base[i]+=np.clip(v-base[i],-.06,.06)
    P=robot.pose(dict(zip(names,map(float,q))));issued=robot.pose(dict(zip(names,map(float,last))))
    origin=issued[:3,3] if row['phase'] in ('align','descend','close') else P[:3,3]
    goal=np.array(row['goal_m']);delta=goal-origin;step=delta*min(1.,.005/max(np.linalg.norm(delta),1e-9))
    seed=base[ai];lo=np.maximum(layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(layout.upper[ai]-1e-5,seed+.04)
    alternatives=[]
    for scale in [1.,.5,.25,0.]:
        ref=origin+scale*step
        def residual(x):
            trial=dict(zip(names,map(float,base)));trial.update(zip(arm,x));T=robot.pose(trial)
            return np.r_[T[:3,3]-ref,.12*Rotation.from_matrix(R.T@T[:3,:3]).as_rotvec(),.002*(x-seed)]
        fit=least_squares(residual,np.maximum(lo+1e-7,np.minimum(hi-1e-7,seed)),bounds=(lo,hi),max_nfev=20)
        target=base.copy();target[ai]=fit.x;err=abs(target[ai]-q[ai]);j=ai[int(err.argmax())];valid,bad,n=checked(geometry,names,q,target)
        alternatives.append(dict(reference_step_scale=scale,joint=names[j],q_rad=float(q[j]),previous_target_rad=float(last[j]),proposed_target_rad=float(target[j]),
                                 maximum_arm_tracking_rad=float(err.max()),passes_original008=bool(err.max()<=.08),
                                 nominal_path_valid=valid,path_samples=n,blocking_pairs=bad,target=target.tolist()))
    history=[]
    for t in range(max(0,tick-6),min(len(qs),tick+4)):
        errors=abs(a[max(0,t-1),ai]-qs[t,ai]);j=ai[int(errors.argmax())]
        history.append(dict(tick=t,joint=names[j],q_rad=float(qs[t,j]),previous_target_rad=float(a[max(0,t-1),j]),tracking_rad=float(errors.max())))
    result=dict(card=cid,tick=tick,phase=row['phase'],source_sha256=sha(run/'policy.log'),
                original_guard_rad=.08,original_rejection_reproduced=alternatives[0]['maximum_arm_tracking_rad']>.08,
                actual_issued_equals_previous=bool(np.array_equal(a[tick],a[tick-1])),
                measured_goal_error_mm=float(np.linalg.norm(P[:3,3]-goal)*1000),support_m=row['support_z_m'],minimum_finger_z_m=row['minimum_finger_z_m'],
                history=history,alternatives=alternatives,
                scope='Actual legal q/issued commands plus logged current goal and initial pose reconstruct original solve. Smaller reference steps are numerical counterfactuals, not executed recovery. No contact-force cause inferred.')
    write(SP/f'{cid}_owned_tracking_probe.json',result)
    print({k:v for k,v in result.items() if k not in ('alternatives','history')})
    for x in alternatives:print({k:v for k,v in x.items() if k!='target'})
    return result


if __name__=='__main__':inspect(sys.argv[1])
