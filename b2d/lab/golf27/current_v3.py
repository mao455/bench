"""Compact live view including post-score audit work and actual current counterexamples."""
from datetime import datetime,timezone
import os,time,uuid,psutil
from b2d.lab.core import LAB,read,lines
from .state import SP,budget,live_pids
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
  elif record is None or record.get('status')=='audit_error':audit_pending.append(c['id'])
  elif record.get('status')=='complete' and (not (SP/'joint_records'/f'golf27_{c["id"]}.json').exists() or not (SP/'plots'/f'{c["id"]}_timeline.png').exists()):audit_pending.append(c['id'])
 starts={e['pid']:e for e in lines(SP/'timeline.jsonl') if e.get('event')=='serial_driver_started'};drivers=[dict(pid=pid,started=e['time']) for pid,e in starts.items() if live_driver(pid,e['time'])]
 effective={}
 for p in sorted((SP/'batch_reviews').glob('*.json'),key=lambda p:(p.stem[:4],2 if 'audit-v2' in p.stem else 1)):effective[p.stem[:4]]=(p,read(p))
 recent=list(effective.values())[-3:];counterexamples=[]
 for c in cards[-8:]:
  r=records.get(c['id'],{});f=r.get('joint60_data',{}).get('first_formal');conf=r.get('confirmations',[None]*4)
  if f:counterexamples.append(f"{c['id']}: step {f['physics_step']} {f['joint']}; golf confirm {conf[1]}")
  elif r.get('status')=='complete' and conf[1] is None:counterexamples.append(f"{c['id']}: no formal joint violation, no golf delivery; not a task success")
 batches=[read(p) for p in sorted((SP/'batches').glob('*.json'))];last_batch=batches[-1] if batches else {};plan=last_batch.get('plan',{});unknown=sum(r.get('joint_event_success') is None for r in records.values());success=sum(r.get('joint_event_success') is True for r in records.values())
 return dict(budget=b,activity=activity,audit_pending=audit_pending,live_serial_drivers=drivers,allocated=len(cards),scored=len(scores),audited=len(records),joint_second=success,joint_second_unknown=unknown,current_method=plan.get('method','H001'),current_design=plan.get('design','paired_AB_BA'),candidates=plan.get('candidates',{}),counterexamples=counterexamples,recent_reviews=[dict(path=str(p.relative_to(SP)),batch=r.get('batch'),outcome=r.get('outcome'),decision=r.get('next_experiment')) for p,r in recent])

def update(note=None):
 s=snapshot();b=s['budget'];next_action='监测已登记执行与收割' if s['activity'] or s['audit_pending'] or s['live_serial_drivers'] else '根据完整审查选择、实现、登记下一实验'
 page=['# golf27 CURRENT',f'更新：{datetime.now(timezone.utc).isoformat()}','目标：正常Full中稳定、全程关节合规地严格交付四球；当前诊断为首球保留与严格高尔夫联合事件。',f"当前方法：{s['current_method']}；设计：{s['current_design']}",f"候选：{ {a:v.get('path') for a,v in s['candidates'].items()} }",f"授权 {b['authorization_id']}；固定起点 {b['clock_started_at']}；截止 {b['deadline']}；剩余 {b['remaining_wall_s']:.0f}秒。",f"分配 {b['reserved_runs']}/{b['max_runs']}局，{b['reserved_steps']}/114240拍；原评分{s['scored']}、物理审计{s['audited']}；合规二球{s['joint_second']}，未知{s['joint_second_unknown']}。",f"执行/待执行：{s['activity']}",f"已评分但尚缺审计/图：{s['audit_pending']}；实查存活串行驱动：{s['live_serial_drivers']}",f"最近判决：{s['recent_reviews']}",'关键反例：'+'；'.join(s['counterexamples']),f'下一动作：{next_action}。','恢复：.envs/policy/bin/python -m b2d.lab.golf27.auto_v2 resume','证据入口：batch_reviews/、records/、joint_records/、plots/、anomalies/、timeline.jsonl。','已观察到同一目标在普通回合结束后由宿主继续推进；没有验证宿主崩溃或机器重启后的自动恢复。串行驱动只执行已登记批次，不设计新方法。']
 ownership=SP/'ownership_reviews/G008.json'
 if ownership.exists():
  evidence=read(ownership);page.append('控制来源修订：'+str(evidence['difference'])+'；依据 ownership_reviews/G008.json，原审查保留。')
 if note:page.append(note)
 tmp=SP/('CURRENT.'+uuid.uuid4().hex+'.tmp');tmp.write_text('\n\n'.join(page)+'\n');os.replace(tmp,SP/'CURRENT.md');return s
if __name__=='__main__':
 import json
 print(json.dumps(update(),ensure_ascii=False))
