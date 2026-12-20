"""Read-only ledger summary; publishing never registers, resumes or changes old state."""
import json, os, time, uuid
from datetime import datetime, timezone
from b2d.lab.core import LAB, PROJECT, read, lines, append
from b2d.lab.storage import live_pids
from .state import SP
from .review import intersection


def mark(event,**data):
    append(SP/'timeline.jsonl',dict(event=event,time=time.time(),**data))


def count_metric(records,name,getter):
    values=[getter(record) for record in records]
    return dict(metric=name,passed=sum(value is True for value in values),
        failed=sum(value is False for value in values),unknown=sum(value is None for value in values),
        known=sum(value is not None for value in values),allocated=len(values))


def second_outcome(record):
    value=record.get('joint_event_success')
    if value is True or record.get('status')=='complete':return value
    if record.get('joint60')=='fail':return False
    return None


def snapshot(root=None):
    root=SP if root is None else root
    cards=lines(root/'experiments.jsonl')
    scores={row['card_id']:row for row in lines(root/'results.jsonl')}
    records=[];activity=[]
    for card in cards:
        path=root/'records'/f"golf27_{card['id']}.json"
        record=read(path) if path.exists() else dict(status='missing_evidence')
        records.append(record)
        if card['id'] not in scores:
            run=LAB/'runs'/card['run_id']
            activity.append(dict(card=card['id'],pids=live_pids(run),started=run.exists()))
    receipt=read(root/'authorization.json') if (root/'authorization.json').exists() else {}
    clock=read(root/'clock.json') if (root/'clock.json').exists() else {}
    stop=read(root/'stop_before_midnight.json') if (root/'stop_before_midnight.json').exists() else {}
    deadlines=[value for value in (receipt.get('deadline'),clock.get('deadline')) if value is not None]
    if stop.get('authorization_id')==receipt.get('authorization_id') and stop.get('simulation_dispatch_deadline_epoch') is not None:
        deadlines.append(stop['simulation_dispatch_deadline_epoch'])
    deadline=min(deadlines) if deadlines else None
    metrics=[count_metric(records,'compliant_second',second_outcome),
        count_metric(records,'first_ball_terminal_retained',lambda row:bool(row['terminal_spatial_inside'][0]) if row.get('status')=='complete' and row.get('terminal_spatial_inside') else None),
        count_metric(records,'formal_60Hz',lambda row:True if row.get('joint60')=='pass' else False if row.get('joint60')=='fail' else None)]
    terminal_scores=[scores.get(card['id'],{}) if record.get('status')=='complete' else {} for card,record in zip(cards,records)]
    for name in ('native','strict'):
        metrics.append(count_metric(terminal_scores,name,lambda score:score.get(name)))
    joined=[]
    for card,record in zip(cards,records):
        score=scores.get(card['id'],{}) if record.get('status')=='complete' else {}
        joint_full=record.get('joint20_recompute',{}).get('Jfull',score.get('Jfull'))
        values=[score.get('native'),score.get('strict'),None if joint_full not in ('pass','fail') else joint_full=='pass',None if record.get('joint60') not in ('pass','fail') else record['joint60']=='pass']
        joined.append(dict(Jfull=values[2],native_strict=intersection(*values[:2]),native_strict_Jfull=intersection(*values[:3]),all=intersection(*values)))
    for name,key in (('Jfull','Jfull'),('native_strict','native_strict'),('native_strict_Jfull','native_strict_Jfull'),('native_strict_Jfull_J60','all')):
        metrics.append(count_metric(joined,name,lambda row:row[key]))
    reviews=[read(path) for path in sorted((root/'batch_reviews').glob('*.json'))]
    known=sum(row.get('status')=='complete' for row in records)
    stages=[]
    source=root/'stage_summary_final.json'
    if source.exists():
        historical=[row for row in read(source)['rows'] if row.get('complete')]
        for name,key in (('原口径抓取实动','capture_motion_step'),('原口径实测闭合','close_motion_step'),('可见拿稳','held_witness_ticks')):
            passed=sum(bool(row.get(key)) if key=='held_witness_ticks' else row.get(key) is not None for row in historical)
            stages.append(dict(metric=name,passed=passed,known=len(historical)))
    outcomes=[]
    for card,record in zip(cards,records):
        run=LAB/'runs'/card['run_id']
        status=read(run/'status.json') if (run/'status.json').exists() else {}
        if record.get('status')=='complete':
            native=scores.get(card['id'],{}).get('native')
            outcome='task_success' if native is True else 'task_failure' if native is False else 'native_score_unknown'
        elif status.get('state') in ('executed','completed'):outcome='audit_error'
        elif record.get('status')=='truncated' or status.get('simulator_pid') or (run/'audit/action_trace.jsonl').exists():outcome='interrupted_without_terminal'
        elif status:outcome='deployment_failure'
        elif record.get('status')=='audit_error':outcome='audit_error'
        else:outcome='unstarted_or_missing_evidence'
        outcomes.append(outcome)
    return dict(audit_cutoff=datetime.now(timezone.utc).isoformat(),authorization_id=receipt.get('authorization_id'),
        allocated=len(cards),settled=len(scores),physical_complete=known,physical_unknown=len(cards)-known,
        evidence_statuses={status:sum(row.get('status')==status for row in records) for status in sorted({row.get('status','unknown') for row in records})},
        settlement_categories={category:outcomes.count(category) for category in sorted(set(outcomes))},
        framework_version=read(PROJECT/'configs/research/framework.lock.json')['version'] if (PROJECT/'configs/research/framework.lock.json').exists() else 'unavailable',
        reserved_steps=sum(card.get('allocated_steps',1190) for card in cards),max_runs=receipt.get('max_runs'),
        max_policy_steps=receipt.get('max_policy_steps'),deadline=deadline,activity=activity,metrics=metrics,
        latest_decision=reviews[-1].get('next_experiment') if reviews else None,
        research_stop=next((row for row in reversed(lines(root/'timeline.jsonl')) if row.get('event')=='research_stopped'),None),
        historical_stage_metrics=stages,
        command='python -m b2d.lab.golf27 current'+(' --session '+root.name if root.parent.name=='sessions' else ''),
        execution='stopped; a current explicit receipt and admission are required',
        source=str(root.relative_to(PROJECT)))


