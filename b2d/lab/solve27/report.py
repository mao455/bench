"""Current study report from immutable run evidence, including aborted attempts."""
import csv,collections,time
from b2d.lab.core import *
def generate():
 sp=study_path('solve27');rows=[];runs=[];videos=[]
 for entity in entities('run'):
  if entity['metadata'].get('study')!='solve27':continue
  r=Path(entity['path']);m=read(r/'manifest.json');s=read(r/'status.json');policy=m['candidate'] if m['candidate']=='act' else Path(m['candidate']).name;runs.append({'run':r.name,'policy':policy,'status':s,'allocated_episodes':m['allocated_episodes']})
  summaries=read(r/'audit/summary.json')['episodes'] if (r/'audit/summary.json').exists() else []
  by_ep={x['episode']:x for x in summaries}
  for f in (r/'metrics').rglob('per_episode.jsonl'):
   for n in lines(f):
    ep=n['episode_index'];e=by_ep.get(ep,{});diag=sp/'diagnostics'/f'{r.name}_{ep}'/'diagnostic.json';d=read(diag) if diag.exists() else {}
    valid=s['state']=='completed' and not n.get('error') and (n.get('policy_query_count')==1190 or bool(n.get('success')))
    row={'run':r.name,'policy':policy,'split':m['split'],'episode':ep,'state':s['state'],'planned_decisions':m['plan']['policy_steps'],'actual_decisions':n.get('policy_query_count'),'physics_steps':n.get('steps'),'native_success':bool(n.get('success')),'valid_full':valid,'strict_status':e.get('strict_status','unknown'),'lscr':n.get('latched_stage_completion_rate'),'layout_fingerprint':e.get('layout_fingerprint'),'first_transport_proxy':d.get('transport_proxy',[{}])[0].get('first_controlled_transport_proxy'),'error':n.get('error')}
    for i,event in enumerate(e.get('strict_audit',{}).get('events',[])):row['ball'+str(i+1)+'_stable_start']=event.get('first_stable_start')
    rows.append(row)
  if (r/'videos/index.json').exists():videos.extend(read(r/'videos/index.json'))
 totals={}
 for policy in sorted({x['policy'] for x in rows}):
  rr=[x for x in rows if x['policy']==policy];full=[x for x in rr if x['valid_full']];totals[policy]={'valid_full':len(full),'native_successes':sum(x['native_success'] for x in full),'strict':dict(collections.Counter(x['strict_status'] for x in full)),'partial_or_failed':sum(not x['valid_full'] for x in rr)}
 card=read(sp/'study.json');report={'generated':time.time(),'study':'solve27','ongoing':time.time()<card['deadline'],'totals':totals,'runs':runs,'episodes':rows,'budget':{'started':card['created'],'deadline':card['deadline'],'elapsed_wall_s':time.time()-card['created'],'reserved_attempts':sum(x['allocated_episodes'] for x in runs),'actual_decisions':sum(x['actual_decisions'] or 0 for x in rows)},'caveat':'single-session simulation discovery; no LLM causal comparison; incomplete studies have no stopping claim'}
 write(sp/'report.json',report);write(sp/'video_index.json',videos)
 fields=list(dict.fromkeys(k for row in rows for k in row))
 with (sp/'episodes.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 text=['# solve27 进行中报告','',f"更新时间 {time.strftime('%Y-%m-%d %H:%M:%S')}；此报告不表示研究已结束。",'','|策略|有效整局|原生成功|严格状态|短截或失败记录|','|---|---:|---:|---|---:|']
 for p,t in totals.items():text.append(f"|{p}|{t['valid_full']}|{t['native_successes']}|{t['strict']}|{t['partial_or_failed']}|")
 text+=['','当前研究状态见 state.json / NEXT.md；假设及否定记录见 iteration.jsonl。','所有视频来自原次执行，见 video_index.json。未有完整成功时不得把离台或随手运动代理写成入箱成功。','统计仅包括本 study，旧1101及1301仅为诊断先验。失败与计划但未实际启动的剩余批次均保留；预算按保守预留计，实际决策单列。']
 (sp/'REPORT.md').write_text('\n'.join(text)+'\n');return totals
if __name__=='__main__':print(json.dumps(generate(),ensure_ascii=False))
