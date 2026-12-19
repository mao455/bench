"""Compact live view including post-score audit work and actual current counterexamples."""
from datetime import datetime,timezone
import os,time,uuid,psutil
from b2d.lab.core import LAB,PROJECT,read,lines
from .state import SP,SESSION_ID,budget,live_pids
from .current import mark

def live_driver(pid,started):
 try:
  p=psutil.Process(pid);return p.is_running() and p.status()!=psutil.STATUS_ZOMBIE and abs(p.create_time()-started)<10 and 'b2d.lab.golf27.auto' in ' '.join(p.cmdline())
 except (psutil.NoSuchProcess,psutil.AccessDenied):return False

def snapshot():
 b=budget();cards=lines(SP/'experiments.jsonl');scores={r['card_id']:r for r in lines(SP/'results.jsonl')};activity=[];audit_pending=[];records={}
 for c in cards:
  run=LAB/'runs'/c['run_id'];rp=SP/'records'/f'golf27_{c["id"]}.json';record=read(rp) if rp.exists() else None
  if record is not None:records[c['id']]=record
  if c['id'] not in scores:
   status=read(run/'status.json') if (run/'status.json').exists() else {};activity.append(dict(card=c['id'],run=c['run_id'],pids=live_pids(run),state=status.get('state','reserved')))
  elif record is None or record.get('status')!='complete':audit_pending.append(c['id'])
  elif record.get('status')=='complete' and (not (SP/'joint_records'/f'golf27_{c["id"]}.json').exists() or not (SP/'plots'/f'{c["id"]}_timeline.png').exists()):audit_pending.append(c['id'])
 starts={e['pid']:e for e in lines(SP/'timeline.jsonl') if e.get('event')=='serial_driver_started'};drivers=[dict(pid=pid,started=e['time']) for pid,e in starts.items() if live_driver(pid,e['time'])]
 effective={}
 for p in sorted((SP/'batch_reviews').glob('*.json'),key=lambda p:(p.stem[:4],2 if 'audit-v2' in p.stem else 1)):effective[p.stem[:4]]=(p,read(p))
 recent=list(effective.values())[-3:];counterexamples=[]
 for c in cards[-8:]:
  r=records.get(c['id'],{});f=r.get('joint60_data',{}).get('first_formal');conf=r.get('confirmations',[None]*4)
  if f:counterexamples.append(f"{c['id']}: step {f['physics_step']} {f['joint']}; golf confirm {conf[1]}")
  elif r.get('status')=='complete' and conf[1] is None:counterexamples.append(f"{c['id']}: no formal joint violation, no golf delivery; not a task success")
 batches=[read(p) for p in sorted((SP/'batches').glob('*.json'))];last_batch=batches[-1] if batches else {};plan=last_batch.get('plan',{})
 known=[r for r in records.values() if r.get('status')=='complete' and r.get('joint_event_success') is not None]
 unknown=len(cards)-len(known);success=sum(r.get('joint_event_success') is True for r in known)
 audited=sum(r.get('status')=='complete' for r in records.values())
 return dict(budget=b,activity=activity,audit_pending=audit_pending,live_serial_drivers=drivers,allocated=len(cards),scored=len(scores),audited=audited,joint_second=success,joint_second_unknown=unknown,current_method=plan.get('method','H001'),current_design=plan.get('design','paired_AB_BA'),candidates=plan.get('candidates',{}),counterexamples=counterexamples,recent_reviews=[dict(path=str(p.relative_to(SP)),batch=r.get('batch'),outcome=r.get('outcome'),decision=r.get('next_experiment')) for p,r in recent])

