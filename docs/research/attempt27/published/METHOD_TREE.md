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
|S008|joint_compliance|final support clearance using agreement of two independently registered rigid arms；admit final finger setpoint only with interior joint reserve and parent path/support checks|consensus_surface_v1, joint_interior_v1|4/4|
|S009|no_object_progress|reject below-support source before integrating descent goal|support_source_v1|20/20|
|S010|joint_compliance|final support clearance using agreement of two independently registered rigid arms；fixed support model validity at final command boundary|consensus_surface_v1, static_support_v1|4/4|
|S011|no_object_progress|final support clearance using agreement of two independently registered rigid arms；retain imposed distal preparation or return distal target ownership to existing ACT proposal|consensus_surface_v1, preparation_exit_v1|4/4|
|S012|joint_compliance|final support clearance using agreement of two independently registered rigid arms；admit final parent command or choose a bounded arm brake after mixed-phase geometry|consensus_surface_v1, phase_reference_v1|4/4|
|S013|unverified_visual_correction|reject below-support source before integrating descent goal；apply or cancel the optional planar golf correction, preserving the existing observation computation|support_source_v1, golf_overlay_ablation_v1|0/4|

每次chosen前保存实测事件、候选问题、最强替代、分歧预测、完整顺序和证据哈希。新名字或数字阈值不能清空同一机制的失败。未知收益不虚构分数。

S008由A018物理步1218的反例选择：首次轻微越界时名义指面距桌145mm、任务球至少102mm、箱AABB104mm。此前目标贴近下限；没有接触力证明。该反例使单靠支持面解释不足，选择同臂控制下的手指目标内部余量。

S010由通用保护失效扫描选择：原守护在模型年龄10→11拍时撤去已接受的抬高修正。移除/加入实际事件改变下一方法，实际登记并执行固定支持面模型有效性对照。模型未更新的真实年龄保留，初始标定误差及缺模型仍未知。A031636拍、A032786拍真实同输入边界分别改令0.080000/0.020526rad，父重建误差<6e−8rad。

初始停滞扫描还发现未确认的第一帧中心长期限制后续搜索。重新建轨候选在A03416拍和A02936拍真实改令0.04rad，父重建误差0，但全量提名13条记录的离线检测筛查出现152.143mm错误接受。该候选被否定，仿真分配0；三帧一致不能当成身份正确。完整失败代码和测试保留，不以新阈值改名继续。

研究收割归因已修复：评估守护不等于新条件到达，既有支持面改令不等于过期模型干预。原证据账保留，追加修订分别统计条件到达、候选改令和继承改令；S010新分支到达0/2、有效改令0/2，不能以790次检查算到达。

S011准备退出候选由全量实测扫描提名：只有同一1895布局的两条轨迹满足连续100拍观测、远离捕获区且接近无进展。A028539拍、A027544拍同输入真实边界改令0.06rad，父重建误差<3e−8rad；原四球成功A022无分叉。候选保留支持面及原保护，新布局1921/1922四卡已完成：两法均保留[1,1]，新退出分支0/2、同状态改令0/2。候选两局Jfull失败；不能把继承运动归因于未触发改动。
