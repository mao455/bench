"""Actual ownership Policy.act on C118 until first changed command; no child feedback."""
import os,sys,copy
from types import SimpleNamespace
import numpy as np,h5py
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES,candidate_hash

def run(name):
 d=CANDIDATES/name;sys.path.insert(0,str(d));os.chdir(PROJECT/'data/Bench2Dex')
 from identity_parent_controller import Policy
 from golf_memory import SphereMemory
 from robot import Robot
 from routes import Routes
 card=read(SP/'cards/C118.json');root=LAB/'runs'/card['run_id'];es=events(root,1880)
 e=next(e for e in es if e['skill_event']=='choice27_supported_prediction' and e['tick']==476)
 layout=JointLayout.from_dict(read(root/'audit/layout_episode_001880.json'));urdf=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf';robot=Robot(urdf);routes=Routes(robot,urdf);memory=SphereMemory();memory.tracks=copy.deepcopy(e['input_history']);logs=[]
 p=Policy.__new__(Policy)
 for k,v in dict(layout=layout,robot=robot,routes=routes,golf_local=np.array(read(d/'capture_prior.json')['held_center_local_m']),calibration=read(d/'calibration.json'),downstream=True,bridge_done=True,owned=False,downstream_stopped=False,supported_finished=False,supported_gate_seen=False,supported_capture=None,supported_sequence=0,tracking_wait_used=False,tracking_wait_deadline=None,act_queries=0,actor=None,preshape=SimpleNamespace(started=False,finished=False),measured_step=0.).items():setattr(p,k,v)
 p.event=lambda key,**kw:logs.append(dict(skill_event=key,tick=p.t-1,**kw))
 p.golf_observer=SimpleNamespace(memory=memory,plane=np.array(e['predictor_inputs']['support_plane']),update=lambda tick,rgb,anchor:memory.select(tick,anchor))
 rows=[];source=next((root/'recordings').rglob('*.hdf5'))
 with h5py.File(source) as f:
  for t in range(476,478 if name=='tracking_wait_v26' else 477):
   p.t=t+1;p.last_target=f['action/commanded'][t-1].copy();obs=Obs(q=f['robot/qpos'][t],rgb={},instruction='')
   target=p.act(obs)[0];delta=float(np.max(abs(target-f['action/commanded'][t])))
   rows.append(dict(tick=t,command_error_to_actual_A_rad=delta,owned=p.supported_capture is not None,target=target.tolist()))
   if delta>1e-6:break
 out=dict(candidate_hash=candidate_hash(d),legal_inputs_only=True,actual_offline_command_divergence=any(r['command_error_to_actual_A_rad']>1e-6 for r in rows),rows=rows,events=logs,source_sha256=sha(source),scope='Actual identity ownership Policy.act from recorded legal history/q/issued command. A command476 must match actual; B shares command476 then stops at first477 fork. No private object inputs, no post-fork borrowed physical feedback. Raw original visual detector not rerun; recorded legal histories used.')
 if name=='rotation_view_v24r':assert rows[0]['command_error_to_actual_A_rad']==0
 else:assert rows[0]['command_error_to_actual_A_rad']==0 and rows[-1]['tick']==477 and rows[-1]['command_error_to_actual_A_rad']>.03
 write(SP/f'{name}_tracking_admission_proof.json',out);print(name,rows[-1]['tick'],rows[-1]['command_error_to_actual_A_rad'])
if __name__=='__main__':run(sys.argv[1])
