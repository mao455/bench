"""Authorization-scoped reservations; historical receipts never grant new execution."""
import contextlib, os, re, fcntl, time, uuid, sqlite3
from pathlib import Path
from b2d.lab.core import (PROJECT, LAB, LabError, read, write, append, lines, sha,
    digest, protocol, reserve, snapshot, register, registry, verify_framework,
    verify_snapshot, within, slug)
from b2d.lab.storage import live_pids
from .decisions import validate_abandonment, mechanism_key

LEGACY_SP=LAB/'studies/golf27'
SESSION_ID=os.environ.get('B2D_GOLF27_AUTHORIZATION_ID')
if SESSION_ID and not re.fullmatch(r'[a-zA-Z0-9_-]+',SESSION_ID):
    raise ValueError('Invalid session authorization ID')
SP=LEGACY_SP/'sessions'/SESSION_ID if SESSION_ID else LEGACY_SP

@contextlib.contextmanager
def mutex(path=None):
    p=path or SP/'ledger.lock';p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX);yield


def candidate_hash(path):
    p=Path(path)
    return digest({str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts})


def verify_tools(lock=None):
    expected='configs/research/framework.lock.json'
    if lock is not None and Path(lock).as_posix()!=expected:
        raise LabError('Historical execution locks are read-only; use matching Git/snapshot')
    verified=verify_framework()
    protocol()
    return dict(lock=expected,sha256=verified['sha256'],version=verified['version'])


def authorization():
    path=SP/'authorization.json'
    if not SESSION_ID or not path.is_file():
        raise PermissionError('No explicit current authorization ID and receipt')
    receipt=read(path)
    if receipt.get('authorization_id')!=SESSION_ID or receipt.get('study')!='golf27':
        raise PermissionError('Authorization identity mismatch')
    if receipt.get('simulation_authorized') is not True or not receipt.get('user_authorization'):
        raise PermissionError('No simulation authorization')
    if receipt.get('execution_version')!=read(PROJECT/'configs/research/framework.lock.json')['version']:
        raise PermissionError('Sealed historical authorization cannot authorize this executor')
    if receipt.get('protocol_sha256')!=sha(PROTOCOL_PATH):
        raise PermissionError('Receipt does not bind the current protocol')
    for key in ('max_runs','max_policy_steps','max_wall_seconds','per_run_seconds'):
        if type(receipt.get(key)) is not int or receipt[key]<=0:
            raise PermissionError('Invalid budget '+key)
    if receipt['per_run_seconds']>protocol()['budgets']['per_run_seconds']:
        raise PermissionError('Run cap exceeds public protection')
    if receipt.get('workers')!=1 or receipt.get('split')!='paired' or receipt.get('training',0)!=0:
        raise PermissionError('This executor supports explicitly authorized nonlearning paired runs only')
    if not isinstance(receipt.get('started_at'),(int,float)) or not isinstance(receipt.get('deadline'),(int,float)):
        raise PermissionError('Receipt must fix the original continuous clock')
    if receipt['deadline']>receipt['started_at']+receipt['max_wall_seconds']:
        raise PermissionError('Receipt extends its wall budget')
    return receipt


PROTOCOL_PATH=PROJECT/'configs/research/protocol.yaml'


def budget(add_runs=0):
    receipt=authorization()
    batches=[read(path) for path in (SP/'batches').glob('*.json')]
    if any(batch.get('authorization_sha256')!=sha(SP/'authorization.json') for batch in batches):
        raise PermissionError('Allocation belongs to another authorization')
    used=sum(len(batch['cards']) for batch in batches)
    horizon=protocol()['tasks']['27']
    if used+add_runs>receipt['max_runs'] or (used+add_runs)*horizon>receipt['max_policy_steps']:
        raise PermissionError('Quota exceeded; failed and canceled slots remain charged')
    clock_path=SP/'clock.json'
    clock=read(clock_path) if clock_path.exists() else None
    if clock and (clock['authorization_sha256']!=sha(SP/'authorization.json') or clock['authorization_id']!=SESSION_ID):
        raise PermissionError('Clock identity mismatch; cannot reopen')
    deadline=min(receipt['deadline'],clock['deadline'] if clock else receipt['deadline'])
    remaining=max(0,deadline-time.time())
    if add_runs and remaining<60:raise PermissionError('Wall budget exhausted')
    return dict(authorization_id=SESSION_ID,authorization_sha256=sha(SP/'authorization.json'),
        reserved_runs=used,reserved_steps=used*horizon,max_runs=receipt['max_runs'],
        max_policy_steps=receipt['max_policy_steps'],max_wall_seconds=receipt['max_wall_seconds'],
        per_run_seconds=receipt['per_run_seconds'],remaining_wall_s=remaining,
        clock_started_at=receipt['started_at'],deadline=deadline)


