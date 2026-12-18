"""Reconstruct issued-command plateaus in independent descent, without rerunning physics."""
import sys
import numpy as np,h5py
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.control import JointLayout
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES


def main(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
    start=next(e['tick'] for e in ev if e['skill_event']=='choice27_supported_takeover')
    rows=[e for e in ev if e['skill_event']=='choice27_independent_command' and e['phase']=='descend']
    sys.path.insert(0,str(CANDIDATES/c['option']));from robot import Robot;from path_geometry import Geometry;from tracking_guard import checked
    urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);g=Geometry(urdf)
    l=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));names=l.names;arm=l.groups['right_arm'];ai=[names.index(n) for n in arm]
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
    R=robot.pose(dict(zip(names,map(float,q[start]))))[:3,:3]
    yaws=[e for e in ev if e['skill_event']=='choice27_away_prediction' and e['selected'] is not None]
    if yaws:R=np.asarray(yaws[0]['selected']['R'])
    hand={n:float(q[start,names.index(n)]) for n in l.groups['right_hand']}
    for i in range(2,6):hand[f'right_finger{i}_joint3']=.6;hand[f'right_finger{i}_joint4']=.5
    selected=[e for e in rows if e['tick'] in [rows[0]['tick'],450,455,456,460,480,520,rows[-1]['tick']]];results=[]
    for e in selected:
        t=e['tick'];last=a[t-1].astype(float);base=last.copy();measured=q[t]
        for n,v in hand.items():j=names.index(n);base[j]+=np.clip(v-base[j],-.06,.06)
        issued=robot.pose(dict(zip(names,map(float,last))));P=robot.pose(dict(zip(names,map(float,measured))));goal=np.array(e['goal_m']);delta=goal-issued[:3,3];ref=issued[:3,3]+delta*min(1.,.005/max(np.linalg.norm(delta),1e-9))
        seed=base[ai];lo=np.maximum(l.lower[ai]+1e-5,seed-.04);hi=np.minimum(l.upper[ai]-1e-5,seed+.04);alternatives=[]
        for weight in [.12,.06,.03,0.]:
            def residual(x):
                d=dict(zip(names,map(float,base)));d.update(zip(arm,x));T=robot.pose(d)
                return np.r_[T[:3,3]-ref,weight*Rotation.from_matrix(R.T@T[:3,:3]).as_rotvec(),.002*(x-seed)]
            fit=least_squares(residual,np.maximum(lo+1e-7,np.minimum(hi-1e-7,seed)),bounds=(lo,hi),max_nfev=20)
            target=base.copy();target[ai]=fit.x;T=robot.pose(dict(zip(names,map(float,target))));valid,bad,n=checked(g,names,measured,target)
            alternatives.append(dict(orientation_weight=weight,status=int(fit.status),message=fit.message,nfev=int(fit.nfev),optimality=float(fit.optimality),target=target.tolist(),actual_issued_error_rad=float(np.max(abs(target-a[t]))),proposed_step_rad=float(np.max(abs(target-last))),tracking_rad=float(np.max(abs(target[ai]-measured[ai]))),path_valid=bool(valid),blocking_pairs=bad,ref_position_error_mm=float(np.linalg.norm(T[:3,3]-ref)*1000),goal_progress_mm=float((np.linalg.norm(issued[:3,3]-goal)-np.linalg.norm(T[:3,3]-goal))*1000),orientation_error_rad=float(np.linalg.norm(Rotation.from_matrix(R.T@T[:3,:3]).as_rotvec())),joint_range_margins_rad={n:float(min(target[j]-l.lower[j],l.upper[j]-target[j])) for n,j in zip(arm,ai)}))
        results.append(dict(tick=t,measured_goal_error_mm=float(np.linalg.norm(P[:3,3]-goal)*1000),issued_goal_error_mm=float(np.linalg.norm(issued[:3,3]-goal)*1000),actual_command_step_rad=float(np.max(abs(a[t]-a[t-1]))),alternatives=alternatives))
    out=dict(card=cid,rows=results,source_sha256=sha(run/'policy.log'),scope='Numerical production IK reconstruction from current measured q, last issued target, logged legal goal and initial/selected wrist orientation. Alternate orientation weights are diagnostics only, not complete grasp or environment-safe paths. No physics or protection changed.')
    write(SP/f'{cid}_owned_solver_plateau_probe.json',out)
    for row in results:
        print(row['tick'],'measured/issued goal mm',row['measured_goal_error_mm'],row['issued_goal_error_mm'])
        for a in row['alternatives']:print({k:v for k,v in a.items() if k not in ['target','joint_range_margins_rad','blocking_pairs']})


if __name__=='__main__':main(sys.argv[1])
