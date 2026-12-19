"""Append-only multi-batch extension of the original golf27 ledger and clock."""
import time,uuid
from pathlib import Path
from b2d.lab.core import *
from b2d.lab.handoff27.research_loop import decide,mechanism_key,validate_abandonment
from .state import SP,LEGACY_SP,SESSION_ID,budget,mutex,candidate_hash,next_layout,verify_tools as verify_parent
from .current import mark
from .stop_policy import admit_batch


def verify_tools(lock):
    p=within(PROJECT/lock,PROJECT/'configs/research/golf27',True);v=read(p)
    if v.get('study')!='golf27' or not v.get('multi_batch'):raise LabError('Wrong multi-batch lock')
    if v.get('independent_session'):
        if not SESSION_ID or budget()['authorization_id']!=SESSION_ID:raise LabError('Independent execution requires its explicit session')
        parent=PROJECT/v['parent_execution_lock']
        if sha(parent)!=v['parent_execution_lock_sha256']:raise LabError('Parent execution manifest drift')
        verify_framework();protocol()
    else:
        if SESSION_ID:raise LabError('Legacy execution lock cannot authorize this session')
        verify_parent()
    for name,h in v['files'].items():
        if sha(PROJECT/name)!=h:raise LabError('Multi-batch tool drift: '+name)
    return dict(lock=lock,sha256=sha(p))


def record_history(batch_id,entry,source_path,mechanism,revision=1):
    """An immutable, content-addressed batch entry; replayed harvest is idempotent."""
    value=dict(batch=batch_id,entry=entry,mechanism=mechanism,revision=revision,source=str(source_path.relative_to(PROJECT)),source_sha256=sha(source_path));dest=SP/'auto_history'/f'{batch_id}.json'
    with mutex():
        if dest.exists():
            if read(dest)!=value:raise LabError('History changed: explicit revision required')
        else:write(dest,value);mark('batch_decision_recorded',batch=batch_id,source=value['source'])
    history=sorted([read(p) for p in (SP/'auto_history').glob('*.json')],key=lambda r:(r['entry']['batch'],r.get('revision',1)))
    relevant=[r['entry'] for r in history if r['mechanism']==mechanism]
    return dict(history_batches=[r['batch'] for r in history],mechanism_batches=[r['batch'] for r in relevant],decision=decide(relevant))


def import_h001():
    path=SP/'batch_reviews/G001-audit-v2.json'
    if not path.exists():path=SP/'batch_reviews/G001.json'
    if not path.exists():return None
    r=read(path);s=read(SP/'batches/G001.json')['plan']['H001']
    return record_history(path.stem,r['entry'],path,s['mechanism_key'],2 if 'audit-v2' in path.stem else 1)


def next_numbers():
    ids=[int(c['id'][1:]) for c in lines(SP/'experiments.jsonl')];bids=[int(p.stem[1:]) for p in (SP/'batches').glob('G*.json')]
    if SESSION_ID:
        for root in [LEGACY_SP,*list((LEGACY_SP/'sessions').glob('*'))]:
            ids.extend(int(c['id'][1:]) for c in lines(root/'experiments.jsonl'))
            bids.extend(int(p.stem[1:]) for p in (root/'batches').glob('G*.json'))
    return max(ids,default=0)+1,max(bids,default=0)+1


def choose_plan(observation,rules):
    """Rules map measured, predeclared outcomes to actual candidate/design plans."""
    hits=[r for r in rules if all(observation.get(k)==v for k,v in r['when'].items())]
    if len(hits)!=1:raise LabError('Missing or ambiguous next-plan evidence; researcher must resolve or add a hypothesis')
    return hits[0]['plan']


