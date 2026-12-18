"""Actual Capture.step from recorded legal observer state; stop at one action."""
import sys,os,copy
from types import SimpleNamespace
import h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.control import JointLayout,Obs
from b2d.lab.reach27.geometry import events,URDF
from .signals import SP
from .source_contract import SourceContract

def main(method,tick):
 directory=PROJECT/('research/work/choice27/B/rep1/tracking_wait_v26' if method=='parent' else 'research/work/attempt27/B/rep1/source_contract_v1');sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex')
 from geometric_capture import Capture
 from robot import Robot
 from routes import Routes
 c=read(LAB/'studies/choice27/cards/C125.json');r=LAB/'runs'/c['run_id'];ev=events(r,1882);pred=next(e for e in ev if e['tick']==tick and e['skill_event']=='choice27_post_view_wrist_prediction');previous=next(e for e in ev if e['tick']==tick-1 and e['skill_event']=='choice27_post_view_wrist_prediction');s=pred['capture_state'];old=previous['capture_state'];layout=JointLayout.from_dict(read(r/'audit/layout_episode_001882.json'));robot=Robot(URDF);routes=Routes(robot,URDF);logs=[];d=s['detector_selected'];detector=SimpleNamespace(plane=np.asarray(s['plane']),memory=SimpleNamespace(select=lambda *args:None),update=lambda *args:None if d is None else dict(d,center=np.array(d['center'])))
 prior=read(directory/'capture_prior.json');p=SimpleNamespace(robot=robot,routes=routes,layout=layout,t=tick+1,last_target=np.asarray(pred['previous_target'],np.float32),golf_observer=detector,golf_local=np.array(prior['held_center_local_m']),calibration=read(directory/'calibration.json'),act_queries=0,measured_step=0.,event=lambda event,**kw:logs.append(dict(event=event,**kw)))
 with h5py.File(next((r/'recordings').rglob('*.hdf5'))) as f:
  rgb={name:np.asarray(Image.open(r/'audit'/a['artifact']).convert('RGB')) for name,a in pred['raw_RGB'].items()};obs=Obs(q=f['robot/qpos'][tick],rgb=rgb,instruction='');p.last_target=f['action/commanded'][tick-1].copy();cap=Capture(p,obs)
  for k in ['R','local','goal','plane']:setattr(cap,k,np.asarray(s[k]))
  for k in ['phase','view_arrived','view_deadline','view_box','view_history']:setattr(cap,k,copy.deepcopy(s[k]))
  cap.C=np.asarray(old['center']);cap.Ctick=old['center_tick'];cap.hand=dict(s['hand']);cap.age=s['age']-1;cap.total=s['total']-1;cap.yaw_decided=True;cap.integrator_announced=True
  cap.view_wrist.memory.tracks=copy.deepcopy(previous['history']);cap.view_wrist.reference=np.asarray(previous['next_reference_m']);cap.view_wrist.last_tick=tick-1;cap.view_wrist.sequence=previous['sequence']+1
  if hasattr(cap,'contract'):
   cap.contract=SourceContract(cap.C,cap.Ctick,'wrist_history' if tick==545 else 'supported');cap.contract.bind()
  target=cap.step(obs);live=f['action/commanded'][tick];delta=float(np.max(np.abs(target-live)))
  out=dict(method=method,tick=tick,phase_after=cap.phase,done=cap.done,actual_Capture_step=True,legal_inputs_only=True,command_difference_rad=delta,parent_command=live.tolist(),candidate_command=target.tolist(),events=logs,source_hash=sha(directory/'geometric_capture.py'),scope='one actual action from saved current legal observer/history state; no privileged state or future feedback;565 is a separate local regression, not continuation after hypothetical545 fork')
  write(SP/f'C125_{method}_{tick}_actual_capture.json',out);print(method,tick,'phase',cap.phase,'delta',delta,'events',[e for e in logs if e['event'].startswith('attempt27')])
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]))
