"""Small static public views from the one private ledger; raw evidence stays local."""
from collections import Counter,defaultdict
from datetime import datetime
from math import sqrt
from pathlib import Path
import os,tempfile
from b2d.lab.core import PROJECT,read,lines,sha
from .state import SP,budget

def atomic(path,text):
 path.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as f:f.write(text);name=f.name
 os.replace(name,path)

def interval(k,n):
 if not n:return '未知'
 z=1.96;p=k/n;den=1+z*z/n;mid=(p+z*z/(2*n))/den;d=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/den
 return f'{100*(mid-d):.1f}–{100*(mid+d):.1f}%'

def recurrent_summary():
 path=SP/'batch_reviews/S012_recurrent.json'
 if not path.exists():return ''
 review=read(path)
 text='\n## S012 后续手型复用：独立复核\n\n|方法|分配|首次手型到达|后续重启到达|实际改令|首轮G100|首个重启G100|最终高尔夫|末态依次保留|原生且严格|Jfull通过|\n|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|\n'
 for name,g in review['groups'].items():
  text+=f'|{name}|{g["assigned"]}|{g["initial_arrived"]}|{g["recurrent_arrived"]}|{g["recurrent_executed"]}|{g["initial_G100"]}|{g["first_rearm_G100"]}|{g["final_golf"]}|{g["retained_stages"]}|{g["native_strict"]}|{g["Jfull_pass"]}|\n'
 text+='\n父法影子触发不是执行；同局多个周期不增加独立布局数。G100按各窗口起点重新计算举升，已在运输或已交付的球须结合最终保留解释。纯几何预测只涉及名义指面，不宣称抓取成功。\n'
 for row in review['rows']:
  text+=f'\n{row["card_id"]}：合法输入与实际下发独立复核为{row["cutoff"]["status"]}，后续周期{len(row["cycles"])}个。'
 for pair in review['pairs']:
  text+=f'\n{pair["A"]}/{pair["B"]}：真实候选分叉{pair["actual_B_fork"]}拍，前缀匹配{pair["prefix"]["same_history_prefix"]}，末态保留B减A为{pair["retained_B_minus_A"]}。'
 text+=f'\n证据后的下一选择：`{review["selected_next"]}`。尚未形成部署资格。\n'
 return text

