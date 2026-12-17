"""Feature-only candidate pool extraction. Never opens metrics/audits/outcomes."""
from b2d.lab.core import *
from .analysis import policy_rows
from .tree import select_boundary
SP=study_path('domain27')
def extract(run_id):
 run=LAB/'runs'/run_id;m=read(run/'manifest.json');rows,events=policy_rows(run)
 # Domain feature rows are logged before the branch command. All later rows ignored.
 branch=[]
 for line in (run/'policy.log').read_text(errors='replace').splitlines():
  if line.startswith('{"screen_branch"'):branch.append(json.loads(line))
 pool=[]
 for i,ep in enumerate(range(m['plan']['start'],m['plan']['start']+m['plan']['episodes'])):
  match=[v for v in branch if v['reset_serial']==i+1]
  v=match[0] if match else None
  pool.append({'episode':ep,'split':m['split'],'x':v['x_m'] if v else None,'delta':.02,'prefix_run':run_id,'branch_tick':v['tick'] if v else None,'reachable':v is not None,'reason':'first perceptual capture event, preaction' if v else 'not reached in fixed short prefix'})
 write(SP/'screen_pool.json',{'time':time.time(),'pool':pool,'source':'only policy.log screen_branch rows; score and later motion not consumed','rule_hash':sha(SP/'screen_rule.json')})
 rule=read(SP/'screen_rule.json')
 valid=[p['x'] for p in pool if p['x'] is not None]
 if not valid:raise LabError('No reached boundaries; return to perception parent')
 # Quantile rule fixed before data, purely feature distribution, never label optimized.
 import numpy as np
 b=float(np.median(valid));result=select_boundary(pool,b,rule['delta'],rule['n_side'],rule['n_control'])
 result.update(boundary_basis='prelocked median of legal prefix features, no outcomes',pool_size=len(pool),sequential_counterfactual=[p['episode'] for p in pool[:8]],selected_episodes=[p['episode'] for p in result['selected']])
 write(SP/'screen_selection.json',result);return result
if __name__=='__main__':
 import sys
 print(json.dumps(extract(sys.argv[1]),ensure_ascii=False))
