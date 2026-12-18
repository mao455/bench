"""Same-state source-only counterfactual through the actual first-ball Policy.act.

Uses archived legal pre-source center, encoders, last command, planned route,
phase, fixed box belief and lossless RGB. Does not rerun physics or change policy.
"""
import io,os,sys
import h5py,numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES


def probe(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];directory=CANDIDATES/c['option'];sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex')
 import first_ball
 ev=events(run,c['episodes'][0]);forecasts=[e for e in ev if e['skill_event']=='choice27_first_source_prediction' and e['enabled'] and e['choice']!='original'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));source=next((run/'recordings').rglob('*.hdf5'));ds={e['tick']:e for e in ev if e['skill_event']=='decision'};rows=[]
 with h5py.File(source) as f:
  for e in forecasts:
   tick=e['input_cutoff_tick']
   if e['phase']!='approach':continue
   route=next(x for x in reversed(ev) if x['skill_event']=='route_selected' and x['tick']<tick);away=next(x for x in reversed(ev) if x['skill_event']=='approach_away_from_container' and x['tick']<=route['tick']);arrived=any(x['skill_event']=='planned_approach_arrived' and x['tick']<tick for x in ev);phase_start=max(x['tick'] for x in ev if x['skill_event']=='transition' and x['next_mode']=='approach' and x['tick']<tick)
   rgb={cam:np.asarray(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']}
   for cam,path in e['raw_RGB_artifacts'].items():rgb[cam]=np.asarray(Image.open(run/'audit'/path).convert('RGB'))
   obs=Obs(q=f['robot/qpos'][tick],rgb=rgb,instruction='Place the ping-pong ball, golf ball, mini soccer ball, and tennis ball into the box, in that order.');actions={};details={}
   for enabled in [False,True]:
    first_ball.FIRST_SOURCE_ENABLED=enabled;p=first_ball.Policy(layout);p.t=tick+1;p.mode=e['phase'];p.age=tick-phase_start-1;p.last_target=f['action/commanded'][tick-1].copy();p.C=np.asarray(e['previous_center']);p.last_center=p.C.copy();p.last_visible=tick;p.goal=np.asarray(ds[tick-1]['goal']);p.capture_R=Rotation.from_euler('z',away['yaw_delta_rad']+route['yaw_offset_rad']).as_matrix()@np.asarray(p.prior['orientation']);p.route_target=None if arrived else np.asarray(route['endpoint_q']);p.box_anchor=np.asarray(ds[tick]['box']);p.B=p.box_anchor.copy();p.box_anchor_tick=tick+1-ds[tick]['box_observation_age_ticks'];p.box_seen=p.box_anchor_tick
    records=[];p.event=lambda event,**kw:records.append(dict(skill_event=event,**kw));a=p.act(obs)[0];key='B' if enabled else 'A';actions[key]=a
    details[key]=dict(target=a.tolist(),mode=p.mode,goal=p.goal.tolist(),selected_center=p.C.tolist(),source=[x for x in records if x['skill_event']=='choice27_first_source_prediction'],solver=[x for x in records if x['skill_event']=='solver_diagnostics'],geometry_rejections=[x for x in records if x['skill_event']=='geometry_command_rejected'])
   error=float(np.max(abs(actions['B']-f['action/commanded'][tick])));changed=float(np.max(abs(actions['B']-actions['A'])));rows.append(dict(tick=tick,live_B_reconstruction_error_rad=error,same_state_B_minus_A_max_rad=changed,actual_issued_step_rad=float(np.max(abs(f['action/commanded'][tick]-f['action/commanded'][tick-1]))),cases=details));print(cid,tick,'live_error',error,'source_only_command_difference',changed,flush=True)
 result=dict(card=cid,rows=rows,all_live_commands_reproduced=all(r['live_B_reconstruction_error_rad']<1e-6 for r in rows),source_sha256=sha(source),scope='Actual first_ball.Policy.act from recorded relevant approach state. Original fixed-route target is retained until actual arrival. Lossless source RGB; other cameras archived JPEG. Counterfactual shares B state at each tick, not an accumulated parent trajectory. Only valid where live B command reproduced; no new physics or success claim.')
 write(SP/f'{cid}_first_source_action_probe.json',result)


if __name__=='__main__':probe(sys.argv[1])
