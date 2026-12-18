"""Independent live preopen prediction audit against actual q and sent targets."""
import sys
import numpy as np
import h5py
from b2d.control import JointLayout
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import Geometry,events
from .state import SP,CANDIDATES
from .preopen_boundary import forecast
from .warm_capture_cutoff import equivalent


def audit(cid):
 c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];ev=events(run,ep)
 rows=[e for e in ev if e['skill_event']=='choice27_preopen_prediction']
 if not rows:return dict(card=cid,status='not_reached',predictions=0)
 layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));names=layout.names
 sys.path.insert(0,str(CANDIDATES/c['option']));from capture_space import corridor
 g=Geometry();prior=read(CANDIDATES/c['option']/'tennis_prior.json');hand=[names.index(n) for n in layout.groups['left_hand']]
 with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
 count=0;bad=[];errors=[];gate_ticks={e['tick'] for e in ev if e['skill_event']=='tennis_preopen_geometric_gate'}
 for e in rows:
  t=e['input_cutoff_tick'];v=e['predictor_inputs'];d=next(x for x in ev if x['skill_event']=='decision' and x['tick']==t)
  settled=bool(t-1 in gate_ticks and np.max(abs(q[t,hand]-q[t-1,hand]))<.02)
  center=d.get('center');local=np.array(prior['held_center_local_m'])
  result=forecast(g,names,q[t],a[t-1],a[t],center,local,prior['radius_m'],settled,count,corridor)
  error=max(float(np.max(abs(q[t]-v['q_measured']))),float(np.max(abs(a[t-1]-v['previous_target']))),float(np.max(abs(a[t]-v['final_target']))));errors.append(error)
  vector_ok=(settled==v['settled'] and count==v['previous_confirmation_count'] and equivalent(center,v['sphere_m']) and equivalent(local.tolist(),v['local_capture_m']))
  future=dict(v,future_score=True,future_objects=[999,999,999])
  repeated=forecast(g,names,np.array(future['q_measured']),np.array(future['previous_target']),np.array(future['final_target']),future['sphere_m'],future['local_capture_m'],future['radius_m'],future['settled'],future['previous_confirmation_count'],corridor)
  if not vector_ok or error>2e-7 or not equivalent(result,e) or not equivalent(result,repeated) or not e['before_divergent_action']:
   bad.append(dict(tick=t,error_rad=error,vector_ok=vector_ok,first_disagreement=next((k for k,vv in result.items() if not equivalent(vv,e.get(k))),None)))
  count=result['confirmation_count']
 out=dict(card=cid,status='verified' if not bad else 'mismatch',predictions=len(rows),max_vector_error_rad=max(errors),mismatches=bad,source_sha256=sha(run/'policy.log'),scope='Complete prediction reconstructed from current measured q, prior/final issued commands, current recorded RGB-derived center and original nominal model. Future score/object fields ignored. Recorded center identity remains a hypothesis.')
 write(SP/f'{cid}_preopen_cutoff.json',out);return out


if __name__=='__main__':
 import json
 for cid in sys.argv[1:]:print(json.dumps(audit(cid),ensure_ascii=False))
