"""Legal recorded inputs -> exact candidate command. No simulated child states."""
import sys,importlib.util
from types import SimpleNamespace
import numpy as np
from b2d.control import JointLayout,Obs
from b2d.lab.core import *
from b2d.lab.reach27.geometry import Geometry
from .state import SP

def main():
 path=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';sys.path.insert(0,str(path));from reference_domain import admit
 G=Geometry();allrows=[]
 for cid in ['G001','G002','G003','G004']:
  card=SP/'cards'/f'{cid}.json';record=SP/'records'/f'golf27_{cid}.json'
  if not record.exists() or read(record).get('status')!='complete':continue
  c=read(card);r=read(record);run=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));rows=lines(run/'audit/attempt27_layers.jsonl');previous=None;first=None;arrivals=0
  for e in rows:
   state=e['legal_controller_state_before_observe'];enabled=e['ACT_calls']>0 and state.get('downstream') and state.get('bridge_done') and not state.get('downstream_stopped',False)
   obs=Obs(q=np.array(e['q']),rgb={},instruction='');p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=G),last_target=np.array(layout.initial_target if e['last_command'] is None else e['last_command']))
   target,report=admit(p,obs,np.array(e['issued']),previous,enabled);previous=obs.q.copy();arrivals+=report['domain']=='available'
   if report['changed']:
    first=dict(tick=e['tick'],changed_joint=report['joint'],delta_rad=float(max(abs(target-e['issued']))),report=report);break
  f=r['joint60_data']['first_formal'];row=dict(card=cid,first_command=first,arrivals=arrivals,first_fault=f,lead_steps=None if first is None or f is None else f['physics_step']-3*first['tick'],scope='same legal q/last/parent command and actual entry flag, stop at first command fork; no ACT calls or child dynamics');allrows.append(row)
 write(SP/'reference_replay.json',dict(candidate_sha256=digest({str(p.relative_to(path)):sha(p) for p in path.rglob('*') if p.is_file() and '__pycache__' not in p.parts}),records=allrows))
 print([(r['card'],None if r['first_command'] is None else r['first_command']['tick'],r['lead_steps']) for r in allrows])
if __name__=='__main__':main()
