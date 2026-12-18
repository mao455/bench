"""Independent reach27 accounting; original registry/reserve and global worker lease."""
from datetime import datetime
import contextlib,fcntl,time,os
from b2d.lab.core import *
SP=study_path('reach27');CANDIDATES=PROJECT/'research/work/reach27/B/rep1'

@contextlib.contextmanager
def mutex():
    SP.mkdir(parents=True,exist_ok=True)
    with (SP/'ledger.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX);yield

def candidate_hash(path):
    if path is None:return 'official_ACT_unmodified'
    p=within(path,CANDIDATES,True)
    return digest({str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts})

def budget():
    a=read(SP/'authorization.json');deadline=datetime.fromisoformat(a['deadline']).timestamp()
    cards=lines(SP/'experiments.jsonl')
    return dict(started_at=a['started_at'],deadline=deadline,remaining_wall_s=max(0,deadline-time.time()),nontrain_reserved=sum(len(c['episodes']) for c in cards),decisions_reserved=sum(len(c['episodes'])*c['steps'] for c in cards),train_decisions=0,allocation='fresh reach27 wall authorization; no old attempt/clock transferred')

def verify_tools():
    from b2d.lab.skill27.state import verify_tools as old_verify
    protocol();verify_framework();verify_official(PROJECT/'data');old_verify()
    p=PROJECT/'configs/research/reach27/tools.lock.json';m=read(p)
    for n,h in m['files'].items():
        if sha(PROJECT/n)!=h:raise LabError('reach27 tool drift: '+n)
    return dict(version=m['version'],sha256=sha(p))

def seal(version,regression):
    from b2d.lab.skill27.state import verify_tools as old_verify
    protocol();verify_framework();verify_official(PROJECT/'data');old_verify()
    p=PROJECT/'configs/research/reach27/tools.lock.json'
    parent=sha(p) if p.exists() else sha(PROJECT/'configs/research/skill27/tools.lock.json')
    old=read(p) if p.exists() else None
    if old:write(SP/'tool_versions'/f'{parent}.json',old)
    files={str(x.relative_to(PROJECT)):sha(x) for base in ('b2d/lab/reach27','configs/research/reach27','docs/research/reach27','tests/research/reach27') for x in (PROJECT/base).rglob('*') if x.is_file() and '__pycache__' not in x.parts and x.name!='tools.lock.json'}
    differences={n:dict(old=(old or {}).get('files',{}).get(n),new=h) for n,h in files.items() if (old or {}).get('files',{}).get(n)!=h}
    write(p,dict(version=version,parent=parent,parent_framework=sha(PROJECT/'configs/research/framework.lock.json'),parent_skill27=sha(PROJECT/'configs/research/skill27/tools.lock.json'),regression=regression,differences=differences,files=files));return str(p)

def unfinished():
    done={r['card_id'] for r in lines(SP/'results.jsonl')}
    done.update(r['card_id'] for r in lines(SP/'dispositions.jsonl') if r['status']=='canceled_before_execution')
    return [c for c in lines(SP/'experiments.jsonl') if c['id'] not in done]

def allocated_layouts(split):
    with registry() as db:used={x[0] for x in db.execute('select episode from samples where task=? and split=?',('27',split))}
    # Include unexecuted historic assessment reservations, never reclaim by relabelling.
    for p in (LAB/'studies').glob('*/assessments.jsonl'):
        for a in lines(p):used.update(a.get('episodes',[]) if a.get('split','paired')==split else [])
    return used

def next_sample(split='paired',count=1):
    used=allocated_layouts(split);lo,hi=protocol()['splits'][split]
    for start in range(lo,hi-count+2):
        if all(i not in used for i in range(start,start+count)):return list(range(start,start+count))
    raise LabError('No unused contiguous layouts remain','split_exhausted')

def preregister(card):
    verify_tools()
    with mutex():
        cards=lines(SP/'experiments.jsonl')
        if any(x['id']==card['id'] for x in cards):raise LabError('Immutable card already exists')
        for key in ('node','parent_decision','freedom','H1','H2','prediction','on_refute','change','category'):
            if not card.get(key):raise LabError('Missing evidence/decision field '+key)
        if card['prediction'].get('op') not in ('>=','<=','=='):raise LabError('Prediction needs a machine-comparable predicate')
        split=card.get('split','paired');steps=card.get('steps',400)
        if split not in ('paired','probe','p0'):raise LabError('Only development supported until qualified admission; no training/validation relabelling')
        if not 1<=steps<=1190:raise LabError('Invalid decision horizon')
        card=dict(card,split=split,steps=steps);card.setdefault('candidate',None)
        episodes=card.get('episodes') or next_sample(split)
        if episodes!=list(range(episodes[0],episodes[0]+len(episodes))):raise LabError('Native runner requires contiguous episodes')
        if budget()['remaining_wall_s']<60:raise LabError('Insufficient wall time for meaningful run','budget_exhausted')
        # Repeated proxy-only branches cannot be queued without changing an upstream freedom.
        reviews=lines(SP/'reviews.jsonl');recent=[x for x in reviews if x.get('node')==card['node']][-2:]
        if len(recent)==2 and all(x.get('proxy_only') for x in recent) and all(x.get('freedom')==card['freedom'] for x in recent):raise LabError('Two batches without downstream benefit: change parent freedom')
        h=candidate_hash(card['candidate']);rid=time.strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]
        # Each new attempt has its own allocation, including A/A and retries; resume never reserves again.
        reserve('reach27','27',split,episodes,'B',digest([h,card['id'],steps]),rid)
        snap=snapshot(card['candidate']);card.update(episodes=episodes,candidate_hash=h,run_id=rid,snapshot=str(snap),time=time.time(),allocated_episodes=len(episodes),allocated_steps=len(episodes)*steps,timeout_seconds=1800)
        append(SP/'experiments.jsonl',card);write(SP/'cards'/f"{card['id']}.json",card)
        register('reach27_card',card['id'],SP/'cards'/f"{card['id']}.json",'reserved',{'study':'reach27','run_id':rid,'allocated_episodes':len(episodes),'allocated_steps':len(episodes)*steps})
        render();return card

