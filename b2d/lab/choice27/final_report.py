"""Stage and validate static final views from sealed, deduplicated study evidence."""
import argparse, json, shutil, tempfile, time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from b2d.lab.core import PROJECT, LAB, read, write, lines, sha
from .state import SP, budget, live_pids
from .publish_progress import build as progress, atomic, interval, late_box_summary


def partition(c):
    if c['selection']=='S001': return 'A/A 漂移检查'
    if c['selection']=='S004': return '基础设施原布局重试'
    p=c.get('analysis_partition','')
    if p=='firstball5_qualification': return '首球连续5局'
    if p=='firstball20_qualification': return '首球锁定20局'
    if p=='matched_frozen_firstball_reference': return '首球考核配对父参考'
    if p=='targeted_reused_layout_counterexample_replication': return '既有布局定向复现'
    return '自然新布局开发配对'


def collect():
    cards=lines(SP/'experiments.jsonl'); rows=lines(SP/'results.jsonl')
    assert len(cards)==len({c['id'] for c in cards}), 'duplicate allocation'
    assert len(rows)==len({r['card_id'] for r in rows}), 'duplicate score'
    scores={r['card_id']:r for r in rows}; joined=[]
    for c in cards:
        root=LAB/'runs'/c['run_id']; status=read(root/'status.json') if (root/'status.json').exists() else {}
        joined.append(dict(scores.get(c['id'],{}),card_id=c['id'],version=Path(c['candidate']).name,
            episode=c['episodes'][0],partition=partition(c),runtime=status.get('state','not_started'),
            allocated_steps=c['allocated_steps'],scored=c['id'] in scores))
    def count(rr):
        known=[r for r in rr if r['scored']]; complete=[r for r in known if r['runtime']=='executed']
        return dict(allocated=len(rr),scored=len(known),layouts=len({r['episode'] for r in rr}),
            runtime=dict(Counter(r['runtime'] for r in rr)),native_pass=sum(r.get('native') is True for r in known),
            strict=dict(Counter(r.get('strict_status','unknown') for r in known)),
            native_strict=sum(r.get('native') is True and r.get('strict_status')=='pass' for r in known),
            native_strict_Jfull=sum(bool(r.get('native_strict_Jfull')) for r in known),
            Q1_M=sum(r.get('Q1')=='pass' and r.get('M')=='pass' for r in known),
            Q1_M_J400=sum(bool(r.get('Q1_M_J400')) for r in known),
            J400=dict(Counter(r.get('J400','unknown') for r in known)),Jfull=dict(Counter(r.get('Jfull','unknown') for r in known)),
            geometry=dict(Counter(r.get('full_geometry','unknown') for r in known)),
            completed_geometry=dict(Counter(r.get('full_geometry','unknown') for r in complete)),
            completed_ordered=dict(Counter(str(r.get('ordered_stages')) for r in complete)),
            completed_retained=dict(Counter(str(r.get('retained_stages')) for r in complete)))
    groups=defaultdict(list);parts=defaultdict(list)
    for r in joined:groups[(r['version'],r['partition'])].append(r);parts[r['partition']].append(r)
    sources=['authorization.json','experiments.jsonl','results.jsonl','choices_after_evidence.jsonl','historical_audit.json','final_regression.log']
    sources += [str(p.relative_to(SP)) for p in sorted((SP/'batch_reviews').glob('*.json'))]
    sources += [p.name for p in SP.glob('S02*_actual*json')]
    sources += [n for n in ['S025_bounded_reproduction_disposition.json','C118_takeover_tracking_audit.json','tracking_wait_v26_divergence.json','video_final_append_receipt.json','ball_asset_audit.json','R089_first_vs_peak_joint_clarification.json','C125_inherited_source_physical_audit.json','C125_source_switch_command_audit.json'] if (SP/n).exists()]
    evidence={p:sha(SP/p) for p in sources if (SP/p).exists()}
    return dict(created=datetime.now().astimezone().isoformat(timespec='seconds'),budget=budget(),
        total=count(joined),partitions={p:count(rr) for p,rr in parts.items()},
        versions=[dict(version=k[0],partition=k[1],**count(rr)) for k,rr in groups.items()],
        rows=joined,sources=evidence,run_wall_seconds=sum(r.get('wall_seconds') or 0 for r in joined),
        allocated_steps=sum(c['allocated_steps'] for c in cards),
        unknown_cards=[r['card_id'] for r in joined if r.get('strict_status')=='unknown'],
        incomplete_cards=[r['card_id'] for r in joined if r['runtime']!='executed'],
        original_success_cards=[r['card_id'] for r in joined if r.get('native') is True and r.get('strict_status')=='pass'])


