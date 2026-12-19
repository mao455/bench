"""Independent admission; preparation never reserves a sample or starts a clock."""
import contextlib
import os
import re
import fcntl
import time
import uuid
from pathlib import Path
from b2d.lab.core import (PROJECT, LAB, LabError, read, write, append, lines, sha,
                          digest, protocol, reserve, snapshot, register, registry, verify_framework)
from b2d.lab.attempt27.state import next_layout
from b2d.lab.reach27.state import live_pids
LEGACY_SP=LAB/'studies/golf27'
SESSION_ID=os.environ.get('B2D_GOLF27_AUTHORIZATION_ID')
if SESSION_ID and not re.fullmatch(r'[a-zA-Z0-9_-]+',SESSION_ID):raise ValueError('Invalid session authorization ID')
SP=LEGACY_SP/'sessions'/SESSION_ID if SESSION_ID else LEGACY_SP
LOCK=PROJECT/'configs/research/golf27/execution-v1.2.json'
H001=LAB/'studies/handoff27/selections/H001.json'
CANDIDATES={'A':PROJECT/'research/work/attempt27/B/rep1/support_source_v1',
            'B':PROJECT/'research/work/handoff27/B/rep1/shape_entry_ablation_v1'}

@contextlib.contextmanager
def mutex(path=None):
    p=path or SP/'ledger.lock';p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX);yield

def candidate_hash(path):
    p=Path(path)
    return digest({str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts})

def verify_tools(lock=None):
    lock=Path(lock or LOCK)
    if lock.resolve()!=LOCK.resolve():raise LabError('Old or foreign execution lock rejected')
    v=read(lock)
    if v.get('study')!='golf27':raise LabError('Wrong study execution lock')
    for name,h in v['files'].items():
        if sha(PROJECT/name)!=h:raise LabError('Frozen source drift: '+name)
    if sha(H001)!=v['H001_sha256']:raise LabError('H001 evidence drift')
    previous=v.get('parent_execution_lock')
    if previous and sha(PROJECT/previous)!=v['parent_execution_lock_sha256']:raise LabError('Previous execution lock drift')
    parent=PROJECT/v['parent_lock']
    if sha(parent)!=v['parent_lock_sha256']:raise LabError('Parent lock drift')
    for name,h in read(parent)['files'].items():
        if sha(PROJECT/name)!=h:raise LabError('Frozen parent drift: '+name)
    verify_framework();protocol()
    return dict(lock=str(lock.relative_to(PROJECT)),sha256=sha(lock))

def authorization():
    path=SP/'authorization.json'
    if not path.exists():raise PermissionError('No independent golf27 simulation authorization')
    a=read(path)
    if SESSION_ID and a.get('authorization_id')!=SESSION_ID:raise PermissionError('Explicit session ID and receipt disagree')
    if a.get('study')!='golf27' or a.get('simulation_authorized') is not True:raise PermissionError('No independent golf27 simulation authorization')
    if not a.get('authorization_id') or not a.get('user_authorization'):raise PermissionError('Missing independent authorization receipt')
    for k in ('max_runs','max_policy_steps','max_wall_seconds','per_run_seconds'):
        if type(a.get(k)) is not int or a[k]<=0:raise PermissionError('Missing or invalid budget '+k)
    if a['per_run_seconds']>1800:raise PermissionError('Run cap exceeds original1800s')
    if a.get('workers')!=1 or a.get('split')!='paired' or a.get('training',0)!=0:raise PermissionError('Scope mismatch')
    return a

def budget(add_runs=0):
    a=authorization();batches=list((SP/'batches').glob('*.json'))
    used=sum(len(read(p)['cards']) for p in batches)
    if used+add_runs>a['max_runs'] or (used+add_runs)*1190>a['max_policy_steps']:raise PermissionError('New golf27 allocation quota exceeded; canceled and failed slots remain charged')
    clock=SP/'clock.json';c=read(clock) if clock.exists() else None
    if c is not None and (c['authorization_sha256']!=sha(SP/'authorization.json') or c['authorization_id']!=a['authorization_id']):raise PermissionError('Clock belongs to another authorization; cannot reopen')
    remaining=a['max_wall_seconds'] if c is None else max(0,c['deadline']-time.time())
    if add_runs and remaining<60:raise PermissionError('Wall budget exhausted')
    return dict(authorization_id=a['authorization_id'],authorization_sha256=sha(SP/'authorization.json'),reserved_runs=used,reserved_steps=1190*used,max_runs=a['max_runs'],max_policy_steps=a['max_policy_steps'],max_wall_seconds=a['max_wall_seconds'],per_run_seconds=a['per_run_seconds'],remaining_wall_s=remaining,clock_started_at=None if c is None else c['started_at'],deadline=None if c is None else c['deadline'])

def start_clock():
    with mutex():
        b=budget();p=SP/'clock.json'
        if not p.exists():
            t=time.time();write(p,dict(study='golf27',authorization_id=b['authorization_id'],authorization_sha256=b['authorization_sha256'],started_at=t,deadline=t+b['max_wall_seconds']))
        b=budget()
        if b['remaining_wall_s']<60:raise PermissionError('Wall budget exhausted')
        return b

