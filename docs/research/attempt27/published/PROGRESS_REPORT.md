# attempt27 进展报告

本轮已结算，未获得合格稳定四球方法。下列结果含故障、取消、未知和未触发，不拼接不同版本的成功率。

固定起时 2026-12-19T02:53:08+08:00，截止北京时间2026-12-19 14:53:08。单worker、每次1800秒、正常Full、1190拍、60/20Hz、K=1；无训练、official、holdout。

## 当前实跑

|卡|布局|版本|原生/严格|Q1/M|J400/Jfull|末态按序稳定级数|状态|
|---|---:|---|---|---|---|---:|---|
|A001|1883|distal_preshape_v8r|None/unknown|unknown/unknown|unknown/unknown|0|启动故障|
|A002|1883|distal_preshape_v8r|None/unknown|unknown/unknown|unknown/unknown|None|取消，额度保留计费|
|A003|1883|distal_preshape_v8r|False/fail|fail/unknown|pass/pass|0|已结束|
|A004|1883|distal_preshape_v8r|False/fail|fail/unknown|fail/fail|0|已结束|
|A005|1884|distal_preshape_v8r|False/fail|pass/pass|pass/fail|3|已结束|
|A006|1884|surface_domain_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A007|1885|surface_domain_v1|False/fail|pass/pass|pass/pass|1|已结束|
|A008|1885|distal_preshape_v8r|False/fail|pass/pass|pass/fail|1|已结束|
|A009|1886|tracking_wait_v26|False/fail|pass/pass|pass/fail|1|已结束|
|A010|1886|source_contract_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A011|1887|source_contract_v1|False/fail|fail/unknown|fail/fail|3|已结束|
|A012|1887|tracking_wait_v26|False/fail|fail/unknown|fail/fail|1|已结束|
|A013|1888|surface_domain_v1|False/fail|pass/pass|pass/fail|3|已结束|
|A014|1888|verified_cycle_v1|False/fail|pass/pass|pass/fail|2|已结束|
|A015|1889|verified_cycle_v1|False/fail|pass/pass|pass/pass|1|已结束|
|A016|1889|surface_domain_v1|False/fail|pass/pass|pass/pass|1|已结束|
|A017|1890|distal_preshape_v8r|False/fail|pass/pass|pass/fail|1|已结束|
|A018|1890|consensus_surface_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A019|1891|consensus_surface_v1|False/fail|pass/pass|pass/fail|2|已结束|
|A020|1891|distal_preshape_v8r|False/fail|pass/pass|fail/fail|3|已结束|
|A021|1892|distal_preshape_v8r|False/fail|pass/pass|pass/fail|3|已结束|
|A022|1892|support_source_v1|True/pass|pass/pass|pass/fail|4|已结束|
|A023|1893|support_source_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A024|1893|distal_preshape_v8r|False/fail|pass/pass|pass/fail|3|已结束|
|A025|1894|distal_preshape_v8r|False/fail|pass/pass|pass/fail|3|已结束|
|A026|1894|support_source_v1|True/unknown|pass/pass|pass/fail|3|已结束|
|A027|1895|support_source_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A028|1895|distal_preshape_v8r|False/fail|pass/pass|pass/pass|1|已结束|
|A029|1896|distal_preshape_v8r|False/fail|fail/unknown|pass/pass|0|已结束|
|A030|1896|support_source_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A031|1897|consensus_surface_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A032|1897|joint_interior_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A033|1898|joint_interior_v1|False/fail|pass/pass|fail/fail|1|已结束|
|A034|1898|consensus_surface_v1|False/fail|fail/unknown|pass/pass|0|已结束|
|A055|1919|consensus_surface_v1|False/fail|pass/pass|pass/pass|1|已结束|
|A056|1919|static_support_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A057|1920|static_support_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A058|1920|consensus_surface_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A035|1899|support_source_v1|False/fail|fail/unknown|pass/pass|0|已结束|
|A036|1900|support_source_v1|True/unknown|pass/pass|fail/fail|3|已结束|
|A037|1901|support_source_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A038|1902|support_source_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A039|1903|support_source_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A040|1904|support_source_v1|False/fail|pass/pass|fail/fail|1|已结束|
|A041|1905|support_source_v1|False/fail|pass/pass|pass/fail|0|已结束|
|A042|1906|support_source_v1|False/unknown|pass/pass|pass/fail|3|截断1108拍，上游故障|
|A043|1907|support_source_v1|False/fail|fail/unknown|pass/pass|0|已结束|
|A044|1908|support_source_v1|False/fail|pass/pass|pass/fail|3|已结束|
|A045|1909|support_source_v1|False/fail|fail/unknown|pass/pass|0|已结束|
|A046|1910|support_source_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A047|1911|support_source_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A048|1912|support_source_v1|False/fail|pass/pass|pass/fail|3|已结束|
|A049|1913|support_source_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A050|1914|support_source_v1|False/fail|pass/pass|pass/fail|2|已结束|
|A051|1915|support_source_v1|False/fail|pass/pass|pass/fail|3|已结束|
|A052|1916|support_source_v1|False/fail|pass/pass|pass/fail|3|已结束|
|A053|1917|support_source_v1|False/fail|fail/unknown|pass/pass|0|已结束|
|A054|1918|support_source_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A059|1921|consensus_surface_v1|False/fail|unknown/unknown|pass/pass|1|已结束|
|A060|1921|preparation_exit_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A061|1922|preparation_exit_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A062|1922|consensus_surface_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A063|1923|consensus_surface_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A064|1923|phase_reference_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A065|1924|phase_reference_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A066|1924|consensus_surface_v1|False/fail|pass/pass|pass/fail|1|已结束|
|A067|1925|support_source_v1|False/fail|pass/pass|pass/fail|3|已结束|
|A068|1925|golf_overlay_ablation_v1|False/fail|pass/pass|pass/fail|3|已结束|
|A069|1926|golf_overlay_ablation_v1|False/fail|pass/pass|pass/fail|0|已结束|
|A070|1926|support_source_v1|False/fail|pass/pass|pass/fail|3|已结束|

