# golf27 当前进展

本轮为离线重构；新增分配、仿真、训练均为零。旧授权不构成新运行权限。

审计截止：2026-12-20T06:20:00.112987+00:00

当前框架：`lab-v2-maintained-source`；本轮可用新增额度为 0。

历史分配 24；已结算 24；完整物理记录 21；终局未知 3。

终局类别：{"interrupted_without_terminal": 3, "task_failure": 21}。审计文件状态另行保留，不把部署失败、运行中断和任务失败混为一类。

|口径|通过|已知失败|未知|有效分母|
|---|---:|---:|---:|---:|
|compliant_second|0|21|3|21|
|first_ball_terminal_retained|18|3|3|21|
|formal_60Hz|19|2|3|21|
|native|0|21|3|21|
|strict|0|21|3|21|
|Jfull|19|2|3|21|
|native_strict|0|21|3|21|
|native_strict_Jfull|0|21|3|21|
|native_strict_Jfull_J60|0|21|3|21|

原已完成实验阶段分母（保留原口径，非本轮物理成绩）：

- 原口径抓取实动：3/21。
- 原口径实测闭合：3/21。
- 可见拿稳：0/21。

状态只读命令：`python -m b2d.lab.golf27 current --session independent-20261220`

最近封存研究建议：`{'action': 'replace_nominal_contact_objective_with_measured_support_feedback', 'local_discrimination_action': 'replace_nominal_contact_objective_with_measured_support_feedback', 'mechanistic_comparability': 'layout-level outcome; causal same-state contrast unavailable'}`；保留原结算，建议本身不派发任务。当前离线判断见方法树。

阶段到达、实测闭合与拿稳以 [已完成实验结算](FINAL_REPORT.md) 的分母为准；取景不算抓取接管。

[方法树](METHOD_TREE.md) · [现役入口与历史恢复](../README.md)

原始证据仅本机：`runs/lab/studies/golf27/sessions/independent-20261220`；正式容差 1e-4 rad，二球确认包含第 3c−1 物理步。
