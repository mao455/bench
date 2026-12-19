"""Whole-batch anomaly queue and evidence keys; no manual alternative research ledger."""
from collections import Counter
from b2d.lab.core import *
from .state import SP

def collect(bid):
 b=read(SP/'batches'/f'{bid}.json');rows=[];queue=[];inputs={}
 for c in b['cards']:
  path=SP/'records'/f'golf27_{c["id"]}.json';r=read(path);inputs[str(path.relative_to(PROJECT))]=sha(path);f=r.get('joint60_data',{}).get('first_formal');conf=r.get('confirmations',[None]*4);events=r.get('ownership_transitions',[]);act=next((e['tick']+1 for e in events if e['skill_event']=='bridge_measured_arrival'),None)
  row=dict(card=c['id'],arm=c['arm'],layout=c['episodes'][0],confirmations=conf,joint_second=r.get('joint_event_success'),first_retained=r.get('first_ball_retained_through_second'),joint60=r.get('joint60'),first_fault=f,actual_ACT_entry=act);rows.append(row)
  if f:queue.append(dict(card=c['id'],event='first_joint_failure',physics_step=f['physics_step'],joint=f['joint'],phase='before_ACT' if act is not None and f['physics_step']<3*act else 'after_ACT',earliest_decision='actual measured joint margin / approach / applied command before this step; cause unknown'))
  for j in range(1,4):
   if conf[j] is not None and any(v is None for v in conf[:j]):queue.append(dict(card=c['id'],event='later_object_confirmed_without_earlier_delivery',object_index=j,confirmation_tick=conf[j],missing_indices=[i for i,v in enumerate(conf[:j]) if v is None],earliest_decision='successor entry without measured possession and delivery confirmation'))
  if r.get('first_ball_retained_through_second') is False:queue.append(dict(card=c['id'],event='prior_delivery_lost',earliest_decision='transition allowing first object to leave container'))
 decision_keys=dict(challenger_joint_feasible=any(r['arm']=='B' and r['joint_second'] is True for r in rows),audit_complete=all(read(SP/'records'/f'golf27_{c["id"]}.json').get('status')=='complete' for c in b['cards']))
 out=dict(batch=bid,selection_observation=decision_keys,records=rows,anomaly_queue=queue,input_hashes=inputs,formal_faults=dict(Counter(r['first_fault']['joint'] for r in rows if r['first_fault'])),scope='all allocated cards; unknown and pre-entry failures retained; queue uses physical signals, never card-specific triggers')
 dest=SP/'evidence'/f'{bid}.json'
 if dest.exists() and read(dest)!=out:raise LabError('Evidence already frozen; explicit new revision needed')
 if not dest.exists():write(dest,out)
 return out
if __name__=='__main__':
 import sys
 r=collect(sys.argv[1]);print(r['selection_observation'],r['formal_faults'],r['anomaly_queue'])
