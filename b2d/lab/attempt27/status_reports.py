"""Generate public summaries from the ledger; preserve negative and pending rows."""
from collections import defaultdict
from b2d.lab.core import PROJECT,read,write,lines,sha
from .state import SP,status

def main():
 from .publish import main as progress
 progress();dest=PROJECT/'docs/research/attempt27/published';scores={r['card_id']:r for r in lines(SP/'results.jsonl')};cards=lines(SP/'experiments.jsonl');groups=defaultdict(list)
 for c in cards:groups[(c['selection'],c['option'])].append(c)
 text=['# attempt27 实验与完整分母','','|批次|方法|已结束/分配|保留球数|原生且严格|Q1∩M|Jfull通过|','|---|---|---:|---|---:|---:|---:|']
 for (batch,method),cs in groups.items():
  rs=[scores[c['id']] for c in cs if c['id'] in scores];text.append(f'|{batch}|{method}|{len(rs)}/{len(cs)}|{[r.get("retained_stages") for r in rs]}|{sum(bool(r.get("native") and r.get("strict")) for r in rs)}|{sum(r.get("Q1")=="pass" and r.get("M")=="pass" for r in rs)}|{sum(r.get("Jfull")=="pass" for r in rs)}|')
 text+=['','故障、取消、未触发和截断均保留；None为未知。重复布局与连续帧不作为独立样本。没有同版合格四球结论。首球和整局准入分开，J另验。每对沿用0.03rad与2拍容差，前缀不匹配只能作布局比较。','',f'本机结果账SHA256：`{sha(SP/"results.jsonl")}`。']
 (dest/'EXPERIMENTS.md').write_text('\n'.join(text)+'\n')
 tree=['# attempt27 方法树：实测问题改变实验','','|批次|选定问题|最早可改决定|方法|已收齐|','|---|---|---|---|---|']
 for s in lines(SP/'selections.jsonl'):
  methods=[o for o in s['options'] if o['name'] in s['chosen']];decisions='；'.join(dict.fromkeys(o['method']['decision'] for o in methods));done=sum(i in scores for i in s['order']);tree.append(f'|{s["id"]}|{s.get("problem","unknown")}|{decisions}|{", ".join(s["chosen"])}|{done}/{len(s["order"])}|')
 tree+=['','每次chosen前保存实测事件、候选问题、最强替代、分歧预测、完整样本顺序和证据哈希。未知收益不虚构分数。新名字或数字阈值不能清空同一机制的失败。','', 'S008的新证据来自A018物理步1218：首次轻微越界发生时名义手指与桌面145mm、任务球至少102mm、箱AABB104mm分离。目标此前贴近下限；没有原生接触力，其他扰动仍未知。该反例使“只改支持面”不足，选择同臂控制下的手指内部目标余量对照。移除/加入实际反例会改变下一实验；A018和A019同输入真实最终边界均在400拍改令。S008保留S006没有净交付收益、接触异常及下游失败，不因此获得默认资格。','', 'S007首个四球成功A022在同输入JPEG前缀回放没有改令；同状态抽样也为零。来源筛选发生不等于动作变化，不能据该成功归因控制收益。A012的局部改令仍是真实离线证据，闭环覆盖继续单列。']
 (dest/'METHOD_TREE.md').write_text('\n'.join(tree)+'\n')
 extra=['','## 最新批次及证据限制','','S006已完整收齐：父法保留[1,3]球，候选[1,2]球，均无原生且严格四球成功；没有净交付改善。1890的20Hz峰从1.661692rad降至0.003082rad，但原Jfull仍失败；60Hz峰0.003174rad。数值带与诊断带分别保留。','', 'S007仍按五个新布局、AB/BA交替的完整分母进行。A022四球原生及严格通过，Jfull失败；A023候选1球、同布局A024父法3球。A022同输入回放不产生指令分叉，不能把4球结果归功于新来源筛选。该局JPEG回放进入了approach、descend和close，之后transport状态与原闭环不同，超出比较前缀的部分不作反事实。','', '新增最终指令候选joint_interior_v1只在400拍后改变手指目标，留min(0.05rad,5%关节范围)的内部余量，保持原腕轨迹，并再次检查原路径与支持面保护。真实边界回放A018/A019均改令；同一实际RPC前10拍与未加日志版本完全一致，无额外ACT查询。S008两新布局1897/1898四卡已冻结并排在S007后。尚未取得该方法闭环结果。','', '全量旧局中所有严格成功、物理到达后两球或发生移箱的284条记录已补物理子段账：对象、前态、当时控制来源、已有预测或缺失、实动、物体变化、副作用、后继状态和原录像定位均有字段。小修正不新增尝试，模糊扫碰/失持仍未知；这些账不能自动变成经视觉验证的首试成功率。','', '首球名义路线检查发现原顺序与跨方向候选的指面AABB在简化捕获段都低于桌面约24.76mm。这是近似几何/简化手势与实际成功之间的模型矛盾，尚非原生碰撞证据；没有据此更换首球抓姿。','', '高尔夫“只用支持面替换球心”离线8案例筛查未通过：C061所选9帧均仍有>50mm误差，C057保留12帧大误差；C006丢失原7帧选择，C035/C036没有可选帧。未提升为新闭环策略。']
 p=dest/'PROGRESS_REPORT.md';s=p.read_text().replace('S006新布局1890/1891实跑中。','S006新布局1890/1891已完成，结果见最新批次。');p.write_text(s+'\n'.join(extra)+'\n')
 current=[]
 for batch in ['S007','S008','S009']:
  for (b,method),cs in groups.items():
   if b!=batch:continue
   rs=[scores[c['id']] for c in cs if c['id'] in scores];current.append(f'{batch} {method}: {len(rs)}/{len(cs)}已结束，保留球数{[r.get("retained_stages") for r in rs]}，原生且严格{sum(bool(r.get("native") and r.get("strict")) for r in rs)}，Jfull通过{sum(r.get("Jfull")=="pass" for r in rs)}。')
 with p.open('a') as stream:stream.write('\n最新账目（覆盖前文进行时状态）：\n\n'+'\n\n'.join(current)+'\n')
 (dest/'DOMAIN_REPORT.md').write_text('''# attempt27 方法适用范围与未知\n\n各判断只可使用当前合法RGB、实测q、命令和历史。物体真值仅进入离线审计。保留原生及独立严格评分。\n\n|方法|进入条件与时间|预计改变|退出或弃判|已知边界|\n|---|---|---|---|---|\n|source_contract_v1|对象身份、坐标系、来源及目标版本一致；观测≤10拍|阻止过期/冲突中心直接闭合|有界重观测或重新规划|C125实际回归有效；S004闭合入口0到达，不能推断足球病因|\n|consensus_surface_v1|400拍后、桥接结束；两臂独立配准一致；支持面≤10拍|提高低于经验净空的最终臂目标|缺模型保留原保护；修正仍须检查|独立历史49/60帧获准、最大误差7.172mm；不是误差保证；闭环无净交付增益|\n|support_source_v1|首球接近/下降阶段，有当前支持面和球尺度先验|拒绝低于支持面允许下界的球心，选择当前腕部替代或重观测|没有/过期支持面则弃判；保留父法超时恢复|只检下界，不能证明身份或可抓；A022来源变了但未复现改令|\n|joint_interior_v1|400拍后、桥接结束；最终手指目标近原限位|向内保留50mrad或范围5%，保持父法臂目标|最终几何/支持面不接受则保留父命令|只检目标余量，不能保证受力下实测合规；S008闭环待收齐|\n\n不能从成功样本最大最小值声明完整定义域。全局同预算交付优先，拒绝/未触发/故障/截断保留分母；单局重复及连续帧不独立。已有反例继续约束后代。\n''')
 if (SP/'S009_locked_blocks.json').exists():
  with (dest/'DOMAIN_REPORT.md').open('a') as stream:stream.write('\nS007同版5新布局Q1/M/J400均5/5，通过首球第一关。S009已锁同一候选20新布局1899–1918，10+10各需8次Q1∩M；仍执行正常Full。研究登记新增严格限域的首400拍资格检查入口，要求源5局同码、独立布局、原J400均通过；混版、重复和缺分均拒绝。该入口保留整局资格撤销，不能清空S007五局Jfull失败，也不授予四球资格。\n')
 print('generated public summaries from',len(scores),'completed of',len(cards),'allocated cards')
if __name__=='__main__':main()
