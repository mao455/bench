# golf27 当前进展

账本范围：`grasp-20261220-085820`。本页只读汇总，旧命令与状态不构成新运行权限。

审计截止：2026-12-20T12:20:19.138957+00:00

当前框架：`lab-v2-maintained-source`。

范围内分配 14；已结算 14；完整物理记录 10；终局未知 4。

预占 14/24 局、16660/28560 策略拍。账面余量不等于可执行余量，还须满足分区、截止与全部保护。

原始有效截止：2026-12-20T14:58:20+00:00。不因刷新状态延长。

研究已停止：paired布局1601–1999共399个全部占用；现役替代入口不能保持本轮参数、共用额度和900秒上限；无合规可派发下一批。没有自动安排下一轮。

终局类别：{"interrupted_without_terminal": 4, "task_failure": 10}。审计文件状态另行保留，不把部署失败、运行中断和任务失败混为一类。

|口径|通过|已知失败|未知|有效分母|
|---|---:|---:|---:|---:|
|compliant_second|0|10|4|10|
|first_ball_terminal_retained|5|5|4|10|
|formal_60Hz|10|0|4|10|
|native|0|10|4|10|
|strict|0|10|4|10|
|Jfull|10|0|4|10|
|native_strict|0|10|4|10|
|native_strict_Jfull|0|10|4|10|
|native_strict_Jfull_J60|0|10|4|10|

状态只读命令：`python -m b2d.lab.golf27 current --session grasp-20261220-085820`

最近封存研究建议：`{'action': 'resolve_unknown_offline', 'missing_evidence': ['complete stage/command/response coverage', 'comparable prefix and successor evidence', 'observable per-run failure or verified gain'], 'return_to': None}`；保留原结算，建议本身不派发任务。当前判断见方法树。

阶段到达、实测闭合与拿稳以 [已完成实验结算](FINAL_REPORT.md) 的分母为准；取景不算抓取接管。

[方法树](METHOD_TREE.md) · [现役入口与历史恢复](../README.md)

原始证据仅本机：`runs/lab/studies/golf27/sessions/grasp-20261220-085820`；正式容差 1e-4 rad，二球确认包含第 3c−1 物理步。