def render(summary):
    page=['# golf27 当前进展',
        '账本范围：`'+str(summary['authorization_id'] or 'historical')+'`。本页只读汇总，旧命令与状态不构成新运行权限。',
        '审计截止：'+summary['audit_cutoff'],
        '当前框架：`'+summary['framework_version']+'`。',
        f"范围内分配 {summary['allocated']}；已结算 {summary['settled']}；完整物理记录 {summary['physical_complete']}；终局未知 {summary['physical_unknown']}。"]
    if summary['max_runs'] is not None:
        page.append(f"预占 {summary['allocated']}/{summary['max_runs']} 局、{summary['reserved_steps']}/{summary['max_policy_steps']} 策略拍。账面余量不等于可执行余量，还须满足分区、截止与全部保护。")
    if summary['deadline'] is not None:
        page.append('原始有效截止：'+datetime.fromtimestamp(summary['deadline'],timezone.utc).isoformat()+'。不因刷新状态延长。')
    if summary.get('research_stop'):
        page.append('研究已停止：'+str(summary['research_stop'].get('reason'))+'。没有自动安排下一轮。')
    page.append('终局类别：'+json.dumps(summary['settlement_categories'],ensure_ascii=False)+'。审计文件状态另行保留，不把部署失败、运行中断和任务失败混为一类。')
    table=['|口径|通过|已知失败|未知|有效分母|','|---|---:|---:|---:|---:|']
    for metric in summary['metrics']:
        table.append(f"|{metric['metric']}|{metric['passed']}|{metric['failed']}|{metric['unknown']}|{metric['known']}|")
    page.append('\n'.join(table))
    if summary['historical_stage_metrics']:
        page.append('原已完成实验阶段分母（保留原口径，非本轮物理成绩）：\n\n'+'\n'.join(f"- {row['metric']}：{row['passed']}/{row['known']}。" for row in summary['historical_stage_metrics']))
    page.extend(['状态只读命令：`'+summary['command']+'`',
        '最近封存研究建议：`'+str(summary['latest_decision'])+'`；保留原结算，建议本身不派发任务。当前判断见方法树。',
        '阶段到达、实测闭合与拿稳以 [已完成实验结算](FINAL_REPORT.md) 的分母为准；取景不算抓取接管。',
        '[方法树](METHOD_TREE.md) · [现役入口与历史恢复](../README.md)',
        '原始证据仅本机：`'+summary['source']+'`；正式容差 1e-4 rad，二球确认包含第 3c−1 物理步。'])
    return '\n\n'.join(page)+'\n'


def update(note=None,publish=False,root=None):
    result=snapshot(root)
    if publish:
        path=PROJECT/'docs/research/golf27/published/AUTO_CURRENT.md'
        temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
        temporary.write_text(render(result))
        os.replace(temporary,path)
    return result


if __name__=='__main__':
    import sys
    from .auto import main
    main(['current',*sys.argv[1:]])