A003/A004同版A/A在第18拍指令、第19拍实测已超过0.03rad；首400拍最大实测差0.7844rad。容差不放宽，后续新布局配对须另核前缀，失配只作布局比较。

S003的1884：A末态按序稳定确认3球、B末态按序稳定确认1球；20Hz最大关节超限从1.94364rad降到0.026997rad。1885两边均末态按序稳定确认1球，B通过Jfull。两布局没有证明四球净收益。B仍有合规失败，且安全保持、未触发和抓取失败不能计成功。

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

source_contract_v1修复来源连续性和闭合目标版本。实际Capture重建C125父指令误差<1e−7rad：545拍拒111.249mm来源跳变并改令0.006514rad；565拍拒20拍旧中心闭合，改令0.06rad。S004四局已完成，父法末态按序稳定级数[1,1]、候选按序稳定级数[1,3]；闭合入口0次到达。480拍出现来源拒绝，但不能把未进入闭合或前缀失配后的交付差记成修复收益，也不能以高尔夫个案解释足球。

verified_cycle_v1处理新发现的上游退出错误：手升高不等于球已被拿起。对全量匹配控制器，发现92次、61布局在目标未升高且手已远离时停止视觉修正。候选以当前多视角目标随掌稳定升高/入箱证据退出；A007同输入实际控制层471拍改令0.006551rad。S005新布局1888/1889已完成，父法末态按序稳定级数[3,1]、候选按序稳定级数[2,1]，原生严格均0/2，无净交付改善；不继续微调退出阈值。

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
|`runs/lab/studies/attempt27/results.jsonl`|`8b3e71683405a7295aef6b3dd2ae479882ebbbaa0f40c973a0a6ccd3b37f55d4`|
|`runs/lab/studies/attempt27/initial_checks.json`|`8c1791bcdd5f54f8755eac4ce88d02ee553ad818a89773f152bd2eb912862be5`|
|`runs/lab/studies/attempt27/C035_alignment_joints.json`|`8d9ac6285106918b75e7d8237128e8b68dddaf2ff2bb3a6eab785717ce65e00c`|
|`runs/lab/studies/attempt27/C035_C036_first_fork.json`|`2fa46995372467a470c0959ce7b8597bf2c87a4ab63e2a879e575d2c3ccbddf5`|
|`runs/lab/studies/attempt27/C035_cross_geometry.json`|`fe1696b688edc5393b44ef7b5c108b8adf20d668d2a72c9114e7adf76532fa48`|
|`runs/lab/studies/attempt27/C035_box_bottom_corners.json`|`96735ed34c9d37223e517aca057db55668ba8f0c19b97a9bd414ae2016c37db8`|
|`runs/lab/studies/attempt27/unverified_cycle_exit_full_scan.json`|`e0d8bbd7da741655d18c2d3a83f9bf1a5f87753a46b112f18fea3cd9faba4915`|
|`runs/lab/studies/attempt27/real_counterexample_selection_test.json`|`040b61fbbfb3d80e422804426ed82a615a926f6ff1ee84d21f3a9869997f2bf3`|

