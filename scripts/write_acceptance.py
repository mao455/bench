"""Generate a local factual stage report from recorded evidence."""
import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
setup=ROOT/'runs/setup_20261214'
report={'phase':'本轮仅基础设施，不是完整基准复现','project':str(ROOT),'tasks':{},'downloads':{},'native_runs':[]}
for name in ['selection_assets_three_tasks.json','selection_12_27_34_weights.json','selection_demo_samples.json']:
 d=json.loads((ROOT/'data'/name).read_text());missing=[r[3] for r in d['files'] if not (ROOT/'data'/r[2]/r[3]).is_file() or (ROOT/'data'/r[2]/r[3]).stat().st_size!=r[4]]
 report['downloads'][name]={'files':len(d['files']),'bytes':sum(r[4] for r in d['files']),'missing':missing}
for task in ['12','27','34']:
 models={}
 for model in (['act','dp'] if task=='12' else ['act']):
  p=setup/f'recorded_inference_{task}_{model}.json'
  if p.exists():models[model]=json.loads(p.read_text())
 probes=[p.parent for p in (ROOT/'runs').glob(f'robot{task}_probe_*/status.json') if json.loads(p.read_text()).get('state')=='passed']
 probe=sorted(probes)[-1] if probes else None
 report['tasks'][task]={'model_inference':models,'unloaded_probe':str(probe) if probe else None,'official_full_budget_episodes':0,'official_successes':None}
for p in sorted((ROOT/'runs').glob('*/commands.json')):
 d=p.parent
 if not (d/'status.json').exists():continue
 status=json.loads((d/'status.json').read_text());plan=json.loads(p.read_text())
 if status['state']=='planned':continue
 trace=d/'audit/action_trace.jsonl';trace_rows=[json.loads(x) for x in trace.read_text().splitlines()] if trace.exists() else []
 row={'run':str(d),'status':status['state'],'error':status.get('error'),'official_score_eligible':plan['official_score_eligible'],'budget':plan['budget'],
      'physics_trace_steps':len(trace_rows),'policy_queries':trace_rows[-1]['policy_queries'] if trace_rows else 0,'last_queue_length':trace_rows[-1]['queued_actions'] if trace_rows else None,
      'wall_seconds':status.get('finished',status['started'])-status['started'],'videos':[v['mp4'] for v in status.get('videos',[])]}
 report['native_runs'].append(row)
(ROOT/'docs/infrastructure_evidence.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
lines=['bench 基础设施阶段验收记录','日期：2026-12-14（Asia/Shanghai）',f'工程：{ROOT}',
 '范围：安装、选择性下载、官方模型真实记录输入推理、RPC 与实际关节动作、原生短时运行和视频。未训练，未执行完整预算 20 回合复现。',
 '已有实验工程、权重和原压缩包保留；只回收本工程创建的进程。','', '下载状态：']
for name,d in report['downloads'].items():lines.append(f"  {name}: {d['files']} 文件，{d['bytes']} 字节，缺失 {len(d['missing'])}")
lines += ['  示范为每任务首条主文件及 _1 的基础设施样本，不是完整示范集。',
 '  官方 ModelScope 镜像按固定 HF revision 的 SHA256 / Git blob SHA1 验证；清单在 data/mirror_downloads.jsonl。','', '按任务：']
for task,d in report['tasks'].items():
 lines += [f'  任务 {task}:']
 for model,r in d['model_inference'].items():lines.append(f"    {model.upper()} 官方推理：shape={r['shape']}，finite={r['finite']}，首查询 {r['inference_seconds']:.3f}s，Torch 峰值分配 {r['peak_cuda_allocated_bytes']/2**30:.3f} GiB。输入为真实示范观测，不是策略闭环成绩。")
 if d['unloaded_probe']:
  probe=Path(d['unloaded_probe']);groups=json.loads((probe/'probe_results.json').read_text())['groups']
  lines += [f'    空载动作：{probe}',f'    视频：{probe}/unloaded_probe.mp4（160 帧，8 秒，已解码及抽帧查看）']
  for g in groups:lines.append(f"      {g['group']}: {g['joint']}, 命令幅度={g['command_peak_to_peak_rad']:.6f} rad，实测幅度={g['measured_peak_to_peak_rad']:.6f} rad，相关={g['command_measurement_correlation']:.4f}，其余目标差分={g['other_active_target_delta_max']}, passed={g['passed']}")
 lines.append('    正式完整预算有效回合数：0；正式成功数/成功率：未测。')
lines += ['', '原生任务运行（短预算均不计正式成绩）：']
for r in report['native_runs']:
 lines += [f"  {r['run']}",f"    {r['status']}；物理步 {r['physics_trace_steps']}，模型查询 {r['policy_queries']}，末尾队列 {r['last_queue_length']}，整次进程耗时 {r['wall_seconds']:.1f}s（含启动，不能当纯推理速度）"]
 if r['error']:lines.append('    错误：'+r['error'])
 for v in r['videos']:lines.append('    视频：'+v)
lines += ['', '验证与版本：',f'  单元/集成测试：{setup}/tests_final.log',f'  官方客户端 RPC：{setup}/official_rpc_final.log',f'  实际环境、GPU、残余 pip 元数据冲突：{setup}/doctor_final.json',
 '  runtime 关节布局：configs/robots/*_runtime.json；每次正式运行重新导出并核对，不直接套用历史布局。',
 '  上游 Bench2Dex ef3bbc61446d3bcd0694ab66641a5e992e59031a；Isaac Lab v2.3.2 / 37ddf626871758333d6ed89cf64ad702aef127d0。',
 '  Isaac Sim 5.1.0.0 / Torch 2.7.0+cu128 / torchvision 0.22.0+cu128 / NumPy 1.26.4。','',
 '如何修改和运行：','  source /home/CNS2025331827/docs/bench/scripts/activate.sh','  编辑 b2d/policies/custom.py 的 Policy.act(obs)。',
 '  python -m b2d.launch --task 12 --policy custom --channel full --episodes 1 --smoke-steps 40 --video',
 '  查看 policy_trace.jsonl -> audit/action_trace.jsonl -> 实测 qpos 与视频；必须看实际动作证据，不能只看进程退出码。','',
 '下一阶段明确未完成：','  三项任务按原生完整预算的 20 个正式闭环回合、正式 SR/LSCR/效率统计、自定义 ACT 桥接与原版的同历史等价性、34 号两次真实交接验收。',
 '  本轮不以短时失败或空载关节动作冒充任务成功。详细环境修复与恢复命令见 docs/ENVIRONMENT.md，调用链见 docs/ACTION_PATH.md。']
(ROOT/'docs/acceptance_report.zh-CN.txt').write_text('\n'.join(lines)+'\n')
print(ROOT/'docs/acceptance_report.zh-CN.txt')
