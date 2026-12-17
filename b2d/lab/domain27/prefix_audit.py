"""Compare common-prefix commands, measured state, raw RGB and ACT buffer history."""
from b2d.lab.core import *
import numpy as np
SP=study_path('domain27')
def compare(a,b,episode,branch_a,branch_b):
 runs=[LAB/'runs'/x for x in (a,b)];data=[]
 for run in runs:
  rows=[r for r in lines(run/'audit/decisions.jsonl') if r.get('episode')==episode and r['command']=='get_action_chunk']
  data.append(rows)
 n=min(len(data[0]),len(data[1]),max(0,min(branch_a,branch_b)-1));qa=qb=None
 out={'runs':[a,b],'episode':episode,'branch_ticks':[branch_a,branch_b],'prefix_n':n,'branch_tick_difference':abs(branch_a-branch_b),'thresholds':{'q_rad':.03,'action_rad':.03,'branch_ticks':2},'same_ACT_state_rule':'one ACT call per actual observation; reset before every episode; no extra counterfactual calls; identical weights and temporal aggregation settings'}
 if n:
  qa=np.array([r['q'] for r in data[0][:n]]);qb=np.array([r['q'] for r in data[1][:n]]);aa=np.array([r['action'] for r in data[0][:n]]);ab=np.array([r['action'] for r in data[1][:n]])
  out.update(q_max_rad=float(abs(qa-qb).max()),action_max_rad=float(abs(aa-ab).max()),RGB_exact_frames=sum(all(x['cameras'][k]['sha256']==y['cameras'][k]['sha256'] for k in x['cameras']) for x,y in zip(data[0][:n],data[1][:n])))
  out['compatible']=out['q_max_rad']<=.03 and out['action_max_rad']<=.03 and out['branch_tick_difference']<=2
 else:out['compatible']=None
 # Raw branch NPZ may be absent historically; never substitute compressed JPEG for exact ACT input.
 raw=[]
 for run in runs:
  paths=sorted((run/'audit/branch_observations').glob(f'{episode}_*.npz'));raw.append(paths[0] if paths else None)
 if all(raw):
  x,y=[np.load(p) for p in raw];out['branch_rgb_mae_uint8']={k:float(np.mean(abs(x[k].astype(float)-y[k].astype(float)))) for k in x.files if k!='q'};out['branch_raw_paths']=[str(p) for p in raw]
 else:out['branch_raw_paths']=[str(p) if p else None for p in raw]
 out['causal_limit']='matching layout with nonidentical RGB is approximate history matching; failures outside tolerance remain engineering pairs only'
 append(SP/'prefix_audits.jsonl',out);return out
if __name__=='__main__':
 import sys
 print(json.dumps(compare(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]))))
