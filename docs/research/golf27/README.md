# golf27 入口与历史恢复

2026-12-20 独立任务使用新的本机收据与六小时时钟。2026-12-19 的 44 项、截止、结算和快照不变。新任务不会续旧授权，也不把旧午夜截止套入新 ID。

本轮已结算 G045–G068：24/24 局、28,560/28,560 预占策略拍，剩余可运行额度为零。21 条完整轨迹、3 条终局未知；3 次真实闭合均空抬，合规二球与严格四球均未成功。详见 [结算](published/FINAL_REPORT.md)。

现行控制入口是 `research/work/golf27/B/rep1/mesh_cartesian_v2/controller.py`，直接调用独立首球控制器；不加载 ACT。首球视觉保留及实测张手通过后进入二球观察、路线、闭合和视觉试抬。双手指令没有父策略整向量回退，参数 `grasp_index` 在同一个包中选择几何方案。三、四球衔接尚未完成，不宣称已解决 Full。

本机收尾：`B2D_GOLF27_AUTHORIZATION_ID=independent-20261220 .envs/policy/bin/python -m b2d.lab.golf27.current_v3 --publish`。此命令只刷新状态，不启动实验。全部卡已收割，没有待派发卡；本轮不能再登记或启动仿真。state、auto_state、stop_policy、auto_v3 和 worker 使用同一收据和截止，继承全局布局占用与 worker 租约。训练为零。

公开进展只从 [AUTO_CURRENT](published/AUTO_CURRENT.md) 阅读；本轮机器权威页位于 `runs/lab/studies/golf27/sessions/independent-20261220/CURRENT.md`。每个能力保留一条活跃实现，变体用参数，失败分支及时退役。

第一批移除 27 个未被独立入口引用的 Python 模块及 6 个未读取的资源，共 33 文件、1,337 行，包括旧 ACT 继承链、action_goal_prior、整向量回退和无条件 preload 覆盖。逐文件与 G044 原快照逐字节比对后删除；路径、SHA256、卡号、快照及行数在本机 `runs/lab/studies/golf27/sessions/independent-20261220/retired_sources.json`。源码可从 [1cd16d1 原包](https://github.com/mao455/bench/tree/1cd16d16c7122b6fa2860738ebc2bc989b3a6117/research/work/golf27/B/rep1/mesh_cartesian_v2) 或 G044 原不可变快照恢复到隔离目录。旧 packaging_followup 属于原版本历史生成器，需在对应快照中运行，不能针对当前独立控制包重放。

独立执行锁以原 execution-auto-v16 的 SHA 为父来源，列出执行、服务、审计的递归导入集合和逐项预期改动；候选与资源另由生产快照完整冻结。旧锁没有改写。完整生产 RPC 加载与动作测试通过后才登记新卡。

G045–G068 均使用 execution-independent-v1。收尾的 execution-independent-v2 以 v1 原文 SHA 为父，只更新 current_v3 的额度耗尽、未知分母与终局汇总；已逐项拒绝其他漂移并验证。旧锁原文另存本机 framework_versions，v2 未用于任何新卡，不增加授权或额度。

近处接触路线在 mesh_arm_route 中唯一维护：先选合规接触分支，再连接预形、接近、试抬及交付；cartesian_route 只负责相机观察位。route_original 与未被现行入口读取的 golf_vision、support_sphere、wrist_edges 已退役，可从 G050/G053 原不可变快照恢复；逐文件 SHA 与原因在同一本机会话目录的 retired_route_source.json、retired_observers.json。合计退役 37 文件 / 1,597 行；新卡不依赖这些历史文件。更大范围的历史包、旧探针与兼容执行器尚未迁移，不列为当前生产入口。

以下为此前完成的历史退役，结论不作本轮新证据。

|退役路径|原提交|文件数|内容集合 SHA256|当前入口与原因|
|---|---|---:|---|---|
|`research/work/choice27/B/rep1/shape_identity_v18`|[b09e3cf](https://github.com/mao455/bench/blob/b09e3cffcdd81e0b7227f20107058079a346922d/research/work/choice27/B/rep1/shape_identity_v18)|56|`b216a7807435bde8bcdfb6fcb6523598ff2b953117a49bbcff33f91d12a78314`|无生产替代；未登记的旧探索包，重复基础代码，无当前受跟踪代码/锁消费者。历史本机探针需先恢复。|
|`research/work/reach27/B/rep1/capture_servo_v9`|[b09e3cf](https://github.com/mao455/bench/blob/b09e3cffcdd81e0b7227f20107058079a346922d/research/work/reach27/B/rep1/capture_servo_v9)|25|`00b88a6d994dea8de9e74d4789ed493b7e95682c0654272c721a5bdc5e36d33d`|无生产替代；未登记的旧探索包，重复基础代码，无当前受跟踪代码/锁消费者。历史本机探针需先恢复。|
|`research/work/reach27/B/rep1/orange_families_v23`|[b09e3cf](https://github.com/mao455/bench/blob/b09e3cffcdd81e0b7227f20107058079a346922d/research/work/reach27/B/rep1/orange_families_v23)|29|`6edffd1c1cf1baae3a62b922fb9f3d27c182c6393d80b2eab922eade4042e459`|无生产替代；未登记的旧探索包，重复基础代码，无当前受跟踪代码/锁消费者。历史本机探针需先恢复。|
|`research/work/reach27/B/rep1/scale_identity_v24`|[b09e3cf](https://github.com/mao455/bench/blob/b09e3cffcdd81e0b7227f20107058079a346922d/research/work/reach27/B/rep1/scale_identity_v24)|29|`281afa2a3f2e517348732e0e9101b8eb273684b16e1fcd8fecc7658dfa83890d`|无生产替代；未登记的旧探索包，重复基础代码，无当前受跟踪代码/锁消费者。历史本机探针需先恢复。|

上述四包没有关联实验卡或候选快照。删除前逐文件比对 Git 字节、SHA256，在 runs 下隔离恢复，并通过生产相同的 YAML 权限检查、entry 导入和 Policy() 构造；没有加载 ACT 或启动仿真。此项没有覆盖完整动作 I/O 等价验证。逐文件清单只在本机 refactor_20261219/retirement.json。

恢复到新建的仓库外临时目录，保留原路径：

```bash
restore_dir=/tmp/bench-history-recovery
mkdir -p "$restore_dir"
git archive b09e3cffcdd81e0b7227f20107058079a346922d research/work/choice27/B/rep1/shape_identity_v18 research/work/reach27/B/rep1/capture_servo_v9 research/work/reach27/B/rep1/orange_families_v23 research/work/reach27/B/rep1/scale_identity_v24 | tar -x -C "$restore_dir"
```

已逐文件验证 G001、G041、G044 原快照，ID 分别为 `efa03b17d32170e85b590150862e18c9355eed126fad32aff3c8d1f8d3f4a6ef`、`066ae60763de114b56ddcf66f983d904318391d2e11a6f9617e96ab9050caa33`、`dc9919e93dc4ba2faea97ffc5ae2cb615cb4ea4db3f1409382128289e56c3584`。G041 原缺 candidate.yaml 的部署失败必须保留；校验通过不等于其部署可成功。

[阶段性结算](published/FINAL_REPORT.md) · [方法树](published/METHOD_TREE.md) · [复现](published/METHOD_AND_REPRODUCE.md)。
