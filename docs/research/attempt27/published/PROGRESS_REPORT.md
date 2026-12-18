# attempt27 进展报告

研究继续进行，未获得合格稳定四球方法。下列结果含故障、取消、未知和未触发，不拼接不同版本的成功率。

固定起时 2026-12-19T02:53:08+08:00，截止北京时间2026-12-19 14:53:08。单worker、每次1800秒、正常Full、1190拍、60/20Hz、K=1；无训练、official、holdout。

## 当前实跑

|卡|布局|版本|原生/严格|Q1/M|J400/Jfull|顺序保留|状态|
|---|---:|---|---|---|---|---:|---|
|A001|1883|distal_preshape_v8r|None/unknown|unknown/unknown|unknown/unknown|0|启动故障|
|A002|1883|distal_preshape_v8r|None/unknown|unknown/unknown|unknown/unknown|None|取消，额度保留计费|
|A003|1883|distal_preshape_v8r|False/fail|fail/unknown|pass/pass|0|已完成|
|A004|1883|distal_preshape_v8r|False/fail|fail/unknown|fail/fail|0|已完成|
|A005|1884|distal_preshape_v8r|False/fail|pass/pass|pass/fail|3|已完成|
|A006|1884|surface_domain_v1|False/fail|pass/pass|pass/fail|1|已完成|
|A007|1885|surface_domain_v1|False/fail|pass/pass|pass/pass|1|已完成|
|A008|1885|distal_preshape_v8r|False/fail|pass/pass|pass/fail|1|已完成|
|A009|1886|tracking_wait_v26|False/fail|pass/pass|pass/fail|1|已完成|
|A010|1886|source_contract_v1|False/fail|pass/pass|pass/fail|1|已完成|
|A011|1887|source_contract_v1|False/fail|fail/unknown|fail/fail|3|已完成|
|A012|1887|tracking_wait_v26|False/fail|fail/unknown|fail/fail|1|已完成|
|A013|1888|surface_domain_v1|False/fail|pass/pass|pass/fail|3|已完成|
|A014|1888|verified_cycle_v1|False/fail|pass/pass|pass/fail|2|已完成|
|A015|1889|verified_cycle_v1|False/fail|pass/pass|pass/pass|1|已完成|
|A016|1889|surface_domain_v1|False/fail|pass/pass|pass/pass|1|已完成|
|A017|1890|distal_preshape_v8r|False/fail|pass/pass|pass/fail|1|已完成|
|A018|1890|consensus_surface_v1|False/fail|pass/pass|pass/fail|1|已完成|
|A019|1891|consensus_surface_v1|False/fail|pass/pass|pass/fail|2|已完成|
|A020|1891|distal_preshape_v8r|False/fail|pass/pass|fail/fail|3|已完成|
|A021|1892|distal_preshape_v8r|False/fail|pass/pass|pass/fail|3|已完成|
|A022|1892|support_source_v1|True/pass|pass/pass|pass/fail|4|已完成|
|A023|1893|support_source_v1|False/fail|pass/pass|pass/fail|1|已完成|
|A024|1893|distal_preshape_v8r|False/fail|pass/pass|pass/fail|3|已完成|
|A025|1894|distal_preshape_v8r|False/fail|pass/pass|pass/fail|3|已完成|
|A026|1894|support_source_v1|True/unknown|pass/pass|pass/fail|3|已完成|
|A027|1895|support_source_v1|False/fail|pass/pass|pass/fail|1|已完成|
|A028|1895|distal_preshape_v8r|False/fail|pass/pass|pass/pass|1|已完成|
|A029|1896|distal_preshape_v8r|False/fail|fail/unknown|pass/pass|0|已完成|
|A030|1896|support_source_v1|False/fail|pass/pass|pass/fail|1|已完成|

A003/A004同版A/A在第18拍指令、第19拍实测已超过0.03rad；首400拍最大实测差0.7844rad。容差不放宽，后续新布局配对须另核前缀，失配只作布局比较。

