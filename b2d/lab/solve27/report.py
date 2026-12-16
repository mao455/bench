"""Study-only reporting from native evidence; missing evidence never passes."""
import csv,collections,time
from b2d.lab.core import *

def full_native(row,plan):
    queries=row.get('policy_query_count')
    if not queries or not isinstance(row.get('steps'),int):return False
    steps=row['steps'];native_success=bool(row.get('success'))
    # Native early stop may occur after physics step1 or2 of the last K=1 action.
    execution_complete=(3*(queries-1)<steps<=3*queries) if native_success else (steps==3*queries)
    return bool(plan['policy_steps']==1190 and not row.get('error') and 0<queries<=1190 and (queries==1190 or native_success) and execution_complete)

def retained_prefix(events):
    last=-1;count=0
    for e in events:
        t=e.get('first_stable_start')
        if t is None or t<=last or not e.get('last_10_good'):break
        count+=1;last=t
    return count

def prediction_tables(reviews):
    tables={}
    for r in reviews:
        group=r.get('selection','sequential');key=r['candidate']+' / '+group+(' / '+r['endpoint'] if r.get('endpoint') else '')
        t=tables.setdefault(key,dict(TP=0,FP=0,TN=0,FN=0,unknown=0,not_reached=0,total=0,judged=0))
        t['total']+=1;p=r.get('prediction','unknown');o=r.get('outcome','unknown')
        if o=='not_reached':t['not_reached']+=1
        elif p not in ('pass','fail') or o not in ('pass','fail'):t['unknown']+=1
        else:
            t['judged']+=1;t['TP' if p=='pass' and o=='pass' else 'FP' if p=='pass' else 'TN' if o=='fail' else 'FN']+=1
    for t in tables.values():t['judged_coverage']=t['judged']/t['total'] if t['total'] else None
    return tables

def matched_best(comparison,best):
    pairs=[x for x in comparison.get('pairs',[]) if x['candidate']==best and x['full_task_comparison']]
    return {'pair_records':len(pairs),'unique_layouts':len({(x['split'],x['episode']) for x in pairs}),'native_successes':[sum(bool(x['native'][i]) for x in pairs) for i in (0,1)],'strict_passes':[sum(x['strict'][i]=='pass' for x in pairs) for i in (0,1)],'baseline_only_complete':sum(x['native'][0] and not x['native'][1] for x in pairs),'candidate_only_complete':sum(x['native'][1] and not x['native'][0] for x in pairs),'order':['P0',best],'comparison_generated':comparison.get('generated')}

