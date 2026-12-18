"""Offline alternative: combine legal yaw with lateral transit before vertical approach."""
import sys,time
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
 from routes import Routes
 from tracking_guard import checked
 ev=events(run,c['episodes'][0]);e=next(e for e in ev if e['skill_event']=='choice27_yaw_rescue_prediction' and e['selected'] is not None);v=e['original_prediction']['predictor_inputs'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));names=layout.names;arm=layout.groups['right_arm'];ai=[names.index(n) for n in arm];urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf);g=routes.geometry;context=read(SP/f'{cid}_route_feasibility_probe.json');box=context['box'];surface=context['support_z_m'];R=np.asarray(e['selected']['R']);start=np.asarray(v['q_measured']);folded=np.asarray(v['folded']);P=robot.pose(dict(zip(names,start)));goal=np.asarray(e['stages'][1]['goal_m']);cases=[];begin=time.monotonic()
 for fraction in [0.,.5,1.]:
  transit=goal.copy();transit[2]=P[2,3]+fraction*(goal[2]-P[2,3])
  for seedname,seed in [('current',folded),('rotation',np.asarray(e['stages'][0]['target'])),('align',np.asarray(e['stages'][1]['target']))]:
   fit=routes.solve(dict(zip(names,start)),arm,seed[ai],transit,R,layout.lower[ai]+1e-5,layout.upper[ai]-1e-5);case=dict(transit_m=transit.tolist(),fraction=fraction,seed=seedname,endpoint=fit is not None,complete=False);cases.append(case)
   if fit is None:continue
   target=folded.copy();target[ai]=fit;valid,bad,samples=checked(g,names,start,target);env=environment_path(g,names,start,target,box,surface);case.update(M=bool(valid),blocking_pairs=bad,environment=env,target=target.tolist())
   if not valid or not env['clear']:continue
   q=target.copy();steps=[];stages=[]
   for stage in e['stages'][1:]:
    final=np.asarray(stage['goal_m']);reached=False
    for age in range(90):
     T=robot.pose(dict(zip(names,q)));error=float(np.linalg.norm(final-T[:3,3]));tol=.01 if stage['phase']=='align' else .008
     if error<tol:reached=True;break
     seed=q[ai].copy();lo=np.maximum(layout.lower[ai]+1e-5,seed-.04);hi=np.minimum(layout.upper[ai]-1e-5,seed+.04);delta=final-T[:3,3];ref=T[:3,3]+delta*min(1.,.005/max(np.linalg.norm(delta),1e-9));candidate=q.copy()
     def residual(x):
      trial=dict(zip(names,candidate));trial.update(zip(arm,x));T1=robot.pose(trial);return np.r_[T1[:3,3]-ref,.12*Rotation.from_matrix(R.T@T1[:3,:3]).as_rotvec(),.002*(x-seed)]
     fit=least_squares(residual,np.maximum(lo+1e-7,np.minimum(hi-1e-7,seed)),bounds=(lo,hi),max_nfev=20);candidate[ai]=fit.x;valid,bad,samples=checked(g,names,q,candidate);env=environment_path(g,names,q,candidate,box,surface);steps.append(dict(phase=stage['phase'],age=age,path_valid=bool(valid),environment=env,target=candidate.tolist()));q=candidate
     if not valid or not env['clear']:break
    stages.append(dict(phase=stage['phase'],reached=reached,ticks=age,error_mm=error*1000))
    if not reached:break
   ticks=int(np.ceil(np.max(abs(target[ai]-np.asarray(v['last_issued'])[ai]))/.04));case.update(transit_ticks=ticks,stages=stages,steps=steps,complete=bool(len(stages)==2 and all(x['reached'] for x in stages)),required_ticks=ticks+len(steps)+70,remaining=v['remaining_owned_ticks'])
 feasible=[x for x in cases if x['complete'] and x['required_ticks']<=x['remaining']];best=min(feasible,key=lambda x:x['required_ticks']) if feasible else None;out=dict(card=cid,tick=e['tick'],cases=cases,selected=best,seconds=time.monotonic()-begin,scope='All search inputs are archived legal RGB box/sphere and measured q/issued targets. Three transit heights and three existing seeds, no native geometry/score. Full nominal joint transit and subsequent existing5mmCartesian paths tested; ideal tracking only, online observation arrival and real contacts unknown.70reserve includes20close40trial10settling exactly once.');write(SP/f'{cid}_raised_yaw_route_probe.json',out)
 for x in cases:print(cid,x['fraction'],x['seed'],x['endpoint'],x.get('M'),x.get('environment'),x['complete'],x.get('required_ticks'),flush=True)
 print('best',None if best is None else [best['fraction'],best['seed'],best['required_ticks']],out['seconds'],flush=True)

if __name__=='__main__':probe(sys.argv[1])