S003的1884：A保留3球、B保留1球；20Hz最大关节超限从1.94364rad降到0.026997rad。1885两边均保留1球，B通过Jfull。两布局没有证明四球净收益。B仍有合规失败，且安全保持、未触发和抓取失败不能计成功。

## C035原记录复核

HEAD fe16d64；C035封存候选42文件全部一致。原片1092帧，三段分别0–379、520–804、790–964拍，完整解码已验证。本机入口 `runs/lab/studies/attempt27/media/index.html`；视频不发布。

第t帧q等于物理步3t−1后的实测，当前命令覆盖3t到3t+2；全序列最大差0。相机曝光时间戳缺失，不能宣称相机采样与q完全同刻。

首次诊断越界：物理1263步，右拇指joint3，实测−0.487972rad，指令0.019091rad，下限−0.4638rad，超出0.024172rad，处于高尔夫接近。预形结束500拍以后：右小指joint4峰在1704步（568拍），超2.497433rad；左小指joint4峰在2054步（684拍），超1.572925rad。两峰分属足球不同接近过程，右峰时名义指面与球仍有约31mm距离、手最低处接近或低于桌面；缺原生接触力，不能都归因于足球负载。

C035/C036首个>0.03rad指令差在250拍，早于400拍候选干预；首400实测差0.11956rad。C036高尔夫467拍开始相对掌明显失持，至470拍相对速度约1.175m/s，而预形释放要到494拍。局部举升不能充当运输入口；本对比不能给出匹配前缀的干预因果结论。

四格名义几何：H1/B1通过，H1/Bk未通过，Hk/B1和Hk/Bk通过，±15mm扰动下该结论不变。原组合本身也通过，故静态判据不能区分第一次动态失败；不支持“后来球位单独挽救旧动作”，不作动力学反事实。

箱底角按原USD和初始90°资产姿态核对，初始离桌误差0.878mm。离桌>5mm连续片段810–827、851–878、881–904、906–916拍；最大角点96.642mm、倾角15.126°、水平位移373.535mm。属于真实运动，具体受力与必要性尚待对照。

首球原搜索在首个可行偏航族中挑最低关节路程，不是全方向最优。相同49次IK求解上限下，跨方向找到名义路程3.0447rad，对照4.4250rad，±10mm输入敏感性均有解；这不证明真实抓取、扫桌和后继入口更好，目前未据此外推升级首球。

## 代码实际改变什么

surface_domain_v1在最终指令边界，以当前合法双目支持面和q检查指面余量，再经原限速、跟随和路径检查；实际数值首分叉C035411拍0.004317rad，另一个动作C006440拍0.016924rad。闭环产生真实改令和运动，已有负向交付结果。

source_contract_v1修复来源连续性和闭合目标版本。实际Capture重建C125父指令误差<1e−7rad：545拍拒111.249mm来源跳变并改令0.006514rad；565拍拒20拍旧中心闭合，改令0.06rad。S004四局已完成，父法保留[1,1]、候选[1,3]；闭合入口0次到达。480拍出现来源拒绝，但不能把未进入闭合或前缀失配后的交付差记成修复收益，也不能以高尔夫个案解释足球。

verified_cycle_v1处理新发现的上游退出错误：手升高不等于球已被拿起。对全量匹配控制器，发现92次、61布局在目标未升高且手已远离时停止视觉修正。候选以当前多视角目标随掌稳定升高/入箱证据退出；A007同输入实际控制层471拍改令0.006551rad。S005新布局1888/1889已完成，父法保留[3,1]、候选[2,1]，原生严格均0/2，无净交付改善；不继续微调退出阈值。

每拍保留原ACT聚合后未裁剪输出、等价角、裁剪后提案、各控制层输出、最终指令和q；从S004开始还复制原模型既有all_actions张量，保存归一化/反归一化的原网络动作块及聚合时钟，没有额外调用ACT。旧v8r字段明确只是裁剪后提案。

## 扫描器的反例与限制

扫描615条旧记录，610有原始HDF、5缺失，涵盖6个研究。不同版本、重复布局、完整和截断分开；物理接近分段不是已经验证的首试抓取率，所有分母须保留未知。

