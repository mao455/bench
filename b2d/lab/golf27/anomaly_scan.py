"""Run-wide physical/stalled-progress queue, independent of prompted objects/ticks."""
from collections import Counter
import numpy as np
from b2d.lab.core import *
from b2d.lab.reach27.geometry import events
from .state import SP

def scan(cid):
 c=read(SP/'cards'/f'{cid}.json');rp=SP/'records'/f'golf27_{cid}.json';r=read(rp);run=LAB/'runs'/c['run_id'];rows=lines(run/'audit/attempt27_layers.jsonl');ev=events(run,c['episodes'][0]);q=np.array([x['q'] for x in rows]);a=np.array([x['issued'] for x in rows]);modes=[x['legal_controller_state_before_observe'].get('mode') for x in rows];queue=[];confirmed=r.get('confirmations',[None]*4)
 first=r.get('joint60_data',{}).get('first_formal')
 if first:queue.append(dict(kind='first_measured_joint_failure',priority='hard_constraint',tick=first['issued_policy_tick'],joint=first['joint'],physics_step=first['physics_step'],source='60Hz physical trace'))
 for j,t in enumerate(confirmed):
  if t is not None and any(x is None for x in confirmed[:j]):queue.append(dict(kind='successor_without_prior_delivery',priority='handoff',tick=t,object_index=j,missing_indices=[i for i,v in enumerate(confirmed[:j]) if v is None]))
 stalled=[]
 for end in range(40,len(rows)):
  start=end-40;unfinished=any(t is None or t>end for t in confirmed);still=max(np.ptp(q[start:end+1],axis=0))<.005 and max(np.ptp(a[start:end+1],axis=0))<.005
  if unfinished and still and len(set(modes[start:end+1]))==1:stalled.append(end)
 if stalled:
  parts=np.split(np.array(stalled),np.flatnonzero(np.diff(stalled)>1)+1)
  for p in parts:
   start=max(0,int(p[0])-40);end=int(p[-1]);queue.append(dict(kind='unchanged_command_and_measured_state_without_completion',priority='lost_budget',tick=start,end_tick=end,seconds=(end-start)/20,mode=modes[start],joint_motion_bound_rad=.005,window_ticks=40))
 for skill in sorted(set(e['skill_event'] for e in ev)):
  group=[e for e in ev if e['skill_event']==skill];known=[e for e in group if 'command_changed' in e]
  if len(known)>=40 and not any(e['command_changed'] for e in known):queue.append(dict(kind='logged_method_never_changes_command',priority='coverage',tick=known[0]['tick'],method=skill,observations=len(known),cause='not identified by event count alone'))
 ranks={'hard_constraint':0,'handoff':1,'lost_budget':2,'coverage':3};queue.sort(key=lambda e:(ranks[e['priority']],e['tick']));out=dict(card=cid,record_sha256=sha(rp),queue=queue,all_allocated=True,not_a_causal_attribution=True,thresholds=dict(stall_window_ticks=40,joint_range_rad=.005),unseen_video_status='not established by code; researcher must record whether footage was previously reviewed')
 dest=SP/'anomalies'/f'{cid}.json'
 if dest.exists() and read(dest)!=out:raise LabError('Anomaly evidence changed; explicit revision required')
 if not dest.exists():write(dest,out)
 return out
if __name__=='__main__':
 import sys
 for cid in sys.argv[1:]:
  r=scan(cid);print(cid,r['queue'])
