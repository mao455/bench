# 公共接口

`Obs`：五路 uint8 RGB、实测 q、指令；无 seed、卡号、真值、接触或评价信号。`JointLayout` 按运行时名字映射双臂双手；输出为绝对目标 float32[1,D]，SI 米/弧度。20 Hz 决策对应三个 60 Hz 物理步，K=1。

`core.candidate_spec(path, parameters)` 校验候选清单、输入权限和具名参数；`grasp_index` 仅接受现有范围内整数，拒绝布尔、未知项和越界值。`core.snapshot(candidate, parameters)` 生成一次不可变执行输入；其写入 registry 的功能仅用于另行授权登记，本轮测试限临时根。`verify_snapshot` 校验内容与绑定，旧 schema 仅允许读取。`service.load_candidate` 是生产 YAML、导入、构造和配置边界；服务还校验公共模块实际位置。

`state.register_plan` 绑定证据、机制、参数、布局与授权，幂等恢复部分登记。`runner.execute` 核验卡/批次/快照、当前授权、全局 worker 租约、环境和磁盘，再使用公共 `run_plan(service_module=...)`。`auto.resume` 只执行已有工作；无参数只帮助。`current.update` 默认只读，`publish=True` 只更新公开页。`review.harvest` 单独结算，图表不是结算前提；旧封存结果不重写。

`controller.recover` 只在接触前、有新视觉证据和剩余时间时重规划另一取景路线；失败后清除旧进度。无安全目标则明确终止；不会回到 ACT。遮挡、失效标定、陈旧箱位先判未知；过期承载见证不授权运输，实测共动后滑脱撤销资格。有限搜索失败只说明当前搜索未找到路线。

`segment_analysis.segment_telemetry` 使用同关节、同方向、同阶段的有限实动窗口，换向/换阶段/新干预截断归属。连续三个物理步大于 0.03 rad 是实动口径，不是持物证明。`review.review_records` 逐局记录最早可证失效；`decisions.decide` 保留未知、可比收益、单方案反证和跨批回溯。任何建议都不调用执行器。

公共 RL 保留 GAE、终止/截断、检查点和导出接口；抓取训练尚无已验证的 A/B/S 奖励或新授权。本轮无任何训练。通用任务 12、34 和正式 P0 的公共接口保持独立。