def latest_preshape_summary():
 text='\n## 接触前预形的新证据\n\nS008旧补偿对固定ACT意图累积约800–812mm腔中心漂移；用绝对ACT参考的实际生产函数数值回放消除漂移。这是实现反例，不是物理成功。S009保留同一手形与保护，只更正该参考，并记录完整事前向量。\n'
 for sid in ['S008','S009','S010','S011']:
  path=SP/'batch_reviews'/f'{sid}.json'
  if not path.exists():
   text+=f'\n{sid}尚未完成整批复核，单侧成绩不代替完整配对。\n';continue
  review=read(path);text+=f'\n### {sid}：{review["assigned"]}次分配，{review["layouts"]}个独立布局\n\n|方法|到达/分配|实改令|100拍G|最终高尔夫|原生且严格|Jfull通过|预测输入独立核对|\n|---|---:|---:|---:|---:|---:|---:|---:|\n'
  forecast_notes=[]
  for name,g in review['groups'].items():
   text+=f'|{name}|{g["arrived"]}/{g["assigned"]}|{g["changed"]}|{g["controlled_G_100ticks"]}|{g["final_golf_delivered"]}|{g["native_strict"]}|{g["Jfull_pass"]}|{g.get("exact_live_prediction_replay_verified",0)}|\n'
   forecast=g.get('audited_C_G_forecast_outcomes')
   if forecast:forecast_notes.append(f'\n{name}独立核对后的实际补偿执行预测：命中{forecast["hit"]}、误报{forecast["false_positive"]}、弃判{forecast["abstained"]}、未到达{forecast["not_reached"]}、窗口未知{forecast["unknown_horizon"]}。未定义负向G预测，漏报和正确拒绝不可计算；直接法旁路预测不增加补偿法执行样本。\n')
  text+=''.join(forecast_notes)
  for row in review['rows']:
   if row.get('final_golf_delivered') is None:text+=f'\n{row["card_id"]}整局截断，最终交付未知；表中最终高尔夫仅计已完成的确定通过，不能把未知当失败。截断时保留{row["retained_stages"]}球。\n'
  text+='\n各对照须逐局检查前缀；数值同输入等价不能代替共同物理历史。旧S008缺现场预测向量，S009逐卡截断重算及未来篡改检查另列。\n'
 probe=SP/'C035_preshape_phase_probe.json'
 if probe.exists():
  text+='\nC037在网球运输规划第1118拍发生RPC超时，最终交付未知；完整100拍预测窗口仍有效。C035四球原生、严格均通过，但Jfull失败。400–500拍直接预形期间非拇指远端60Hz越界峰为0，拇指峰0.675021rad；首次越过0.005rad诊断带在物理步1263，目标合法。预形结束后右手远端峰2.497433rad，左手峰1.572925rad。最早异常和后续手型恢复必须分别处理，成功不能取消异常。\n'
 resource=SP/'resource_review_quarter1.json'
 if resource.exists():
  r=read(resource);text+=f'\n四分之一预算复核：已用{r["elapsed_wall_s"]/3600:.2f}小时，已完成仿真串行耗时{r["worker_completed_wall_s"]/3600:.2f}小时，最近10局中位{r["latest10_median_worker_s"]:.1f}秒。离线分析与仿真并行，不重复相加；无训练支出。截止仍为2026-12-19 01:58:05 +08。\n'
 if (SP/'selections/S010.json').exists():
  text+='\nS010已选择两新布局1832/1833，固定A直接预形、B将拇指joint3/4加入相同0.6/0.5rad形状，指令每拍最多0.06rad。首400同输入命令/状态相同；两段ACT调用59/54未增。独立旁路在单次Policy调用后、RPC发令前记录完整合法输入和指面升高预测；尚未完成配对时不填收益。\n'
 if (SP/'C037_transport_budget_first_probe.json').exists():
  cost=read(SP/'C037_transport_budget_first_probe.json')
  text+=f'\nC037超时的实际函数数值复现：原规划{cost["original_wall_s"]:.3f}秒，45条路线至少需要{cost["minimum_required_ticks"]}拍，实际剩{cost["original_remaining_ticks"]}拍。仅将已有时间排除条件提前到几何检查前，耗时{cost["budget_first_wall_s"]:.3f}秒，所有45条时间估计与无解决定相同；S011/S012共同继承该修复。原RPC30秒、物理与判据未改；新的物理回合尚须实际到达相应运输分支。\n'
 if (SP/'batch_reviews/S010_thumb.json').exists():
  text+='\nS010真实到达的布局1833：A直接预形G与最终高尔夫均通过、末态3球；B固定拇指预形G与最终高尔夫均失败、末态1球。首100拍拇指峰分别0.003951535/0.003266573rad，差0.000684962rad，不支持显著减轻严重异常。1832两法在首球识别失败，均未触发修改。固定拇指形状不再优先。\n'
 if (SP/'selections/S011.json').exists():
  text+='\nS011改为更窄的编码器限位趋势：连续两拍向下运动均超过0.01rad、目标减实测超过0.03rad、尚未越过名义下界且线性预测5拍内到界。C035/C036原记录在419/421拍预警，C038/C041/C042不预警；这些是开发证据。新B保持预警时实测右臂关节构型，不额外抬高，保留原手指闭合；A只记录同一预测。两个新布局1834/1835按A/B、B/A顺序执行。两法共同提前原运输时间排除判断；原物理、预算和RPC保护不改。\n'
 if (SP/'batch_reviews/S011_contact_hold.json').exists():
  text+='\nS011四次均到达首次预形，但限位趋势预警0次、实际保持0次；97/99/112/124条预测均通过独立截断重算。G100为0/4，父法后续高尔夫交付1/2，候选0/2，不能归因于未触发保持。C043/C046首次预形期间非拇指远端越界峰0，结束后分别1.524593/1.604920rad，说明后续接近的手形恢复是当前实际异常路径。\n'
 if (SP/'selections/S012.json').exists():
  text+='\nS012已选后续右手预形复用：首次预形与两臂、拇指、左手保持原流程；在已完成打开之后，新的近端闭合意图或实测向下接近重新启用原远端形状。打开始终跟随当前一次ACT提案，经过实际限速与路径检查完成；不把打开命令当作物体已释放证据。新布局1836/1837按A/B、B/A配对，尚未收齐前不报告物理收益。\n'
 if (SP/'C047_initial_box_route_probe.json').exists():
  text+='\nS012的C047在首球阶段即停止：第3拍两个箱体观测相差973.824mm，各自名义误差40mm，旧代码仍把立体估计锁为持久模型。第6拍原路线无解；在同一实测q上仅改用当拍已有俯视RGB估计，原生产规划器找到完整名义路线。C048则在第298拍进入await_box后等待至终局，两局均未进入新手型分支。另一视角估计并非真值，此数值对照只证明观测选择会改变可行路线，不是抓取恢复。\n'
 text+=recurrent_summary()
 if (SP/'batch_reviews/S012_recurrent.json').exists():
  text+='\nS012不能解读为受载关节问题已解决：C049四次重启共555条实际改令，15拍后的形状误差约0.00063–0.00072rad，但初次闭合的名义指面到真实球面仍约71mm，球未升。合法视觉历史当时可用，18mm量级的观测误差无法解释全部距离。C050父法保留3球、C049候选保留1球，前缀最大实测差0.476599rad，故仅作布局级对照。\n'
 if (SP/'selections/S013.json').exists():
  text+='\nS013回到真实接近目标：在400拍以后，先读已有支持面上的球体视觉历史；观测年龄≤10拍、折叠手型中点距球心>36mm且名义完整预抓路径可行时，B接管右臂与右手，保持当前掌位完成预形，再对齐、下降、协同闭合和试抬。A只记录同一预测。独立段不调用ACT，保留220拍、几何、跟随和桌面保护；未知或不可行时父法继续。移除旧独立段必先抬高60mm和清空观测的实现偏好。C006记录回放未触发且两法相同；C050/C049分别在400/411拍实际改变命令，首400完全一致，独立段ACT调用为0。分叉后仍使用父版记录状态，因此回放中跟随保护退出不代表真实子策略物理结果。新布局1838/1839通过正常入口配对。\n'
 if (SP/'batch_reviews/S013_supported.json').exists():
  text+='\nS013完整结果：1838两法均保留1球，1839两法均原生且严格通过、保留4球；四局Jfull全部失败。C052候选400拍真正接管，410进入对齐、451进入下降、480因0.08rad原跟随保护退出，未到闭合；独立段ACT调用0。C053虽四球成功，但420次预测均缺少可选球体历史，新接管0次，不能归因于本轮独立控制。全部现场预测独立重算通过；实际分叉前缀C051/C052差0.203914rad，只能作布局级比较。\n'
 if (SP/'C052_owned_environment_probe.json').exists():
  text+='\nC052跟随退出不是继续推压的充分理由：480拍肘实测1.677090rad、前目标1.745134rad、新目标1.759105rad，误差0.082015rad。步长减半数值上可降至0.075043rad，但455拍起目标腕部/法兰已与离线箱体模型相交，实测腕部距箱体约2.4–6.2mm，指面仍离球60–90mm。模型相交不是原生接触力证据。选择因此退回接近侧和腕姿，不放宽原保护。四元数按xyzw，与归一化官方旋转函数核对；原float32范数产生约1.14e-8m差异单独记录。\n'
 if (SP/'C052_box_instance_addendum.json').exists():
  text+='\nC052箱体实例补核：场景资产尺度[0.15,0.15,0.15]沿装配代码原样传给任务箱体；记录的任务随机化是位置、偏航与桌高，0.8–1.2尺度随机化属于独立干扰物。未记录实例USD/PhysX形状转储，故此为配置与装配溯源，不是原生接触测量；冻结的原网格证据保持不改。\n'
 if (SP/'selections/S014.json').exists():
  text+='\nS014比较冻结独立捕获与改变接近侧：初始预形到达后，按合法箱体→球方向选择30°步进的腕偏航，使掌相对球的向外投影至少40mm，并要求完整名义旋转/对齐/下降路线可行。C052数值例中原投影−96.910mm，−30/−60/−90°分别为−56.757/−1.397/+54.337mm，规则选−90°；完全转向的−150.72°在当前有限IK搜索无解。离线箱体网格只作解释，控制不读取其真姿态；0.04rad步长、0.08rad跟随和220拍预算均保留。新布局1840/1841，尚未完成配对前不宣称物理改进。\n'

 if (SP/'batch_reviews/S014_away.json').exists():
  text+='\nS014四局全部完成：1840两法均首球观测失败、保留0球；1841两法均保留1球，偏航预测和实际旋转均0次。四局原生/严格均失败；Jfull分别失败/通过/失败/通过，空手或静止通过不能当受载恢复。C057的400拍球观测已20拍旧，后续447–450拍名义预抓路径与左手相交；同输入有限外向偏航也未找到完整路径，因此不能只放宽观测年龄。\n'
 if (SP/'selections/S015.json').exists():
  text+='\nS015由真实停滞改选：C057/C058在左手预张开时，旧门控仍用接管时尚未求解的臂目标。首次误拒485/459拍；实际q与真正下发目标的15mm捕获通道均清楚，旧目标却判阻挡。旧/真目标最大差0.072696/0.013039rad；前者随后在502拍永久保持。新A仅加旁路记录；B在最终目标生成后检查同一通道；C保留旧门控，但仅在原30拍预张开超时、尚未闭合时回交当前观测ACT，并清除旧聚合、禁止重复接管。新布局1842/1843按A/B/C、C/B/A执行。\n'
  text+='\nS015数值证据：C057完整Policy.act同输入回放中，B在490拍改变状态、500拍才改变实际命令；C在502拍回交、503拍改变命令，ACT调用从69变101。两法首400命令/状态与A完全一致；A全部535命令与原v15相同。C053原成功局的JPEG全流程回放未到下游，不能冒充成功保持；另用当时实测交接和已记录合法观测调用真正Policy.act，三法36拍全部命令一致。43项针对性检查通过，物理收益等待新局。\n'
 return text