def start_clock():
    with mutex():
        bounded=budget()
        if bounded['remaining_wall_s']<60:raise PermissionError('Wall budget exhausted')
        path=SP/'clock.json'
        if not path.exists():
            write(path,dict(study='golf27',authorization_id=SESSION_ID,
                authorization_sha256=bounded['authorization_sha256'],
                started_at=bounded['clock_started_at'],deadline=bounded['deadline']))
        return bounded


def next_layout(count=1,split='paired'):
    if type(count) is not int or count<1 or split not in ('paired','train','validation'):
        raise LabError('Invalid development layout request')
    used=set()
    database=LAB/'registry.sqlite'
    if database.exists():
        with sqlite3.connect('file:'+str(database)+'?mode=ro',uri=True) as connection:
            used.update(row[0] for row in connection.execute('select episode from samples where task=? and split=?',('27',split)))
    for path in (LAB/'studies').rglob('experiments.jsonl'):
        for card in lines(path):
            if card.get('split','paired')==split:used.update(card.get('episodes',[]))
    for path in (LAB/'studies').glob('*/assessments.jsonl'):
        for row in lines(path):
            if row.get('split','paired')==split:used.update(row.get('episodes',[]))
    for path in (LAB/'studies').rglob('batches/*.json'):
        for card in read(path).get('cards',[]):
            if card.get('split','paired')==split:used.update(card.get('episodes',[]))
    lower,upper=protocol()['splits'][split]
    for start in range(lower,upper-count+2):
        if not used.intersection(range(start,start+count)):return list(range(start,start+count))
    raise LabError('Development layouts exhausted')


def next_numbers():
    cards=[];batches=[]
    for root in [LEGACY_SP,*list((LEGACY_SP/'sessions').glob('*'))]:
        cards.extend(int(row['id'][1:]) for row in lines(root/'experiments.jsonl'))
        for path in (root/'batches').glob('G*.json'):
            batches.append(int(path.stem[1:]))
            cards.extend(int(card['id'][1:]) for card in read(path)['cards'])
    return max(cards,default=0)+1,max(batches,default=0)+1


def diagnostic_source(reference):
    receipt=authorization()
    rule=protocol().get('development_replay',{})
    if rule.get('study')!='golf27' or rule.get('split')!='paired' or reference not in receipt.get('diagnostic_sources',[]):
        raise LabError('Diagnostic source is not explicitly authorized')
    if not isinstance(reference,dict) or set(reference)!={'path','sha256'}:
        raise LabError('Invalid diagnostic source binding')
    path=within(PROJECT/reference['path'],LEGACY_SP,True)
    if sha(path)!=reference['sha256']:raise LabError('Diagnostic source card changed')
    card=read(path);episodes=card.get('episodes',[]);lower,upper=protocol()['splits']['paired']
    if card.get('study')!='golf27' or card.get('split')!='paired' or len(episodes)!=1 or type(episodes[0]) is not int or not lower<=episodes[0]<=upper:
        raise LabError('Diagnostic source outside same-study paired partition')
    if card.get('authorization_id')==SESSION_ID or card.get('diagnostic_source'):
        raise LabError('Diagnostic replay requires the original historical card')
    manifest=verify_snapshot(card['snapshot'])
    if manifest['id']!=card['source_hash']:raise LabError('Diagnostic source snapshot mismatch')
    run=within(LAB/'runs'/slug(card['run_id']),LAB/'runs',True)
    execution=read(run/'manifest.json');plan=execution['plan']
    seeds=[protocol()['seed']['full_namespace']+27*protocol()['seed']['task_stride']+episodes[0]-1]
    if execution.get('study')!='golf27' or str(execution.get('task'))!='27' or execution.get('source_hash')!=card['source_hash'] or plan.get('channel')!='full' or plan.get('expected_seeds')!=seeds:
        raise LabError('Diagnostic source execution or Full seed mismatch')
    with registry() as connection:
        rows=connection.execute('select study,task,split,episode from samples where run=?',(card['run_id'],)).fetchall()
    if rows!=[('golf27','27','paired',episodes[0])]:raise LabError('Diagnostic source allocation mismatch')
    return card,seeds


