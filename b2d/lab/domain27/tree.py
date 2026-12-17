"""One source for method graph, append-only preregistration, admission and review."""
from b2d.lab.core import *
SP=study_path('domain27')
def tree():return read(SP/'method_tree.json')
def save(t):
 if (SP/'freeze.json').exists():raise LabError('Frozen tree is immutable')
 write(SP/'method_tree.json',t);render(t)
def render(t=None):
 t=t or tree();out=['# domain27 方法树','',t['purpose'],'','根约束：'+json.dumps(t['constraints'],ensure_ascii=False),'']
 for n in t['nodes']:
  out+=['## '+n['id']+' — '+n['title'],'','来源：'+n.get('origin','Agent新提出')+'；父节点：'+str(n.get('parent'))+'；状态：'+n.get('status','proposed'),'']
  for k,v in n.items():
   if k not in ('id','title','origin','parent','status'):out+=['- **'+k+'**：'+(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False))]
  out+=['']
 (SP/'METHOD_TREE.md').write_text('\n'.join(out))
def add_node(n):
 t=tree()
 if any(x['id']==n['id'] for x in t['nodes']):raise LabError('Stable node ID already exists')
 if n.get('parent') and not any(x['id']==n['parent'] for x in t['nodes']):raise LabError('Missing parent')
 t['nodes'].append(n);save(t)
def candidate_hash(candidate):
 if not candidate:return 'native_ACT'
 p=Path(candidate);return digest({x.name:sha(x) for x in sorted(p.glob('*')) if x.is_file()})
def preregister(card):
 required={'id','hypothesis','parent_version','unique_mechanism','fixed','split','episodes','candidate','prediction','reason','revoke_if','metrics','budget','tree_choice','sequential_counterfactual'}
 if not required<=card.keys():raise LabError('Incomplete preregistration: '+str(required-card.keys()))
 if any(c['id']==card['id'] for c in lines(SP/'experiment_cards.jsonl')):raise LabError('Cards are append-only and unique')
 t=tree();nodes={n['id']:n for n in t['nodes']}
 if card['hypothesis'] not in nodes:raise LabError('Hypothesis absent from tree')
 n=nodes[card['hypothesis']]
 parent=n.get('parent')
 while parent:
  ancestor=nodes[parent]
  if ancestor.get('status') in ('refuted','frozen'):raise LabError('Ancestor premise withdrawn: '+parent)
  parent=ancestor.get('parent')
 if n.get('status') in ('refuted','frozen'):raise LabError('Refuted hypothesis cannot be inherited')
 for inherited in card.get('inherits',[]):
  if nodes[inherited].get('status') in ('refuted','frozen'):raise LabError('Inherited refuted premise')
 if card.get('local_patch'):
  fam=card['family'];prior=[c for c in lines(SP/'experiment_cards.jsonl') if c.get('local_patch') and c.get('family')==fam]
  if len({c['candidate_sha256'] for c in prior}|{candidate_hash(card['candidate'])})>1 or n.get('historical_local_stop'):raise LabError('Local patch allowance exhausted')
 card={**card,'time':time.time(),'candidate_sha256':candidate_hash(card['candidate']),'tree_sha256':sha(SP/'method_tree.json')}
 append(SP/'experiment_cards.jsonl',card);return card

def admit(study,split,start,episodes,policy,candidate,steps):
 if study!='domain27':raise LabError('Wrong study scope')
 requested=list(range(start,start+episodes));cards=lines(SP/'experiment_cards.jsonl');ch=candidate_hash(candidate)
 for node in tree()['nodes']:
  method_state=node.get('method_states',{}).get(Path(candidate).name if candidate else 'act','')
  if method_state.startswith('frozen'):raise LabError('Method frozen after repeated counterexamples')
 good=[c for c in cards if c['split']==split and set(requested)<=set(c['episodes']) and c['candidate_sha256']==ch and c.get('steps')==steps]
 if not good:raise LabError('No preregistered card matching candidate/hash/samples/horizon')
 card=good[-1];n=next(n for n in tree()['nodes'] if n['id']==card['hypothesis'])
 if n.get('status') in ('refuted','frozen'):raise LabError('Hypothesis withdrawn')
 nodes={v['id']:v for v in tree()['nodes']};parent=n.get('parent')
 while parent:
  if nodes[parent].get('status') in ('refuted','frozen'):raise LabError('Withdrawn parent premise: '+parent)
  parent=nodes[parent].get('parent')
 with registry() as c:
  used=c.execute('SELECT study,episode FROM samples WHERE task=? AND split=?',('27',split)).fetchall()
  own={e for s,e in used if s==study};other={e for s,e in used if s!=study}
  if set(requested)&other:raise LabError('Historical sample forbidden')
  new=[e for e in requested if e not in own];next_ep=max([e for _,e in used],default=protocol()['splits'][split][0]-1)+1
  if new!=list(range(next_ep,next_ep+len(new))):raise LabError('New layout allocation must remain sequential')
 if split=='validation':
  f=read(SP/'freeze.json')
  if sha(SP/'method_tree.json')!=f['tree_sha256']:raise LabError('Frozen tree changed')
  if ch not in f['candidate_hashes'] or not set(requested)<=set(f['episodes']):raise LabError('Outside frozen comparison')
 if split=='validation':
  from .freeze import verify
  verify()
 return card

def select_boundary(pool,b,delta,n_side=3,n_control=2):
 # Intentionally reject outcome fields rather than silently ignoring them.
 allowed={'episode','split','x','delta','prefix_run','branch_tick','reachable','reason'}
 for p in pool:
  if set(p)-allowed:raise LabError('Selection pool contains unblinded/unapproved fields')
 lower=sorted([p for p in pool if p['reachable'] and p['x'] is not None and p['x']<b-delta],key=lambda p:b-p['x'])
 upper=sorted([p for p in pool if p['reachable'] and p['x'] is not None and p['x']>b+delta],key=lambda p:p['x']-b)
 selected=lower[:n_side]+upper[:n_side];rest=[p for p in pool if p not in selected and p['reachable'] and p['x'] is not None]
 selected+=sorted(rest,key=lambda p:-abs(p['x']-b))[:n_control]
 return {'selected':selected,'rejected':[dict(p,reject_reason='unknown/unreached/uncertainty band or fixed quota') for p in pool if p not in selected],'rule':{'b':b,'delta':delta,'n_side':n_side,'n_control':n_control},'time':time.time()}

def record_result(run_id,card):
 run=LAB/'runs'/run_id;status=read(run/'status.json');a=read(run/'audit/summary.json') if (run/'audit/summary.json').exists() else None
 if any(r['run_id']==run_id for r in lines(SP/'results.jsonl')):return
 append(SP/'results.jsonl',{'time':time.time(),'run_id':run_id,'card_id':card['id'],'candidate_sha256':card['candidate_sha256'],'status':status['state'],'audit':a,'infrastructure_failure':status['state']=='failed'})

def next_step():
 from .state import budget_check
 t=tree();live=[n['id'] for n in t['nodes'] if n.get('status') not in ('refuted','frozen')]
 return {'current_path':t['current_path'],'live':live,'strongest_counterexample':t.get('strongest_counterexample'),'competitors':t.get('competitors'),'next_experiment':t.get('next_experiment'),'budget':budget_check('domain27','probe',0,0)}