def away_summary():
 path=SP/'batch_reviews/S014_away.json'
 if not path.exists():return ''
 r=read(path)
 text='\n## S014 改变接近方向：完整配对\n\n|方法|分配|到达偏航预测|找到名义路径|实际旋转|旋转到达|进入闭合|独立G|末态保留|原生且严格|Jfull通过|\n|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|\n'
 for name,g in r['groups'].items():
  text+=f'|{name}|{g["assigned"]}|{g["yaw_prediction_arrived"]}|{g["selected_nominal_yaw"]}|{g["actual_yaw"]}|{g["actual_arrival"]}|{g["close_arrived"]}|{g["independent_G"]}|{g["retained"]}|{g["native_strict"]}|{g["Jfull_pass"]}|\n'
 for row in r['rows']:
  trigger=row['trigger'];motion=row['motion']
  text+=f'\n{row["card"]}：实际偏航起点{None if trigger is None else trigger["input_cutoff_tick"]}拍，合法输入复核{row["cutoff"]["status"]}。'
  if motion:text+=f'15拍实测腕姿变化{motion["measured15_orientation_change_rad"]:.6f}rad，第一条目标增量{motion["first_issued_step_rad"]:.6f}rad，旋转预测窗口命中{motion["arrival_forecast_result"]}。'
  if row['exit']:text+=f'独立段退出：{row["exit"]["reason"]}。'
 for pair in r['pairs']:
  text+=f'\n{pair["A"]}/{pair["B"]}：真实偏航分叉{pair["actual_yaw_fork"]}拍，前缀匹配{pair["prefix"]["same_history_prefix"]}，末态保留B减A={pair["retained_B_minus_A"]}。'
 text+='\n提前接管与实际偏航分叉分开；未触发的分支不能解释最终得失。名义外向投影不是接触或抓取证据。\n'
 text+=f'证据后的下一检查：`{r["selected_next"]}`。\n'
 return text

def identity_summary():
 text='\n## 球身份与控制权：新增离线反例\n\n'
 for cid in ['C052','C057','C058','C059','C061','C062']:
  path=SP/f'{cid}_supported_identity_audit.json'
  if not path.exists():continue
  r=read(path);chosen=[x for x in r['rows'] if x['eligible']]
  text+=f'{cid}：支持球历史被选{r["selected_frames"]}帧；'
  if chosen:
   d=chosen[0];text+=f'首次获准接管{d["tick"]}拍，观测年龄{d["age_ticks"]}拍，离线球心误差{d["current_center_error_mm"]:.3f}mm。'
  elif r['median_error_mm'] is not None:text+=f'选中帧误差中位{r["median_error_mm"]:.3f}mm。'
  text+='连续帧不是独立布局。\n\n'
 text+='C061在411拍接管、501拍因90拍阶段预算回交；掌到达错误目标并不等于球到达。C062在410拍实际执行-90度偏航，457拍因球观测过期回交；这是继承的偏航机制首次在本批实际执行，不属于preopen修正收益。身份审计使用原生球心仅作隔离离线标签，控制器不可读取。\n\n'
 text+='RGB径向轮廓与已知机器人遮挡排除的诊断，减少了C061/C057的200mm量级错认，但仍有约6–28mm定位误差与遮挡后缺测；尚未证明抓取收益。旧RGB立体凸起拟合在C059/C057共34个检查帧均无15mm以内候选，增加输出数量不是正确识别。\n'
 rp=SP/'resource_review_quarter2.json'
 if rp.exists():
  r=read(rp);text+=f'\n半程资源复核：已用{r["elapsed_wall_s"]/3600:.2f}小时，已完成仿真串行{r["worker_completed_wall_s"]/3600:.2f}小时，最近10局中位{r["latest10_median_worker_s"]:.1f}秒；原截止不变，优先真实身份与早期失持，保留开发、审计和发布时间。\n'
 rejected=SP/'S016_offline_counterexample.json'
 if rejected.exists():
  r=read(rejected);text+=f'\n后续反例推翻短窗口判断：实际Policy.act在{r["card"]}第{r["tick"]}拍仍选错球心{r["error_mm"]:.3f}mm。S016增强轮廓候选在物理发卡前撤销，物理分配0；保存代码与反例，不将零分配计为成功或失败回合，也不继续微调阈值。\n'
 if (SP/'selections/S017.json').exists():
  text+='\nS017因此改为两新布局1844/1845的四局对照：A保留原独立抓取接管，B恢复原ACT与直接远端预形负责抓取，取消独立支持球接管。两法都保留原横向视觉修正与全部保护；被否定的轮廓历史仅作旁路记录。原始当前俯视RGB额外以无损PNG保存在本机，便于独立重算筛选，控制器不读取评分。\n'
 proof=SP/'act_capture_v8x_divergence.json'
 if proof.exists():
  r=read(proof)
  for c in r['checks']:text+=f'\n真实Policy回放{c["card"]}：首400命令及父控制状态一致，首次改令{c["first_actual_command_difference"]}拍，ACT调用{c["ACT_calls"]}对{c["reference_ACT_calls"]}；跨方法最大命令差{c["maximum_across_method_difference_rad"]:.6f}rad，不能当作单拍速度。'
  text+='\n分叉后仍输入归档父法反馈，物理收益须看各自的新闭环。\n'
 return text


def preopen_summary():
 path=SP/'batch_reviews/S015_preopen.json'
 if not path.exists():return '\nS015六局完整配对尚在执行；不使用已完成单侧结果决定未完成对照。\n'+identity_summary()
 r=read(path)
 text='\n## S015 预打开门控与回交：完整配对\n\n|方法|分配|预打开到达|门控判断不同|实际回交|进入闭合|最终高尔夫|末态依次保留|原生且严格|Jfull通过|\n|---|---:|---:|---:|---:|---:|---:|---|---:|---:|\n'
 for name,g in r['groups'].items():
  text+=f'|{name}|{g["assigned"]}|{g["preopen"]}|{g["gate_changed_decision"]}|{g["ACT_return"]}|{g["close"]}|{g["final_golf"]}|{g["retained"]}|{g["native_strict"]}|{g["Jfull_pass"]}|\n'
 for row in r['rows']:
  text+=f'\n{row["card_id"]}：预测{row["predictions"]}条、复核{row["cutoff"]["status"]}；首次改变阶段动作{row["first_changed_phase_action_tick"]}拍；原生{row["native"]}，严格{row["strict_status"]}。'
 text+='\n正常转入align不代表修复产生分歧；无实际新分叉的回合不能归因于候选修复。缺高尔夫时网球进展不等于有序四球完成。原复核器曾把正常预打开到达当作继续该分支的依据，已追加S015_choice_correction，撤销该建议，回到球身份与控制权。封存原报告不覆盖。\n'
 diagnostic=SP/'C065_owned_solver_plateau_probe.json'
 if diagnostic.exists():
  text+='\nC065独立下降在460拍的实测掌误差72.118mm，但已下发目标FK距目标仅0.000298mm，关节跟随差0.063962rad仍小于原0.08rad保护。原IK数值复现匹配至约5e-8rad；放松腕姿权重不产生新进展。因此这次停顿是实测未跟上已到位目标，不能归为求解精度或通过放宽保护处理。离线箱体网格显示命令腕部相交、实测腕部最近约3.58mm；未据此声称原生接触力。\n'
 boundary=SP/'C065_yaw_boundary_probe.json'
 if boundary.exists():
  r=read(boundary);x=r['cases'][0];text+=f'\n更早的搜索遗漏：原30度网格在-90度仅有37.837mm外向投影，-120度又未找到端点。保持原40mm条件，直接求边界得到{r["boundary_yaw_rad"]*180/3.141592653589793:.5f}度，完整名义旋转、对齐、下降路径通过，含原闭合/试抬共需{x["required_ticks"]}拍。原规划门槛未放宽。离线对固定箱体的新路径最小间隙54.516mm；尚未实跑该修正。\n'
 return text+identity_summary()


