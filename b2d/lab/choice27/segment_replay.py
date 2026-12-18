"""One isolated control process, same original legal segment history, no simulator."""
import io,os,sys,contextlib
from pathlib import Path
import numpy as np,h5py
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write
from b2d.control import JointLayout,Obs
from .state import SP,candidate_hash

def main(candidate,cid):
 candidate=Path(candidate).resolve();sys.path.insert(0,str(candidate));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'));os.chdir(PROJECT/'data/Bench2Dex');from controller import Policy
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));p=Policy(layout);p.t=400;p.downstream=True;p.bridge_done=True;p.initial_q=layout.initial_target.copy();acts=[];states=[];dest=SP/f'{candidate.name}_{cid}_segment'
 with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f,Path(str(dest)+'.log').open('w') as sink:
  p.last_target=f['action/commanded'][399]
  for tick in range(400,min(620,len(f["robot/qpos"]))):
   rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']};obs=Obs(q=f['robot/qpos'][tick],rgb=rgb,instruction='Place the ping-pong ball, golf ball, mini soccer ball, and tennis ball into the box, in that order.')
   with contextlib.redirect_stdout(sink):p.observe(obs);a=p.act(obs)
   p.last_target=a[0].copy();acts.append(a[0]);cap=p.capture_replacement;states.append(dict(tick=tick,phase=cap.phase,done=cap.done,advance=getattr(cap,'advance_reference',False),ACT_calls=p.act_queries))
   if cap.done:break
 np.savez_compressed(str(dest)+'.npz',actions=np.asarray(acts));write(str(dest)+'.json',dict(candidate_hash=candidate_hash(candidate),source_card=cid,legal_inputs_only=True,states=states,scope='same historical q/RGB; independent process. Beyond first changed action is counterfactual, not physical feedback'))
if __name__=='__main__':main(sys.argv[1],sys.argv[2])
