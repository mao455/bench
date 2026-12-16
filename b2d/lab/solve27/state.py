import time
from pathlib import Path
from b2d.lab.core import *
CARD=PROJECT/'configs/research/solve27/card.json'
def init():
    sp=study_path('solve27');sp.mkdir(parents=True,exist_ok=True)
    if (sp/'study.json').exists():return read(sp/'study.json')
    card=read(CARD);card.update(id='solve27',created=1797431831.6331973,deadline=1797431831.6331973+21600,protocol_sha256=sha(PROTOCOL),condition_run='B',model_actual_id=None,token_usage=None,cost_usd=None)
    with registry() as c:
        card['samples']={}
        for split in ('preflight','p0','probe','paired','validation','train'):
            used=c.execute('SELECT MAX(episode) FROM samples WHERE task=? AND split=?',('27',split)).fetchone()[0]
            lo,hi=protocol()['splits'][split];card['samples'][split]=max(lo,(used+1) if used else lo)
    write(sp/'study.json',card);write(sp/'state.json',{'best':None,'stage':'baseline_triage','freeze_started':False,'next':'P0 two new full layouts; triage old 1101 and 1301'});register('study','solve27',sp,'active',card)
    return card

def budget_check(study,split,episodes,steps):
    if study!='solve27':raise LabError('solve27-v2 only accepts solve27')
    card=read(study_path(study)/'study.json')
    if time.time()>=card['deadline']:raise LabError('Six-hour wall budget exhausted','budget_exhausted')
    runs=[x for x in entities('run') if x['metadata'].get('study')==study]
    used=sum(x['metadata'].get('allocated_episodes',0) for x in runs if x['metadata'].get('split')!='train')
    train=sum(x['metadata'].get('allocated_steps',0) for x in runs if x['metadata'].get('split')=='train')
    if split=='train':
        if train+episodes*(steps or 1190)>60000:raise LabError('Training decision reservation exhausted','budget_exhausted')
    else:
        state=read(study_path(study)/'state.json');limit=96 if split=='validation' or state.get('freeze_started') else 80
        if used+episodes>limit:raise LabError('Non-training cap or reserved final pairs reached','budget_exhausted')
    if split=='validation':
        freeze=read(study_path(study)/'freeze.json')
        if not freeze.get('locked'):raise LabError('Validation requires one preregistered freeze')
    return {'nontrain_reserved':used,'train_decisions_reserved':train,'remaining_wall_s':card['deadline']-time.time()}

def verify_tools():
    p=PROJECT/'configs/research/solve27/tools.lock.json';m=read(p)
    for name,h in m['files'].items():
        if sha(PROJECT/name)!=h:raise LabError('solve27 tool drift: '+name)
    return {'version':m['version'],'sha256':sha(p)}
