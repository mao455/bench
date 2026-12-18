"""Same preaction legal vectors: distinguish stale history from fixed-path gating."""
import sys
from types import SimpleNamespace
import numpy as np
from b2d.control import JointLayout,Obs
from b2d.lab.core import LAB,read,write
from b2d.lab.reach27.geometry import events
from .state import SP,CANDIDATES
from .warm_capture_cutoff import resources
from .away_capture_boundary import plan


def inspect(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
 layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'))
 robot,routes,checked=resources(CANDIDATES/c['option']);rows=[]
 for e in ev:
  if e['skill_event']!='choice27_supported_prediction' or e['tick'] not in (400,447,450):continue
  v=e['predictor_inputs'];d=e['observation']
  if d is None:continue
  box=next((x['box'] for x in reversed(ev) if x['tick']<=e['tick'] and x['skill_event']=='decision' and x.get('box') is not None),None)
  p=SimpleNamespace(t=e['tick']+1,layout=layout,last_target=np.array(v['last_issued']),robot=robot,routes=routes,B=box,box_seen=None)
  hand={n:float(v['folded'][layout.names.index(n)]) for n in layout.groups['right_hand']}
  forecast=plan(p,Obs(q=np.array(v['q_measured']),rgb={},instruction=''),np.array(d['center']),hand,210,checked)
  rows.append(dict(tick=e['tick'],original_reason=e['reason'],original_condition=e['condition_inputs'],original_pregrasp_blocking_pairs=e.get('pregrasp_blocking_pairs'),yaw=forecast))
  print(cid,e['tick'],e['reason'],forecast['reason'],None if forecast['selected'] is None else forecast['selected']['yaw_rad'],flush=True)
 write(SP/f'{cid}_rejected_gate_yaw_probe.json',dict(rows=rows,scope='This does not relabel stale observations as current. Original age/history exclusion is retained. Checks whether finite legal yaw planning is independently feasible at the original gate using only the already available history; no controller edit or physical rescue.'))


if __name__=='__main__':inspect(sys.argv[1])
