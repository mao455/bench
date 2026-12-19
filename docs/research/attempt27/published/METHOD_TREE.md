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
|S013|unverified_visual_correction|reject below-support source before integrating descent goal；apply or cancel the optional planar golf correction, preserving the existing observation computation|support_source_v1, golf_overlay_ablation_v1|4/4|

每次chosen前保存实测事件、候选问题、最强替代、分歧预测、完整顺序和证据哈希。新名字或数字阈值不能清空同一机制的失败。未知收益不虚构分数。

S008由A018物理步1218的反例选择：首次轻微越界时名义指面距桌145mm、任务球至少102mm、箱AABB104mm。此前目标贴近下限；没有接触力证明。该反例使单靠支持面解释不足，选择同臂控制下的手指目标内部余量。

S010由通用保护失效扫描选择：原守护在模型年龄10→11拍时撤去已接受的抬高修正。移除/加入实际事件改变下一方法，实际登记并执行固定支持面模型有效性对照。模型未更新的真实年龄保留，初始标定误差及缺模型仍未知。A031636拍、A032786拍真实同输入边界分别改令0.080000/0.020526rad，父重建误差<6e−8rad。

初始停滞扫描还发现未确认的第一帧中心长期限制后续搜索。重新建轨候选在A03416拍和A02936拍真实改令0.04rad，父重建误差0，但全量提名13条记录的离线检测筛查出现152.143mm错误接受。该候选被否定，仿真分配0；三帧一致不能当成身份正确。完整失败代码和测试保留，不以新阈值改名继续。

研究收割归因已修复：评估守护不等于新条件到达，既有支持面改令不等于过期模型干预。原证据账保留，追加修订分别统计条件到达、候选改令和继承改令；S010新分支到达0/2、有效改令0/2，不能以790次检查算到达。

S011准备退出候选由全量实测扫描提名：只有同一1895布局的两条轨迹满足连续100拍观测、远离捕获区且接近无进展。A028539拍、A027544拍同输入真实边界改令0.06rad，父重建误差<3e−8rad；原四球成功A022无分叉。候选保留支持面及原保护，新布局1921/1922四卡已完成：两法末态按序稳定级数均[1,1]，新退出分支0/2、同状态改令0/2。候选两局Jfull失败；不能把继承运动归因于未触发改动。

## 本轮最终结算（替代先前进行中状态）

70项登记已结清，预留83300拍，训练0；其中67项正常执行，A042在1108拍上游fatal episode错误后截断，A001启动故障，A002执行前取消；不能称70局完整物理执行。A026/A036原生早停但严格未知，A042截断严格未知，均保留在各自分母。

末态按序稳定级数是按任务顺序、末窗稳定条件确认的前缀，既不是物理箱内球数，也不是首试成功率。A069该值为0，但最后记录帧乒乓球和足球仍在箱内；乒乓球1181拍速度0.0802075043m/s超过原0.05m/s阈值，交付后未发生几何出箱。足球1176拍入箱，但1180–1181拍未静止。原生和严格评分均未改动。

S012：参考/候选的末态按序稳定级数均[1,1]，各原生且严格0/2，四局Jfull全部失败。候选实际新改令0/2；两对指令/实测首分叉140/141、142/143拍，早于干预，只能作布局比较。

S013：参考末态按序稳定级数[3,3]、候选[3,0]；各原生且严格0/2，四局Q1∩M和J400通过、Jfull全部失败。A068无消融实改令，A069有30拍真实改令，首次416拍右臂六关节改变，最大差为肘关节−0.01189947rad，候选边界重建误差0。两对指令/实测首分叉41/42、138/139拍，早于干预，不能把终局差归因消融；未证明净收益，不满足预注册扩展条件。

S012四局60Hz最大超限依次为A063 0.677683、A064 1.162170、A065 0.190107、A066 0.659300rad；S013依次为A067 1.897283、A068 1.712794、A069 1.088034、A070 1.342554rad。逐关节部位、时长、实测和指令仍在本机各卡safety_execution_review及原60Hz审计，不以峰值替代全过程。
