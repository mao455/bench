"""Compare the gate's frozen pre-IK target against the command actually issued."""
import sys
import numpy as np
import h5py
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,CANDIDATES


def inspect(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep);names=read(run/f'audit/layout_episode_{ep:06d}.json')['active_joint_names']
 sys.path.insert(0,str(CANDIDATES/c['option']));from capture_space import corridor
 prior=read(CANDIDATES/c['option']/'tennis_prior.json');g=Geometry();start=next(e['tick'] for e in ev if e['skill_event']=='tennis_action_owner_changed');rows=[]
 with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
  q=f['robot/qpos'][:];a=f['action/commanded'][:]
 for e in ev:
  if e['skill_event']!='tennis_preopen_geometric_gate':continue
  t=e['tick'];d=next(x for x in ev if x['skill_event']=='decision' and x['tick']==t);C=d['center']
  if C is None:continue
  fixed=a[start-1].astype(float).copy()
  for n in prior['open_hand']:
   if n.startswith('left_'):fixed[names.index(n)]=a[t,names.index(n)]
  cases={}
  for label,arr in [('measured',q[t]),('frozen_before_IK',fixed),('previous_issued',a[t-1]),('actual_issued_after_IK',a[t])]:
   cases[label]=corridor(g,dict(zip(names,map(float,arr))),np.array(C),np.array(prior['held_center_local_m']),prior['radius_m'])
  rows.append(dict(tick=t,logged_actual=e['actual_corridor'],logged_commanded=e['commanded_corridor'],cases=cases,
                   maximum_frozen_vs_issued_rad=float(np.max(abs(fixed-a[t]))),measured_open_error_rad=e['exact_posture_error_rad'],settled=e['measured_fingers_settled']))
 result=dict(card=cid,rows=rows,source_sha256=sha(run/'policy.log'),scope='Actual RGB-derived center, nominal robot geometry, measured q and actual issued commands only. Frozen gate target reconstructed from takeover predecessor; verifies whether gate tests the command that will actually execute. Native object/contact truth excluded.')
 write(SP/f'{cid}_preopen_command_probe.json',result)
 for r in rows:
  if r['tick'] in [start,start+8,start+18,start+28,start+30]:print(r,flush=True)


if __name__=='__main__':inspect(sys.argv[1])
