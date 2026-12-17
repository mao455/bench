"""Original and engineering gates side by side, fixed five then twenty new layouts."""
import sys,json,time
from b2d.lab.core import *
from .state import SP,preregister,next_sample,candidate_hash,budget,render

def gate(rows,minimum):
    return dict(n=len(rows),Q1=sum(r['Q1']=='pass' for r in rows),Q1_and_M=sum(bool(r['Q1_and_M']) for r in rows),original=sum(r['Q1']=='pass' for r in rows)>=minimum,engineering=sum(bool(r['Q1_and_M']) for r in rows)>=minimum)

def begin(basis):
    cards=lines(SP/'experiments.jsonl');c=next(x for x in cards if x['id']==basis);rs=[r for r in lines(SP/'episodes.jsonl') if r['card_id']==basis]
    if len(rs)!=5 or len({r['episode'] for r in rs})!=5 or c['category']!='five_new_basis':raise LabError('Need one continuous five-new-layout basis card')
    b=gate(rs,4)
    if not b['original'] or not b['engineering']:raise LabError('Five-layout Q1 and engineering gate not passed; continue development')
    previous=lines(SP/'assessments.jsonl')
    for p in previous:
        if not (SP/f"assessment_{p['id']}.json").exists():return run(p['id'])
    if budget()['remaining_wall_s']<1500:raise LabError('Insufficient wall reserve for fixed twenty; continue cheaper legal work')
    eps=next_sample('paired',20);rid=f'Q{len(previous)+1:02d}'
    audit={n:sha(PROJECT/n) for n in ('b2d/lab/skill27/q1.py','b2d/lab/skill27/geometry.py','b2d/lab/reach27/geometry.py','configs/research/reach27/M-v1.json')}
    rec=dict(id=rid,basis=basis,candidate=c['candidate'],candidate_hash=c['candidate_hash'],episodes=eps,batches=[eps[:10],eps[10:]],audit=audit,H=360,steps=400,time=time.time())
    # Record intention before registering both batches; recovery fills only missing immutable cards.
    append(SP/'assessments.jsonl',rec)
    for i,es in enumerate(rec['batches']):
        cc=dict(id=f'{rid}{i+1}',node='FIRST_BALL_ASSESSMENT',parent_decision='frozen route/capture/transport policy',freedom='unchanged full controller and scoring',H1='同版每批10新布局至少8次Q1且M',H2='感知、保持或几何边界使该批至少3个不通过',prediction=dict(metric='Q1_and_M_count',op='>=',value=8),on_refute='.envs/policy/bin/python -m b2d.lab.reach27.report',on_support=f'python -m b2d.lab.reach27.assessment run {rid}',change='锁定代码、配置、权重、布局、Q1/M，20新布局分10+10，中途不调参',category='assessment',episodes=es,candidate=c['candidate'],steps=400)
        preregister(cc)
    return run(rid)

def run(rid):
    from .runner import execute
    rec=next(r for r in lines(SP/'assessments.jsonl') if r['id']==rid);dest=SP/f'assessment_{rid}.json'
    if dest.exists():return read(dest)
    batches=[]
    for i,es in enumerate(rec['batches']):
        if candidate_hash(rec['candidate'])!=rec['candidate_hash']:raise LabError('Assessment policy drift')
        if any(sha(PROJECT/n)!=h for n,h in rec['audit'].items()):raise LabError('Assessment scoring drift')
        execute(f'{rid}{i+1}');rs=[r for r in lines(SP/'episodes.jsonl') if r['card_id']==f'{rid}{i+1}']
        if len(rs)!=10:raise LabError('Assessment data missing: harvest original run, do not repeat')
        b=gate(rs,8);batches.append(b)
        if not b['original'] or not b['engineering']:
            for j in range(i+1,2):
                card=read(SP/'cards'/f'{rid}{j+1}.json');append(SP/'results.jsonl',dict(card_id=card['id'],run_id=card['run_id'],state='cancelled_before_execution',rows=[],candidate_hash=card['candidate_hash'],reason='preceding batch failed; allocation retained, no sample recycling',time=time.time()))
            break
    result=dict(id=rid,batches=batches,original_pass=len(batches)==2 and all(x['original'] for x in batches),engineering_pass=len(batches)==2 and all(x['engineering'] for x in batches),unexecuted=20-sum(x['n'] for x in batches),candidate_hash=rec['candidate_hash'],time=time.time())
    write(dest,result)
    if result['original_pass'] and result['engineering_pass']:
        last=read(SP/'cards'/f'{rid}2.json');write(SP/'first_ball_admission.json',dict(**result,record=rec,snapshot=last['snapshot'],next='preserve first400 decisions, extend from measured retain state without reset'))
    render();return result
if __name__=='__main__':print(json.dumps(begin(sys.argv[2]) if sys.argv[1]=='begin' else run(sys.argv[2]),ensure_ascii=False))