def register_plan(plan_path):
    plan_path=within(plan_path,SP/'plans',True);p=read(plan_path);tv=verify_tools(p['tools_lock'])
    validate_abandonment(p)
    source=PROJECT/p['evidence_source']
    if sha(source)!=p['evidence_sha256']:raise LabError('Evidence snapshot changed')
    if p.get('selection_rules'):
        evidence=read(source)
        if evidence.get('selection_observation')!=p['selection_observation']:raise LabError('Selection observation not supported by evidence snapshot')
        selected=choose_plan(p['selection_observation'],p['selection_rules'])
        if selected!=p['chosen_plan']:raise LabError('Evidence selects a different candidate/design plan')
        for key in ('method','candidates','slots','design'):
            if selected.get(key)!=p.get(key):raise LabError('Selected plan does not bind actual '+key)
    for ref in p.get('inherited_counterexamples',[]):
        path=within(PROJECT/ref['source'],PROJECT,True)
        if sha(path)!=ref['sha256']:raise LabError('Inherited counterexample source drift')
    slots=p['slots'];n=len(slots);unique=1+max(v['layout_offset'] for v in slots)
    if not n or sorted(set(v['layout_offset'] for v in slots))!=list(range(unique)):raise LabError('Invalid consecutive layout allocation')
    with mutex():
        known=[read(path) for path in (SP/'batches').glob('*.json') if read(path).get('plan_sha256')==sha(plan_path)]
        if known:
            batch=known[0]
            if batch['authorization_sha256']!=budget()['authorization_sha256']:raise PermissionError('Batch authorization drift')
        else:
            b=admit_batch(budget(n),n,read(SP/'stop_before_midnight.json'))
            pending=[c for c in lines(SP/'experiments.jsonl') if c['id'] not in {r['card_id'] for r in lines(SP/'results.jsonl')}]
            if pending:raise LabError('Finish existing batch before allocating another')
            start,bnumber=next_numbers();bid=f'G{bnumber:03d}';layouts=next_layout(unique);cards=[]
            for offset,slot in enumerate(slots):
                candidate=within(PROJECT/p['candidates'][slot['arm']]['path'],PROJECT/'research/work',True);h=candidate_hash(candidate)
                if h!=p['candidates'][slot['arm']]['sha256']:raise LabError('Candidate drift')
                snap=snapshot(candidate);cid=f'G{start+offset:03d}'
                cards.append(dict(id=cid,study='golf27',batch=bid,selection=bid,arm=slot['arm'],run_id=time.strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8],episodes=[layouts[slot['layout_offset']]],split='paired',steps=1190,allocated_steps=1190,allocated_episodes=1,candidate=str(candidate),candidate_hash=h,snapshot=str(snap),source_hash=snap.name,role='frozen_reference' if slot['arm']=='A' else 'intervention',tools=tv,authorization_sha256=b['authorization_sha256'],mechanism_key=p['mechanism_key'],parameters=p['candidates'][slot['arm']].get('parameters',{}),authorization_id=b['authorization_id']))
            batch=dict(id=bid,study='golf27',state='registered',registered_at=time.time(),authorization_sha256=b['authorization_sha256'],tools=tv,plan=p,plan_sha256=sha(plan_path),cards=cards,layouts=layouts,preregistered_before_results=True)
            write(SP/'batches'/f'{bid}.json',batch);mark('batch_registered',batch=bid,cards=[c['id'] for c in cards],evidence_source=p['evidence_source'],choice=p['chosen_plan'])
        # Resume a partially committed allocation, including registry-before-card interruption.
        for c in batch['cards']:
            with registry() as db:found=db.execute('select study,task,split,episode from samples where run=?',(c['run_id'],)).fetchall()
            expected=[('golf27','27','paired',c['episodes'][0])]
            if found and found!=expected:raise LabError('Allocation ownership mismatch')
            if not found:reserve('golf27','27','paired',c['episodes'],'B',digest([c['candidate_hash'],c['id']]),c['run_id'])
            dest=SP/'cards'/f'{c["id"]}.json'
            if dest.exists() and read(dest)!=c:raise LabError('Immutable card changed')
            if not dest.exists():write(dest,c)
            if c['id'] not in {r['id'] for r in lines(SP/'experiments.jsonl')}:append(SP/'experiments.jsonl',c)
            register('golf27_card','golf27_'+c['id'],dest,'reserved',dict(study='golf27',run_id=c['run_id']))
    return batch
