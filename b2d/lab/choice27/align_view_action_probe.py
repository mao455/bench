"""Actual capture solver on a legal alternate view goal, with ideal-following rollout."""
import os,sys
from types import SimpleNamespace
import fcl,h5py,numpy as np
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from .align_view_path_probe import projected_clear


def probe(cid):
 plan=read(SP/f'{cid}_rgb_box_envelope_probe.json');selected=plan['selected']
 if selected is None:print(cid,'abstain_no_model_clear_view');return
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];directory=CANDIDATES/c['option'];sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex')
 from geometric_capture import Capture
 from robot import Robot
 from routes import Routes
 layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));ev=events(run,c['episodes'][0]);commands={e['tick']:e for e in ev if e['skill_event']=='choice27_independent_command'};start=next(e['tick'] for e in ev if e['skill_event']=='choice27_supported_takeover');align=next(e['tick'] for e in ev if e['skill_event']=='choice27_capture_transition' and e['next']=='align');t=plan['tick'];current=commands[t];previous=commands[t-1];urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf);g=routes.geometry;prior=read(directory/'capture_prior.json');source=next((run/'recordings').rglob('*.hdf5'));cases={};box=fcl.CollisionObject(fcl.Box(*plan['envelope_size_m']),fcl.Transform(np.eye(3),plan['nominal_box_center_m']))
 with h5py.File(source) as f:
  initial=f['robot/qpos'][t].astype(float);last=f['action/commanded'][t-1].copy();true_target=f['action/commanded'][t].copy()
  for key in ['A','B']:
   old=dict(center=np.asarray(current['sphere_m']),observed_tick=t-current['observation_age_ticks']);detector=SimpleNamespace(plane=np.array([0.,0.,current['support_z_m']+.75]),memory=SimpleNamespace(select=lambda *args:old),update=lambda *args:old);logs=[];p=SimpleNamespace(robot=robot,routes=routes,layout=layout,t=start+1,last_target=f['action/commanded'][start-1].copy(),golf_observer=detector,golf_local=np.asarray(prior['held_center_local_m']),act_queries=0,measured_step=0.,event=lambda event,**kw:logs.append(dict(skill_event=event,**kw)));cap=Capture(p,Obs(q=f['robot/qpos'][start],rgb={},instruction=''))
   named=dict(zip(layout.names,map(float,f['robot/qpos'][align])));P=robot.pose(named);poses=g.poses(named);middle=(poses['right_finger1_tip_link'][:3,3]+poses['right_finger2_tip_link'][:3,3])/2;cap.local=P[:3,:3].T@(middle-P[:3,3]);cap.phase='align';cap.age=t-align;cap.total=t-start;cap.yaw_decided=True;cap.integrator_announced=True;cap.goal=np.asarray(previous['goal_m']);cap.C=np.asarray(previous['sphere_m']);cap.Ctick=t-1-previous['observation_age_ticks'];p.t=t+1;p.last_target=last.copy();q=initial.copy()
   if key=='B':cap.goal=robot.pose(dict(zip(layout.names,q)))[:3,3]+np.asarray(selected['offset_m'])
   desired=cap.goal.copy();rows=[]
   for i in range(1 if key=='A' else 16):
    target=cap.step(Obs(q=q,rgb={},instruction=''));poses=g.poses(dict(zip(layout.names,map(float,target))));P=robot.pose(dict(zip(layout.names,map(float,target))));clear=True;gap=100.
    for name,body in zip(g.names,g.models):
     if name.startswith(('left_','L_')):continue
     tf=poses[name];obj=fcl.CollisionObject(body,fcl.Transform(tf[:3,:3],tf[:3,3]));res=fcl.CollisionResult();fcl.collide(obj,box,fcl.CollisionRequest(),res);clear=clear and not res.is_collision;dist=0. if res.is_collision else max(0.,float(fcl.distance(obj,box,fcl.DistanceRequest(),fcl.DistanceResult())));gap=min(gap,dist)
    rows.append(dict(rollout_tick=i,target=target.tolist(),command_delta_rad=float(np.max(abs(target-p.last_target))),goal_error_mm=float(np.linalg.norm(P[:3,3]-desired)*1000),box_envelope_clear=bool(clear),box_envelope_gap_mm=gap*1000,visibility=projected_clear(g,poses,cap.C),done=cap.done));q=target.copy();p.last_target=target.astype(np.float32);p.t+=1
    if cap.done:break
   cases[key]=rows
 A=np.asarray(cases['A'][0]['target']);B=np.asarray(cases['B'][0]['target']);result=dict(card=cid,tick=t,baseline_live_error_rad=float(np.max(abs(A-true_target))),first_goal_only_command_difference_rad=float(np.max(abs(A-B))),cases=cases,source_sha256=sha(source),scope='Actual Capture.step at recorded stale align, only alternate desired view pose changes. Baseline must reproduce actual command. Subsequent B ticks assume perfect target following, NOT simulator feedback, observations, or success. Logged current stale model stays stale. Box test is legal initial RGB envelope, never native box truth.')
 write(SP/f'{cid}_align_view_action_probe.json',result);print(cid,'baseline',result['baseline_live_error_rad'],'firstdifference',result['first_goal_only_command_difference_rad'],'end_error',cases['B'][-1]['goal_error_mm'],'visibility',cases['B'][-1]['visibility']['uncovered_fraction'],'all_box_clear',all(x['box_envelope_clear'] for x in cases['B']),flush=True)


if __name__=='__main__':probe(sys.argv[1])