在未先看录像的1885布局，原扫描排序为空；系统抽查未报警窗口发现长时间没有物体进展。这推翻了“只扫越界、重接近和箱体运动就足够”的假设。已补“任务未完、物体不动且接近无进展”及静止窗口；阶段切换不能反向制造停滞。C035移箱也可触发成本审查，但未证明有害，保留该动作及未知。修复后不能再称对1885盲测；下一独立布局另锁。

真实方法树反例测试：从同一全量快照移除/加入C036，absolute_cavity_v10的“举升即可作为运输完成”资格改变，下一问题转到持物及运输入口。全树合规优先级仍受许多其他异常支持。

## 复现与恢复

先 `.envs/policy/bin/python -m b2d.lab.attempt27 status`，核对PID和原截止，再收割。已登记卡通过同模块`run/harvest`；不重新分配或重置时钟。测试：`.envs/policy/bin/python -m unittest discover -s tests/research/attempt27 -v`。C035审计模块：`signals`、`case_figures`、`cross_geometry`、`box_corners`、`route_search`。C125：`source_replay parent 545` 与 `source_replay candidate 545`，565同理。

## 本机来源校验

|文件|SHA256|
|---|---|
|`runs/lab/studies/attempt27/authorization.json`|`f4108edf8f5e15d3da41225a9d6ad573702ed69822def4e9999263c7ce9d6fb5`|
|`runs/lab/studies/attempt27/results.jsonl`|`0fd03c75330e67264450b8785fc47edcda9f121b6f9dd74fda4f13f9c3eb64f8`|
|`runs/lab/studies/attempt27/initial_checks.json`|`8c1791bcdd5f54f8755eac4ce88d02ee553ad818a89773f152bd2eb912862be5`|
|`runs/lab/studies/attempt27/C035_alignment_joints.json`|`8d9ac6285106918b75e7d8237128e8b68dddaf2ff2bb3a6eab785717ce65e00c`|
|`runs/lab/studies/attempt27/C035_C036_first_fork.json`|`2fa46995372467a470c0959ce7b8597bf2c87a4ab63e2a879e575d2c3ccbddf5`|
|`runs/lab/studies/attempt27/C035_cross_geometry.json`|`fe1696b688edc5393b44ef7b5c108b8adf20d668d2a72c9114e7adf76532fa48`|
|`runs/lab/studies/attempt27/C035_box_bottom_corners.json`|`96735ed34c9d37223e517aca057db55668ba8f0c19b97a9bd414ae2016c37db8`|
|`runs/lab/studies/attempt27/unverified_cycle_exit_full_scan.json`|`e0d8bbd7da741655d18c2d3a83f9bf1a5f87753a46b112f18fea3cd9faba4915`|
|`runs/lab/studies/attempt27/real_counterexample_selection_test.json`|`040b61fbbfb3d80e422804426ed82a615a926f6ff1ee84d21f3a9869997f2bf3`|

## 新增反例与下一步

独立支持面筛查先否定了单模型8mm误差带：另一组20布局60帧中55帧获准，1帧误差8.965mm。随后让左右刚性臂各自配准，要求两者与整体估计一致；另20个reach27历史布局60帧中49帧获准，最大误差7.172mm，未据此宣称最坏情况保证。consensus_surface_v1采用8mm经验误差加2mm净空，在C035第412拍、C006第448拍实际改令，S006新布局1890/1891已完成，结果见最新批次。

未先看录像的1887布局复查发现：邻近网球的被动接近会污染足球操作中的尝试计次。已按同手更近物体、实测物体变化、抬升相对运动和已交付状态分出被动接近与交付后相互作用。C035足球交付前保留四段独立进入；中间两段偏左手作用，不能追认有意预定位。首球、高尔夫和网球各一段捕获的筛查计数稳定；完整首试率仍待逐类多视角确认。