def ownership_summary():
 path=SP/'batch_reviews/S017_ownership.json'
 if not path.exists():return ''
 r=read(path);text='\n## S017 控制权对照：完整四局\n\n|方法|分配|原接管条件到达|实际接管|取消接管|G220|最终高尔夫|末态依次保留|原生且严格|Jfull通过|\n|---|---:|---:|---:|---:|---:|---:|---|---:|---:|\n'
 for name,g in r['groups'].items():
  text+=f'|{name}|{g["assigned"]}|{g["gate_arrivals"]}|{g["takeovers"]}|{g["suppressed"]}|{g["G220"]}|{g["final_golf"]}|{g["retained"]}|{g["native_strict"]}|{g["Jfull_pass"]}|\n'
 text+='\n取消独立接管在两局均真实执行，但两法四局均只保留首球；不能宣称ACT恢复更可靠。两组前缀最大实测差0.161271/0.119688rad，超过原0.03rad，均只作布局级对照。四局原始RGB/编码器预测和原门控独立复核通过。\n'
 if (SP/'selections/S018.json').exists():
  text+='\nS018据此修搜索遗漏：只在原30度有限族找不到完整路径时，加入原40mm投影边界的精确候选；原本选出的路线优先保留，原25秒搜索、220拍技能、速度/跟随/M保护均不变。两新布局1846/1847固定A/B、B/A；独立边界规划的物理效果尚待完整收割。\n'
 proof=SP/'boundary_yaw_v20_divergence.json'
 if proof.exists():
  text+='\n实际Policy.act数值验证：C065首400命令/父状态一致，410拍首次改令，跨方法最大差0.654391rad；这不是单拍速度。C062原已找到路线的正常对照500拍全部命令/父状态一致。影子父法与旧v16r的C065全部500命令相同。47项针对性检查通过；分叉后的归档父反馈不代替子法真实物理。\n'
 return text


def first_source_summary():
 text=''
 p=SP/'batch_reviews/S018_boundary_yaw.json'
 if p.exists():
  text+='\n## S018到达复核与S019首球来源选择\n\nS018四局全部完成，A/B各保留[0,1]球，原生与严格均失败；各自Jfull通过1/2。四局偏航预测、旋转和新修复触发均为0。1846两局更早在首球重复退让，1847两局缺少可选第二球历史；下一选择必须回到实际到达阻塞，不能继续宣称偏航修复有收益。\n'
 if (SP/'first_source_counterexample.json').exists():
  text+='\nC069第130拍采用三角化后，首球球心误差从5.507mm变为60.071mm；第131拍原创新保护拒绝当前腕部观测并触发退让。实际下发掌目标竖直步长从−4.861mm变为+35.359mm，当时掌对前目标FK误差仅1.564mm。来源回放中两估计相差66.670mm，超过原误差半径之和47.364mm；C070同类值为71.692mm对44.424mm。原生中心只作隔离离线解释。[完整来源复核](FIRST_SOURCE_AUDIT.md)。\n'
 if (SP/'selections/S019.json').exists():
  text+='\nS019在实现前选择原来源优先级A与冲突仲裁B：仅在闭合前、当前腕部已知半径估计与历史连续且两来源区域不重叠时，保留腕部估计；没有连续来源时弃判。原60mm创新、缺测、关节和几何保护不变。五个连续新布局1848–1852固定A/B交替执行，共10局；五个B单独构成首球5局准入分母，至少4个Q1∩M后才锁定20个全新布局，每10个至少8个。不得拼入父版或旧版本成绩。\n'
 if (SP/'source_consistency_v21_first_source_divergence.json').exists():
  text+='\n实际Policy.act同输入回放：C069/C070在132/133拍首次改令。C065正常历史两法均经过闭合、试抬、留箱与回交，阶段序列一致，ACT调用均56，最大跨方法指令差0.001922rad。C053的JPEG回放停留在approach，虽然400拍命令相同，也不能据此声称保住原成功。影子父法全部测试命令与原父法相同；50项检查通过。归档父反馈不代替候选物理响应。\n'
 if (SP/'S019_first_source_scope_addendum.json').exists():
  text+='\n加载范围更正：复制的candidate.yaml仍含旧first400_changed:false描述；该字段不控制执行，不能据它继承旧准入。S019登记、实际开关、源码SHA校验及分歧证明均明确B改变首400。冻结快照保持不改，逐卡更正回执另存；首球候选仍按5+20重新验证。\n'
 for p in sorted((SP/'batch_reviews').glob('*_first_source.json')):
  r=read(p);text+=f'\n### {r["selection"]}来源选择完整复核\n\n|方法|分配|冲突回合|实际仲裁回合|进入闭合|Q1∩M|Q1∩M∩J400|原生∩严格|Jfull通过|末态保留|\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---|\n'
  for name,g in r['groups'].items():
   text+=f'|{name}|{g["assigned"]}|{g["conflicts"]}|{g["source_applied"]}|{g["close"]}|{g["Q1_M"]}|{g["Q1_M_J400"]}|{g["native_strict"]}|{g["Jfull_pass"]}|{g["retained"]}|\n'
  q=r['qualification'];text+=f'\n候选准入：{q["Q1_M"]}/{q["denominator"]}，门槛通过={q["pass"]}；下一选择`{r["selected_next"]}`。完整关节异常仍单列，不构成部署资格。\n'
 if (SP/'selections/S020.json').exists():
  text+='\nS020已按原规则锁定同一候选20个全新布局1853–1872，按连续10+10块考核，每块至少8个Q1∩M；代码与配置未调参。S019为4/5Q1∩M，四个通过同时满足J400；20局结果与原五局、父对照分开。C082第76–79拍有4次来源仲裁，前3拍实际仍保持，第79拍才出现同输入来源选择导致的实际命令分歧：肩升关节0.004109263rad，目标掌位差[-1.2994,-0.7318,+1.9530]mm；76–78拍仍由旧路线目标控制。随后B实测15拍掌位移[+16.857,-16.962,-85.657]mm，这是单侧真实响应，不能替代匹配父子物理对照。\n'
 if (SP/'C073_align_observation_probe.json').exists():
  text+='\n最新到达阻塞：[第二球对齐与观测复核](ALIGN_OBSERVATION_AUDIT.md)。C073在90拍align中，56拍实测进入10mm，但0拍同时满足10拍内观测；目标最大跳66.228mm。C082为31拍进入10mm、0拍同时新鲜，末态目标误差0.000302mm仍等待。这不是单纯IK未到达。旧模型保持和当前腕部重新观测是不同机制。S021已在实现前选定有界主动换视角；物理收益仍待新布局验证。\n'
 return text+active_view_summary()


