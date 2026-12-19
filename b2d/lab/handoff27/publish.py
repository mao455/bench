"""Publish bounded, reproducible results; raw recordings and videos remain local."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha,digest
from .audit import SP,OLD


def main():
    dest=PROJECT/'docs/research/handoff27/published';dest.mkdir(parents=True,exist_ok=True);rows=read(SP/'records.json');a=[r for r in rows if r['study']=='attempt27'];s=read(SP/'audit_summary.json');cov=read(SP/'shape_replay_coverage.json');diff=read(SP/'historical_decision_differences.json')['rows'];soc=read(SP/'soccer_timing_comparison.json')['records'];cost=read(SP/'cost_estimate.json');aa=read(SP/'AA_earliest_input_audit.json');available=[r for r in a if 'joint60_data' in r];entry=s['actual_golf_approach_compliant'];native=sum(r['score'].get('native') is True for r in a);strict=Counter(r['score'].get('strict_status','unknown') for r in a);four=sum(r['score'].get('native') is True and r['score'].get('strict') is True and r['joint60']=='pass' for r in available)
    matrix='''|S009 20个新布局|原Jfull通过|原Jfull失败|
|---|---:|---:|
|Q1与M均通过|0|16|
|其余|4|0|
'''
    summary=f'''# handoff27：先回答合规第二球能否成立

**现有记录没有展示该联合事件；这不是不可能性或越界必要性的证明。** 全轮70条预分配中，首球始终留箱、第二球独立严格确认、从开局到该确认末点60Hz实测关节合规的联合事件为 **0/70**：68条有可审计物理记录均未成立，2条启动失败/取消缺证据。按“首球确认后仍合规”的交接机会分母为0/{s['second_stage_compliant_entry']}；按实测手指距第二球名义80mm以内的接近代理、进入时仍合规分母为0/{entry}。后者不是已证明可抓的入口。

70条分配合并去重后仍70条；另加C035/C036共72条。67条正常执行，A042第1108拍截断，A001启动失败，A002执行前取消。A042的已见前缀保留，不能算完整整局。旧评分不修改：原生{native}/70，独立严格pass {strict.get('pass',0)}/70、unknown {strict.get('unknown',0)}/70；原J400为61通过/7失败/2未知，原Jfull为13通过/55失败/2未知；原生∩严格∩60HzJfull四球为{four}/70。

{matrix}
16条Q1∩M通过记录中14条过原J400，逐卡原20HzJ复算与原账全部一致。4条Jfull通过记录均未确认首球，不能用它们证明合规抓取成功。末态按序稳定级数至少2的21条，首次正式越界全部早于第二球确认：**前21、后0**。按0.005rad诊断带则为**前18、后3**；后3条为A013、A014、A019。这3条仍已先超过原1e−4rad正式容差，不能换诊断阈值宣布合规。

首次阻断不是统一的“第400拍手臂接管”。例如A022先在385拍记录桥接实测到位、386拍实际ACT动作开始、400拍可选远端预形介入，物理1283步正式越界，第二球530拍才确认。C035实际ACT动作从369拍开始；正式首次为1250步右拇指joint2，诊断首次才是1263步右拇指joint3，第二球506拍确认。全量问题发现将优先级落到高尔夫阶段；有6个布局先在首球阶段越界，后段候选不能修复这部分前缀。合法发令后实测越界已经定位，但接触力缺失，尚不能唯一归因于预形、接近姿态或执行动力学。

研究流程已修复：到达、实际改令、竞争预测判决、后继交接及物理首故障分开。23项旧方法/批次判决从原账自动重算，原判决和差异保留。旧自然语言预测没有完整可执行观测判据时记未知，不能把到达当新判别；前缀不匹配时交接改善也记未知。两批真实到达改令但同首故障、无判别无改善会回退。覆盖例外必须通过当前快照、记录哈希及计数检验；可核实的探索例外仍允许。历史实际实验不会被改写，新研究的H001选择已经改变为**先验证首次预形介入的实际改令覆盖**。

已实现`shape_entry_ablation_v1`：只取消可选的右手非拇指远端预形修改；多数首正式异常出在未直接改令的拇指，因此这只是检验接触几何耦合的低成本对照，不是已认定病因。候选保留ACT、原限位、限速、跟随和几何保护，并重查替代指令路径。它既不是支持面抬臂保护，也不是S011的100拍无进展后取消。S009回放16/20出现首条不同指令、14/20早于正式故障；加A022后17/21与15/21。原生产控制器重建最大误差0，实际候选类也逐项一致，额外ACT调用0。4局没到达，2局首故障更早；**这些是同输入回放，不是候选闭环实动或净收益**。若早于故障的真实改令仍保留同类首故障，或损失第二球交付，预注册去向是重新选接近/抓姿，不能继续调同一个预形门槛。

A/A最早不一致已前移到第0拍五路原始RGB哈希；视觉估计第1拍、任意微小命令第9拍、0.03rad指令第18拍、实测第19拍分叉，ACT尚未调用。布局配置与初始q一致不等于完整实验状态一致；随机状态/渲染状态未完整保存，不预设原因。后续正常Full只能严格核实际前缀；失配做布局级比较。

足球专项在本轮看图前冻结规则（这些足球阶段进入前均已正式越界，不能据此推断合规条件下的成功率），另查4条确认和3条未确认轨迹。15mm名义间隙下成功的首次两侧到达差为2/7/2/7拍，失败中也有2拍，因此“小到达差足以成功”不成立。C035本次0/15/30mm口径给25/29/29拍，成功段5/6/5拍；另按5mm间隙复核已还原用户的27/6：首次右543/左570拍，成功段右660/左654拍；该复核不改写事先冻结的三阈值筛查。球在550拍启动（0.01/0.02/0.04m/s阈值均同），右近端闭合代理最早557拍；成功段可能早已闭合，不能用窗口内未再跨增量门槛宣布没有闭合。实际球心已做0及六个±15mm轴向平移，和间隙阈值、速度阈值、±1拍采样误差分别处理。四格原组合在7个球心位置仍通过，仍不能解释第一次动态失败；不能冒充动力学反事实。

本机逐局CSV、共轴图、7段带拍号三视角片段：`runs/lab/studies/handoff27/index.html`。A041真实几何出箱与A069“末窗不稳定但末帧2球在箱”分开。所有证据由同一原始记录链派生，没有平行手填研究账。新仿真授权0、分配0、训练0，旧12小时预算未重开。当前缺候选闭环实动、因果归属和净收益；不具备原任务成绩资格。

[逐局表与完整分母](EPISODES.md) · [研究判决差异](RESEARCH_LOOP.md) · [控制、成本及复现](METHOD_AND_REPRODUCE.md)
'''
    (dest/'FINAL_REPORT.md').write_text(summary);(SP/'FINAL_REPORT.md').write_text(summary)
    table=['# 逐局复核：正式越界与第二球确认','','以下物理步为60Hz零基编号；20Hz确认拍c对应已完成物理步3c−1。当前指令在3t开始发出，不能用t+1的命令解释该段。原J为旧20Hz判据，60Hz另列。None/unknown不静默当失败或成功。','','|研究/卡|布局|原生/严格状态|Q1/M|原J400/Jfull|60Hz Jfull|首正式步/关节|首诊断步|峰值rad|第二球确认拍|首球保留至确认|联合事件|状态|','|---|---:|---|---|---|---|---|---:|---:|---:|---|---|---|']
    for r in rows:
        j=r.get('joint60_data',{});f=j.get('first_formal');d=j.get('first_diagnostic');peak=j.get('peak');score=r['score'];table.append(f'|{r["study"]}/{r["card"]}|{r["layout"]}|{score.get("native")}/{score.get("strict_status","unknown")}|{score.get("Q1")}/{score.get("M")}|{score.get("J400")}/{score.get("Jfull")}|{r.get("joint60","unknown")}|{None if f is None else str(f["physics_step"])+"/"+f["joint"]}|{None if d is None else d["physics_step"]}|{None if peak is None else round(peak["excess_rad"],6)}|{r.get("confirmations",[None,None])[1]}|{r.get("first_ball_retained_through_second")}|{r.get("joint_event_success")}|{r["status"]}|')
    table+=['','## 阶段分母及暴露','','这是按严格交付顺序的阶段机会窗，非首试抓取率；后续无交付者完整计入暴露，早停/截断保留。进入时合规使用从开局以来的60Hz前缀；正常整局失败不能倒推前段依赖越界。异常发作率为所有观测窗中的越界连续段数/物理秒，和“首次越界”计数分别列。','','|阶段|阶段机会|进入仍合规|完成交付|合规进入后完成（期间可能越界）|合规进入后新首越界|总暴露s|发作/秒|未完成|截断|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for p in s['stage_denominators']:table.append(f'|{p["stage"]+1}|{p["entered"]}|{p["entered_compliant"]}|{p["confirmed"]}|{p["confirmed_from_compliant_entry"]}|{p["new_violation"]}|{p["exposure_s"]:.2f}|{p["onsets_per_second"] or 0:.6f}|{p["uncompleted"]}|{p["censored"]}|')
    table+=['','每局物理接近、命令闭合代理、随掌抬升/滑脱代理、释放名义间隙、实际入箱、末窗状态和后继均见本机`records/<study>_<card>.json`。未发生、前段未交付、未到达、截断与缺记录各自保留。代理未通过不能据此宣布抓取不可能；原生接触力未知。局部过程是否为预计划整理或空手运输，缺有效所有权/物体证据时仍未知。','',matrix]
    (dest/'EPISODES.md').write_text('\n'.join(table).rstrip()+'\n')
    lines_=['# 研究控制流程修复及历史判决差异','','不改attempt27/choice27/reach27原账。新判决由原cards/results/evidence和同一逐局物理记录自动生成；旧23项方法/批次判决全文封存在新派生回执中。每批按输入哈希只写一次，可重复执行相同重算，不允许覆盖不同证据。','','旧到达并不构成新判别；旧预测缺少可执行、事前登记的不同结果映射时记unknown。相似布局前缀不一致时不得从末态数值差推断交接改善。这里不伪造匹配前缀，因此多项新结论为待离线补证据，而非“继续调参”。原始实验次序不改写。','','|批次/方法|旧new_discrimination|新判别|旧预填首故障|实际首故障分布|新的研究动作|','|---|---|---|---|---|']
    for d in diff:lines_.append(f'|{d["batch"]}/{d["option"]}|{d["old_new_discrimination"]}|{d["new_discrimination"]["value"]}|{d["old_first_failure"]}|{d["new_first_failure_distribution"]}|{d["new_next_decision"]["research_action"]}|')
    lines_+=['','历史重算不等于历史实际下一卡改变。新研究实际选择H001并执行了生产同输入回放：把“低覆盖的后置取消/相位修补”回退到首次可选预形发令。该选择来自高尔夫首越界事件覆盖35个独立布局，先前首球越界覆盖6个布局；C035/C036合并按run+layout身份，同布局不冒充独立样本。','','优先级覆盖新接口核对快照digest、记录ID、原记录digest、具体到达/改令/交付丢失/后继计数。旧字符串或路径列表不能直接通过新接口，不等于其事实必然为假。可核实的低排序探索例外仍允许；未知事件仍可生成新问题。','','回归覆盖：两批均到达且真实改令但同首故障/无判别/无交接改善回退；两批未到达回退；反例但成绩未提高仍改变方法；真实交接改善；历史未知；无效/异快照/错计数覆盖引用；同一机制仅改名字/参数不能当放弃条件。']
    (dest/'RESEARCH_LOOP.md').write_text('\n'.join(lines_)+'\n')
    methods=f'''# 控制、成本与复现

[共享实际控制边界](../../../../b2d/lab/handoff27/shape_admission.py) · [候选目录](../../../../research/work/handoff27/B/rep1/shape_entry_ablation_v1) · [自动流程](../../../../b2d/lab/handoff27/recompute.py)

仅改变首次可选预形的接受决定；原生产控制器、候选类与离线回放共用boundary函数。先由原控制器计算并检验，再对取消可选修改后的最终提案验证限位、限速和原路径检查。继承ACT和视觉，不额外调用ACT；缺记录或保护拒绝不伪造改令。S011取消条件未到达的负证据、S008余量失败及原预形研究失败不清空。候选尚未登记或实跑。

S009四条未到达为A035/A043/A045/A053；A036/A040的首故障在400拍以前，当前预形候选无法补救。加A022共21条离线输入，17条真实首分叉、15条在故障前至少2拍，生产父指令最大误差0。实际候选类逐帧与共享边界输出一致。正提前量仅表示时间机会，候选在此期间是否产生足够实动和改善仍未知。

H001已冻结可推翻预测：真实早改令后同类首故障仍在，或者第二球交付丢失，转到接近/抓姿选择；不能继续微调取消门槛。未触发、前缀失配、记录缺失或实际运动不足为弃判，不当新判别。不以局号、真值、接触、未来或评分控制策略。

若另获预算，最小布局级对照为2个新开发布局、AB/BA共4个Full，先固定分配，不按预测挑局。预留{cost['allocation_steps_if_authorized']}拍、单次1800s上限共{cost['reserved_wall_upper_s']}s；历史S009单局墙钟中位数{cost['old_S009_run_wall_median_s']:.1f}s，范围{cost['old_S009_run_wall_range_s'][0]:.1f}–{cost['old_S009_run_wall_range_s'][1]:.1f}s，仅作成本参考。若另加2次A/A，预留上限{cost['AA_plus_pair_reserved_upper_s']}s。当前新仿真授权/分配均0，不新起时钟，不启用状态分支诊断、训练、真机、official或holdout。

A003/A004同snapshot、同布局配置，首0拍RGB已不同，q首差10拍（1e−7rad）、命令首差9拍；18/19拍分别过0.03rad。第9拍都选择yaw0/seed0，但端点不同。两次均检查7个候选，用时0.3354/0.3417s，未达到25s墙钟上限；路由代码用固定候选种子、每端点90次求值、总25s墙钟；全局RNG/渲染状态没有完整记录。ACT没有在该早期分叉前被调用，不能把它当首分叉解释。边界新增路径检查的本机温态离线测量中位数1.615ms、最大观察值3.999ms（17条输入各5次），不含ACT/图像解码/仿真，不是真实时限保证。

复现（均离线；不要调用旧研究harvest或更改旧账）：

```bash
.envs/policy/bin/python -m b2d.lab.handoff27.audit
.envs/policy/bin/python -m b2d.lab.handoff27.recompute
.envs/policy/bin/python -m b2d.lab.handoff27.aa_audit
.envs/policy/bin/python -m b2d.lab.handoff27.geometry_screen
.envs/policy/bin/python -m b2d.lab.handoff27.shape_replay
.envs/policy/bin/python -m b2d.lab.handoff27.propose
.envs/policy/bin/python -m b2d.lab.handoff27.artifacts
.envs/policy/bin/python -m b2d.lab.handoff27.publish
.envs/policy/bin/python -m unittest discover -s tests/research/handoff27 -v
```

原账、图像、关节及视频均仅本机。来源摘要：

|本机文件|SHA256|
|---|---|
'''
    for path in [OLD/'results.jsonl',OLD/'evidence.jsonl',SP/'input_manifest.json',SP/'audit_summary.json',SP/'historical_decision_differences.json',SP/'shape_replay_coverage.json',SP/'soccer_timing_comparison.json',SP/'C035_cross_geometry_center_translation.json']:
        methods+=f'|`{path.relative_to(PROJECT)}`|`{sha(path)}`|\n'
    (dest/'METHOD_AND_REPRODUCE.md').write_text(methods)
    (PROJECT/'docs/research/handoff27/README.md').write_text('# handoff27\n\n当前仅授权离线工作，新仿真预算0、时钟未启动。旧研究只读。\n\n[结论](published/FINAL_REPORT.md) · [逐局分母](published/EPISODES.md) · [流程修复](published/RESEARCH_LOOP.md) · [复现](published/METHOD_AND_REPRODUCE.md)\n')
    print('published',len(rows),'records; original scores retained; no raw data copied')
if __name__=='__main__':main()
