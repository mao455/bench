"""Actual capture step at an archived alignment hold with current wrist observation.

Numerical evidence only. This changes an input observation in an isolated copy,
not the registered controller or a simulation. No future object state is read.
"""
import os,sys
from types import SimpleNamespace
import h5py,numpy as np
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES


def probe(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];directory=CANDIDATES/c['option'];sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex')
 from geometric_capture import Capture
 from robot import Robot
 from routes import Routes
 layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));ev=events(run,c['episodes'][0]);commands={e['tick']:e for e in ev if e['skill_event']=='choice27_independent_command'};start=next(e['tick'] for e in ev if e['skill_event']=='choice27_supported_takeover');data=read(SP/f'{cid}_wrist_reobserve_probe.json');selected=next((r for r in data['rows'] if r['selected'] is not None),None)
 if selected is None:print(cid,'unreached');return
 tick=selected['tick'];current=commands[tick];before=commands[tick-1];urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf);prior=read(directory/'capture_prior.json');source=next((run/'recordings').rglob('*.hdf5'));cases={}
 with h5py.File(source) as f:
  obs=Obs(q=f['robot/qpos'][tick],rgb={},instruction='Place the ping-pong ball, golf ball, mini soccer ball, and tennis ball into the box, in that order.')
  for key in ['A','B']:
   old=dict(center=np.asarray(current['sphere_m']),observed_tick=tick-current['observation_age_ticks']);new=dict(center=np.asarray(selected['selected']['center']),observed_tick=selected['selected']['observed_tick']);detector=SimpleNamespace(plane=np.array([0.,0.,current['support_z_m']+.75]),memory=SimpleNamespace(select=lambda *args:old),update=lambda *args:old if key=='A' else new)
   logs=[];p=SimpleNamespace(robot=robot,routes=routes,layout=layout,t=start+1,last_target=f['action/commanded'][start-1].copy(),golf_observer=detector,golf_local=np.asarray(prior['held_center_local_m']),act_queries=0,measured_step=float(np.max(abs(f['robot/qpos'][tick]-f['robot/qpos'][tick-1]))),event=lambda event,**kw:logs.append(dict(skill_event=event,**kw)))
   cap=Capture(p,Obs(q=f['robot/qpos'][start],rgb={},instruction=obs.instruction));P=robot.pose(dict(zip(layout.names,map(float,f['robot/qpos'][start]))));poses=routes.geometry.poses(dict(zip(layout.names,map(float,f['robot/qpos'][start]))));middle=(poses['right_finger1_tip_link'][:3,3]+poses['right_finger2_tip_link'][:3,3])/2;cap.local=P[:3,:3].T@(middle-P[:3,3]);cap.phase='align';cap.age=tick-start;cap.total=tick-start;cap.yaw_decided=True;cap.integrator_announced=True;cap.goal=np.asarray(before['goal_m']);cap.C=np.asarray(before['sphere_m']);cap.Ctick=tick-1-before['observation_age_ticks'];p.t=tick+1;p.last_target=f['action/commanded'][tick-1].copy();target=cap.step(obs)
   cases[key]=dict(target=target.tolist(),phase=cap.phase,goal=cap.goal.tolist(),actual_command_error_rad=float(np.max(abs(target-f['action/commanded'][tick]))),events=logs)
 A=np.asarray(cases['A']['target']);B=np.asarray(cases['B']['target']);pa,pb=[robot.pose(dict(zip(layout.names,map(float,v)))) for v in [A,B]]
 result=dict(card=cid,tick=tick,baseline_reproduction_error_rad=cases['A']['actual_command_error_rad'],current_wrist_observed_tick=selected['selected']['observed_tick'],command_difference_rad=float(np.max(abs(B-A))),issued_palm_difference_mm=((pb[:3,3]-pa[:3,3])*1000).tolist(),cases=cases,source_sha256=sha(source),scope='Actual Capture.step; current named q, actual last target, initial measured capture state and recorded detector output reconstructed. B receives current archived-wrist estimate from prior diagnostic. Exact A reproduction required. Flat support-plane equivalent at this high alignment pose only; no actual descendant feedback or success claim.')
 write(SP/f'{cid}_wrist_reobserve_action_probe.json',result);print({k:v for k,v in result.items() if k!='cases'})


if __name__=='__main__':probe(sys.argv[1])