def active_view_summary():
 text='\n## 主动换视角与首球准入边界\n'
 p=SP/'S020_firstblock_qualification_counterexample.json'
 if p.exists():
  complete=SP/'batch_reviews/S020_first_source.json'
  tail='后10局已完整完成8/10，合计15/20，20局J400全部通过，原生且严格0/20。' if complete.exists() else '剩余锁定10局继续完成，不按事后无望而删减分母。'
  text+='\nS020连续前10局C083–C092仅7/10满足Q1∩M，低于8/10，因此同版5+20整体准入不成立；'+tail+'S021退回首400未改的issued_gate_v16t父版。\n'
 if (SP/'selections/S021.json').exists():text+='\nS021仅在第二球align实测误差小于10mm、模型超过10拍旧时选择一次40mm横移视角。八方向有限搜索保留原M、5mm参考步长、0.04rad关节步长、0.08rad跟随、桌面和RGB箱体不确定包络保护；最多15拍等待三条不同时间的运动后观测、15mm一致性和当前21mm腕部估计35mm以内相符。可见性预测与身份、抓取G分开。C073/C084实际Capture数值首令分别改变0.016932367/0.006879817rad；C082无安全包络路径而拒绝，C061错误身份在无新观测数值夹具中24拍有限回交。这些还不是物理成功。\n'
 for p in sorted((SP/'batch_reviews').glob('*_active_view.json')):
  r=read(p);text+=f'\n### {r["selection"]}完整物理复核\n\n|方法|分配|分支到达|模型可行|实际换视角|视角到达|重新观测|独立段G|末态保留|原生且严格|Jfull通过|\n|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|\n'
  for name,g in r['groups'].items():text+=f'|{name}|{g["assigned"]}|{g["branch_arrived"]}|{g["model_feasible"]}|{g["view_triggered"]}|{g["view_arrived"]}|{g["fresh_reacquired"]}|{g["owned_G"]}|{g["retained"]}|{g["native_strict"]}|{g["Jfull_pass"]}|\n'
  text+=f'\n证据后的下一选择：`{r["selected_next"]}`。前缀不匹配仅报告布局级净得失；影子父法不计候选执行。\n'
 if (SP/'selections/S022.json').exists():
  text+='\nS022由完整S021反例改选：C105实际503拍改令，15拍掌移动40.145mm，512到达新视角，但513–527原支持面检测全缺失，独立G失败。当前腕部516/520/527三次估计在原15mm一致性内，527源历史spread7.995mm，旧代码因另一来源缺失而不读取腕部。新B只在已到达视角后的观测及返回align/descend使用此独立来源，原21mm半径、35mm对应、36mm机器人排除区、10拍新鲜度与全部动作保护/预算保留；A仅旁路记录。真实Capture同输入527拍新命令差0.038203816rad；首400三历史命令与控制状态完全一致，15条当前lossless输入和未来篡改检查通过。原独立审计器曾把tuple/list关节名表示差异误报为不匹配，修正仅规范表示，旧失败回执保留。物理收益以新配对为准。\n'
 for p in sorted((SP/'batch_reviews').glob('*_post_view_wrist.json')):
  r=read(p);text+=f'\n### {r["selection"]}独立腕部来源完整复核\n\n|方法|分配|到达来源窗口|历史有效|实际应用|实际改令|下降|闭合|独立G|末态保留|原生且严格|Jfull通过|\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|\n'
  for name,g in r['groups'].items():text+=f'|{name}|{g["assigned"]}|{g["source_stage_arrivals"]}|{g["eligible_runs"]}|{g["applied_runs"]}|{g["command_changed_runs"]}|{g["descend"]}|{g["close"]}|{g["owned_G"]}|{g["retained"]}|{g["native_strict"]}|{g["Jfull_pass"]}|\n'
  text+=f'\n下一选择：`{r["selected_next"]}`；当前观察一致不等于身份或抓取成功；前缀不匹配仅布局级比较。\n'
 return text+rotation_view_summary()


def rotation_view_summary():
 text=''
 if (SP/'C107_success_joint_counterexample.json').exists():
  text+='\nS022的C107原生且严格通过、保留4球，但J400峰越界0.025998rad、Jfull峰2.538722rad，命令均在名义范围内。最早为152拍右食指joint3；整局峰是575拍右小指joint4。不能把这个成功作为关节合规示范；新腕部来源没有触发。\n'
 if (SP/'selections/S023.json').exists():
  text+='\nS023回到真实到达阻塞：C109在457拍已完成47拍空手转向，实测到目标最大误差0.006477rad，但观测17拍旧超过10拍，原流程立即回交。48拍原腕部重算无一个有效历史，不能只打开来源或刷新旧时间戳。当前合法40mm视角搜索预测可见区域比例0.414063→1，路径通过RGB箱体包络；新B在该位置执行既有换视角和15拍确认，A仅旁路记录。实际Capture回放在457拍改令0.025026517rad，A与原实际命令完全一致；首400三历史命令/状态一致，正常C065保留，三次初始箱体lossless RGB重算与未来篡改检查通过，55项检查通过。新布局1877/1878固定A/B、B/A。\n'
  text+='\n没有盲目重新启用精确偏航：C107已有边界路线离线实际箱体网格无相交，但对合法RGB箱体不确定包络，align插值路径相交；原200拍估计已包含10拍稳定，不能再加一次而断言超过209拍；该预算推断已撤回并保留更正回执。按实际5mm IK参数化复算，align第37步右食指末端仍与合法RGB箱体包络相交。名义端点有解不等于合法完整路径和预算充分。\n'
 for p in sorted((SP/'batch_reviews').glob('*_rotation_view.json')):
  r=read(p);text+=f'\n### {r["selection"]}转向后视角恢复完整复核\n\n|方法|分配|到达|模型可行|实际换视角|到达视角|重新观测|独立G|末态保留|原生且严格|Jfull通过|\n|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|\n'
  for name,g in r['groups'].items():text+=f'|{name}|{g["assigned"]}|{g["branch_arrived"]}|{g["model_feasible"]}|{g["view_triggered"]}|{g["view_arrived"]}|{g["fresh_reacquired"]}|{g["owned_G"]}|{g["retained"]}|{g["native_strict"]}|{g["Jfull_pass"]}|\n'
  text+=f'\n下一选择：`{r["selected_next"]}`。保持全部指派分母；未到达、错误预测与真实接管分开。\n'
 return text+late_box_summary()


