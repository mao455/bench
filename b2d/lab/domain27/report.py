"""Reproducible local-only evidence report, unique layouts and unknowns explicit."""
from b2d.lab.core import *
from .analysis import build
from .decision import cost
SP=study_path('domain27')
def wilson(k,n):
 if not n:return None
 z=1.96;d=1+z*z/n;m=(k/n+z*z/(2*n))/d;e=z*((k/n*(1-k/n)+z*z/(4*n))/n)**.5/d
 return [max(0,m-e),min(1,m+e)]
def report():
 build();c=read(SP/'comparison.json');budget=cost();rows=c['rows'];groups={}
 for split in ('development','validation'):
  for name in sorted({r['candidate'] for r in rows}):
   rr=[r for r in rows if r['candidate']==name and (r['split']=='validation')==(split=='validation') and r['full_valid']]
   if not rr:continue
   unique={(r['split'],r['episode']):r for r in rr};rr=list(unique.values());k=sum(r['joint_success'] for r in rr);n=len(rr)
   groups[split+'/'+name]={'layouts':n,'native':sum(r['native'] for r in rr),'native_strict':k,'strict_unknown':sum(r['strict']=='unknown' for r in rr),'G360':sum(r['G360'] for r in rr),'G360_and_final_retained':sum(r['G360_and_retained'] for r in rr),'reach':sum(r['stage_reached'] for r in rr),'handoff_after_reach':sum(r['G360'] and r['stage_reached'] for r in rr),'wilson95':wilson(k,n),'first_ball_final':sum(r['final_first_retained'] is True for r in rr),'seconds':sum(r['seconds'] for r in rr)}
 pairs=c['pairs'];records={'generated':time.time(),'groups':groups,'cost':budget,'pairs':pairs,'no_LLM_workflow_causal_comparison':True,'no_sim_to_real':True,'router':'not established; no complementary-domain claim','reliability_rule':'8 fresh frozen validation layouts and>=6 native+strict by one method; smaller n exploratory'}
 write(SP/'report.json',records)
 out=['# domain27 发现性研究报告','',f"开始：2026-12-17 14:09:15 Asia/Shanghai；已登记{budget['nontraining_attempts']}/96次非训练尝试，训练{budget['training_decisions']}/60000决策。",'', '[方法树](METHOD_TREE.md) · [历史逐路径复盘](HISTORY_REVIEW.md) · [逐局表](episodes.csv) · [配对表](pairs.csv) · [事前实验卡](experiment_cards.jsonl) · [原始结果](results.jsonl) · [决策改变](decisions.jsonl)','', '工程结果和研究结果分开：原生/严格成功只按完整原执行计数。未触发、命令未改变和失去定位不能算下游物理反例。独立控制接管由policy.log的原始ACT、限位参考、实际命令、实测q、事件和差分共同核查。','', '|分区/固定方法|独立完整布局|原生|原生且严格|严格未知|第一球G360|G360且末态保持|95% Wilson区间|','|---|---:|---:|---:|---:|---:|---:|---|']
 for label,g in groups.items():out.append('|'+label+'|'+'|'.join(str(g[k]) for k in ['layouts','native','native_strict','strict_unknown','G360','G360_and_final_retained','wilson95'])+'|')
 out+=['','区间仅描述有限布局二项计数；不是单条历史的精确成功概率。第一球抬升可达与稳定交接分开。短前缀不在完整局分母。','', '|布局/分区|A|B|整局配对|第一球G360配对|B独立改令拍数|共同前缀可比|','|---|---|---|---|---|---:|---|']
 for p in pairs:out.append('|'+str(p['episode'])+'/'+p['split']+'|'+p['A']+'|'+p['B']+'|'+p['outcome']+'|'+p['G360_outcome']+'|'+str(p['independent_intervention_steps'])+'|'+str(p['prefix']['compatible'])+'|')
 out+=['', '相同布局指纹不是相同历史；前缀容差q和动作最大差0.03rad，分支时刻差另报。渲染哈希不等时保留其差异，不能用JPEG精确重放ACT。超容差的配对只算布局级工程比较，不能冒充同状态干预。','', '## 原执行视频','']
 for r in rows:
  if r['split']=='validation' or r['independent_steps'] or r['joint_success']:
   for v in r['videos']:
    if str(r['episode']).zfill(6) in v['mp4']:out.append(f"- {r['candidate']} / {r['episode']} / native={r['native']} strict={r['strict']}：[原录像]({v['mp4']})，run={r['run']}，snapshot={r['snapshot']}。")
 out+=['','## 适用范围与未知项','', '只在任务27原生Full开发和一次冻结验证分区执行。无official/holdout，无真机，无RL续训。名义标定、颜色关联、支撑面估计与相机遮挡仍有误差；没有真实接触力。四球后段未到达不能当成后段方法失败样本。未测反事实和未实现路由保持未知。','', '没有F/H/B独立工作流对照，不能声称本次B会话或LLM方法优越。仿真结果不构成sim-to-real。','', '## 恢复','', '```bash','cd /home/CNS2025331827/docs/bench','source scripts/activate.sh','python -m b2d.lab.domain27 status','python -m b2d.lab.domain27.report','# 只恢复NEXT.md列出的未完成卡；不要重建study或重开验证','```','']
 (SP/'REPORT.md').write_text('\n'.join(out));return {'groups':groups,'attempts':budget['nontraining_attempts']}
if __name__=='__main__':print(json.dumps(report(),ensure_ascii=False))
