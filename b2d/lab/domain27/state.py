"""Persisted budget since first work; reentry never resets time or reservations."""
from b2d.lab.core import *
CARD=PROJECT/'configs/research/domain27/card.json'
def init():
 sp=study_path('domain27');sp.mkdir(parents=True,exist_ok=True)
 if (sp/'study.json').exists():return read(sp/'study.json')
 boot=read(sp/'bootstrap.json');card=read(CARD)
 card.update(id='domain27',created=boot['started'],deadline=boot['started']+21600,protocol_sha256=sha(PROTOCOL),model_actual_id=None,token_usage=None,cost_usd=None)
 with registry() as c:
  card['samples']={}
  for split in ('preflight','p0','probe','paired','validation','train'):
   used=c.execute('SELECT MAX(episode) FROM samples WHERE task=? AND split=?',('27',split)).fetchone()[0]
   lo,hi=protocol()['splits'][split];card['samples'][split]=max(lo,(used+1) if used else lo)
 write(sp/'study.json',card);write(sp/'state.json',{'stage':'baseline','freeze_started':False,'next':'new paired baseline then registered alternative; preserve validation time'})
 register('study','domain27',sp,'active',card);return card

def budget_check(study,split,episodes,steps):
 if study!='domain27':raise LabError('domain27 accepts only its own study')
 card=read(study_path(study)/'study.json');state=read(study_path(study)/'state.json')
 runs=[r for r in entities('run') if r['metadata'].get('study')==study]
 used=sum(r['metadata'].get('allocated_episodes',0) for r in runs if r['metadata'].get('split')!='train')
 train=sum(r['metadata'].get('allocated_steps',0) for r in runs if r['metadata'].get('split')=='train')
 left=card['deadline']-time.time()
 if episodes and left<=0:raise LabError('Six-hour wall budget exhausted','budget_exhausted')
 if split=='train':
  if train+episodes*(steps or 1190)>60000:raise LabError('Training reservation exhausted','budget_exhausted')
 elif episodes and used+episodes>(96 if split=='validation' else 64):raise LabError('Attempt cap; 32 attempts reserved for final freeze','budget_exhausted')
 if episodes and state.get('freeze_started') and split!='validation':raise LabError('No development after validation freeze')
 if episodes and split=='validation':
  f=read(study_path(study)/'freeze.json')
  if not f.get('locked'):raise LabError('Validation requires unique freeze')
 return {'nontrain_reserved':used,'train_decisions_reserved':train,'remaining_wall_s':left,'development_remaining':max(0,64-used),'total_remaining':96-used}

def verify_tools():
 p=PROJECT/'configs/research/domain27/tools.lock.json';m=read(p)
 for name,h in m['files'].items():
  if sha(PROJECT/name)!=h:raise LabError('domain27 tool drift: '+name)
 return {'version':m['version'],'sha256':sha(p)}
