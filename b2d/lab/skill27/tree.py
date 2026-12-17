"""Append-only pre-action cards and results; minimal shared decision panel."""
from b2d.lab.core import *
from .state import SP,budget_check
import shutil

def candidate_hash(candidate):
    if not candidate:return 'official_ACT_unmodified'
    p=within(candidate,PROJECT/'research/work/skill27/B/rep1',True)
    return digest({str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts})

def next_sample(split):
    with registry() as c: v=c.execute('select max(episode) from samples where task=? and split=?',('27',split)).fetchone()[0]
    lo,hi=protocol()['splits'][split]; ep=max(lo,lo if v is None else v+1)
    if ep>hi:raise LabError('Split exhausted')
    return ep

def preregister(card):
    if any(c['id']==card['id'] for c in lines(SP/'experiments.jsonl')):raise LabError('Card is immutable')
    for key in ('hypothesis','parent_version','change','prediction','competitor','revoke_if','metrics','split','steps'):
        if not card.get(key):raise LabError('Missing preregistration: '+key)
    card=dict(card)
    card.setdefault('candidate',None);card.setdefault('episodes',[next_sample(card['split'])]);card.setdefault('parent',None)
    card.update(candidate_hash=candidate_hash(card['candidate']),time=time.time(),hypothesis_kind=card.get('hypothesis_kind','Agent new hypothesis'))
    budget_check('skill27',card['split'],len(card['episodes']),card['steps'])
    lo,hi=protocol()['splits'][card['split']]
    if any(not lo<=e<=hi for e in card['episodes']):raise LabError('Split violation')
    with registry() as c:
        for e in card['episodes']:
            owners=c.execute('select distinct study from samples where task=? and split=? and episode=?',('27',card['split'],e)).fetchall()
            if any(o[0]!='skill27' for o in owners):raise LabError('Historical/cross-study layout forbidden')
    append(SP/'experiments.jsonl',card);render();return card

def admit(study,split,start,episodes,policy,candidate,steps,parent=None):
    if study!='skill27':raise LabError('Wrong study')
    ch=candidate_hash(candidate); done={r['card_id'] for r in lines(SP/'results.jsonl')}
    done.update(r['card_id'] for r in lines(SP/'cancelled_cards.jsonl'))
    matching=[c for c in lines(SP/'experiments.jsonl') if c['id'] not in done and c['split']==split and c['episodes']==list(range(start,start+episodes)) and c['steps']==(steps or 1190) and c['candidate_hash']==ch and c.get('parent')==parent]
    if len(matching)!=1:raise LabError('Exactly one immutable prospective card must match execution')
    card=matching[0]
    if (candidate is None)!=(policy=='act'):raise LabError('Policy mismatch')
    return dict(card_id=card['id'],prediction=card['prediction'],reason=card['change'],hypothesis=card['hypothesis'],candidate_hash=ch)

def record_result(run_id,admission):
    run=LAB/'runs'/run_id; result=dict(card_id=admission['card_id'],run_id=run_id,time=time.time(),status=read(run/'status.json'))
    append(SP/'results.jsonl',result)
    state=read(SP/'state.json');state['latest_run']=run_id;write(SP/'state.json',state);render()

def update(**kwargs):
    state=read(SP/'state.json');state.update(kwargs);write(SP/'state.json',state)
    append(SP/'decisions.jsonl',dict(time=time.time(),**kwargs));render()

def render():
    state=read(SP/'state.json');b=budget_check('skill27','paired',0,0);cards=lines(SP/'experiments.jsonl');results=lines(SP/'results.jsonl');free=shutil.disk_usage(PROJECT).free/1e9
    active=[r['id'] for r in entities('run') if r['metadata'].get('study')=='skill27' and r['state'] in ('running','starting')]
    command='python -m b2d.lab.skill27 status' if active else state['next_command']
    now='\n'.join([f"01 目标    {state['goal']}",f"02 进度    {state['stage']}；首球放行={state.get('first_ball_passed',False)}",f"03 最佳    {state['best']}",f"04 反例    {state['counterexample']}",f"05 分歧    {state['difference']}",f"06 动作    {state['next_action']}",f"07 判决    {state['decision']}",f"08 资源    剩余{b['remaining_wall_s']/3600:.2f}小时；尝试{b['nontrain_reserved']}/180；训练{b['train_decisions_reserved']}/60000；磁盘{free:.1f}GB；运行{active}",f"09 证据    最新卡{cards[-1]['id'] if cards else '未知，登记首卡'}；run={state.get('latest_run','未知，下一局获取')}",f"10 立即执行 {command}"])
    tmp=SP/'NOW.tmp';tmp.write_text(now+'\n');os.replace(tmp,SP/'NOW.md')
    cancelled={r['card_id']:r for r in lines(SP/'cancelled_cards.jsonl')}
    text='# skill27 实验卡\n\n'
    for c in reversed(cards):
        rs=[r for r in results if r['card_id']==c['id']]
        if not rs and c['id'] in cancelled:rs=[dict(cancelled_before_execution=cancelled[c['id']])]
        text+=f"## {c['id']} — {c['hypothesis']}\n\n"+'\n'.join(f'- **{k}**：{json.dumps(v,ensure_ascii=False)}' for k,v in c.items())+'\n\n'+f"结果：{json.dumps(rs,ensure_ascii=False)}\n\n"
    (SP/'EXPERIMENTS.md').write_text(text)
    if not (SP/'method_tree.json').exists():write(SP/'method_tree.json',dict(root='Q1 then ordered four balls',current='FIRST_DELIVERY',nodes=[dict(id='FIRST_DELIVERY',parent='TASK',status='active',purpose='first ball released and retained',source='user',alternatives=['independent closed-loop capture/transport/release','ACT baseline'],minimal_counterexample='stable scoring while hand supports ball',x='observed center/palm/box relation before action',b='method-specific physical boundary, not sample median',uncertainty='calibration/association must be measured')]))
    tree=read(SP/'method_tree.json');by_id={n['id']:n for n in tree['nodes']};chain=[];seen=set();cursor=tree['current']
    while cursor in by_id and cursor not in seen:
        seen.add(cursor);chain.append(by_id[cursor]);cursor=by_id[cursor].get('parent')
    ordered=chain+[n for n in tree['nodes'] if n['id'] not in seen]
    path=' → '.join(n['id'] for n in reversed(chain)) or tree['current']
    parts=['# skill27 方法树','',f"当前路径：{path}",'',f"最强反例：{state['counterexample']}",'']
    for n in ordered:
        parts += [f"## {n['id']}",'']+[f"- **{k}**：{json.dumps(v,ensure_ascii=False)}" for k,v in n.items()]+['']
    (SP/'METHOD_TREE.md').write_text('\n'.join(parts))
    return now
