"""Run the actual Policy.act including its single ACT query on identical legal histories."""
import os,sys,io,contextlib
from pathlib import Path
import numpy as np,h5py
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.control import JointLayout,Obs
from .state import SP,CANDIDATES,candidate_hash

def run(name,cid,stop=440):
    candidate=CANDIDATES/name;sys.path.insert(0,str(candidate));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'));os.chdir(PROJECT/'data/Bench2Dex')
    from controller import Policy
    card=read((SP if cid.startswith('C') else LAB/'studies/reach27')/'cards'/f'{cid}.json');root=LAB/'runs'/card['run_id'];ep=card['episodes'][0]
    layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{ep:06d}.json'));p=Policy(layout);path=next((root/'recordings').rglob(f'episode_{ep:06d}.hdf5'));actions=[];states=[];proposals=[]
    dest=SP/f'{name}_{cid}_active_view_prefix'
    with h5py.File(path) as f,Path(str(dest)+'.log').open('w') as sink:
        for tick in range(min(stop,len(f['robot/qpos']))):
            rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']}
            obs=Obs(q=f['robot/qpos'][tick],rgb=rgb,instruction='Place the ping-pong ball, golf ball, mini soccer ball, and tennis ball into the box, in that order.')
            with contextlib.redirect_stdout(sink):p.observe(obs);action=p.act(obs)
            p.last_target=action[0].copy();actions.append(action[0]);states.append(dict(t=p.t,mode=p.mode,downstream=p.downstream,bridge_done=p.bridge_done,owned=p.owned,act_queries=p.act_queries))
            raw=getattr(p,'choice27_raw_ACT_proposal',None);proposals.append(np.full(len(layout.names),np.nan) if raw is None else raw)
    np.savez_compressed(str(dest)+'.npz',actions=np.asarray(actions),raw_ACT=np.asarray(proposals))
    out=dict(candidate_hash=candidate_hash(candidate),source_sha256=sha(path),states=states,scope='Identical recorded legal RGB/q, actual Policy.act and one real ACT proposal per eligible step. After fork this is not physical child feedback.')
    write(str(dest)+'.json',out);print(name,cid,len(actions),'ACT_calls',p.act_queries,flush=True)

if __name__=='__main__':run(sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 440)