## 新增反例与下一步

独立支持面筛查先否定了单模型8mm误差带：另一组20布局60帧中55帧获准，1帧误差8.965mm。随后让左右刚性臂各自配准，要求两者与整体估计一致；另20个reach27历史布局60帧中49帧获准，最大误差7.172mm，未据此宣称最坏情况保证。consensus_surface_v1采用8mm经验误差加2mm净空，在C035第412拍、C006第448拍实际改令，S006已完成，父法末态按序稳定级数[1,3]、候选按序稳定级数[1,2]，无净交付改善。

未先看录像的1887布局复查发现：邻近网球的被动接近会污染足球操作中的尝试计次。已按同手更近物体、实测物体变化、抬升相对运动和已交付状态分出被动接近与交付后相互作用。C035足球交付前保留四段独立进入；中间两段偏左手作用，不能追认有意预定位。首球、高尔夫和网球各一段捕获的筛查计数稳定；完整首试率仍待逐类多视角确认。

同一盲复查还验证了通用无进展告警：A012第139拍起物体不动，238拍形成100拍证据，原控制一直descend到956拍。不同当前视觉来源交替驱动相反的下降目标。合法支持面检查能区分低于桌面允许球心的三角化来源与当前腕部来源；support_source_v1局部实际Policy在100/238拍分别改令0.000356/0.003722rad。父命令重建误差0.000021/0.000092rad，JPEG重放限制单列；从开局的A012 JPEG回放未到原descend，不能藏掉这个不可比结果。S007五个新布局配对已完成：父法按序稳定级数[3,3,3,1,0]、候选按序稳定级数[4,1,3,1,1]，两组末态按序稳定级数均合计10；此和不是物理箱内球数，无净增益；候选5/5通过Q1∩M与J400，S009据此锁同版20新布局。

ACT原网络块已实际复算：预测长度30拍，正权重0.2偏好旧预测，稳态加权年龄24.558拍，最新10拍合计权重1.588%。五个新运行的原聚合重建误差均小于8.34e−8rad。reach27已实跑过反转权重，不能把它重新命名为新方法再跑；当前没有重复该实验。

修复了研究机制的两个真实遗漏：以run单独作键会合并同run的不同布局，现改用run与layout，恢复615条旧记录；收割后的完整批次之前没有写入资格证据账，现已回填并接入自动收割。仅改数字阈值或名称不清除同一机制的失败，回归已覆盖这两项。完整无进展扫描覆盖所有可用旧记录；活动记录含新局另列。

C035箱运动期间由ACT及既有保护控制，未找到显式移箱目标。原箱位的离线名义运输搜索有解，但起点使用真实后段持球状态，不能证明完整无移箱闭环可达。原始视频、三段标注片和新对照/失败影片集中于本机 `runs/lab/studies/attempt27/review.html`，不上传。

## 当前执行结算

S008完整结果：父法按序稳定级数[1,0]、手指内部余量候选按序稳定级数[1,1]，两对前缀在80/81拍、3/5拍已超0.03rad，均早于干预。不能把布局差归因于手指修正。候选两局Jfull均失败；60Hz峰1.282694和0.007011rad。A033早于干预的145拍越界保留，A034原observe未退出，合规保持不能记任务成功。

A032手指余量405拍首次改令，A033403拍首次改令；两局均未交付第二球。A032762拍的大异常发生在支持面模型已过期时，S010因此针对模型有效性，而非再次修改手指余量阈值。

