"""Same-input arm proposal with frozen input cutoff; no simulated child response."""
import sys,importlib.util
from types import SimpleNamespace
import numpy as np
from b2d.lab.core import *
from b2d.lab.reach27.geometry import Geometry,URDF
from b2d.control import JointLayout,Obs
from .state import SP

def main():
 path=PROJECT/'research/work/golf27/B/rep1/capture_offset_v1';sys.path.insert(0,str(path));from approach_offset import propose
 from reference_domain import admit
 from robot import Robot
 robot=Robot(URDF);g=Geometry();records=[]
 for cid in ['G001','G002','G003','G004','G005']:
  card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json'));r=read(SP/'records'/f'golf27_{cid}.json');previous=None;offset=0.;first=None;attempts=[]
  for e in lines(run/'audit/attempt27_layers.jsonl'):
   state=e['legal_controller_state_before_observe'];enabled=e['ACT_calls']>0 and state.get('downstream') and state.get('bridge_done') and not state.get('downstream_stopped',False)
   obs=Obs(q=np.array(e['q']),rgb={},instruction='');p=SimpleNamespace(layout=layout,last_target=np.array(layout.initial_target if e['last_command'] is None else e['last_command']),robot=robot,routes=SimpleNamespace(geometry=g))
   parent,_=admit(p,obs,np.array(e['issued']),previous,enabled);previous=obs.q.copy()
   if not enabled:continue
   offset=min(.012,offset+.001);out,report=propose(p,obs,parent,offset);delta=float(max(abs(out-parent)));attempts.append(dict(tick=e['tick'],delta_rad=delta,report=report))
   if delta>1e-7:first=attempts[-1];break
  f=r.get('joint60_data',{}).get('first_formal');record=dict(card=cid,first_command=first,lead_steps=None if f is None or first is None else f['physics_step']-3*first['tick'],attempts=attempts,scope='exact shared proposal/admission on legal q and command; parent reference reconstructed; stop at first arm fork; no dynamics');records.append(record)
 write(SP/'offset_replay.json',dict(records=records));print([(r['card'],None if r['first_command'] is None else r['first_command']['tick'],r['lead_steps']) for r in records])
if __name__=='__main__':main()
