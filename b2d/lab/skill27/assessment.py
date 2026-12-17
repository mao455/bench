"""First-ball assessment is development, never a global freeze. Two separate8/10."""
import sys
from b2d.lab.core import *
from .state import SP,budget_check
from .tree import preregister,candidate_hash,next_sample,update
from .report import build

def verdict(batches):
    counts=[sum(x=='pass' for x in b) for b in batches]
    failures=[sum(x!='pass' for x in b) for b in batches]
    passed=len(batches)==2 and all(len(b)==10 and n>=8 for b,n in zip(batches,counts))
    failed=any(n>=3 for n in failures)
    return dict(passed=passed,failed=failed,counts=counts,executed=[len(b) for b in batches],unknown=[sum(x in ('unknown','not_evaluated') for x in b) for b in batches])

def begin(candidate,basis_card):
    path=Path(candidate).resolve();h=candidate_hash(path);rows=build();basis=[r for r in rows if r['card']==basis_card and r['candidate_hash']==h]
    if len(basis)!=5 or len({r['episode'] for r in basis})!=5 or sum(r['Q1']=='pass' for r in basis)<4:
        raise LabError('Continue first-ball development: current fixed5-layout basis has fewer than4Q1','development_required')
    previous=lines(SP/'assessments.jsonl')
    for a in previous:
        if not (SP/f"assessment_{a['id']}_result.json").exists():raise LabError('Resume active assessment '+a['id'])
    b=budget_check('skill27','paired',20,400)
    if b['remaining_wall_s']<1200:raise LabError('Insufficient assessment wall reserve; continue shorter useful development')
    start=next_sample('paired');rid=f'Q{len(previous)+1:02d}'
    audit={n:sha(PROJECT/n) for n in ('b2d/lab/skill27/q1.py','b2d/lab/skill27/geometry.py','b2d/lab/solve27/triage27.py')}
    record=dict(id=rid,candidate=str(path),candidate_hash=h,H=360,steps=400,episodes=list(range(start,start+20)),batches=[list(range(start,start+10)),list(range(start+10,start+20))],audit=audit,time=time.time(),basis_card=basis_card)
    append(SP/'assessments.jsonl',record)
    for i,eps in enumerate(record['batches']):
        preregister(dict(id=f'{rid}{i+1}',hypothesis='H_FIRST_BALL_ADMISSION',parent_version=h,change='Fixed unchanged controller and scoring on10of20 prospectively selected unused unscreened native Full layouts; no tuning between batches',prediction='Q1>=8/10 separately in each batch if controller is ready for second-ball handoff',competitor='Full visual/contact variation still causes3or more nonpasses in either batch',revoke_if='Either batch<8/10: return development, keep unexecuted separate; no global freeze',metrics={'Q1':'8/10 +8/10','G360':'separate','H':360,'observation':40,'audit_hashes':audit},split='paired',steps=400,episodes=eps,candidate=str(path)))
    update(stage='first_ball_assessment',next_command=f'python -m b2d.lab.skill27.assessment run {rid}',next_action='同一版本固定20个全新布局，分10+10；中间不改参数',decision='两批各≥8放行第二球；失败继续首球开发')
    return record

def run(rid):
    import subprocess
    rec=next(r for r in lines(SP/'assessments.jsonl') if r['id']==rid)
    if (SP/f'assessment_{rid}_result.json').exists():return read(SP/f'assessment_{rid}_result.json')
    batches=[]
    for i,eps in enumerate(rec['batches']):
        if candidate_hash(rec['candidate'])!=rec['candidate_hash']:raise LabError('Assessment candidate changed')
        for n,h in rec['audit'].items():
            if sha(PROJECT/n)!=h:raise LabError('Assessment scoring changed')
        cid=f'{rid}{i+1}'
        subprocess.run([sys.executable,'-m','b2d.lab.skill27','run',cid],check=True,cwd=PROJECT)
        rows=[r for r in build() if r['card']==cid]
        if len(rows)!=10:raise LabError('Assessment rows missing; recover original run before proceeding')
        batches.append([r['Q1'] for r in rows]);v=verdict(batches)
        if v['failed']:break
    result=dict(id=rid,**verdict(batches),candidate_hash=rec['candidate_hash'],time=time.time(),unexecuted=20-sum(map(len,batches)),raw=batches)
    write(SP/f'assessment_{rid}_result.json',result)
    if result['passed']:
        write(SP/'first_ball_admission.json',dict(**result,record=rec))
        update(first_ball_passed=True,stage='second_ball_development',best=f"{rec['candidate_hash'][:8]} 首球两批{result['counts']}各/10通过",next_command='python -m b2d.lab.skill27 next',next_action='保存首球最佳不可变快照，正常reset连续接第二球；先登记下游候选',decision='任何首球行为改动必须回归或重新考核')
    else:
        update(first_ball_passed=False,stage='first_ball_development',next_command='python -m b2d.lab.skill27 next',counterexample=f"首球考核{rid}未过，原始计数{result['counts']}，执行{result['executed']}，未执行{result['unexecuted']}",next_action='查考核中首个物理失败，按原预算继续开发；考核不冻结研究',decision='重建瓶颈后用全新布局重新考核')
    return result
if __name__=='__main__':
    import sys
    if sys.argv[1]=='begin':print(json.dumps(begin(sys.argv[2],sys.argv[3]),ensure_ascii=False))
    else:print(json.dumps(run(sys.argv[2]),ensure_ascii=False))
