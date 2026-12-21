# golf27 当前进展

账本范围：`<本轮授权>`。本页只读汇总，旧命令与状态不构成新运行权限。

审计截止：2026-12-21T12:23:05.639920+00:00

当前框架：`lab-v2-maintained-source`。

范围内分配 30；已结算 30；完整物理记录 22；终局未知 8。

预占 30/60 局、35700/71400 策略拍。账面余量不等于可执行余量，还须满足分区、截止与全部保护。

原始有效截止：2026-12-21T12:40:09+00:00。不因刷新状态延长。

研究已停止：最后观测候选回放变差且无已准备的下一项有区分力实验；研究者提前释放，非预算或模型额度耗尽；原时钟不延长。没有自动安排下一轮。

终局类别：{"interrupted_without_terminal": 8, "task_failure": 22}。审计文件状态另行保留，不把部署失败、运行中断和任务失败混为一类。

|口径|通过|已知失败|未知|有效分母|
|---|---:|---:|---:|---:|
|compliant_second|0|22|8|22|
|first_ball_terminal_retained|22|0|8|22|
|formal_60Hz|22|0|8|22|
|native|0|22|8|22|
|strict|0|22|8|22|
|Jfull|22|0|8|22|
|native_strict|0|22|8|22|
|native_strict_Jfull|0|22|8|22|
|native_strict_Jfull_J60|0|22|8|22|

状态只读命令：`python -m b2d.lab.golf27 current --session "$SESSION"`

最近封存研究建议：`{'action': 'resolve_unknown_offline', 'missing_evidence': ['comparable prefix and successor evidence', 'observable per-run failure or verified gain'], 'return_to': None}`；保留原结算，建议本身不派发任务。当前判断见方法树。

阶段到达、实测闭合与拿稳以 [已完成实验结算](FINAL_REPORT.md) 的分母为准；取景不算抓取接管。

[方法树](METHOD_TREE.md) · [现役入口与历史恢复](../README.md)

原始证据仅本机：`runs/lab/studies/golf27/sessions/<本轮授权>`；正式容差 1e-4 rad，二球确认包含第 3c−1 物理步。