def late_box_summary():
 text=''
 if (SP/'selections/S024.json').exists():
  text+='\n## S024：持球运输中的箱体来源恢复\n\n完整S023两法均未触发转向后视角分支，A保留[0,3]、B[0,0]。原本已准备直接联合转腕/接近，但C113的新证据改变选择：首球实际已升高约250mm且掌内位置保持稳定，箱体原生XY位移为0，原俯视箱体估计却漂移320.284mm，误差中位120.656mm。早期没有建立双目锚点，离开observe/clearance后原代码不再尝试该来源，运输持续追逐错误目标到1190拍。\n'
  text+='\n已有MaskedBox用当前编码器投影整机并遮除机器人，再用当前双目RGB找箱体；普通未遮罩双目在400/420/430拍会选到机器人。S024不再优先第二球路径，改为400拍后、无初始锚点且仍在首球raise/transport/await_box时，发现最近10条且20拍内原箱体XY观测跨度>80mm（两份原40mm误差带）后使用现有MaskedBox/BoxBelief。每5拍更新当前双目；沿用三次25mm位置一致性、50mm尺寸门槛、新鲜5拍、手面高于箱沿60mm时至多40拍历史模型。未知则持球等待；没有永久锚点或虚构新观测时刻。\n'
  text+='\n实际first_ball.Policy数值回放：A重现C113的400–430拍全部原命令；B在404拍停止追逐旧箱体，转入await_box，实际目标差0.022934675rad，并在首次分歧停止借用父反馈。三段实际Policy首400命令与状态完全一致；新候选仅更新自己的first_ball源码校验，原加载保护保留。27条/1条因果预测、12张/2张当前双目图和未来篡改检查通过；归档证明使用JPEG，实跑记录lossless。55项检查通过。新首球恢复仍是开发候选，未重新完成5+20首球或整局准入，不能由首400同输入一致宣称部署资格。\n'
 for p in sorted((SP/'batch_reviews').glob('*_late_box.json')):
  r=read(p);text+=f'\n### {r["selection"]}完整物理复核\n\n|方法|分配|来源恢复到达|模型可用|实际改令|分叉后首球交付|末态保留|原生且严格|Jfull通过|\n|---|---:|---:|---:|---:|---:|---|---:|---:|\n'
  for n,g in r['groups'].items():text+=f'|{n}|{g["assigned"]}|{g["arrived"]}|{g["usable_runs"]}|{g["actual_command_runs"]}|{g["postfork_firstball_delivery"]}|{g["retained"]}|{g["native_strict"]}|{g["Jfull_pass"]}|\n'
  text+=f'\n下一选择：`{r["selected_next"]}`。原生、严格、关节与前缀因果范围分别报告；原首球段早已不调用ACT，本修复不重复计为移除ACT。\n'
 return text


