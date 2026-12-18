"""One isolated controller per process on original legal first400 observations."""
import os,sys,io,contextlib,importlib.util
from pathlib import Path
import numpy as np,h5py
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.control import JointLayout,Obs
from .state import SP,candidate_hash

def run(candidate,cid,ep):
    candidate=Path(candidate).resolve();sys.path.insert(0,str(candidate));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'));os.chdir(PROJECT/'data/Bench2Dex')
    from controller import Policy
    card=read(LAB/'studies/reach27/cards'/f'{cid}.json');root=LAB/'runs'/card['run_id'];l=JointLayout.from_dict(read(root/f'audit/layout_episode_{ep:06d}.json'));p=Policy(l);path=next((root/'recordings').rglob(f'episode_{ep:06d}.hdf5'));acts=[];states=[]
    with h5py.File(path) as f,(SP/f'{candidate.name}_{cid}_{ep}_prefix.log').open('w') as sink:
        for tick in range(400):
            rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']};obs=Obs(q=f['robot/qpos'][tick],rgb=rgb,instruction='Place the ping-pong ball, golf ball, mini soccer ball, and tennis ball into the box, in that order.')
            with contextlib.redirect_stdout(sink):p.observe(obs);action=p.act(obs)
            p.last_target=action[0].copy();acts.append(action[0]);states.append(dict(t=p.t,mode=p.mode,downstream=p.downstream,bridge_done=p.bridge_done,owned=p.owned,act_queries=p.act_queries))
    dest=SP/f'{candidate.name}_{cid}_{ep}_prefix';np.savez_compressed(str(dest)+'.npz',actions=np.asarray(acts));write(str(dest)+'.json',dict(candidate_hash=candidate_hash(candidate),recording_sha256=sha(path),states=states,scope='identical recorded legal input, not physical repeat'))
if __name__=='__main__':run(sys.argv[1],sys.argv[2],int(sys.argv[3]))