S010固定支持面模型与S009首球资格已按单worker顺序完成。S010保留“初始模型可能错误”和“还未取得模型”两类失败；固定桌面先验不等于精确标定。下面表格来自完整结果账，故障、未知和未触发保留。

|批次|方法|已结束/分配|末态按序稳定级数|原生且严格|Q1∩M|J400通过|Jfull通过|
|---|---|---:|---|---:|---:|---:|---:|
|S001|distal_preshape_v8r|2/2|[0, None]|0|0|0|0|
|S002|distal_preshape_v8r|2/2|[0, 0]|0|0|1|1|
|S003|distal_preshape_v8r|2/2|[3, 1]|0|2|2|0|
|S003|surface_domain_v1|2/2|[1, 1]|0|2|2|1|
|S004|tracking_wait_v26|2/2|[1, 1]|0|1|1|0|
|S004|source_contract_v1|2/2|[1, 3]|0|1|1|0|
|S005|surface_domain_v1|2/2|[3, 1]|0|2|2|1|
|S005|verified_cycle_v1|2/2|[2, 1]|0|2|2|1|
|S006|distal_preshape_v8r|2/2|[1, 3]|0|2|1|0|
|S006|consensus_surface_v1|2/2|[1, 2]|0|2|2|0|
|S007|distal_preshape_v8r|5/5|[3, 3, 3, 1, 0]|0|4|5|2|
|S007|support_source_v1|5/5|[4, 1, 3, 1, 1]|1|5|5|0|
|S008|consensus_surface_v1|2/2|[1, 0]|0|1|2|1|
|S008|joint_interior_v1|2/2|[1, 1]|0|2|1|0|
|S009|support_source_v1|20/20|[0, 3, 1, 1, 1, 1, 0, 3, 0, 3, 0, 1, 1, 3, 1, 2, 3, 3, 0, 1]|0|16|18|4|
|S010|consensus_surface_v1|2/2|[1, 1]|0|2|2|1|
|S010|static_support_v1|2/2|[1, 1]|0|2|2|0|
|S011|consensus_surface_v1|2/2|[1, 1]|0|1|2|1|
|S011|preparation_exit_v1|2/2|[1, 1]|0|2|2|0|
|S012|consensus_surface_v1|2/2|[1, 1]|0|2|2|0|
|S012|phase_reference_v1|2/2|[1, 1]|0|2|2|0|
|S013|support_source_v1|2/2|[3, 3]|0|2|2|0|
|S013|golf_overlay_ablation_v1|2/2|[3, 0]|0|2|2|0|

S007的A022原生及严格四球通过，但Jfull失败，局部来源重放没有指令分叉；不能归因来源筛选。A026原生成功但严格未知；另有真实同状态来源改令，仍不补齐末态稳定证据或前缀可比性。

初始重新建轨候选已实现并通过针对性检查，实际RPC10拍与未加日志版本完全一致。实际Policy回放两条停滞历史产生首条不同命令，正常A033120拍A/B无分叉；JPEG父重建最大差0.063523rad，不能宣称重放完整复现原局。随后13条实测问题筛查仅3条接受，其中1条偏离目标152.143mm，故未分配实跑。

284条历史物理子段账仍为待多视角确认的计次区间；不能据字段齐全宣布首试成功率。局部原始记录、视频和浏览器点击播放回执仅在本机保留。

S010已完整收齐：父法按序稳定级数[1,1]、候选按序稳定级数[1,1]，候选固定模型过期分支0/2；不能归因持久化收益。候选60Hz峰0.001693与0.151878rad，均Jfull失败。正常模型下的既有支持面修正不算新分支触发。

S011 preparation_exit_v1只取消实测无进展的手指预形，通过原0.06rad释放和几何检查把远端目标交回既有ACT；新布局四卡已完成，原参考[1,1]、候选按序稳定级数[1,1]；候选连续观测窗口最长仅16/25拍，未达到冻结的100拍条件。同状态重建误差均<3e-8rad、无新分支改令，两对前缀在19/21拍和136/137拍已失配。不能宣称闭环收益。