def build(docs=None, update_local=True):
 if docs is None and (SP/'FINAL_RECEIPT.json').exists():
  sealed=read(SP/'FINAL_RECEIPT.json')
  if sealed['results_sha256']!=sha(SP/'results.jsonl'):raise ValueError('Scores changed after sealing; use a new staged final review')
  return dict(sealed=True,report='docs/research/choice27/published/FINAL_REPORT.md')
 docs=Path(docs) if docs is not None else PROJECT/'docs/research/choice27';public=docs/'published';rows=lines(SP/'results.jsonl');cards=lines(SP/'experiments.jsonl');assert len({r['card_id'] for r in rows})==len(rows);by=defaultdict(list)
 for r in rows:by[r['version']].append(r)
 stamp=datetime.now().astimezone().isoformat(timespec='seconds');b=budget();pending=[c for c in cards if c['id'] not in {r['card_id'] for r in rows}]
 table=['|版本|已收割分配数|Q1∩M∩J400|原生∩严格|其95% Wilson区间|Jfull通过/失败/未知|末态依次保留球数|','|---|---:|---:|---:|---|---|---|']
 for name,rs in by.items():
  n=len(rs);k=sum(r['native'] is True and r['strict'] is True for r in rs);js=Counter(r['Jfull'] for r in rs);table.append(f"|{name}|{n}|{sum(r['Q1_M_J400'] for r in rs)}|{k}|{interval(k,n)}|{js['pass']}/{js['fail']}/{js['unknown']}|{', '.join('未知（启动失败）' if r.get('launch_failure') else str(r['retained_stages']) for r in rs)}|")
 overview=f'''# choice27 进行中结果

更新时间：{stamp}。研究仍在执行；这不是完成报告。

已预分配 {len(cards)} 次，已收割 {len(rows)} 次，待完成 {len(pending)} 次。原生且严格通过 {sum(r['native'] is True and r['strict'] is True for r in rows)} 次；同时满足 Jfull 的整局通过 {sum(r['native_strict_Jfull'] for r in rows)} 次。不同方法、A/A、自然新布局和基础设施重试不合并为一个方法的成功率。下表分母是已收割的分配数，包含已分配后截断的失败。

'''+ '\n'.join(table)+'''

C006、C008 原生和严格通过，但 Jfull 失败。C008 的新参考修正未触发，不能将其成功归于该修正。C009/C010 因退出事件包含 numpy.bool_ 而截断；严格及完整关节结论保留未知。原生失败分不改写，但截断不能当成完整物理失败。

S001 父版 A/A 在第141拍已超过0.03rad前缀容差，首400拍最大差2.7097rad；图像也不同。物理配对只能逐局核验前缀，不放宽容差。相同输入的隔离数值回放另计。

S002 的两个新布局1818/1819分别为父版与独立接管。最终保留3对1、4对0；两组均父版独胜于第二球最终交付。新方法实际拥有111/172拍且ACT调用为零，但闭合前即退出。

S003 的4次分配、2个新布局均到达预测器，新的参考见证触发0次。布局1820两法最终保留3/4球，仍不能归因于零触发修正；布局1821两局退出日志错误，完整配对结果未知。S004是在1821上各一次基础设施重试，独立记账。

目前改变下一选择的证据是：① C004完整固定方向IK有解，推翻“固定方向不可达”的猜测；② 12mm见证排除了仍在10mm到达阈值外的11.8mm停滞；③ C009/C010闭合令两指沿轴相对靠近28.740/23.148mm，同时中点横向漂移15.682/12.957mm，球却未形成受控举升。S005因此分别比较连续参考和闭合时的掌部补偿。六局均在识别阶段退出，两个新增分支均零触发，不能评价其物理效果。S006改为早期编码器反馈与冻结v31配对，四局均未完成四球。C020预警444拍，446拍残差短暂恢复，随后第1365物理步另一关节越界；掌高固定并不保持指面高度。S007比较原掌高、固定预警腕姿、逐指几何参考：原掌高1/2交付第二球，后两法均0/2；逐指参考2/2满足近期几何预言仍未抓住。S008因此转到接触前预弯手指，比较原ACT、仅预弯、预弯并补偿抓取区域三个选择。

[方法与选择](METHOD_TREE.md) · [前瞻判区](DOMAIN_REPORT.md) · [物理与控制](PHYSICS_AND_CONTROL.md) · [逐卡结果](EXPERIMENTS.md) · [恢复入口](../START_HERE.md)

原轨迹、视频和逐帧诊断仅本机：`runs/lab/studies/choice27/` 与 `runs/lab/runs/`。本报告没有部署或真机成功含义。
'''
 overview+=latest_preshape_summary()+away_summary()+preopen_summary()+ownership_summary()+first_source_summary()
 atomic(public/'PROGRESS_REPORT.md',overview)
 ex=['# choice27 实验卡摘要',f'\n更新：{stamp}。未运行或运行中不填零分。\n','|卡|方法|布局|角色|原生/严格|Q1/M|J400/Jfull|末态保留|run|','|---|---|---:|---|---|---|---|---:|---|']
 for c in cards:
  r=next((r for r in rows if r['card_id']==c['id']),None)
  ex.append(f"|{c['id']}|{Path(c['candidate']).name}|{c['episodes'][0]}|{c['role']}|{str(r['native'])+'/'+r['strict_status'] if r else '待完成'}|{r['Q1']+'/'+r['M'] if r else '未知'}|{r['J400']+'/'+r['Jfull'] if r else '未知'}|{'未知（启动失败）' if r and r.get('launch_failure') else r['retained_stages'] if r else '未知'}|{c['run_id']}|")
 ex+=['\n每次1190决策拍预分配，原生早停保留。失败、截断和重试均计费；S004不是新的独立布局。无训练、official或holdout。','\n## 证据校验（原件仅本机）\n','|文件（相对研究目录）|SHA256|','|---|---|']
 for file in ['results.jsonl','historical_audit.json','AA_review.json','C009_runtime_error.json','C009_closure_probe.json','C010_closure_probe.json','batch_reviews/S002.json','batch_reviews/S003.json','batch_reviews/S004.json','batch_reviews/S005.json','batch_reviews/S006.json','batch_reviews/S007.json','batch_reviews/S008.json','batch_reviews/S009.json','C035_preshape_cutoff.json','C035_preshape_phase_probe.json','C006_cavity_reference_probe.json','C031_cavity_reference_probe.json','resource_review_quarter1.json','C020_floor_assumption_probe.json','residual_boundary_development.json','residual_brake_v5_divergence.json']:
  p=SP/file
  if p.exists():ex.append(f'|`{file}`|`{sha(p)}`|')
 atomic(public/'EXPERIMENTS.md','\n'.join(ex)+'\n')
 method='''# choice27 方法树与选择变更

|物理结果|当前实现与控制者|反例与资格|下一比较|
|---|---|---|---|
|首球留箱并撤离|继承v22规划、视觉反馈和桥接；后续部分已由ACT控制|29次旧首球24次Q1且M；两个成功例仍越界；不将原准入当关节认证|新段在400拍后，成功/失败/边界三段历史同输入命令与状态相同|
|高尔夫可运输|冻结v31 ACT基准；独立几何段拥有全部右关节，左侧保持|S002两个布局独立段均在闭合前停止，整局更差；不能宣称稳定替代ACT|先修实际参考和闭合目标，再与最好父版比较|
|对齐/下降进展|每拍从实测掌推进5mm；v2仅在停滞见证后改参考|C004还有22.963mm误差，命令只变0.000158rad；完整IK可解。S003新见证0/4，12mm阈值漏掉11.8mm停滞|v3连续推进已发目标FK，保留步长、跟随、完整路径与原预算|
|形成两侧夹持|旧实现固定掌、手指joint1各增0.22rad|C009闭合相对轴减距28.740mm，却使腔中心横漂15.682mm；球未动。C010横漂12.957mm，最高仅0.662mm|v4用目标手形FK同步补偿掌部；与共享v3接近的控制比较|
|闭合退出与回交|实际当前RGB/q交回ACT并清空旧聚合|C009/C010日志numpy.bool_导致截断；原始失败不删除|v1r/v2r仅修日志类型；重试独立记账|
|持球运输与释放|继承父版已有规划/视觉反馈及ACT段|R104视觉持点变25.448mm，真相对运动仅1.616mm；旧两批零触发不能归因|未证明独立抓持前不继续调下游持点阈值|

S005已完成新布局1822/1823按A→B→C、C→B→A的6次整局对照：A=v1r，B=连续参考v3，C=协同闭合v4。A/B分叉是首次align动作；B/C分叉是首次close动作。六次均在第454拍因无稳定球观测退出，没有进入align/close的新分支；保留完整分配分母。实际前缀不匹配只报布局级结果。不能拿C后来状态反筛早期A/B分配。

S006回到有实际到达证据的父决策。R089旧反馈第436拍触发，比第434拍越界晚；改用合法关节残差与已发掌部目标可在第428拍预告。数值修正将该状态的掌部目标从129.060mm改为147.707mm，实测当时137.722mm；最大关节指令差0.037262rad，名义路径通过。S006候选触发1/2次；C020实际掌升13.213mm，但第455拍附近开始新的指关节越界，整局仅保留首球。C021未进入后续ACT段，不能将其Jfull通过归因于未触发的干预。仅提高小圆检测灵敏度被C007的58–131mm误识别反驳，未进入控制器。

选择记录与后续修订只追加。S004再次零见证使旧参考见证方法暂停；S005显式重新打开的是具有实际离线分歧的参考推进，不清空旧家族历史。若目标改变而实测不动，停止调参考增益；若腔中心跟随而球不动，撤回中点模型的充分性，退回接触面、观测或抓法。

代码：[入口](../../../../b2d/lab/choice27/__main__.py)、[选择与登记](../../../../b2d/lab/choice27/state.py)、[参考见证](../../../../b2d/lab/choice27/reference_watch.py)、[腔中心预测](../../../../b2d/lab/choice27/cavity_boundary.py)、[协同闭合](../../../../research/work/choice27/B/rep1/coordinated_capture_v4/geometric_capture.py)。
'''
 method+='\nS007撤销继续抬高或固定腕姿的局部修补：逐指目标参考两次实测到达但球均未受控；C024的预警还被golf_done挡住，数值移除门控后461拍改令0.041685rad。S008优先改变接触前手形，并比较是否同步保留名义抓取区域；门控反例和后续重试保护缺口继续保留，不能将一次保护当全局合规。\n'
 method+=latest_preshape_summary()+away_summary()+preopen_summary()+ownership_summary()+first_source_summary()
 atomic(public/'METHOD_TREE.md',method)
 domain='''# choice27 前瞻判区

目前没有被新局验证的可靠抓取成功域。诊断量、运动预言和最终任务成功分别计分。

|批次与决策时点|合法特征/规则|事前分配|到达/有效预测|候选触发|抓取成功预测覆盖|结果与限制|
|---|---|---:|---|---:|---|---|
|S002 接近前|指面最低高度与历史捕获锚点构成余量，0±15mm|4次/2布局|4/4|2次真实独立接管|0/4，全部弃判B成功|两个布局父版第二球交付独胜；不能把风险预测当B成功预测|
|S003 对齐/下降|5拍进展<2mm、目标漂移≤3mm、残差>12mm、已发FK差≥3mm|4次/2布局|4到达预测器|0|0/4|0次B运动预言成立不是0误报的证据；预测覆盖为零。11.8mm残差被门槛排除|
|S004 原布局重试|相同参考见证，仅修退出日志类型|2次/1既有布局|2到达|0|0/2|单列基础设施重试，不能增加独立布局分母|
|S005 close之前|计划闭合导致的横向腔中心漂移；半球半径10.5mm±暂定3mm|6次/2新布局|0到达新分叉|0|0；候选C两次均未到达|全部更早缺少稳定球观测。误报/漏报尚不可评价，暂停下游盲调|
|S006 后续ACT接近|指误差>0.03rad，单拍增长>0.01rad，已发手指步长<0.02rad，掌部向下跟随差>1mm|4次/2新布局|3/4到达并发出预警|候选1/2|任务成功4次均弃判|父版近期异常2/2命中，提前3/9拍；候选1次短暂恢复命中，另1次未到达；整局全部失败|
|S007 同一编码器预警后|对比固定腕姿与逐指几何参考；25拍内已发指面参考缺口≤5mm|6次/2新布局|6次预警|固定腕姿1/2，逐指2/2|任务成功6次弃判|逐指近期预言2/2命中，但交付0/2；固定腕姿近期预言0/1命中，交付0/2；暂停单纯卸载修补|
|S008 接触前预形|预弯导致抓取区域漂移>13.5mm预测协同补偿法更好，7.5–13.5mm未知|6次/2新布局预定|待登记/执行|待执行|本轮首次预弯适用区正向预测C能交付，须保留误报|与原ACT及只预弯配对；先核验首400相同和真实ACT单次提案|

S003截断回放：C007的120个、C008的115个事前见证均与原记录匹配；截止历史重算不变，未读取未来帧或评分。首400命令同输入验证覆盖R055成功、R056失败、Q021边界；它不证明物理复跑的前缀一致。

C003最早联合异常比400拍风险预测晚50拍。这一提前量只支持该回合风险预告，不能说明成功方法已选对。S005已经单独保留C未到达2次、零覆盖，不能据此声明零误报；后续会单独统计成功的命中、误报、漏报、正确拒绝、弃判和未到达；对谁赢另计B独胜、C独胜、同成、同败及不可比。A/A漂移不允许放宽原0.03rad/2拍界限。
'''
 domain+='\nS008的真实Policy.act同输入回放在C006成功史和R096失败史均证明首400命令/状态完全相同，ACT调用数分别59/54且各法一致。原HDF录像使用JPEG：C023/C025第400拍编码器完全相同，但解码RGB哈希与现场输入不同。因此这不是现场原始RGB的逐位回放。S008当前预测事件未另存完整原ACT提案向量，精确现场预测截断重算仍有审计缺口；在下一版只补齐小体积事前输入记录，旧快照与本批结果不修改。\n'
 domain=domain.replace('|S008 接触前预形|预弯导致抓取区域漂移>13.5mm预测协同补偿法更好，7.5–13.5mm未知|6次/2新布局预定|待登记/执行|待执行|本轮首次预弯适用区正向预测C能交付，须保留误报|与原ACT及只预弯配对；先核验首400相同和真实ACT单次提案|','|S008 接触前预形|预弯导致抓取区域漂移>13.5mm预测协同补偿法更好|6次/2新布局|两种预形各2/2到达|各2/2|旧补偿两次正预测均误报；精确现场输入审计缺失|直接预形G与最终高尔夫各1/2，旧补偿各0/2；原生严格均0/2|')
 domain+=latest_preshape_summary()+away_summary()+preopen_summary()+ownership_summary()+first_source_summary()
 atomic(public/'DOMAIN_REPORT.md',domain)
 physics='''# choice27 物理与控制复核

四球在当前仿真实例均为RigidObject与convexDecomposition碰撞网格，无形变自由度证据。现实材质不直接决定仿真实例；接触柔顺、滑移、渲染穿入和形变不能混为一谈。

|球|USD质量 kg|实例尺度|表示与模型限制|
|---|---:|---|---|
|乒乓球|0.2|0.05|刚体网格；不是现实乒乓球质量声明|
|高尔夫|0.046|1|刚体；根到几何中心偏置(-6.5395,-30.4375,20.9435)mm，必须随姿态旋转|
|迷你足球|0.18|1.2|刚体；不能从画面判定软体变形|
|网球|0.058|1|刚体；掌内位置仍可因滑移变化|

动态对象装配覆盖16位置/1速度迭代、最大退穿速度5m/s。未核实的材料默认项保持未知。碰撞网格诊断不是原生接触力记录。原官方物理未改。

R089共52个有界转动关节，运行时全序与活跃序一致、无mimic、单位rad，URDF限位一致，不可换周。HDF预动作q恰等于上一控制区间第三个60Hz物理后状态，最大差0。原始动作和完整目标映射差0。

右小指joint3下界-0.4804rad，峰值实测-2.816644rad，超界2.336244rad；当时命令约-0.038602rad且合法。全体关节首次超过0.005rad在物理步1300，首先是右食指joint3；峰值小指joint3首次超过该带在1322，峰1361（HDF第454拍）。右/左全程峰越界2.336244/0.470486rad。它不是命令裁剪问题，也没有足够力证据确定接触病因。独立接管把早期预形和下降改到更早；是否代价过大由整局交付保留判断。

历史135个Q1且M样本中，首400超过0.005rad为12个，全记录超过该带为89个；窗口不能混用。v22成功异常分别是Q021/1776的0.045244rad和R059/1790的0.005607rad；不能都归到准入批。J400/Jfull使用1e-4rad数值比较容差，0.005rad仅历史诊断带。缺尾段不补帧；60Hz补充审计与20Hz原分母分列。

S003两个进入close的原始回合，在已记录独立段没有关节越界，但C009球最高升0mm，C010仅0.662mm。末尾均被日志错误截断，不能宣称整局合规。C009/C010指间靠拢与腔中心横向漂移是两个不同量，后者令固定掌假设失效；数值掌补偿最大需0.0310/0.0335rad，名义路径通过，物理效果待新布局验证。

R104视觉持点改变25.448mm，而正确根偏置后的掌内真位移1.616mm，不支持25mm滑移或变形归因。本轮一个独立观测诊断的v0误用了wxyz；在作控制选择前已改为HDF的xyzw，与官方quat_rotate_vector逐项核对，旧诊断和更正SHA保留。原评分和物理审计没有该错误。

独立段没有ACT调用；结束后丢弃旧动作聚合，从当前RGB/q回交。此前已经由规划控制的首球、桥接、运输不重复计作本轮移除ACT。S002真实接管成立，但稳定替代尚不成立。
'''
 physics+='\nS006实际反例：C020掌高约123mm不变，ACT转腕仍令食指目标最低表面从-14.8mm降到约-41.6mm。相对FK参考不是真桌面或接触实测。右手全局越界峰0.762952rad，左手1.195323rad，不能仅看短暂残差恢复。与C019前缀最大实测差0.111627rad，超过原容差，只能作布局级比较。S007修正该模型假设，原速度、几何和物理配置不改。\n'
 physics+=latest_preshape_summary()+preopen_summary()+ownership_summary()+first_source_summary()
 atomic(public/'PHYSICS_AND_CONTROL.md',physics)
 latest_selection=lines(SP/'selections.jsonl')[-1]
 latest_cards=[c for c in cards if c['selection']==latest_selection['id']]
 current_stage='执行中' if any(c['selection']==latest_selection['id'] for c in pending) else '本批已收割' if latest_cards else '尚未发卡，实施与回放中'
 now=f'''# choice27 当前状态
更新时间：{stamp}
起时：{b['started_at']}；截止以本机authorization.json为准，恢复不重置。
已登记{len(cards)}，已收割{len(rows)}，剩余墙钟约{b['remaining_wall_s']/3600:.2f}小时。
首球：父版继承v22；S020来源候选5+20准入失败，S021保留原父版首400；全程关节异常仍未解决。
瓶颈：球身份错认、遮挡后控制权交接、早期失持；双手实测越界仍未解决。
当前选择：{latest_selection['id']}，{current_stage}；方法：{' / '.join(latest_selection['chosen'])}。
原生严格成功不能覆盖Jfull失败；新修正未触发不能归因。
命令：`.envs/policy/bin/python -m b2d.lab.choice27 resume`
查看：`.envs/policy/bin/python -m b2d.lab.choice27 status`
报告：[进行中结果](published/PROGRESS_REPORT.md)
停止条件尚未满足；继续有价值的合法控制实验。
'''
 atomic(docs/'NOW.md',now)
 if update_local:atomic(SP/'NOW.md',now)
 return dict(harvested=len(rows),pending=len(pending),public_files=[p.name for p in public.glob('*.md')])
if __name__=='__main__':print(build())