同一盲复查还验证了通用无进展告警：A012第139拍起物体不动，238拍形成100拍证据，原控制一直descend到956拍。不同当前视觉来源交替驱动相反的下降目标。合法支持面检查能区分低于桌面允许球心的三角化来源与当前腕部来源；support_source_v1局部实际Policy在100/238拍分别改令0.000356/0.003722rad。父命令重建误差0.000021/0.000092rad，JPEG重放限制单列；从开局的A012 JPEG回放未到原descend，不能藏掉这个不可比结果。S007已登记五个新布局配对，首球变更按同版5局至少4个Q1∩M后才可锁20局。

ACT原网络块已实际复算：预测长度30拍，正权重0.2偏好旧预测，稳态加权年龄24.558拍，最新10拍合计权重1.588%。五个新运行的原聚合重建误差均小于8.34e−8rad。reach27已实跑过反转权重，不能把它重新命名为新方法再跑；当前没有重复该实验。

修复了研究机制的两个真实遗漏：以run单独作键会合并同run的不同布局，现改用run与layout，恢复615条旧记录；收割后的完整批次之前没有写入资格证据账，现已回填并接入自动收割。仅改数字阈值或名称不清除同一机制的失败，回归已覆盖这两项。完整无进展扫描覆盖所有可用旧记录；活动记录含新局另列。

C035箱运动期间由ACT及既有保护控制，未找到显式移箱目标。原箱位的离线名义运输搜索有解，但起点使用真实后段持球状态，不能证明完整无移箱闭环可达。原始视频、三段标注片和新对照/失败影片集中于本机 `runs/lab/studies/attempt27/review.html`，不上传。

## 最新批次及证据限制

S006已完整收齐：父法保留[1,3]球，候选[1,2]球，均无原生且严格四球成功；没有净交付改善。1890的20Hz峰从1.661692rad降至0.003082rad，但原Jfull仍失败；60Hz峰0.003174rad。数值带与诊断带分别保留。

S007仍按五个新布局、AB/BA交替的完整分母进行。A022四球原生及严格通过，Jfull失败；A023候选1球、同布局A024父法3球。A022同输入回放不产生指令分叉，不能把4球结果归功于新来源筛选。该局JPEG回放进入了approach、descend和close，之后transport状态与原闭环不同，超出比较前缀的部分不作反事实。

新增最终指令候选joint_interior_v1只在400拍后改变手指目标，留min(0.05rad,5%关节范围)的内部余量，保持原腕轨迹，并再次检查原路径与支持面保护。真实边界回放A018/A019均改令；同一实际RPC前10拍与未加日志版本完全一致，无额外ACT查询。S008两新布局1897/1898四卡已冻结并排在S007后。尚未取得该方法闭环结果。

全量旧局中所有严格成功、物理到达后两球或发生移箱的284条记录已补物理子段账：对象、前态、当时控制来源、已有预测或缺失、实动、物体变化、副作用、后继状态和原录像定位均有字段。小修正不新增尝试，模糊扫碰/失持仍未知；这些账不能自动变成经视觉验证的首试成功率。

首球名义路线检查发现原顺序与跨方向候选的指面AABB在简化捕获段都低于桌面约24.76mm。这是近似几何/简化手势与实际成功之间的模型矛盾，尚非原生碰撞证据；没有据此更换首球抓姿。

高尔夫“只用支持面替换球心”离线8案例筛查未通过：C061所选9帧均仍有>50mm误差，C057保留12帧大误差；C006丢失原7帧选择，C035/C036没有可选帧。未提升为新闭环策略。

最新账目（覆盖前文进行时状态）：

S007 distal_preshape_v8r: 5/5已结束，保留球数[3, 3, 3, 1, 0]，原生且严格0，Jfull通过2。

S007 support_source_v1: 5/5已结束，保留球数[4, 1, 3, 1, 1]，原生且严格1，Jfull通过0。

S008 consensus_surface_v1: 0/2已结束，保留球数[]，原生且严格0，Jfull通过0。

S008 joint_interior_v1: 0/2已结束，保留球数[]，原生且严格0，Jfull通过0。

S009 support_source_v1: 0/20已结束，保留球数[]，原生且严格0，Jfull通过0。
