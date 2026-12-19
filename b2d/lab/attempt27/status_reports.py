"""Publish coherent current summaries from complete ledgers and named receipts."""
from collections import defaultdict
from b2d.lab.core import PROJECT,read,lines,sha
from .state import SP

def main():
 from .publish import main as progress
 progress();dest=PROJECT/'docs/research/attempt27/published';scores={r['card_id']:r for r in lines(SP/'results.jsonl')};cards=lines(SP/'experiments.jsonl');groups=defaultdict(list)
 for c in cards:groups[(c['selection'],c['option'])].append(c)
 table=['|批次|方法|已结束/分配|保留球数|原生且严格|Q1∩M|J400通过|Jfull通过|','|---|---|---:|---|---:|---:|---:|---:|']
 for (batch,method),cs in groups.items():
  rs=[scores[c['id']] for c in cs if c['id'] in scores]
  table.append(f'|{batch}|{method}|{len(rs)}/{len(cs)}|{[r.get("retained_stages") for r in rs]}|{sum(bool(r.get("native") and r.get("strict")) for r in rs)}|{sum(r.get("Q1")=="pass" and r.get("M")=="pass" for r in rs)}|{sum(r.get("J400")=="pass" for r in rs)}|{sum(r.get("Jfull")=="pass" for r in rs)}|')
 (dest/'EXPERIMENTS.md').write_text('# attempt27 实验与完整分母\n\n'+'\n'.join(table)+'\n\n故障、取消、未触发和截断均保留；None为未知。A026原生成功、严格未知，末态独立审计只确认3球，不升级为严格成功。重复布局与连续帧不作为独立样本。没有同版合格四球结论。首球准入、整局交付与关节合规分开。前缀容差仍为0.03rad与2拍；失配只作布局比较。\n\n本机结果账SHA256：`'+sha(SP/'results.jsonl')+'`。\n')
 tree=['# attempt27 方法树：实测问题改变实验','','|批次|选定问题|最早可改决定|方法|已收齐|','|---|---|---|---|---|']
 for s in lines(SP/'selections.jsonl'):
  methods=[o for o in s['options'] if o['name'] in s['chosen']];decisions='；'.join(dict.fromkeys(o['method']['decision'] for o in methods));done=sum(i in scores for i in s['order']);tree.append(f'|{s["id"]}|{s.get("problem","unknown")}|{decisions}|{", ".join(s["chosen"])}|{done}/{len(s["order"])}|')
 tree+=['','每次chosen前保存实测事件、候选问题、最强替代、分歧预测、完整顺序和证据哈希。新名字或数字阈值不能清空同一机制的失败。未知收益不虚构分数。','', 'S008由A018物理步1218的反例选择：首次轻微越界时名义指面距桌145mm、任务球至少102mm、箱AABB104mm。此前目标贴近下限；没有接触力证明。该反例使单靠支持面解释不足，选择同臂控制下的手指目标内部余量。','', 'S010由通用保护失效扫描选择：原守护在模型年龄10→11拍时撤去已接受的抬高修正。移除/加入实际事件改变下一方法，实际登记并执行固定支持面模型有效性对照。模型未更新的真实年龄保留，初始标定误差及缺模型仍未知。A031636拍、A032786拍真实同输入边界分别改令0.080000/0.020526rad，父重建误差<6e−8rad。','', '初始停滞扫描还发现未确认的第一帧中心长期限制后续搜索。重新建轨候选在A03416拍和A02936拍真实改令0.04rad，父重建误差0，但全量提名13条记录的离线检测筛查出现152.143mm错误接受。该候选被否定，仿真分配0；三帧一致不能当成身份正确。完整失败代码和测试保留，不以新阈值改名继续。']
 tree+=['','研究收割归因已修复：评估守护不等于新条件到达，既有支持面改令不等于过期模型干预。原证据账保留，追加修订分别统计条件到达、候选改令和继承改令；S010新分支到达0/2、有效改令0/2，不能以790次检查算到达。']
 tree+=['','S011准备退出候选由全量实测扫描提名：只有同一1895布局的两条轨迹满足连续100拍观测、远离捕获区且接近无进展。A028539拍、A027544拍同输入真实边界改令0.06rad，父重建误差<3e−8rad；原四球成功A022无分叉。候选保留支持面及原保护，新布局1921/1922四卡已完成：两法均保留[1,1]，新退出分支0/2、同状态改令0/2。候选两局Jfull失败；不能把继承运动归因于未触发改动。']
 (dest/'METHOD_TREE.md').write_text('\n'.join(tree)+'\n')
 p=dest/'PROGRESS_REPORT.md';s=p.read_text();s=s.replace('S006新布局1890/1891实跑中。','S006已完成，父法保留[1,3]、候选[1,2]，无净交付改善。').replace('S007已登记五个新布局配对，首球变更按同版5局至少4个Q1∩M后才可锁20局。','S007五个新布局配对已完成：父法[3,3,3,1,0]、候选[4,1,3,1,1]，均合计10球，无净增益；候选5/5通过Q1∩M与J400，S009据此锁同版20新布局。')
 latest=['','## 当前执行结算','','S008完整结果：父法[1,0]、手指内部余量候选[1,1]，两对前缀在80/81拍、3/5拍已超0.03rad，均早于干预。不能把布局差归因于手指修正。候选两局Jfull均失败；60Hz峰1.282694和0.007011rad。A033早于干预的145拍越界保留，A034原observe未退出，合规保持不能记任务成功。','', 'A032手指余量405拍首次改令，A033403拍首次改令；两局均未交付第二球。A032762拍的大异常发生在支持面模型已过期时，S010因此针对模型有效性，而非再次修改手指余量阈值。','', 'S010固定支持面模型与S009首球资格已按单worker顺序完成。S010保留“初始模型可能错误”和“还未取得模型”两类失败；固定桌面先验不等于精确标定。下面表格来自完整结果账，故障、未知和未触发保留。','']+table
 latest+=['','S007的A022原生及严格四球通过，但Jfull失败，局部来源重放没有指令分叉；不能归因来源筛选。A026原生成功但严格未知；另有真实同状态来源改令，仍不补齐末态稳定证据或前缀可比性。','', '初始重新建轨候选已实现并通过针对性检查，实际RPC10拍与未加日志版本完全一致。实际Policy回放两条停滞历史产生首条不同命令，正常A033120拍A/B无分叉；JPEG父重建最大差0.063523rad，不能宣称重放完整复现原局。随后13条实测问题筛查仅3条接受，其中1条偏离目标152.143mm，故未分配实跑。','', '284条历史物理子段账仍为待多视角确认的计次区间；不能据字段齐全宣布首试成功率。局部原始记录、视频和浏览器点击播放回执仅在本机保留。']
 latest+=['','S010已完整收齐：父法[1,1]、候选[1,1]，候选固定模型过期分支0/2；不能归因持久化收益。候选60Hz峰0.001693与0.151878rad，均Jfull失败。正常模型下的既有支持面修正不算新分支触发。','', 'S011 preparation_exit_v1只取消实测无进展的手指预形，通过原0.06rad释放和几何检查把远端目标交回既有ACT；新布局四卡已完成，原参考[1,1]、候选[1,1]；候选连续观测窗口最长仅16/25拍，未达到冻结的100拍条件。同状态重建误差均<3e-8rad、无新分支改令，两对前缀在19/21拍和136/137拍已失配。不能宣称闭环收益。']
 from .completed_review import main as completed_review
 completed_review();q=read(SP/'S009_completed_assessment.json')
 latest+=['','S009锁定20局全部完成：Q1∩M两块'+str(q['Q1_M_blocks'])+'，数量门槛通过；J400 '+str(q['J400_pass'])+'/20、失败'+str(q['J400_failures'])+'，因此未获得含关节合规的首球资格。Jfull '+str(q['Jfull_pass'])+'/20；原生'+str(q['native'])+'/20，原生且严格'+str(q['native_and_strict'])+'/20，严格未知'+str(q['strict_unknown'])+'。','', '队列结束后没有自动追加实验；报告刷新时没有待执行卡。原起时与14:53:08截止不变，研究仍需按剩余额度推进。','', 'A041在276拍已严格交付首球，649拍和702拍又退出；箱体507拍已出现运动。不能把Q1∩M当作最终保留交付。A061在1002/1003拍出现实测名义网格交叠，命令姿态未交叠；未触发的准备退出分支不能解释该异常。','', '本机结算依据：`runs/lab/studies/attempt27/S009_completed_assessment.json` SHA256 `'+sha(SP/'S009_completed_assessment.json')+'`；`runs/lab/studies/attempt27/S011_completed_review.json` SHA256 `'+sha(SP/'S011_completed_review.json')+'`。']
 p.write_text(s+'\n'.join(latest)+'\n')
 (dest/'DOMAIN_REPORT.md').write_text('''# attempt27 方法适用范围与未知

在线仅用当前合法RGB、实测q、命令和历史；真值仅进入离线审计。成功样本的范围不宣布为完整定义域。

|方法|进入条件|行为与退出|限制|
|---|---|---|---|
|source_contract_v1|身份、坐标系、来源及目标版本一致；观测≤10拍|冲突重建目标，过期限时重观测|C125实际回归有效；S004闭合入口未到达，不能外推足球病因|
|consensus_surface_v1|400拍后、桥接结束；两臂独立配准一致，模型≤10拍|提高低于10mm净空的最终臂目标，再验原保护|A031模型误差11.49mm超过原8mm经验筛查；无净交付增益|
|support_source_v1|首球接近/下降；当前支持面和尺度先验|拒绝低于支持面下界的球心；未知保留父法恢复|只检下界，不能证明身份或可抓；S007首球5/5；S009两块Q1∩M各8/10，但J400仅18/20，首球数量门槛不解除关节资格失败|
|joint_interior_v1|400拍后、桥接结束；手指目标近限位|保留50mrad或范围5%余量，再验几何与支持面|S008两候选均Jfull失败，未交付第二球|
|static_support_v1|同上；已有一致支持面模型，桌面本局固定|保留过期模型的保护能力；真实观测年龄不刷新，缺失/冲突仍弃判|不能修复初始标定错误、未建立模型或其它接触；无合规或交付保证|
|acquisition_recovery_v1（未晋级）|observe中假设未确认且过期，当前新候选连续一致|至多两次重建初始搜索中心，仍需原确认/路线检查|13条提名历史中出现152.143mm错误接受；仿真分配0，不能以三帧一致证明身份|

S009仅验证首400拍资格：同一候选、五个独立源布局、至少4次Q1∩M且全部J400通过后，锁20新布局10+10各需8次Q1∩M。所有运行仍为正常Full；整局Jfull失败及四球资格撤销不因前缀评估解除。误报、弃判、未到达、故障和截断保留完整分母。
''')
 print('published',len(scores),'completed of',len(cards),'allocated; no raw media copied')
if __name__=='__main__':main()
