"""Real first-ball controller on common legal RGB/q/history; no ACT inference."""
import sys,os,contextlib,cv2,h5py,numpy as np
from b2d.lab.core import PROJECT,read,write
from b2d.control import Obs,JointLayout
from .signals import SP,card_source
from .state import CANDIDATES,candidate_hash

def main(method,cid,study='attempt27'):
 directory=CANDIDATES/method;sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex');from first_ball import Policy
 c,r=card_source(cid,study);layout=JointLayout.from_dict(read(r/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));p=Policy(layout);actions=[];states=[]
 log=SP/f'{method}_{cid}_first_source_replay.log'
 with h5py.File(next((r/'recordings').rglob('*.hdf5'))) as f,log.open('w') as sink:
  for t in range(min(400,len(f['robot/qpos']))):
   rgb={k:cv2.cvtColor(cv2.imdecode(f[f'cameras/{k}/rgb'][t],cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB) for k in f['cameras']};p.t=t+1;p.last_target=layout.initial_target.copy() if not t else f['action/commanded'][t-1].copy();obs=Obs(q=f['robot/qpos'][t],rgb=rgb,instruction='')
   with contextlib.redirect_stdout(sink):action=p.act(obs)
   actions.append(action[0]);states.append(dict(tick=t,mode=p.mode,center=None if p.C is None else p.C.tolist(),goal=None if p.goal is None else p.goal.tolist()))
 np.savez_compressed(SP/f'{method}_{cid}_first_source_replay.npz',actions=np.asarray(actions));write(SP/f'{method}_{cid}_first_source_replay.json',dict(candidate_hash=candidate_hash(directory),states=states,legal_inputs_only=True,ACT_calls=0,scope='actual first_ball.Policy on common JPEG RGB, measured q and previous issued targets. Only A/B prefix before first differing command is comparable; later parent feedback is not a candidate closed loop.'))
 print(method,cid,len(actions),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