def table(headers, rows):
    return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|']+['|'+'|'.join(map(str,row))+'|' for row in rows])+'\n'


def prepare(publish=False, stop_reason=None):
    facts=collect();cards=lines(SP/'experiments.jsonl');pending=[r for r in facts['rows'] if not r['scored']]
    if publish:
        assert not pending, 'unscored allocations must be harvested'
        assert stop_reason, 'exact stop reason required'
        assert not any(live_pids(LAB/'runs'/c['run_id']) for c in cards), 'active run remains'
    stage=Path(tempfile.mkdtemp(prefix='final_views_',dir=SP));dest=PROJECT/'docs/research/choice27'
    shutil.copytree(dest,stage,dirs_exist_ok=True)
    progress(stage,update_local=False)
    public=stage/'published'; t=facts['total']
    counts=['# choice27 分区与版本分母\n','按唯一卡号和唯一评分去重。每个区内的布局去重，跨区可能复用，不能相加当独立布局。自然新布局分区包括既有父法的固定配对；同布局A/B是两次分配、一个布局。原生与严格未知不补成失败；运行截断另列。Wilson区间是分配层描述，重复布局相关性未校正，不能作为泛化置信区间。\n']
    counts.append(table(['分区','分配/评分','区内布局','运行状态','Q1∩M','Q1∩M∩J400','原生∩严格','再∩Jfull','严格P/F/U'],[
        [p,f"{v['allocated']}/{v['scored']}",v['layouts'],v['runtime'],v['Q1_M'],v['Q1_M_J400'],v['native_strict'],v['native_strict_Jfull'],'/'.join(str(v['strict'].get(k,0)) for k in ['pass','fail','unknown'])] for p,v in facts['partitions'].items()]))
    counts.append(table(['版本','分区','分配','布局','Q1∩M∩J400','原生∩严格','95% Wilson','Jfull P/F/U'],[
        [r['version'],r['partition'],r['allocated'],r['layouts'],r['Q1_M_J400'],r['native_strict'],interval(r['native_strict'],r['allocated']),'/'.join(str(r['Jfull'].get(k,0)) for k in ['pass','fail','unknown'])] for r in facts['versions']]))
    counts += ['\n完整执行回合的最多顺序达成阶段：'+str(t['completed_ordered'])+'。末态顺序保留：'+str(t['completed_retained'])+'。非顺序的单球成功不填入顺序进度。\n',
        '\n已记录范围几何结果（截断不认证整局）：'+str(t['geometry'])+'；完整执行回合几何结果：'+str(t['completed_geometry'])+'。J400：'+str(t['J400'])+'；Jfull：'+str(t['Jfull'])+'。关节检查基于20Hz记录，采样间60Hz异常不由此排除。\n',
        '\n严格未知卡：'+', '.join(facts['unknown_cards'])+'。非完整执行卡：'+', '.join(facts['incomplete_cards'])+'。\n']
    atomic(public/'FINAL_COUNTS.md','\n'.join(counts));write(public/'FINAL_COUNTS.json',facts)
    paired=[];score={r['card_id']:r for r in facts['rows']}
    for selection in lines(SP/'selections.jsonl'):
        s=read(SP/'selections'/f"{selection['id']}.json")
        for pair in s.get('pairs',[]):
            if not isinstance(pair,(list,tuple)) or len(pair)!=2 or not all(c in score for c in pair):continue
            a,b=[score[c] for c in pair]
            def outcome(r):return None if r.get('strict_status')=='unknown' or not r['scored'] else r.get('native') is True and r.get('strict_status')=='pass'
            aa,bb=outcome(a),outcome(b);win='未知' if aa is None or bb is None else '同成' if aa and bb else 'A独胜' if aa else 'B独胜' if bb else '同败'
            delta=None if a['runtime']!='executed' or b['runtime']!='executed' or a.get('retained_stages') is None or b.get('retained_stages') is None or a.get('launch_failure') or b.get('launch_failure') else b['retained_stages']-a['retained_stages']
            paired.append([s['id'],pair[0],pair[1],a['episode'],win,delta,a['partition']])
    atomic(public/'FINAL_PAIRS.md','# choice27 固定指派的布局级配对\n\n结果为原生∩严格；净得失为末态顺序保留B−A。这里只汇总预登记二元pair，不补造三法比较或考核配对。共同前缀和真正分叉的因果证据仍查各批复核；不由同布局推定同物理历史。\n\n'+table(['批','A','B','布局','原生∩严格','末态净得失','分区'],paired))
    report=f'''# choice27 最终报告

{facts['created']}。{'收尾预览，尚未封存。' if not publish else '本轮已停止；没有仿真后台继续运行。'}

尚未获得通过全部检查的稳定四球方法。共分配 {t['allocated']} 次、{t['layouts']} 个不同布局；收割 {t['scored']} 次。原生且严格成功 {t['native_strict']} 次，同时满足 Jfull 为 {t['native_strict_Jfull']} 次。成功卡为 {', '.join(facts['original_success_cards'])}。混合版本总数只作研究账，不是一个policy的成功率。

## 1. 机器人具体如何执行，ACT替代到哪一步

起始冻结父法选择v31的可回放原生且严格成功记录；v35的R102严格未知，不因更新便自动升级。两者均不能当关节合规示范。首球沿已有RGB定位、几何规划、闭合、运输、释放和桥接；首400拍并非始终不调用ACT。C065同输入首400含28次ACT调用，不能把已有规划段再次算成本轮移除ACT。后续父法由ACT给动作意图，并有实测参考、步长/路径和视觉平面修正。

独立高尔夫捕获段拥有右臂与右手、左侧保持上一实际目标，按预形→转向/对齐→下降→闭合→试抬执行；未知、路径或跟随拒绝时，从当前RGB/q回交ACT并清掉旧聚合。S002两次实际接管111/172拍，ACT调用0；但两布局第二球均父法独胜，末态3对1、4对0。S013候选1/2实际接管、到达对齐1/2、闭合0/2，独立G=0；其四球成功发生在后续父法，不能计为独立捕获成功。S017直接对比保留接管与交给ACT，两边G220和最终高尔夫均0/2。

因此已经证明部分动作可实际替代ACT，尚未证明稳定捕获或四球性能可由该段替代。没有合格部署候选；后续足球、网球成功仍含ACT贡献，不能概括为纯规划全程成功。

## 2. 物体模型、关节异常和代价

四球实际都为原RigidObject/convexDecomposition，未发现形变自由度。仿真配置质量依次0.2/0.046/0.18/0.058kg，尺度0.05/1/1.2/1；不是现实材料测量。高尔夫根到球心偏置(-6.5395,-30.4375,20.9435)mm随姿态旋转。接触柔顺、摩擦滑移、数值穿透的具体病因仍不能从渲染判定。原物理不变。[逐球资产与模型限制](ASSET_MODEL_SCOPE.md)，[物理控制复核](PHYSICS_AND_CONTROL.md)。

R089实际52个有界转动关节，命名、映射、rad单位、限位和20/60Hz同步已经复核；右小指joint3下界−0.4804rad，实测−2.816644rad，峰超界2.336244rad，命令约−0.038602rad合法。全体关节首次0.005rad越界在物理步1300（右食指joint3）；峰值小指joint3首次为1322，峰1361；不是角度换周或命令超界。缺少足够接触力记录，具体受载原因未解。

历史135个Q1∩M样本，首400超过0.005rad为12个，整段89个。Q021/1776与R059/1790首球异常分别0.045244/0.005607rad，不能都归在准入批。J用1e−4rad数值容差，0.005rad只作历史诊断带。R104视觉持点变化25.448mm、校正根偏置后的掌内真变化1.616mm，撤销了“大幅滑移/软球形变”的推断。

由此实际比较更早预形和卸载：S006 C020掌升13.213mm仍发生后续新越界；S007逐指参考2/2达到近期几何预言，却0/2交付第二球。S010固定拇指形状在到达布局1833将原3球降为1球，首段拇指峰只减少0.000685rad，收益不足。机械约束不靠裁剪评分或扩大容差隐藏。

## 3. 什么能在动作前预测谁赢

目前没有经过新布局验证、可部署的抓取成功域。各个合法风险预告、运动预告与抓取G分别验收。

S009冻结“补偿预形腔中心漂移>13.5mm更有利”的规则，两个新布局、四次固定A/B分配；补偿法两次均到达且真实改令，精确当前输入审计2/2，100拍G命中1、误报1、弃判0、未到达0。未定义负向G预测，漏报/正确拒绝不可计算。直接法两次最终高尔夫通过，补偿法0次确定最终交付，其中C037截断而非完整失败。预测在第一条分歧动作前，验收窗100拍=5s；这是窗口长度，不是已测故障提前量。

S006父法两次异常风险预告提前3/9拍=0.15/0.45s，均命中近期异常；候选一次触发、短暂恢复，另一次未到达。S021候选2次分配，1次到达并实际换视角，15拍掌动40.145mm，原支持面检测随后513–527拍全缺失，独立G=0。可见性高不等于身份正确或可抓。

S022、S023各四次自然Full分配，新增窗口均0到达；S024四次也未到箱体恢复条件。未到达不是误报0或修复有效。[所有分母与条件](DOMAIN_REPORT.md)。

## 4. 哪条证据真正改变了选择

一个已经真正改令并实动的反例链是S008→S009：旧协同补偿对固定ACT意图仍累计约800–812mm漂移，数值复核推翻了增量参考假设。S009改为绝对ACT参考，再在两个新布局固定配对。C036第400拍实际相对父提案改令0.060543rad，累计106条改令；15拍后非拇指远端实测约0.5992–0.5995rad/0.49995–0.49998rad，目标为0.6/0.5rad。100拍内达到G、球最高升246.664mm，但最终只保留1球，父对照C035保留4球。另一候选C037首令402拍、138条改令，腔中心跟随中位1.510mm，球在100拍内升0mm；后续运行截断，最终交付未知。该证据说明参考错误已修、实际动作执行，却不证明几何补偿能交付；下一选择转向首次接触/拇指异常。按布局比较，不因输入回放相同就假定物理前缀相同。这里仍使用ACT意图，不计作完整独立捕获移除ACT。

原计划把C107第二球固定原地转腕+对角接近改为联合转向/接近。离线直接路线在原40mm箱体误差包络之外仍有1.811mm最小余量，同时遵守0.04rad与5mm步长需74拍运输、共157拍，剩209拍；旧“200+10>209”误重复计算稳定时间已撤回。C110所试路线全部拒绝，不能声称通用可行。

但C113暴露更早故障：224–1189共966帧实际持首球，掌内最大偏移0.591926mm，球高241.969–258.580mm；箱体原生全姿态分量不变，旧合法俯视箱估计却漂移320.284mm，中位误差120.656mm。原代码在observe/clearance未建锚点后不再尝试双目，导致持续运输而不释放。于是先选S024，再实现当前MaskedBox+原BoxBelief恢复；原双目遮除当前实测机器人几何后可以识别箱体。

新规则仅400拍后、无锚点且仍持首球运输、最近10条20拍内箱XY跨度>80mm才启动，每5拍当前双目更新。沿用3次25mm一致性、50mm尺寸门槛、5拍新鲜及手高于箱沿60mm时最多40拍记忆。未知先闭手等待，不伪造时间戳或永久冻结箱体。实际first_ball.Policy同输入404拍改令0.022934675rad；父版31条命令精确复现，分叉即停止借用父反馈。

S024完整新布局：A末态[4,1]、B[4,2]，各1/2原生∩严格，全4局Jfull失败；均建立初始锚点，新分支0/4。因此没有把这些成功归于恢复。接着按事前上限在原C113布局执行S025四次Full定向复现，单列复用布局，不改物理、内部状态或资格。

反向证据的真实选择测试：原生严格成功本可进入比较；加入实测关节异常和视觉零改令后，真实eligibility撤销部署资格与视觉收益归因。真实select/register拒绝两批零到达的同族改名，允许保留异常的冻结诊断；无动作分歧证据不能扣费登记。测试采用匿名ID及隔离账本，未污染研究记录。[实际测试](../../../../tests/research/choice27/test_ledger.py)。

## 5. 成绩、丢失能力和未解决瓶颈

原reach27只读重算99次完整预算分配、49布局、1次缺原始启动记录；91个Q1∩M局最多顺序达到1/2/3/4阶段为57/6/27/1，末态0/1/2/3/4为4/55/6/25/1。不能把57全归第二球抓取方式。

本轮已收割Q1∩M={t['Q1_M']}，再∩J400={t['Q1_M_J400']}；完整执行的顺序达成分布{t['completed_ordered']}，末态顺序保留{t['completed_retained']}。严格状态{t['strict']}；未知卡{', '.join(facts['unknown_cards'])}。分区、版本、未知、完整/截断和区间见[最终计数](FINAL_COUNTS.md)，每个原始分数见[实验卡](EXPERIMENTS.md)，配对净得失见[配对表](FINAL_PAIRS.md)。不把不同版本拼为资格。

首球source_consistency_v21连续5局4/5；锁定20局15/20，两个10局块7/10和8/10，第一块未达8/10，因此5+20资格失败。20局J400全通过、Jfull仅1通过、原生∩严格0。新late_box恢复未完成5+20，也未完成同版6局至少4个原生∩严格的整局准入；没有启动锁定validation、official或holdout。

解决的是可复核的实现错误和控制分歧：日志类型、旧目标门控、参考累积漂移、运输规划时间预算提前排除、当前视觉来源恢复。稳定四球和全程实测关节合规没有解决。独立接管有时丢失原ACT交付，局部几何改善不保证球受控；后续手形恢复、观测身份、过旧目标和上游可达性仍相互限制。

## 6. 证据、资源、状态与恢复

起时2026-12-18 13:58:05+08，原截止2026-12-19 01:58:05+08。单worker、每次上限1800s、1190拍、60/20Hz、K=1；已预分配{facts['allocated_steps']}决策拍，运行记录串行墙钟{facts['run_wall_seconds']/3600:.3f}h。离线工作与仿真重叠，不能与墙钟重复相加。训练/official/holdout均0。当前剩余墙钟{facts['budget']['remaining_wall_s']:.1f}s。额外最终回归48项通过，先前专项55项检查与回放证据保持。

停止原因：{stop_reason or '研究仍在执行；本文件仅预览，不能冒充已经停止。'}

恢复口令：**继续 choice27**。恢复不重置原时钟；没有新增授权不能开启过期预算。状态只读命令`.envs/policy/bin/python -m b2d.lab.choice27 status`；按已登记卡恢复/收割，不重新分配同一卡。

原录像仅本机`runs/lab/studies/choice27/videos/index.html`，私有包`runs/lab/studies/choice27/review_videos.zip`；均由实际HDF相机帧或原MP4导出，无仿真重演。代表原片R089、C035、C105、C113、C115；具体文件名和校验见同目录index.json。公开仅源码、静态配置与报告，不上传原轨迹、权重或视频。
'''
    report += '\n'+late_box_summary()
    if (SP/'S025_bounded_reproduction_disposition.json').exists():
        report+='\nS025已经用完事前四次定向复现上限；不再按通用审计器的重试建议盲目加局。正式追加处置见本机S025_bounded_reproduction_disposition.json；实际下一选择为从完整S024的C118证据启动S026。原S025评分回执保持不变。\n'
    s26=SP/'batch_reviews/S026_tracking_admission.json'
    if s26.exists():
        r=read(s26)
        extra='\n## S026：实际接管跟随误差的最早修正\n\nC118在476拍腕3实测0.854356rad、上一目标0.607354rad，差0.247002rad；0.04rad步长最多减到0.207002rad，仍超过0.08rad，故接管当拍退出、命令差0。原日志tracking_rad=1.325329实际上是手形误差，不能当成臂跟踪误差。C065/C068正常接管误差仅0.003043/0.004256rad。\n\nS026在完整S024证据后先选定，再实现tracking_wait_v26：只在原观测/名义路线已允许、原两约束区间却不相交时，接管前保持上一目标，最多10拍且不超过原观测10拍新鲜期；保持路径仍须通过原M。当前实测误差消退才重评接管，不消耗唯一机会；过期/路径失败退回原流程。原首400、物理、命令步长与跟随限制不变。该改动不继承或恢复任何失效部署资格，A仍只作冻结异常参考。\n\n实际生产identity Policy在C118重建合法状态：A476与真实命令完全相同；B476也相同，477首次命令差0.080000043rad，随后停止借用父反馈。三条实际Policy首400命令与状态完全相同，含C065的28次ACT；当前输入与未来字段篡改检查通过。新布局1881/1882事前A/B、B/A固定四次。\n\n'
        extra+=table(['方法','分配','谓词冲突局','实际等待局','等待后允许接管','独立G','末态保留','原生∩严格','Jfull通过'],[[n,g['assigned'],g['conflict_runs'],g['wait_runs'],g['admitted_after_wait'],g['owned_G'],g['retained'],g['native_strict'],g['Jfull_pass']] for n,g in r['groups'].items()])
        extra+='\n证据后的下一选择：`'+r['selected_next']+'`。数值首分叉不冒充自然回合触发；未到达时不归因；等待期间原目标真实发出，逐帧合法输入审计与原评分独立。\n'
        report+=extra
        for view in ['METHOD_TREE.md','DOMAIN_REPORT.md','PHYSICS_AND_CONTROL.md']:
            fp=public/view;atomic(fp,fp.read_text()+extra)

    if (SP/'C125_inherited_source_physical_audit.json').exists():
        detail='\n## C125：最后实际到达的失败链\n\n新增接管等待没有触发；原有腕部观察恢复却首次在本批真实改令。501拍接管，515拍换视角、522到达；537拍当前腕部历史允许恢复，实际相对原来源指令在肘关节改变0.021778226rad，随后15拍掌实动44.393mm。43条当前lossless腕部记录、原视角选择及未来篡改审计通过。此收益属于继承的腕部来源分支，不能记为tracking_wait_v26收益。源码见[来源优先条件](../../../../b2d/lab/choice27/post_view_wrist.py)和[实际闭合入口](../../../../research/work/choice27/B/rep1/tracking_wait_v26/geometric_capture.py)。\n\n实际堵点随后出现：545拍两个合法来源相距111.249mm，腕部来源仍仅8拍旧、在原10拍期限内，新的原支持面来源却被优先采用；下降目标随之跳变。556拍又切回腕部，558拍再退回原来源。565拍抵达的是此前腕部目标，但闭合入口只检验位置误差小于8mm，未同时要求当前中心新鲜/一致；它把20拍旧的另一来源写为闭合中心，超过本段原10拍新鲜条件。闭合20拍掌实际移动99.740mm，试抬未确认，625拍回交ACT。\n\n离线原生解释：537拍视觉球心误差35.078mm，565拍106.071mm，585拍125.073mm；末段球未受控举升。501–625独立段ACT调用0，20Hz关节超限峰0，独立G失败，最终顺序保留1球、整局Jfull仍失败。这里的FK指尖原点距离只是几何标记，未冒充原生接触。\n\n因此下一次有预算的修复应优先核对来源冲突后的控制权，以及闭合目标与当前模型的时间/身份一致性，不能继续只调跟随阈值或把三帧一致当成位置正确。本轮原1800s登记余量已经不足，未添加无法完成正常Full配对的新补丁；保留这条真实失败与已有冻结版本。\n'
        report+=detail
        atomic(public/'C125_SOURCE_SWITCH.md','# 实际来源恢复与后续闭合失败\n'+detail)
        for view in ['METHOD_TREE.md','DOMAIN_REPORT.md','PHYSICS_AND_CONTROL.md']:
            fp=public/view;atomic(fp,fp.read_text()+detail)
    report += '\n## 证据哈希（原件仅本机）\n\n'+table(['研究目录相对文件','SHA256'],facts['sources'].items())
    atomic(public/'FINAL_REPORT.md',report)
    if publish:
        atomic(public/'PROGRESS_REPORT.md','# choice27 研究已停止\n\n完整结论、分母及未知见[最终报告](FINAL_REPORT.md)与[最终计数](FINAL_COUNTS.md)。旧逐批证据保留在方法树、定义域和物理复核中。\n')
        now=f"# choice27 当前状态\n更新：{facts['created']}\n原起时13:58:05+08；原截止2026-12-19 01:58:05+08，恢复不重置。\n分配{t['allocated']}，收割{t['scored']}，原生∩严格{t['native_strict']}，再∩Jfull {t['native_strict_Jfull']}。\n状态：停止；无活动仿真worker。\n停止原因：{stop_reason}\n尚无合格稳定四球候选；异常、未知和失效资格保留。\n报告：[最终报告](published/FINAL_REPORT.md) · [分母](published/FINAL_COUNTS.md)\n只读：`.envs/policy/bin/python -m b2d.lab.choice27 status`\n恢复口令：继续 choice27；不重置预算。\n"
        atomic(stage/'NOW.md',now)
        start=(stage/'START_HERE.md').read_text();start=start.replace('研究仍在执行；','本轮已停止；').replace('最终报告尚未生成。','[最终报告](published/FINAL_REPORT.md)与[按分区的最终计数](published/FINAL_COUNTS.md)已经封存。')
        atomic(stage/'START_HERE.md',start)
    assert sha(SP/'results.jsonl')==facts['sources']['results.jsonl'], 'scores changed during staging'
    assert sum(v['allocated'] for v in facts['partitions'].values())==len(cards)
    assert sum(v['allocated'] for v in facts['versions'])==len(cards)
    for p in public.glob('*.md'):
        text=p.read_text();assert '/home/' not in text, f'private absolute path in {p.name}'
    write(stage/'BUILD_RECEIPT.json',dict(publish=publish,results_sha256=facts['sources']['results.jsonl'],facts_total=t,files={str(p.relative_to(stage)):sha(p) for p in stage.rglob('*.md')}))
    if publish:
        for p in stage.rglob('*.md'):atomic(dest/p.relative_to(stage),p.read_text())
        write(dest/'published/FINAL_COUNTS.json',facts);write(SP/'FINAL_FACTS.json',facts)
        write(SP/'FINAL_RECEIPT.json',dict(created=facts['created'],reason=stop_reason,stage=str(stage.relative_to(PROJECT)),receipt_sha256=sha(stage/'BUILD_RECEIPT.json'),results_sha256=facts['sources']['results.jsonl']))
        atomic(SP/'NOW.md',(stage/'NOW.md').read_text())
    return dict(stage=str(stage),published=publish,totals=t)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--publish',action='store_true');p.add_argument('--stop-reason');a=p.parse_args();print(json.dumps(prepare(a.publish,a.stop_reason),ensure_ascii=False,indent=2))