def verify_card(card):
    if card.get('study')!='golf27' or card.get('authorization_id')!=SESSION_ID:
        raise LabError('Card authorization identity mismatch')
    manifest=verify_snapshot(card['snapshot'],binding=card.get('binding'))
    if manifest.get('schema')!=2 or not card.get('binding') or manifest['id']!=card['source_hash']:
        raise LabError('Historical cards require their matching isolated reader')
    if card.get('parameters')!=manifest['binding']['parameters'] or card.get('entry')!=manifest['binding']['entry']:
        raise LabError('Card parameter or entry drift')
    if card.get('tools',{}).get('sha256')!=manifest['binding']['framework_sha256']:
        raise LabError('Card/framework identity mismatch')
    if card.get('diagnostic_source'):
        original,seeds=diagnostic_source(card['diagnostic_source'])
        if card['episodes']!=original['episodes'] or card.get('expected_seeds')!=seeds or card.get('parent')!=original['run_id'] or card.get('evaluation_scope')!='diagnostic_replay':
            raise LabError('Diagnostic card source or evaluation scope mismatch')
    return manifest

def register_plan(plan_path):
    authorization()
    from .current import mark
    plan_path=within(plan_path,SP/'plans',True);p=read(plan_path);tv=verify_tools()
    required=('mechanism_key','chosen_plan','evidence_source','evidence_sha256','candidates','slots','abandon_if')
    if not isinstance(p,dict) or any(not p.get(key) for key in required):
        raise LabError('Missing required plan input, including chosen_plan')
    if not isinstance(p['chosen_plan'],str) or not isinstance(p['candidates'],dict) or not isinstance(p['slots'],list):
        raise LabError('Invalid plan inputs')
    for slot in p['slots']:
        if not isinstance(slot,dict) or slot.get('arm') not in ('A','B'):
            raise LabError('Invalid plan arm')
        specification=p['candidates'].get(slot['arm'],{})
        if not all(isinstance(specification.get(key),str) and specification[key] for key in ('path','sha256')) or not isinstance(specification.get('parameters',{}),dict):
            raise LabError('Missing candidate input')
    if not p.get('mechanism_key'):raise LabError('A stable method identity is required')
    p['mechanism_key']=mechanism_key(p)
    validate_abandonment(p)
    source=within(PROJECT/p['evidence_source'],PROJECT,True)
    if sha(source)!=p['evidence_sha256']:raise LabError('Evidence snapshot changed')
    if p.get('selection_rules'):raise LabError('Automatic method routing is retired; record the evidence-based research decision directly')
    for ref in p.get('inherited_counterexamples',[]):
        path=within(PROJECT/ref['source'],PROJECT,True)
        if sha(path)!=ref['sha256']:raise LabError('Inherited counterexample source drift')
    slots=p['slots'];n=len(slots)
    if not slots or any(type(slot.get('layout_offset')) is not int or slot['layout_offset']<0 for slot in slots):raise LabError('Invalid layout slots')
    unique=1+max(v['layout_offset'] for v in slots)
    if not n or sorted(set(v['layout_offset'] for v in slots))!=list(range(unique)):raise LabError('Invalid consecutive layout allocation')
    references=[slot.get('diagnostic_source') for slot in slots]
    replay=any(reference is not None for reference in references)
    sources={}
    if replay:
        if not all(references):raise LabError('Do not mix diagnostic and fresh layouts in one batch')
        for slot,reference in zip(slots,references):
            source=diagnostic_source(reference)
            offset=slot['layout_offset']
            if offset in sources and sources[offset]!=source:raise LabError('Diagnostic layout offset has conflicting sources')
            sources[offset]=source
    from .review import repair_missing_history
    repair_missing_history()
    with mutex():
        known=[read(path) for path in (SP/'batches').glob('*.json') if read(path).get('plan_sha256')==sha(plan_path)]
        if known:
            if len(known)!=1:raise LabError('Conflicting batch identities for plan')
            batch=known[0]
            if batch['authorization_sha256']!=budget()['authorization_sha256']:raise PermissionError('Batch authorization drift')
            if batch['plan']!=p:raise LabError('Frozen plan changed')
        else:
            from .stop_policy import admit_batch
            completed={row['card_id'] for row in lines(SP/'results.jsonl')}
            registered={row['id'] for row in lines(SP/'experiments.jsonl')}
            pending=[card for path in (SP/'batches').glob('*.json') for card in read(path)['cards']
                if card['id'] not in completed or card['id'] not in registered or not (SP/'cards'/f"{card['id']}.json").exists()]
            pending.extend(card for card in lines(SP/'experiments.jsonl') if card['id'] not in completed)
            if pending:raise LabError('Finish existing batch before allocating another')
            b=admit_batch(budget(n),n)
            start,bnumber=next_numbers();bid=f'G{bnumber:03d}';layouts=[sources[offset][0]['episodes'][0] for offset in range(unique)] if replay else next_layout(unique);cards=[]
            for offset,slot in enumerate(slots):
                candidate=within(PROJECT/p['candidates'][slot['arm']]['path'],PROJECT/'research/work',True);h=candidate_hash(candidate)
                if h!=p['candidates'][slot['arm']]['sha256']:raise LabError('Candidate drift')
                snap=snapshot(candidate,p['candidates'][slot['arm']].get('parameters',{}));binding=verify_snapshot(snap)['binding'];cid=f'G{start+offset:03d}'
                cards.append(dict(id=cid,study='golf27',batch=bid,selection=bid,arm=slot['arm'],run_id=time.strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8],episodes=[layouts[slot['layout_offset']]],split='paired',steps=1190,allocated_steps=1190,allocated_episodes=1,candidate=str(candidate),candidate_hash=h,snapshot=str(snap),source_hash=snap.name,role='frozen_reference' if slot['arm']=='A' else 'intervention',tools=tv,authorization_sha256=b['authorization_sha256'],mechanism_key=p['mechanism_key'],parameters=binding['parameters'],entry=binding['entry'],binding=binding,authorization_id=b['authorization_id']))
                if replay:
                    original,seeds=sources[slot['layout_offset']]
                    cards[-1].update(diagnostic_source=slot['diagnostic_source'],parent=original['run_id'],expected_seeds=seeds,evaluation_scope='diagnostic_replay')
            batch=dict(id=bid,study='golf27',state='registered',registered_at=time.time(),authorization_sha256=b['authorization_sha256'],tools=tv,plan=p,plan_sha256=sha(plan_path),cards=cards,layouts=layouts,preregistered_before_results=True)
            write(SP/'batches'/f'{bid}.json',batch);mark('batch_registered',batch=bid,cards=[c['id'] for c in cards],evidence_source=p['evidence_source'],choice=p['chosen_plan'])
        # Resume a partially committed allocation, including registry-before-card interruption.
        for c in batch['cards']:
            verify_card(c)
            with registry() as db:found=db.execute('select study,task,split,episode from samples where run=?',(c['run_id'],)).fetchall()
            expected=[('golf27','27','paired',c['episodes'][0])]
            if found and found!=expected:raise LabError('Allocation ownership mismatch')
            if not found:reserve('golf27','27','paired',c['episodes'],'B',digest([c['candidate_hash'],c['id']]),c['run_id'])
            dest=SP/'cards'/f'{c["id"]}.json'
            if dest.exists() and read(dest)!=c:raise LabError('Immutable card changed')
            if not dest.exists():write(dest,c)
            existing=[row for row in lines(SP/'experiments.jsonl') if row['id']==c['id']]
            if existing and existing!=[c]:raise LabError('Experiment registration changed')
            if not existing:append(SP/'experiments.jsonl',c)
            with registry() as db:
                entity=db.execute('select kind,path from entities where id=?',('golf27_'+c['id'],)).fetchone()
            if entity and entity!=('golf27_card',str(dest)):raise LabError('Card registry identity changed')
            if not entity:register('golf27_card','golf27_'+c['id'],dest,'reserved',dict(study='golf27',run_id=c['run_id']))
    return batch


def record_history(batch_id,entry,source_path,mechanism,revision=1):
    """An immutable, content-addressed batch entry; replayed harvest is idempotent."""
    from .current import mark
    from .decisions import decide
    value=dict(batch=batch_id,entry=entry,mechanism=mechanism,revision=revision,source=str(source_path.relative_to(PROJECT)),source_sha256=sha(source_path));dest=SP/'auto_history'/f'{batch_id}.json'
    with mutex():
        if dest.exists():
            if read(dest)!=value:raise LabError('History changed: explicit revision required')
        else:write(dest,value);mark('batch_decision_recorded',batch=batch_id,source=value['source'])
    history=sorted([read(p) for p in (SP/'auto_history').glob('*.json')],key=lambda r:(r['entry']['batch'],r.get('revision',1)))
    relevant=[r['entry'] for r in history if mechanism_key(dict(mechanism_key=r['mechanism']))==mechanism_key(dict(mechanism_key=mechanism))]
    return dict(history_batches=[r['batch'] for r in history],mechanism_batches=[r['batch'] for r in relevant],decision=decide(relevant))