S009锁定20局全部完成：Q1∩M两块[8, 8]，数量门槛通过；J400 18/20、失败['A036', 'A040']，因此未获得含关节合规的首球资格。Jfull 4/20；原生1/20，原生且严格0/20，严格未知['A036', 'A042']。

原62卡队列结束后没有自动追加实验；恢复检查后另登记S012四卡。当前待收割/执行卡数：0。原起时与14:53:08截止不变。

A041在276拍已严格交付首球，649拍和702拍又退出；箱体507拍已出现运动。不能把Q1∩M当作最终保留交付。A061在1002/1003拍出现实测名义网格交叠，命令姿态未交叠；未触发的准备退出分支不能解释该异常。

本机结算依据：`runs/lab/studies/attempt27/S009_completed_assessment.json` SHA256 `130dce9efe30086979ea53566ae66a1234fe3a43a2d5caecc735231bdce2f398`；`runs/lab/studies/attempt27/S011_completed_review.json` SHA256 `e368ce38f8b0c5d367585c37c8c2feafc04d61c5c102208762092b08a6529c84`。

369份现有几何审计中，4例命令端点未交叠、实测却交叠；通用发现器现已把该事件纳入chosen之前的问题生成。另有缺几何审计的历史记录，不能称全量连续物理认证。三例在实际交叠前存在混合臂/手相位反例而同步路径仍通过，另一例未找到该前兆。

S012新方法phase_reference_v1保留原硬保护，以14个有限混合相位检查最终提案；有反例才依次检验有界单臂、双臂或全部关节制动，当前支持面净空不降低。A061同输入1001拍改令0.025305rad，独立1882历史630拍改令0.049381rad；正常四球A022回放无分叉。有限相位不是连续安全保证，分叉后的父轨迹不是候选轨迹。新布局1923/1924正常Full四卡按A/B、B/A执行，实际结果见完整分母表。

首球原始立体凸起检测没有晋级：22布局132帧中112次返回，26次误差超过50mm，最大1998.620mm；该误差只作离线标签，不进入控制。不能用三帧一致或有高度证明目标身份。

A041的右手在480–500拍已进入箱内/贴箱壁，510拍可见倾斜，560拍显著翻转；660–740拍可见首球在箱外。原高尔夫侧向手写修正在405–422拍有实改令，449拍已因手的运动退出这一周期，未验证持球；之后箱体运动主要随ACT及既有保护发生，尚无显式移箱目标证据。不能把早先的错误球心、空手抬起和后续翻箱混为同一个决定。

恢复后的55项回归通过；phase候选实际RPC首10拍有/无记录完全相同、ACT额外调用0。A056剩余告警页已完成本机多视角抽查，仍不据稀疏图像宣布完整首试率。

S012已收齐：父法按序稳定级数[1,1]、候选按序稳定级数[1,1]；两候选实际新分支改令0，790帧逐层重建误差均为0；四局Jfull均失败。不能把未触发的保护写成收益。

S013回退到更早且更常发生的决定：原20局中11局有实际高尔夫侧向修正，6局在实改令时所选点与目标XY相差超过50mm（运动与年龄仍混杂，不直接判身份错误）。新方法直接取消这层可选修正，仍按原次数观察，保留ACT、远端预形、原限位、限速、跟随和几何保护。它是消融实验，不是一个新的可靠身份检测器；准确的修正也可能被取消。

同一合法输入、实际生产golf Policy及Preshape重放：A041405拍最终改令0.01215887rad，A037405拍0.01280344rad，父指令重建误差均0；A022完整四球轨迹无分叉。新布局1925/1926按A/B、B/A正常Full登记A067–A070，结果见上表。尚未据此宣称净交付获益。

机器人遮挡筛查最初混用了双目焦距与顶视焦距，错误结果和计划已单独封存；修正后800个原始候选中735个误差>50mm，遮挡过滤拒275个，但该窗口内没有≤15mm的正例，不能证明保留了可用观测。未晋级、无仿真分配。

## 本轮最终结算（替代先前进行中状态）

70项登记已结清，预留83300拍，训练0；其中67项正常执行，A042在1108拍上游fatal episode错误后截断，A001启动故障，A002执行前取消；不能称70局完整物理执行。A026/A036原生早停但严格未知，A042截断严格未知，均保留在各自分母。