def update(note=None, publish=False):
 from zoneinfo import ZoneInfo
 from .stop_policy import constrain
 s=snapshot();original=s['budget'];authorization=read(SP/'authorization.json')
 b=constrain(original,read(SP/'stop_before_midnight.json'))
 cap=authorization['max_policy_steps'];remaining=max(0,b['remaining_wall_s'])
 when=datetime.fromtimestamp(b['deadline'],ZoneInfo('Asia/Shanghai')).isoformat()
 allocation_available=s['allocated']<b['max_runs'] and b['reserved_steps']+1190<=cap
 can_dispatch=remaining>=b['per_run_seconds']+120 and (allocation_available or bool(s['activity']))
 command='.envs/policy/bin/python -m b2d.lab.golf27.auto resume' if can_dispatch else '.envs/policy/bin/python -m b2d.lab.golf27.current_v3 --publish'
 if SESSION_ID:command='B2D_GOLF27_AUTHORIZATION_ID='+SESSION_ID+' '+command
 records=[read(p) for p in (SP/'records').glob('golf27_G*.json')]
 scores=lines(SP/'results.jsonl');complete=[r for r in records if r.get('status')=='complete']
 native_strict=sum(r.get('native') is True and r.get('strict') is True for r in scores)
 jfull=sum(r.get('native_strict_Jfull') is True for r in scores)
 known={r['card'] for r in complete};unknown=s['allocated']-len(known)
 retained=sum(bool(r.get('terminal_spatial_inside',[False])[0]) for r in complete)
 j60=sum(r.get('joint60')=='pass' for r in complete)
 full_intersection=sum(r.get('score',{}).get('native_strict_Jfull') is True and r.get('joint60')=='pass' for r in complete)
 counters=dict(allocated=s['allocated'],scored=s['scored'],physical_complete=len(complete),physical_unknown=unknown,first_ball_terminal_retained=retained,formal_60Hz_pass=j60,compliant_second=s['joint_second'],native_strict=native_strict,native_strict_Jfull=jfull,native_strict_Jfull_J60=full_intersection)
 s.update(effective_budget=b,stage_counts=counters,command=command)
 next_action='仅离线审计、恢复核验与收尾；本次窗口不再启动仿真' if not can_dispatch else ('监测已登记执行与收割' if s['activity'] or s['live_serial_drivers'] else '根据完整审查选择下一判别；登记仍须独立准入')
 if not allocation_available and not s['activity']:next_action='本次分配额度已耗尽；仅收割、离线审计与收尾，时钟剩余不形成新额度'
 timestamp=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
 facts=[f'审计截止：{timestamp}',f'仿真有效截止：{when}；剩余 {remaining:.0f} 秒；单局上限 {b["per_run_seconds"]} 秒。',f'分配 {s["allocated"]}/{b["max_runs"]} 局，{b["reserved_steps"]}/{cap} 拍；已评分 {s["scored"]}；完整物理审计 {len(complete)}；未知 {unknown}。',f'合规二球 {s["joint_second"]}/{len(complete)}；原生且严格四球 {native_strict}/{s["scored"]}；其中 Jfull 交集 {jfull}。未完成物理审计不计作失败轨迹或成功。',f'当前历史方法：{s["current_method"]}；设计：{s["current_design"]}。',f'下一动作：{next_action}。',f'当前可执行命令：`{command}`']
 page=['# golf27 CURRENT',*facts,f'执行/待执行：{s["activity"]}；存活串行驱动：{s["live_serial_drivers"]}',f'审计缺项：{s["audit_pending"]}',f'最近判决：{s["recent_reviews"]}','关键反例：'+'；'.join(s['counterexamples']),'原授权时钟与收据未修改；原始证据保留在 records/、joint_records/、batch_reviews/ 和 timeline.jsonl。']
 ownership=SP/'ownership_reviews/G008.json'
 if ownership.exists():page.append('控制来源修订：'+str(read(ownership)['difference'])+'；依据 ownership_reviews/G008.json，原审查保留。')
 if note:page.append(note)
 def atomic(path,content):
  tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp');tmp.write_text('\n\n'.join(content)+'\n');os.replace(tmp,path)
 atomic(SP/'CURRENT.md',page)
 if publish:
  public=['# golf27 当前进展',*facts,f'完整轨迹终局首球保留 {retained}/{len(complete)}；正式 60 Hz 限位通过 {j60}/{len(complete)}；原生严格四球、Jfull 与全程 60 Hz 合规交集 {full_intersection}。抓取段最终发令、实动、闭合及拿稳的逐阶段分母见阶段性结算；取景运动不计有效闭合。',('ACT 手指隔离与 RPC 验收见当前方法树；本轮未训练。离线测试不构成抓取成绩。' if SESSION_ID else '旧任务已结算；不沿用旧授权启动新实验。'),'[阶段性结算](FINAL_REPORT.md) · [方法树](METHOD_TREE.md) · [复现与恢复](METHOD_AND_REPRODUCE.md) · [目录及退役索引](../README.md)','本机权威页：'+str((SP/'CURRENT.md').relative_to(PROJECT))+'；原始轨迹、日志和授权只留本机。']
  atomic(PROJECT/'docs/research/golf27/published/AUTO_CURRENT.md',public)
 return s

if __name__=='__main__':
 import argparse,json
 parser=argparse.ArgumentParser();parser.add_argument('--publish',action='store_true')
 print(json.dumps(update(publish=parser.parse_args().publish),ensure_ascii=False))
