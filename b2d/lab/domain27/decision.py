"""Append reviewed falsifiers, enforce family stop, and expose compact next context."""
from b2d.lab.core import *
from .tree import tree,save
SP=study_path('domain27')
def update(hypothesis,candidate,decision,reason,next_experiment):
 from .analysis import build
 build();c=read(SP/'comparison.json');rows=[r for r in c['rows'] if r['candidate']==candidate and r['split']!='validation']
 triggered=[r for r in rows if r['independent_steps']>0];failures=[r for r in triggered if not r['G360']]
 layouts={(r['split'],r['episode']) for r in failures};t=tree();n=next(n for n in t['nodes'] if n['id']==hypothesis)
 before=n.get('status');n['evidence']=[{'run':r['run'],'layout':[r['split'],r['episode']],'G360':r['G360'],'independent_steps':r['independent_steps'],'branch':r['branch']} for r in rows]
 if decision=='freeze' or len(layouts)>=2:
  n['status']='frozen';n['withdrawn_scope']=reason;n['stop_counter']={'triggered_failure_layouts':len(layouts),'not_physical_impossibility':True}
 else:n['status']='active'
 t['next_experiment']=next_experiment;t['strongest_counterexample']=reason;save(t)
 ev={'time':time.time(),'hypothesis':hypothesis,'candidate':candidate,'before':before,'after':n['status'],'decision':decision,'reason':reason,'next_experiment':next_experiment,'failed_unique_triggered_layouts':len(layouts)}
 append(SP/'decisions.jsonl',ev);return ev

def cost():
 runs=[r for r in entities('run') if r['metadata'].get('study')=='domain27'];items=[]
 for r in runs:
  p=Path(r['path']);m=read(p/'manifest.json');s=read(p/'status.json');items.append({'run':r['id'],'candidate':m['candidate'],'split':m['split'],'allocated_attempts':m['allocated_episodes'],'allocated_decisions':m['allocated_steps'],'actual_queries':s.get('actual_policy_queries'),'seconds':s.get('wall_seconds'),'state':s['state'],'failure':s.get('error_class')})
 out={'time':time.time(),'first_work':read(SP/'bootstrap.json')['started'],'items':items,'nontraining_attempts':sum(r['allocated_attempts'] for r in items if r['split']!='train'),'training_decisions':sum(r['allocated_decisions'] for r in items if r['split']=='train'),'actual_decisions_known':sum(r['actual_queries'] or 0 for r in items),'runtime_seconds_known':sum(r['seconds'] or 0 for r in items),'elapsed_wall_seconds':time.time()-read(SP/'bootstrap.json')['started'],'paid_agent_calls':0,'model_tokens':None,'model_cost':None,'model_identity':'authenticated runtime unavailable; one current Codex session','first_effective_counterexample':'derive only from preregistered G and actual triggered action; unknown until reviewed'}
 write(SP/'cost.json',out);return out
if __name__=='__main__':print(json.dumps(cost(),ensure_ascii=False))
