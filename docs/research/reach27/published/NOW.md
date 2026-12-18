> 静态公开副本，发布于 2026-12-18。原始执行证据留在实验机；仅本机路径不是 GitHub 下载链接。研究已停止，历史“当前/待执行”措辞不代表后台仍在运行。最终结论以[最终报告](FINAL_REPORT.md)为准。

# 停止时面板快照

01 目标 第一球可靠脱手留箱、几何复核，随后同局四球
02 版本 research/work/reach27/B/rep1/held_reference_v38；原Q1与工程M分开
03 成绩 已准入measured_handoff_v22：原Q1=4/5、8/10、9/10；Q1且M=4/5、8/10、9/10；新前缀候选须单独准入；整局最多4/4球，原生2/99；最近Q1=1/1，M=1/1，Q1且M=1/1
04 首故障 ball_2_not_delivered
05 成功反例 旧Q1成功不自动满足M；原绕臂录像局号未确认
06 已排除 旧q/RPC逐帧一致；URDF/USD独立FK差<0.001mm；原成功相交非映射误报
07 回溯 trial_lift freezes one estimated palm-local sphere point; joint waypoint completion then sends unchanged commands despite persistent measured sphere-goal error
08 下批 停止；最后两对均未到达v38参考更新分叉；剩余授权小于最近最短完整配对的纯运行墙钟，尚需更早抓持/观测的控制实现、回归和独立审计。便宜离线替代已检查但未形成可部署的区分性干预，不能用无信息复测填满时限
09 资源 余0.06h；PID[]；预分配159次；磁盘568.4GB
10 证据 experiments.jsonl / results.jsonl / geometry/；卡R111
11 执行 python -m b2d.lab.reach27 status

资源余量和 PID 为停止时读数，不代表当前状态；继续沿用原授权起时。
