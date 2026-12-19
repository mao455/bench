"""Reconstruct separated hand/object visits without controller phase labels.

A visit is not automatically a grasp attempt: closure, lift and possession remain
separate measured/proxy fields. Short gap fluctuations do not create new visits.
"""
import numpy as np
from b2d.lab.core import *
from .state import SP

def segments(gap,enter=.03,leave=.08,leave_ticks=6):
 active=None;clear=0;out=[]
 for t,value in enumerate(gap):
  if active is None:
   if value<enter:active=t;clear=0
  else:
   clear=clear+1 if value>leave else 0
   if clear>=leave_ticks:out.append((active,t-leave_ticks+1));active=None;clear=0
 if active is not None:out.append((active,len(gap)-1))
 return out

def scan(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];r=read(SP/'records'/f'golf27_{cid}.json');path=SP/'signals'/f'{c["run_id"]}_{c["episodes"][0]}.npz';x=np.load(path);spec=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');rows=[];counts=[]
 for obj in range(x['C'].shape[1]):
  for side,label in enumerate(['right','left']):
   gap=x['gap'][:,obj,side];idx=[spec['active_joint_names'].index(f'{label}_finger{k}_joint1') for k in range(2,6)];cmd=x['a'][:,idx].mean(1)
   for start,end in segments(gap):
    C=x['C'][start:end+1,obj];p=x['palm'][start:end+1,side,:3,3];closure=[t for t in range(max(3,start),end+1) if cmd[t]-cmd[t-3]>.03];lift=float(np.max(C[:,2])-C[0,2]);rows.append(dict(object_index=obj,side=label,start_tick=start,end_tick=end,remaining_ticks=1190-start,minimum_gap_m=float(np.min(gap[start:end+1])),closure_command_proxy_ticks=closure,object_rise_from_entry_m=lift,object_xy_change_m=float(np.linalg.norm(C[-1,:2]-C[0,:2])),palm_vertical_excursion_m=float(np.ptp(p[:,2])),strict_confirmation=r['confirmations'][obj],grip_attempt='unknown without enclosure/possession evidence',controller_phase_used=False))
   for enter,leave in ((.02,.07),(.03,.08),(.04,.09)):
    counts.append(dict(object_index=obj,side=label,enter_m=enter,leave_m=leave,visits=segments(gap,enter,leave)))
 out=dict(card=cid,record_sha256=sha(SP/'records'/f'golf27_{cid}.json'),signals_sha256=sha(path),visits=rows,threshold_perturbation=counts,scope='kinematic separated visits, not a first-grasp-success denominator; no force inference')
 dest=SP/'anomalies'/f'{cid}_physical_visits.json'
 if dest.exists() and read(dest)!=out:raise LabError('Visit record drift')
 if not dest.exists():write(dest,out)
 return out
if __name__=='__main__':
 import sys
 for cid in sys.argv[1:]:
  r=scan(cid);print(cid,[{k:v for k,v in row.items() if k!='closure_command_proxy_ticks'}|{'closure_proxy_count':len(row['closure_command_proxy_ticks'])} for row in r['visits']])
