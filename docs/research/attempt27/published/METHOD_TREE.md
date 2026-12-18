# attempt27 方法树：实测问题改变实验

|批次|选定问题|最早可改决定|方法|已收齐|
|---|---|---|---|---|
|S001|joint_compliance|ACT proposal to checked actual arm and hand command|distal_preshape_v8r|2/2|
|S002|joint_compliance|ACT proposal to checked actual arm and hand command|distal_preshape_v8r|2/2|
|S003|joint_compliance|ACT proposal to checked actual arm and hand command；final issued reference checked against current stereo support margin|distal_preshape_v8r, surface_domain_v1|4/4|
|S004|inconsistent_target_version|accepted observation source and close admission；reject inconsistent source switch and bind target to fresh observation version|tracking_wait_v26, source_contract_v1|4/4|
|S005|unverified_cycle_exit|final issued reference checked against current stereo support margin；observed-object completion replaces hand-height cycle completion|surface_domain_v1, verified_cycle_v1|4/4|
|S006|joint_compliance|final command support-clearance reference；final support clearance using agreement of two independently registered rigid arms|distal_preshape_v8r, consensus_surface_v1|4/4|
|S007|no_object_progress|observation source acceptance before target integration；reject below-support source before integrating descent goal|distal_preshape_v8r, support_source_v1|10/10|
|S008|joint_compliance|final support clearance using agreement of two independently registered rigid arms；admit final finger setpoint only with interior joint reserve and parent path/support checks|consensus_surface_v1, joint_interior_v1|0/4|
|S009|no_object_progress|reject below-support source before integrating descent goal|support_source_v1|0/20|

每次chosen前保存实测事件、候选问题、最强替代、分歧预测、完整样本顺序和证据哈希。未知收益不虚构分数。新名字或数字阈值不能清空同一机制的失败。

S008的新证据来自A018物理步1218：首次轻微越界发生时名义手指与桌面145mm、任务球至少102mm、箱AABB104mm分离。目标此前贴近下限；没有原生接触力，其他扰动仍未知。该反例使“只改支持面”不足，选择同臂控制下的手指内部目标余量对照。移除/加入实际反例会改变下一实验；A018和A019同输入真实最终边界均在400拍改令。S008保留S006没有净交付收益、接触异常及下游失败，不因此获得默认资格。

S007首个四球成功A022在同输入JPEG前缀回放没有改令；同状态抽样也为零。来源筛选发生不等于动作变化，不能据该成功归因控制收益。A012的局部改令仍是真实离线证据，闭环覆盖继续单列。
