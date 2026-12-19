# golf27 当前进展

审计截止：2026-12-19T23:56:26.903670+08:00

仿真有效截止：2026-12-19T23:55:00+08:00；剩余 0 秒；单局上限 900 秒。

分配 44/96 局，52360/114240 拍；已评分 44；完整物理审计 42；未知 2。

合规二球 0/42；原生且严格四球 1/44；其中 Jfull 交集 0。未完成物理审计不计作失败轨迹或成功。

当前历史方法：mesh_cartesian_v2；设计：randomized_fresh_layouts_fixed_orientation_approach。

下一动作：仅离线审计、恢复核验与收尾；本次窗口不再启动仿真。

当前可执行命令：`.envs/policy/bin/python -m b2d.lab.golf27.current_v3 --publish`

首球保留、合规到达、实际接管、有效闭合、拿稳的联合分母尚未统一重算；不以事件日志代替实际动作归属。

当前控制器尚未通过 ACT 手指隔离验收；本次整理没有新训练或新仿真，不构成候选晋级。

[阶段性结算](FINAL_REPORT.md) · [方法树](METHOD_TREE.md) · [复现与恢复](METHOD_AND_REPRODUCE.md) · [目录及退役索引](../README.md)

本机权威页为 runs/lab/studies/golf27/CURRENT.md；原始轨迹、运行日志和授权记录只在实验机。
