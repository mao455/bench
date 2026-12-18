"""Offline actual five-mm Cartesian parameterization of an already fixed yaw plan."""
import sys
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.control import JointLayout
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from .active_view import environment_path


def probe(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];sys.path.insert(0,str(CANDIDATES/c['option']));from robot import Robot
    from tracking_guard import checked
    from b2d.lab.reach27.geometry import Geometry
    ev=events(run,c['episodes'][0]);e=next(e for e in ev if e['skill_event']=='choice27_yaw_rescue_prediction' and e['selected'] is not None);v=e['original_prediction']['predictor_inputs'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));names=layout.names;arm=layout.groups['right_arm'];ai=[names.index(n) for n in arm];g=Geometry();robot=Robot(PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf');receipt=read(SP/f'{cid}_route_feasibility_probe.json');box=receipt['box'];surface=receipt['support_z_m'];R=np.asarray(e['selected']['R']);q=np.asarray(e['stages'][0]['target']);rows=[];stage_rows=[]
    for stage in e['stages'][1:]:
        goal=np.asarray(stage['goal_m']);reached=False
        for age in range(90):
            P=robot.pose(dict(zip(names,q)));error=float(np.linalg.norm(goal-P[:3,3]));tol=.01 if stage['phase']=='align' else .008
            if error<tol:reached=True;break
            seed=q[ai].copy();lo=np.maximum(layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(layout.upper[ai]-1e-5,seed+.04);delta=goal-P[:3,3];ref=P[:3,3]+delta*min(1.,.005/max(np.linalg.norm(delta),1e-9));target=q.copy()
            def residual(x):
                trial=dict(zip(names,target));trial.update(zip(arm,x));T=robot.pose(trial);return np.r_[T[:3,3]-ref,.12*Rotation.from_matrix(R.T@T[:3,:3]).as_rotvec(),.002*(x-seed)]
            fit=least_squares(residual,np.maximum(lo+1e-7,np.minimum(hi-1e-7,seed)),bounds=(lo,hi),max_nfev=20);target[ai]=fit.x;valid,bad,samples=checked(g,names,q,target);env=environment_path(g,names,q,target,box,surface);rows.append(dict(phase=stage['phase'],age=age,error_mm=error*1000,path_valid=bool(valid),environment=env,target=target.tolist()));q=target
            if not valid or not env['clear']:break
        stage_rows.append(dict(phase=stage['phase'],reached=reached,ticks=age,last_error_mm=error*1000,stop=rows[-1]['environment']))
        if not reached:break
    rotation=int(np.ceil(np.max(abs(np.asarray(e['stages'][0]['target'])-np.asarray(v['folded'])))/.04));motion=rotation+len(rows);out=dict(card=cid,rotation_ticks=rotation,stages=stage_rows,rows=rows,complete=all(x['reached'] for x in stage_rows) and len(stage_rows)==2,motion_ticks=motion,required_with_original60close_trial_and10settling=motion+70,remaining=v['remaining_owned_ticks'],scope='Fixed model and ideal target following, exact existing5mm/.04rad IK parameterization with originalgeometry/RGBbox/floor. No new observations, no physical response or G claim. Original70tickreserve already contains10settling; an additional10 must not be counted again as established cost.');write(SP/f'{cid}_cartesian_yaw_probe.json',out);print({k:v for k,v in out.items() if k!='rows'},flush=True)

if __name__=='__main__':probe(sys.argv[1])
