# 研究控制流程修复及历史判决差异

不改attempt27/choice27/reach27原账。新判决由原cards/results/evidence和同一逐局物理记录自动生成；旧23项方法/批次判决全文封存在新派生回执中。每批按输入哈希只写一次，可重复执行相同重算，不允许覆盖不同证据。

旧到达并不构成新判别；旧预测缺少可执行、事前登记的不同结果映射时记unknown。相似布局前缀不一致时不得从末态数值差推断交接改善。这里不伪造匹配前缀，因此多项新结论为待离线补证据，而非“继续调参”。原始实验次序不改写。

|批次/方法|旧new_discrimination|新判别|旧预填首故障|实际首故障分布|新的研究动作|
|---|---|---|---|---|
|S001/distal_preshape_v8r|False|None|commanded motion causes measured finger limit excursion|{'unknown': 2}|resolve_unknown_offline|
|S002/distal_preshape_v8r|False|None|commanded motion causes measured finger limit excursion|{'unknown': 1, 'joint_violation/first_ball': 1}|resolve_unknown_offline|
|S003/distal_preshape_v8r|False|None|commanded motion causes measured finger limit excursion|{'joint_violation/golf': 2}|resolve_unknown_offline|
|S003/surface_domain_v1|True|None|commanded motion causes measured finger limit excursion|{'joint_violation/golf': 2}|resolve_unknown_offline|
|S004/tracking_wait_v26|False|None|fresh sources conflict or stale center reused at arrival|{'joint_violation/golf': 1, 'joint_violation/first_ball': 1}|resolve_unknown_offline|
|S004/source_contract_v1|True|None|fresh sources conflict or stale center reused at arrival|{'joint_violation/golf': 1, 'joint_violation/first_ball': 1}|resolve_unknown_offline|
|S005/surface_domain_v1|True|None|commanded motion causes measured finger limit excursion|{'joint_violation/golf': 1, 'unknown': 1}|resolve_unknown_offline|
|S005/verified_cycle_v1|True|None|observer disabled when hand rises but ball remains supported|{'joint_violation/golf': 1, 'unknown': 1}|resolve_unknown_offline|
|S006/distal_preshape_v8r|False|None|estimated table support and final finger surface are inconsistent|{'joint_violation/golf': 1, 'joint_violation/first_ball': 1}|resolve_unknown_offline|
|S006/consensus_surface_v1|True|None|estimated table support and final finger surface are inconsistent|{'joint_violation/golf': 2}|resolve_unknown_offline|
|S007/distal_preshape_v8r|False|None|alternating current visual sources move descent goal without measured object progress|{'joint_violation/golf': 4, 'unknown': 1}|resolve_unknown_offline|
|S007/support_source_v1|True|None|alternating current visual sources move descent goal without measured object progress|{'joint_violation/golf': 5}|resolve_unknown_offline|
|S008/consensus_surface_v1|True|None|estimated table support and final finger surface are inconsistent|{'joint_violation/golf': 1, 'unknown': 1}|resolve_unknown_offline|
|S008/joint_interior_v1|True|None|near-stop command lacks physical tracking reserve even when nominal task contacts are far|{'joint_violation/golf': 1, 'joint_violation/first_ball': 1}|resolve_unknown_offline|
|S009/support_source_v1|True|None|alternating current visual sources move descent goal without measured object progress|{'unknown': 4, 'joint_violation/first_ball': 2, 'joint_violation/golf': 14}|resolve_unknown_offline|
|S010/consensus_surface_v1|True|None|estimated table support and final finger surface are inconsistent|{'unknown': 1, 'joint_violation/golf': 1}|resolve_unknown_offline|
|S010/static_support_v1|False|None|model age expiration reintroduces a known downward target below the retained support model|{'joint_violation/golf': 2}|resolve_unknown_offline|
|S011/consensus_surface_v1|True|None|estimated table support and final finger surface are inconsistent|{'unknown': 1, 'joint_violation/golf': 1}|resolve_unknown_offline|
|S011/preparation_exit_v1|False|None|imposed distal posture persists without approach or parent closure excursion|{'joint_violation/golf': 2}|resolve_unknown_offline|
|S012/consensus_surface_v1|True|None|estimated table support and final finger surface are inconsistent|{'joint_violation/golf': 2}|resolve_unknown_offline|
|S012/phase_reference_v1|False|None|synchronized measured-to-command path is clear but independent arm-hand phases can intersect|{'joint_violation/golf': 2}|resolve_unknown_offline|
|S013/support_source_v1|True|None|alternating current visual sources move descent goal without measured object progress|{'joint_violation/golf': 2}|resolve_unknown_offline|
|S013/golf_overlay_ablation_v1|True|None|uncertified plane-conditioned sphere centers modify a checked ACT reference far from the intended object|{'joint_violation/golf': 2}|resolve_unknown_offline|

历史重算不等于历史实际下一卡改变。新研究实际选择H001并执行了生产同输入回放：把“低覆盖的后置取消/相位修补”回退到首次可选预形发令。该选择来自高尔夫首越界事件覆盖35个独立布局，先前首球越界覆盖6个布局；C035/C036合并按run+layout身份，同布局不冒充独立样本。

优先级覆盖新接口核对快照digest、记录ID、原记录digest、具体到达/改令/交付丢失/后继计数。旧字符串或路径列表不能直接通过新接口，不等于其事实必然为假。可核实的低排序探索例外仍允许；未知事件仍可生成新问题。

回归覆盖：两批均到达且真实改令但同首故障/无判别/无交接改善回退；两批未到达回退；反例但成绩未提高仍改变方法；真实交接改善；历史未知；无效/异快照/错计数覆盖引用；同一机制仅改名字/参数不能当放弃条件。