末态按序稳定级数是按任务顺序、末窗稳定条件确认的前缀，既不是物理箱内球数，也不是首试成功率。A069该值为0，但最后记录帧乒乓球和足球仍在箱内；乒乓球1181拍速度0.0802075043m/s超过原0.05m/s阈值，交付后未发生几何出箱。足球1176拍入箱，但1180–1181拍未静止。原生和严格评分均未改动。

S012：参考/候选的末态按序稳定级数均[1,1]，各原生且严格0/2，四局Jfull全部失败。候选实际新改令0/2；两对指令/实测首分叉140/141、142/143拍，早于干预，只能作布局比较。

S013：参考末态按序稳定级数[3,3]、候选[3,0]；各原生且严格0/2，四局Q1∩M和J400通过、Jfull全部失败。A068无消融实改令，A069有30拍真实改令，首次416拍右臂六关节改变，最大差为肘关节−0.01189947rad，候选边界重建误差0。两对指令/实测首分叉41/42、138/139拍，早于干预，不能把终局差归因消融；未证明净收益，不满足预注册扩展条件。

S012四局60Hz最大超限依次为A063 0.677683、A064 1.162170、A065 0.190107、A066 0.659300rad；S013依次为A067 1.897283、A068 1.712794、A069 1.088034、A070 1.342554rad。逐关节部位、时长、实测和指令仍在本机各卡safety_execution_review及原60Hz审计，不以峰值替代全过程。

新增离线修复：反馈偏差按实际修改的XY统计，旧三维指标和错误遮挡焦距记录保留并另写修订；原始资格与原生/严格判据不变。末态稳定缺口和纯竖直/偏航运动加入自动问题发现。A001–A004已补回活动证据，总覆盖685登记；箱运动当前缓存678条、7条未知。最初681条扫描新增/提前129例；刷新685条后的99次变化还包含重新收割后的旧事件，不能相加作独立新增问题数。

复现最后对照归因：`.envs/policy/bin/python -m b2d.lab.attempt27.golf_ablation_actual A069`；终态复核：`.envs/policy/bin/python -m b2d.lab.attempt27.terminal_state_audit A069`；媒体点击：`.envs/policy/bin/python -m b2d.lab.attempt27.browser_media_check`；全量回归：`.envs/policy/bin/python -m unittest discover -s tests/research/attempt27 -v`。恢复只读原authorization、FINAL_RECEIPT与RECOVERY，禁止重置起时或据旧队列重跑。

A064/A065多视角告警及未报警窗口已抽查；A067/A069新片可播放，但本次没有补称逐窗人工审阅。A069已用于末态指标修复，不能作该修复的盲验证。统计曝光时间戳、接触力和未记录的旧控制层仍未知。

|本机依据|SHA256|
|---|---|
|`runs/lab/studies/attempt27/S012_closed_receipt.json`|`c0e668898ff9c02997607d60ec6e24260097089ab143099207b6423ae115475c`|
|`runs/lab/studies/attempt27/S013_completed_receipt.json`|`be7941f8a102d57715e9d51711507b3ad91c66fc79670a38e788c924c7860fec`|
|`runs/lab/studies/attempt27/final_execution_accounting.json`|`6d4bbec25d1ce8fe6366276650ac86a6057e8785339abc944d27add70b5de851`|
|`runs/lab/studies/attempt27/terminal_retention_gap_scan.json`|`effa48e2ae66c561d88cfefcb1c0f06157cb4751f5df55bfc0efcde5e85bc7b5`|
|`runs/lab/studies/attempt27/optional_feedback_metric_correction.json`|`e7196cd76d726ef93564b506657d1e4b8e3535911d1cd8118fc6b15ce06ddb58`|
|`runs/lab/studies/attempt27/browser_media_playback_receipt.json`|`c08d6f1443c3e132f01edbf287589cfd020155361b360160746406334cf128c9`|
|`runs/lab/studies/attempt27/final_regressions.log`|`c5d46eb3e15e5622a4d8189c768051e9b740ce42439d6b7f79def10f30b1dd1c`|
