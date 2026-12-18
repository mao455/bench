"""Initialize an actual controller at recorded pre-closure state; no future/true object reads."""
import sys,os,io,contextlib
import numpy as np,h5py
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.control import JointLayout,Obs
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES,candidate_hash

def main(method,cid):
 candidate=CANDIDATES/method;sys.path.insert(0,str(candidate));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'));os.chdir(PROJECT/'data/Bench2Dex');from controller import Policy;from geometric_capture import Capture
 card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];ep=card['episodes'][0];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));ev=events(run,ep);start=next(e['tick'] for e in ev if e['skill_event']=='choice27_capture_transition' and e['next']=='close');command=next(e for e in ev if e['skill_event']=='choice27_independent_command' and e['tick']==start);path=next((run/'recordings').rglob('*.hdf5'));p=Policy(layout);p.downstream=True;p.bridge_done=True;p.t=start;p.initial_q=layout.initial_target.copy();dest=SP/f'{method}_{cid}_closure';actions=[];states=[]
 with h5py.File(path) as f,open(str(dest)+'.log','w') as sink:
  p.last_target=f['action/commanded'][start-1];q=f['robot/qpos'][start];rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][start],np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']};obs=Obs(q=q,rgb=rgb,instruction='')
  p.t=start+1
  with contextlib.redirect_stdout(sink):cap=Capture(p,obs)
  cap.phase='close';cap.age=0;cap.total=start-400;cap.C=np.array(command['sphere_m']);cap.Ctick=start;cap.center0=cap.C.copy();cap.goal=p.robot.pose(dict(zip(layout.names,map(float,q))))[:3,3].copy();cap.R=p.robot.pose(dict(zip(layout.names,map(float,f['robot/qpos'][400]))))[:3,:3];cap.plane=None
  cap.hand={n:float(p.last_target[layout.names.index(n)]) for n in layout.groups['right_hand']}
  for i in range(1,6):
   n=f'right_finger{i}_joint1';j=layout.names.index(n);cap.hand[n]=min(layout.upper[j]-.05,max(float(q[j]),cap.hand[n])+.22)
  p.capture_replacement=cap
  for tick in range(start,min(start+10,len(f['robot/qpos']))):
   p.t=tick+1;rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']};obs=Obs(q=f['robot/qpos'][tick],rgb=rgb,instruction='')
   with contextlib.redirect_stdout(sink):a=p.act(obs)
   p.last_target=a[0].copy();actions.append(a[0]);states.append(dict(tick=tick,goal_m=cap.goal.tolist(),phase=cap.phase,done=cap.done,ACT_calls=p.act_queries))
   if cap.done:break
 np.savez_compressed(str(dest)+'.npz',actions=np.asarray(actions));write(str(dest)+'.json',dict(candidate_hash=candidate_hash(candidate),source_sha256=sha(path),legal_inputs_only=True,input_cutoff_tick=start,states=states,scope='actual Policy.act, closure entry reconstructed from past q/commands and pre-action RGB estimate; first difference valid, subsequent parent feedback is counterfactual'))
 print(method,cid,'frames',len(actions),'ACT',p.act_queries)
if __name__=='__main__':main(sys.argv[1],sys.argv[2])