def generate():
    sp=study_path('solve27');rows=[];runs=[];videos=[]
    for entity in entities('run'):
        if entity['metadata'].get('study')!='solve27':continue
        r=Path(entity['path']);m=read(r/'manifest.json');s=read(r/'status.json');policy=m['candidate'] if m['candidate']=='act' else Path(m['candidate']).name
        runs.append({'run':r.name,'policy':policy,'status':s,'allocated_episodes':m['allocated_episodes'],'split':m['split']})
        summary=read(r/'audit/summary.json') if (r/'audit/summary.json').exists() else {}
        by_ep={x['episode']:x for x in summary.get('episodes',[])}
        seen=set()
        for f in (r/'metrics').rglob('per_episode.jsonl'):
            for n in lines(f):
                ep=n['episode_index'];seen.add(ep);e=by_ep.get(ep,{});events=e.get('strict_audit',{}).get('events',[])
                dpath=sp/'diagnostics'/f'{r.name}_{ep}';motion=read(dpath/'motion_audit_v2.json') if (dpath/'motion_audit_v2.json').exists() else {}
                row={'run':r.name,'policy':policy,'snapshot':m['source_hash'],'split':m['split'],'episode':ep,'state':s['state'],'planned_decisions':m['plan']['policy_steps'],'actual_decisions':n.get('policy_query_count'),'physics_steps':n.get('steps'),'native_success':bool(n.get('success')),'valid_full':full_native(n,m['plan']),'strict_status':e.get('strict_status','unknown'),'lscr':n.get('latched_stage_completion_rate'),'retained_ordered_prefix':retained_prefix(events),'layout_fingerprint':e.get('layout_fingerprint'),'first_transport_proxy_v2':motion.get('events',[{}])[0].get('first'),'error':n.get('error'),'tool_error':s.get('error'),'native_metrics_file':str(f),'observed_native_episode':True}
                for i in range(4):
                    v=events[i] if i<len(events) else {}
                    for field in ('first_stable_start','first_stable_confirm_tick','first_above_20mm','first_inside','peak_dz_mm','last_10_good'):
                        row[f'ball{i+1}_{field}']=v.get(field)
                    row[f'ball{i+1}_exits']=json.dumps(v.get('exits',[]))
                rows.append(row)
        for ep in range(m['plan']['start'],m['plan']['start']+m['allocated_episodes']):
            if ep not in seen:
                rows.append({'run':r.name,'policy':policy,'snapshot':m['source_hash'],'split':m['split'],'episode':ep,'state':s['state'],'planned_decisions':m['plan']['policy_steps'],'actual_decisions':None,'physics_steps':None,'native_success':None,'valid_full':False,'strict_status':'unknown','lscr':None,'retained_ordered_prefix':0,'layout_fingerprint':None,'first_transport_proxy_v2':None,'error':'allocated episode has no native metric; execution may not have started','tool_error':s.get('error'),'native_metrics_file':None,'observed_native_episode':False})
        if (r/'videos/index.json').exists():
            for v in read(r/'videos/index.json'):
                v={**v,'policy':policy,'split':m['split'],'selection':'sequential development','extra_noise':0 if not m.get('stress') else 'see manifest','extra_delay':0 if not m.get('stress') else 'see manifest'};videos.append(v)
    totals={}
    for policy in sorted({x['policy'] for x in rows}):
        rr=[x for x in rows if x['policy']==policy and x['split']!='train'];full=[x for x in rr if x['valid_full']]
        totals[policy]={'valid_full':len(full),'native_successes':sum(x['native_success'] for x in full),'strict':dict(collections.Counter(x['strict_status'] for x in full)),'partial_or_failed':sum(not x['valid_full'] for x in rr),'stage_funnel':[sum(x['retained_ordered_prefix']>=i for x in full) for i in range(1,5)],'peak_ordered_prefix':max([x['retained_ordered_prefix'] for x in full] or [0])}
    card=read(sp/'study.json');state=read(sp/'state.json');reviews=lines(sp/'prediction_reviews.jsonl');predictions=prediction_tables(reviews)
    budget={'started':card['created'],'deadline':card['deadline'],'elapsed_wall_s':time.time()-card['created'],'reserved_nontraining_attempts':sum(x['allocated_episodes'] for x in runs if x['split']!='train'),'observed_native_episodes':len([x for x in rows if x['split']!='train' and x['observed_native_episode']]),'actual_nontraining_decisions':sum(x['actual_decisions'] or 0 for x in rows if x['split']!='train'),'actual_training_line_decisions':sum(x['actual_decisions'] or 0 for x in rows if x['split']=='train'),'run_wall_s':sum(x['status'].get('wall_seconds',0) for x in runs)}
    paired=matched_best(read(sp/'comparison.json') if (sp/'comparison.json').exists() else {},state.get('best'))
    budget['decision_count_basis']='Native recorded successful execution query counts, including failed-run partial execution; rejected/unrecorded RPC attempts are not invented'
    budget['wall_until_last_run_finished_s']=max([x['status'].get('finished',card['created']) for x in runs] or [card['created']])-card['created']
    report={'paired_best':paired,'default_sample_forecasts':read(sp/'whole_task_forecasts.json') if (sp/'whole_task_forecasts.json').exists() else None,'generated':time.time(),'study':'solve27','ongoing':not bool(state.get('stop_reason')),'stop_reason':state.get('stop_reason'),'best':state.get('best'),'totals':totals,'runs':runs,'episodes':rows,'budget':budget,'prediction_tables':predictions,'prediction_review_count':len(reviews),'caveat':'single-session simulation discovery; no independent F/H/B comparison; camera JPEG cannot recreate exact historical ACT inference; no force-confirmed grasp claims'}
    write(sp/'report.json',report);write(sp/'video_index.json',videos)
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (sp/'episodes.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    text=['# solve27 实验记录','',f"更新 {time.strftime('%Y-%m-%d %H:%M:%S')}。"+('研究仍在进行。' if report['ongoing'] else '停止原因：'+str(report['stop_reason'])),f"当前保留版本：{report['best']}。仅仿真 B 单会话发现性实验。",'',f"同布局完整配对共{paired['pair_records']}条记录、{paired['unique_layouts']}个布局：P0原生成功{paired['native_successes'][0]}，候选原生成功{paired['native_successes'][1]}；严格通过分别{paired['strict_passes'][0]}、{paired['strict_passes'][1]}。原版独自完整成功{paired['baseline_only_complete']}局，候选独自完整成功{paired['candidate_only_complete']}局。",'下方总体分母的样本集合不同，不能直接用总体比例比较算法优劣。','', '|策略|原生完整成功/有效整局|严格通过/失败/未知|四球有序留箱漏斗|短截或失败记录|','|---|---:|---|---|---:|']
    for p,t in totals.items():
        a=t['strict'];text.append(f"|{p}|{t['native_successes']}/{t['valid_full']}|{a.get('pass',0)}/{a.get('fail',0)}/{a.get('unknown',0)}|{t['stage_funnel']}|{t['partial_or_failed']}|")
    text+=['',f"预算与实耗：{json.dumps(budget,ensure_ascii=False)}",'', '原生有效完整局按实际1190拍或原生正常早停判定；后处理出错也不排除有效的任务失败。未启动的批内剩余局只计保守预留，实际采样单列。', '稳定入箱按纠正后的xyzw上游谓词逐球独立计算，连续10个原始20Hz点；同时首次稳定、缺尾及短截保留unknown。', '受控搬运字段采用motion-proxy-v2；无接触力证据，仅是升高、双方位移和共同运动代理。v1原记录保留，不能当作新证据。','', '事前预测四格（按候选、端点和选样方式分开）：', '```json',json.dumps(predictions,ensure_ascii=False,indent=2),'```','', '默认逐局sample_predictions中的unknown不改写；可检验技能预测由带原卡哈希的prediction_reviews逐项关联，未到达与未知单列。', '逐轮原假设、干预、反证与去留见iteration.jsonl；同布局救回与退化见comparison.json。录像来自原次执行，完整索引见video_index.json；首次入箱起点/确认拍、弹出和最终留箱见episodes.csv。','', '下一项实验及当前进程见NEXT.md和processes.jsonl。旧1101/1301仅诊断先验，不纳入本轮新样本。没有独立等预算工作流对照，不宣称改进了LLM本身。真实模型ID、费用和完整工具调用数不可读时保留null。','', '补充人工核对：']
    if (sp/'whole_task_forecasts.json').exists():text.extend(['','逐样本统一默认预测完整覆盖（原记录均unknown；不替代上方技能/批级预测）：','```json',json.dumps(read(sp/'whole_task_forecasts.json')['tables'],ensure_ascii=False,indent=2),'```'])
    if (sp/'FINDINGS.md').exists():text.append((sp/'FINDINGS.md').read_text())
    (sp/'REPORT.md').write_text('\n'.join(text)+'\n');return totals
if __name__=='__main__':print(json.dumps(generate(),ensure_ascii=False))
