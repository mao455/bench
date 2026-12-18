"""Actual candidate layers with one original ACT proposal, shared legal replay inputs."""
import sys,os,cv2,h5py,numpy as np,contextlib
from b2d.lab.core import PROJECT,LAB,read,write,lines
from b2d.control import Obs,JointLayout
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES,candidate_hash

def main(method,cid):
 directory=CANDIDATES/method;sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex')
 import transport_base
 from controller import Policy
 c=read(SP/'cards'/f'{cid}.json');r=LAB/'runs'/c['run_id'];ep=c['episodes'][0];layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{ep:06d}.json'));layers={e['tick']:e for e in lines(r/'audit/attempt27_layers.jsonl')};ev=events(r,ep);anchor=next(e['center'] for e in ev if e['skill_event']=='initial_box_stationarity_hypothesis');current={}
 def frozen_upstream(self,obs):
  row=current['row'];self.actor_decision={};self.choice27_raw_ACT_proposal=None if row['clipped_proposal'] is None else np.asarray(row['clipped_proposal']);return np.asarray(next(z['command'] for z in row['layers'] if z['layer']=='transport_base.Parent'),np.float32)[None,:]
 transport_base.Policy.act=frozen_upstream
 p=Policy(layout);p.B=np.asarray(anchor);p.downstream=True;p.bridge_done=True;p.owned=False;p.downstream_stopped=False;actions=[];log=SP/f'{method}_{cid}_cycle_replay.log'
 with h5py.File(next((r/'recordings').rglob('*.hdf5'))) as f,log.open('w') as sink:
  for t in range(min(700,len(f['robot/qpos']))):
   if t<400 and t%5:continue
   rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][t],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in f['cameras']};q=f['robot/qpos'][t];obs=Obs(q=q,rgb=rgb,instruction='');P=p.robot.pose(dict(zip(layout.names,map(float,q))))
   if t<400:p.golf_observer.update(t,rgb,P[:3,:3]@p.golf_local+P[:3,3]);continue
   p.t=t+1;p.last_target=f['action/commanded'][t-1].copy();p.measured_step=float(np.max(np.abs(q-f['robot/qpos'][t-1])));current['row']=layers[t]
   with contextlib.redirect_stdout(sink):a=p.act(obs)
   actions.append(a[0])
 np.savez_compressed(SP/f'{method}_{cid}_cycle_replay.npz',actions=actions)
 write(SP/f'{method}_{cid}_cycle_replay.json',dict(candidate_hash=candidate_hash(directory),legal_inputs_only=True,actual_candidate_layers=True,start=400,frames=len(actions),scope='shared original upstream command/ACT proposal and decoded legal RGB/q; no extra ACT inference; only prefix until first A/B difference is causally comparable; JPEG replay is not original lossless input'))
 print(method,cid,'frames',len(actions),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
