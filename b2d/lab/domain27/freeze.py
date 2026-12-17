"""One freeze, fixed new samples and order, immutable analysis and source manifests."""
from b2d.lab.core import *
from .tree import candidate_hash,preregister
SP=study_path('domain27')
def freeze(candidates,episodes,reason):
 from .state import budget_check
 if (SP/'freeze.json').exists():raise LabError('Validation freeze already exists; resume it, never refreeze')
 if len(episodes)>8 or not episodes:raise LabError('Fixed validation requires1–8 prespecified layouts')
 budget=budget_check('domain27','probe',0,0)
 if len(episodes)*len(candidates)>budget['total_remaining']:raise LabError('Insufficient reserved validation attempts')
 with registry() as c:
  used=c.execute('SELECT MAX(episode) FROM samples WHERE task=? AND split=?',('27','validation')).fetchone()[0]
 if episodes!=list(range((used or 2000)+1,(used or 2000)+1+len(episodes))):raise LabError('Validation must be new sequential unscreened layouts')
 # Tree and rules frozen BEFORE any validation outcome. Cards are added now.
 t=read(SP/'method_tree.json');live=[n['id'] for n in t['nodes'] if n.get('status') not in ('refuted','frozen')]
 schedule=[]
 for i,ep in enumerate(episodes):
  order=list(candidates);order=order[i%len(order):]+order[:i%len(order)]
  for label in order:
   candidate=candidates[label];hyp='H_ACT' if candidate is None or Path(candidate).name=='native_A' else 'H_REOBS' if Path(candidate).name=='reobserve_B' else 'H_A_domain'
   cid=f'validation_{ep}_{label}'
   card={'id':cid,'hypothesis':hyp,'parent_version':'single development freeze','unique_mechanism':'frozen method comparison, no post-outcome adjustment','fixed':['Full1190','new validation layout','official rules and zero extra noise/delay','rotation by layout'],'split':'validation','episodes':[ep],'candidate':candidate,'steps':None,'prediction':'fixed-method generalization; no reliable complementary switch identified unless explicitly supplied R; frozen domain-bin rule evaluated prospectively','reason':reason,'revoke_if':'native and strict>=6/8 not reached, or historical retention losses persist; report failed reliability','metrics':{'primary':'native AND strict','G':'first stable by360 and final retained','denominator':len(episodes),'unknown':'kept separately; not pass'},'budget':1,'tree_choice':'new unscreened validation at fixed sample size','sequential_counterfactual':'same validation pool; outcomes unknown'}
   preregister(card);schedule.append(cid)
 files={}
 for candidate in candidates.values():
  if candidate:
   for p in Path(candidate).rglob('*'):
    if p.is_file() and '__pycache__' not in p.parts:files[str(p)]=sha(p)
 analysis={str(p):sha(p) for p in (PROJECT/'b2d/lab/domain27').glob('*.py')}
 f={'locked':True,'time':time.time(),'episodes':episodes,'split':'validation','candidates':candidates,'candidate_hashes':[candidate_hash(c) for c in candidates.values()],'candidate_files':files,'tree_sha256':sha(SP/'method_tree.json'),'analysis_files':analysis,'tool_lock_sha256':sha(PROJECT/'configs/research/domain27/tools.lock.json'),'schedule':schedule,'budget_before':budget,'reason':reason,'rule':'8 new layouts required and same frozen strategy>=6 native+strict for reliability target; fewer exploratory only','R':'absent unless explicitly listed; no oracle router','weights':'official unchanged; inherited provenance','time_reserve':'measured development runtime used, all attempts within six-hour deadline'}
 write(SP/'freeze.json',f);(SP/'freeze.json').chmod(0o444)
 state=read(SP/'state.json');state['freeze_started']=True;state['stage']='validation';write(SP/'state.json',state)
 return f

def verify():
 f=read(SP/'freeze.json')
 if sha(SP/'method_tree.json')!=f['tree_sha256']:raise LabError('Frozen tree drift')
 for name,h in {**f['candidate_files'],**f['analysis_files']}.items():
  if sha(name)!=h:raise LabError('Frozen source drift: '+name)
 return f