def live_pids(run):
    import psutil
    p=Path(run)/'status.json'
    if not p.exists():return []
    s=read(p);out=[]
    for key in ('owner_pid','server_pid','simulator_pid'):
        pid=s.get(key)
        if not pid:continue
        try:
            proc=psutil.Process(pid)
            expected=s.get(key.replace('_pid','_created_at'));created=proc.create_time();bound=abs(created-expected)<.001 if expected is not None else created>=s.get('started',0)-5
            if bound and proc.is_running() and proc.status()!=psutil.STATUS_ZOMBIE:out.append(pid)
        except psutil.NoSuchProcess:pass
    return out

def next_action():
    for c in unfinished():
        run=LAB/'runs'/c['run_id']
        if run.exists():
            if live_pids(run):return dict(kind='继续',reason='已分配run有存活进程，禁止重跑',command=f"python -m b2d.lab.reach27 monitor {c['id']}")
            return dict(kind='继续',reason='已启动run先独立收割，不重扣',command=f"python -m b2d.lab.reach27 harvest {c['id']}")
        return dict(kind='继续',reason='已锁定预测与预分配，可执行',command=f"python -m b2d.lab.reach27 run {c['id']}")
    decisions=SP/'decision.json';results=lines(SP/'results.jsonl')
    if decisions.exists():
        d=read(decisions)
        if d.get('after_card')==(results[-1]['card_id'] if results else None):return {k:d[k] for k in ('kind','reason','command')}
    reviews=lines(SP/'reviews.jsonl')
    if reviews:
        r=reviews[-1];return dict(kind=r['next_kind'],reason=r['reason'],command=r['next_command'])
    return dict(kind='回溯',reason='旧轨迹发现候选自相交，先复核原帧与完整路径',command='.envs/policy/bin/python -m b2d.lab.reach27.geometry legacy')

def describe_admission(admission,episodes):
    if not admission:return '尚无首球准入'
    record=admission.get('record',{});basis=[e for e in episodes if e['card_id']==record.get('basis')];name=Path(record.get('candidate','unknown')).name
    original=[f"{sum(e['Q1']=='pass' for e in basis)}/{len(basis)}"]+[f"{b['Q1']}/{b['n']}" for b in admission.get('batches',[])]
    joint=[f"{sum(bool(e['Q1_and_M']) for e in basis)}/{len(basis)}"]+[f"{b['Q1_and_M']}/{b['n']}" for b in admission.get('batches',[])]
    return f"已准入{name}：原Q1="+'、'.join(original)+'；Q1且M='+'、'.join(joint)+'；新前缀候选须单独准入'

def status():
    b=budget();return dict(goal='首球已准入，同局推进后续三球' if (SP/'first_ball_admission.json').exists() else '首球Q1且M，再同局后续任务',budget=b,next=next_action(),cards=len(lines(SP/'experiments.jsonl')),results=len(lines(SP/'results.jsonl')))

def render():
    s=status();reviews=lines(SP/'reviews.jsonl');r=reviews[-1] if reviews else {};cards=lines(SP/'experiments.jsonl');c=cards[-1] if cards else {}
    import shutil
    episodes=lines(SP/'episodes.jsonl');full=[e for e in episodes if e['steps']==1190];best_stages=max((e.get('ordered_stages',0) for e in full),default=0)
    pending=unfinished();pids=[pid for card in pending for pid in live_pids(LAB/'runs'/card['run_id'])]
    admission_summary=describe_admission(read(SP/'first_ball_admission.json') if (SP/'first_ball_admission.json').exists() else None,episodes)
    text='\n'.join([
      '01 目标 第一球可靠脱手留箱、几何复核，随后同局四球',
      f"02 版本 {c.get('candidate','尚未执行')}；原Q1与工程M分开",
      f"03 成绩 {admission_summary}；整局最多{best_stages}/4球，原生{sum(e['full_native'] is True for e in full)}/{len(full)}；最近{r.get('score','待审计')}" if (SP/'first_ball_admission.json').exists() else f"03 成绩 {r.get('score','待审计')}",
      f"04 首故障 {r.get('first_fault','旧实测几何复核中，尚待独立验证')}",
      '05 成功反例 旧Q1成功不自动满足M；原绕臂录像局号未确认',
      f"06 已排除 {r.get('excluded','旧q/RPC逐帧一致；URDF/USD独立FK差<0.001mm；原成功相交非映射误报')}",
      f"07 回溯 {c.get('parent_decision','clearance→approach固定方位/局部IK解支')}",
      f"08 下批 {s['next']['kind']}；{s['next']['reason']}",
      f"09 资源 余{s['budget']['remaining_wall_s']/3600:.2f}h；PID{pids}；预分配{s['budget']['nontrain_reserved']}次；磁盘{shutil.disk_usage(PROJECT).free/1e9:.1f}GB",
      f"10 证据 experiments.jsonl / results.jsonl / geometry/；卡{c.get('id','无')}",
      f"11 执行 {s['next']['command']}"
    ])+'\n';(SP/'NOW.md').write_text(text)
    parts=['# reach27 实验卡','']
    for card in cards:
        parts.extend([f"## {card['id']} · {card['node']}",'',json.dumps(card,ensure_ascii=False,indent=2),''])
    (SP/'EXPERIMENTS.md').write_text('\n'.join(parts));return text
