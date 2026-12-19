"""One atomic page derived from the live ledger, not a second hand-written ledger."""
from datetime import datetime,timezone
import os,uuid,time
from b2d.lab.core import LAB,read,write,lines,append
from .state import SP,budget,live_pids

def update(note=None):
    b=budget();cards=lines(SP/'experiments.jsonl');scores={r['card_id']:r for r in lines(SP/'results.jsonl')};pending=[c for c in cards if c['id'] not in scores];reviews=sorted((SP/'batch_reviews').glob('*.json'),key=lambda p:(p.stem[:4],2 if 'audit-v2' in p.stem else 1));last=read(reviews[-1]) if reviews else {};activity=[]
    for c in pending:
        run=LAB/'runs'/c['run_id'];status=read(run/'status.json') if (run/'status.json').exists() else {};activity.append(dict(card=c['id'],run=c['run_id'],pids=live_pids(run),state=status.get('state','reserved')))
    page=['# golf27 CURRENT','',f'更新：{datetime.now(timezone.utc).isoformat()}','目标：正常Full中首球持续留箱、合规严格高尔夫交接，再推进合规四球。',f'授权：{b["authorization_id"]}；起点：{b["clock_started_at"]}；固定截止：{b["deadline"]}',f'额度：已分配{b["reserved_runs"]}/96局、{b["reserved_steps"]}/114240拍；连续墙钟剩余{b["remaining_wall_s"]:.0f}秒。',f'原评分收割{len(scores)}局；活动/待执行：{activity}',f'最近判决：{last.get("next_experiment","等待首批")}',f'下一动作：{"监测活动进程，然后继续登记顺序" if pending else "收割并根据新证据选择、实现、登记下一实验"}。','关键反例：历史首故障8/14是未被H001直接改令的拇指；A/A第0拍RGB可分叉；未检出抬升代理不等于空手。','证据：batches/、cards/、results.jsonl、records/、batch_reviews/、auto_history/、timeline.jsonl。','恢复：.envs/policy/bin/python -m b2d.lab.golf27.auto resume','普通串行worker只执行已登记任务，不设计新方法；尚无已验证的宿主会话自动恢复能力。']
    if cards:page.insert(5,'最近候选：'+str([(c['id'],c['arm'],c['candidate'].split('/')[-1]) for c in cards[-6:]]))
    if note:page.append(note)
    tmp=SP/('CURRENT.'+uuid.uuid4().hex+'.tmp');tmp.write_text('\n\n'.join(page)+'\n');os.replace(tmp,SP/'CURRENT.md');return dict(budget=b,activity=activity,last_decision=last.get('next_experiment'))

def mark(event,**data):append(SP/'timeline.jsonl',dict(event=event,time=time.time(),**data))
