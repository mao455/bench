"""Actual Policy.act from a reconstructed live preopen handoff and legal detector outputs."""
import io
import os
import sys
import contextlib
import numpy as np
import h5py
from b2d.control import JointLayout,Obs
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES,candidate_hash


def replay(name,cid):
 directory=CANDIDATES/name;sys.path.insert(0,str(directory));os.chdir(PROJECT/'data/Bench2Dex')
 from controller import Policy
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
 start=next(e['tick'] for e in ev if e['skill_event']=='tennis_action_owner_changed');last=min(start+35,max(e['tick'] for e in ev))
 layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));p=Policy(layout)
 with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
 p.t=start+1;p.last_target=a[start-1].copy();p.downstream=True;p.bridge_done=True;p.owned=True;p.mode='act_downstream'
 P=p.robot.pose(dict(zip(layout.names,map(float,q[start]))),'left_palm_link');p.skill_R=P[:3,:3].copy();p.skill_fixed=p.last_target.copy()
 p.skill_open=dict(p.tennis_prior['open_hand']);p.skill_open['left_finger1_joint1']=float(layout.initial_target[layout.names.index('left_finger1_joint1')]);p.skill_closed=dict(p.tennis_prior['closed_hand']);p.skill_goal=P[:3,3].copy();p.skill_ref=P[:3,3].copy();p.skill_phase='preopen';p.skill_age=0;p.skill_confirm=0
 rows=[];actions=[];dest=SP/f'{name}_{cid}_preopen_state';captured=[]
 with open(str(dest)+'.log','w') as sink:
  for tick in range(start,last+1):
   d=next(e for e in ev if e['skill_event']=='decision' and e['tick']==tick);C=d.get('center');p.t=tick+1
   p.locate=lambda obs,named,C=C: None if C is None else dict(center=np.array(C))
   obs=Obs(q=q[tick],rgb={},instruction='Place the ping-pong ball, golf ball, mini soccer ball, and tennis ball into the box, in that order.')
   with contextlib.redirect_stdout(sink):target=p.act(obs)[0]
   actions.append(target);p.last_target=target.copy();rows.append(dict(tick=tick,phase=p.skill_phase,owned=p.owned,act_queries=p.act_queries))
   if not p.owned:break
 np.savez_compressed(str(dest)+'.npz',actions=np.asarray(actions))
 result=dict(candidate=name,candidate_hash=candidate_hash(directory),card=cid,source_sha256=sha(run/'policy.log'),start=start,states=rows,scope='Actual Policy.act from original measured handoff state; locate returns recorded current legal RGB-derived output. No native truth. After divergence parent measured q remains a numerical probe, not physical child feedback.')
 write(str(dest)+'.json',result);print(name,cid,rows[-1],flush=True)


if __name__=='__main__':replay(sys.argv[1],sys.argv[2])