def prepare():
    SP.mkdir(parents=True,exist_ok=True)
    p=SP/'authorization.json'
    if not p.exists():write(p,dict(study='golf27',simulation_authorized=False,clock_started_at=None,max_runs=0,max_policy_steps=0,training=0,source='golf27 instruction has no accompanying independent simulation authorization'))
    layouts=next_layout(2)
    plan=dict(id='G001',study='golf27',state='unreserved_offline_plan',parent_revision='226d2232e766715c677035cb854bee6562823bfd',H001_sha256=sha(H001),H001=read(H001)['spec'],layout_preview=layouts,order=['A','B','B','A'],layout_offsets=[0,0,1,1],candidates={k:dict(path=str(v.relative_to(PROJECT)),sha256=candidate_hash(v)) for k,v in CANDIDATES.items()},allocation_steps=4760,maximum_run_wall_s=1800,maximum_four_run_wall_s=7200,protocol=dict(task='27',split='paired',Full=True,steps=1190,K=1,physics_hz=60,policy_hz=20),preregistration=read(PROJECT/'configs/research/golf27/observations-v1.json'),no_simulation_authorization=True)
    dest=SP/'proposed_G001.json'
    if (SP/'batches/G001.json').exists():return read(SP/'batches/G001.json')
    write(dest,plan);return plan

def register_batch():
    """Journal all four assignments before any reserve; resume preserves partial charges."""
    tv=verify_tools()
    with mutex():
        path=SP/'batches/G001.json'
        if path.exists():
            batch=read(path);b=budget()
            if batch['authorization_sha256']!=b['authorization_sha256']:raise PermissionError('Batch authorization drift')
        else:
            b=budget(4);p=read(SP/'proposed_G001.json')
            if p['H001_sha256']!=sha(H001) or p['H001']!=read(H001)['spec']:raise LabError('H001 drift')
            if p['order']!=['A','B','B','A'] or p['layout_offsets']!=[0,0,1,1]:raise LabError('Frozen four-slot AB/BA assignment required')
            if p['preregistration']!=read(PROJECT/'configs/research/golf27/observations-v1.json'):raise LabError('Prospective observation rules drift')
            if set(p['candidates'])!=set(CANDIDATES) or any((PROJECT/p['candidates'][arm]['path']).resolve()!=path.resolve() for arm,path in CANDIDATES.items()):raise LabError('Frozen A/B candidate identities required')
            for arm,c in p['candidates'].items():
                if candidate_hash(PROJECT/c['path'])!=c['sha256']:raise LabError('Candidate drift')
            layouts=next_layout(2);cards=[]
            for i,(arm,offset) in enumerate(zip(p['order'],p['layout_offsets'])):
                candidate=PROJECT/p['candidates'][arm]['path'];snap=snapshot(candidate)
                cards.append(dict(id=f'G{i+1:03d}',study='golf27',batch='G001',arm=arm,selection='G001',run_id=time.strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8],episodes=[layouts[offset]],split='paired',steps=1190,allocated_steps=1190,allocated_episodes=1,candidate=str(candidate),candidate_hash=p['candidates'][arm]['sha256'],snapshot=str(snap),source_hash=snap.name,role='frozen_reference' if arm=='A' else 'intervention',tools=tv,authorization_sha256=b['authorization_sha256']))
            batch=dict(id='G001',study='golf27',state='registered',allocation_authorized=True,registered_at=time.time(),authorization_sha256=b['authorization_sha256'],tools=tv,plan=p,cards=cards,layouts=layouts,preregistered_before_results=True)
            write(path,batch) # allocation intent counts all four, even if subsequent reserve fails
        for c in batch['cards']:
            with registry() as db:
                found=db.execute('select study,task,split,episode from samples where run=?',(c['run_id'],)).fetchall()
            expected=[('golf27','27','paired',c['episodes'][0])]
            if found and found!=expected:raise LabError('Partial allocation ownership mismatch')
            if not found:reserve('golf27','27','paired',c['episodes'],'B',digest([c['candidate_hash'],c['id']]),c['run_id'])
            dest=SP/'cards'/f'{c["id"]}.json'
            if dest.exists() and read(dest)!=c:raise LabError('Immutable card drift')
            if not dest.exists():
                write(dest,c);append(SP/'experiments.jsonl',c)
                register('golf27_card','golf27_'+c['id'],dest,'reserved',dict(study='golf27',run_id=c['run_id']))
        return batch

def status():
    try:b=budget()
    except PermissionError as e:b=dict(simulation_authorized=False,reason=str(e),clock_started_at=None)
    return dict(budget=b,registered=len(lines(SP/'experiments.jsonl')),results=len(lines(SP/'results.jsonl')),pending=[dict(card=c['id'],run=c['run_id'],pids=live_pids(LAB/'runs'/c['run_id'])) for c in lines(SP/'experiments.jsonl') if c['id'] not in {r['card_id'] for r in lines(SP/'results.jsonl')}])
