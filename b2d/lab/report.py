"""Reports only from exact registered runs, never latest-directory globbing."""
import csv,json
from pathlib import Path
from .core import *
def report(name):
    sp=study_path(name);rows=[];runs=[];videos=[]
    for r in entities('run'):
        if r['metadata'].get('study')!=name:continue
        p=Path(r['path']);m=read(p/'manifest.json');s=read(p/'status.json');runs.append({'run_id':r['id'],'state':s['state'],'path':str(p),'condition':m['condition'],'split':m['split'],'policy':m['plan']['policy'],'wall_seconds':s.get('wall_seconds'),'error':s.get('error')})
        if (p/'audit/summary.json').exists():
            for e in read(p/'audit/summary.json')['episodes']:
                rows.append({'run_id':r['id'],'condition':m['condition'],'split':m['split'],'policy':m['plan']['policy'],'episode':e['episode'],'seed':e['seed'],'success':e['native_success'],'strict':e['strict_status'],'lscr':e['lscr'],'full_budget':e['full_budget'],'physics_steps':e['physics_steps'],'policy_queries':e['policy_queries'],'source_sha256':m['source_hash']})
        if (p/'videos/index.json').exists():videos+=read(p/'videos/index.json')
    result={'study':read(sp/'study.json'),'runs':runs,'episodes':rows,'videos':videos,'limits':{'single_session':True,'F_H_real_trials':False,'formal_blind_evaluation':False,'real_robot':False,'task27_success_claim':any(r['success'] and r['full_budget'] for r in rows)}}
    result['training']=[]
    for item in runs:
        tr=Path(item['path'])/'train'
        if (tr/'summary.json').exists():
            result['training'].append({'run_id':item['run_id'],'summary':read(tr/'summary.json'),'curves':lines(tr/'curves.jsonl'),'resume':read(tr/'resume.json') if (tr/'resume.json').exists() else None,'export':read(tr/'export_check.json') if (tr/'export_check.json').exists() else None})
    result['allocated_rl_decisions']=sum(read(Path(r['path'])/'manifest.json')['allocated_steps'] for r in runs if r['split']=='train')
    result['native_full_development_episodes']=sum(r['full_budget'] and r['split']!='train' for r in rows)
    result['pilot_limit_rl']=protocol()['budgets']['rl_samples_including_eval']
    result['decision']=read(sp/'decision.json') if (sp/'decision.json').exists() else {'status':'awaiting_review'}
    write(sp/'report.json',result);write(sp/'video_index.json',videos)
    with (sp/'episodes.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else ['run_id']);w.writeheader();w.writerows(rows)
    text=['# '+name+' 实验报告','','本报告从登记运行生成。短时预检和 RL 前置子目标不计整任务成功率。F/H 为离线工作流夹具，B 为单会话工程小试；不构成 LLM 优劣或独立盲测证据。','','| 组 | 策略 | 分区 | 局 | 原生成功 | 严格审计 | LSCR | 完整预算 |','|---|---|---|---:|---|---|---:|---|']
    for r in rows:text.append(f"| {r['condition']} | {r['policy']} | {r['split']} | {r['episode']} | {r['success']} | {r['strict']} | {r['lscr']} | {r['full_budget']} |")
    text+=['','## 所有尝试（失败也保留）','']
    text += [f"- `{r['run_id']}` {r['state']}，{r['wall_seconds']} 秒；`{r['path']}`；错误：{r['error']}" for r in runs]
    text+=['','## 视频与恢复','','视频索引：`video_index.json`。每条含原始录像 hash、帧数及解码结果。','',f'```bash\nsource scripts/activate.sh\npython -m b2d.lab status --name {name}\npython -m b2d.lab study run --name {name}\npython -m b2d.lab report --name {name}\n```','', '逐局结果：`episodes.csv`；完整元数据：`report.json`。盲测、真机、全榜均未执行。']
    text+=['','## 真实训练与恢复','',f"RL 实际分配策略拍 {result['allocated_rl_decisions']} / {result['pilot_limit_rl']}，训练与完整任务统计分账。"]
    for training in result['training']:
        t=training['summary'];text.append(f"- {training['run_id']}：{t['mode']}，累计更新 {t['updates']}，累计决策 {t['total_samples']}；仅手指预备子目标，不宣称抓取成功。")
    text+=['','## 决策与限制','',json.dumps(result['decision'],ensure_ascii=False,indent=2),'','本轮部署推理耗时与决策 dispatch 耗时已记录；网络端到端 RPC RTT 尚未独立量测，不据仿真频率声称真机实时性。碰撞后端、12/34 严格手别/交接自动判断为明确 unavailable/unknown；无证据时不通过。']
    (sp/'REPORT.md').write_text('\n'.join(text)+'\n');return {'report':str(sp/'REPORT.md'),'episodes':len(rows),'attempts':len(runs),'videos':len(videos)}
