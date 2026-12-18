# choice27：四球控制方法与适用条件

本研究从新授权开始，旧 reach27 只读。固定 12 小时起时与截止在本机 `runs/lab/studies/choice27/authorization.json`，恢复不重置；单仿真 worker，每局上限 1800 秒。正常任务27、Full、1190决策拍、60/20Hz、K=1。

恢复命令：`source scripts/activate.sh`，随后 `python -m b2d.lab.choice27 resume`。`status`、`next` 只读；`select <JSON>`、`register <JSON>`、`run <card>`、`harvest <card>` 走原 reserve、快照、全局worker锁及官方RPC。原始证据留本机，源码和最终公开报告按仓库同步规范发布。

首批冻结父法是 v31 的逐文件一致副本，仅作异常诊断对照。v22首球29局中24局Q1且M通过；这不认证全部关节。原R089全局成功同时有2.336244rad实测指关节越界，不能作为合格部署示范。新方法从首400拍后接管ACT的右手接近，前瞻记录后再发第一条不同动作。

当前事实以本机追加式 `selections.jsonl`、`experiments.jsonl`、`results.jsonl` 为准。未执行的替代收益未知，不把离线动作分歧计为物理成功。本轮已停止；[当前结果](published/PROGRESS_REPORT.md)、[逐卡结果](published/EXPERIMENTS.md)、[方法树](published/METHOD_TREE.md)、[定义域](published/DOMAIN_REPORT.md)、[当前恢复状态](NOW.md)。[最终报告](published/FINAL_REPORT.md)与[按分区的最终计数](published/FINAL_COUNTS.md)已经封存。
