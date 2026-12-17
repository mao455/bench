# skill27 重要文档与代码发布索引

**首球未通过准入，第二球未开始，四球目标未完成。** 非训练180/180次、90个独立布局；三轮首球考核分别为7/10、7/10、8/10+6/10，前两轮各有第二批10局未执行。训练0/60000，停止时墙钟约5.02/8小时；未启动整局validation。文档保留失败、未知和配对限制。

按用户“重要的md文件和代码文件上传github”的要求，沿用[domain27发布先例](../../domain27/published/README.md)，发布重要Markdown的静态副本。以下代码已公开，本次仅增加报告副本、索引及相应文档版本锁。没有启动仿真或改写本机研究记录。

## 先读结论与证据

|文档|内容|
|---|---|
|[最终报告](FINAL_REPORT.md)|原始分母、首球考核、动作变化、收益与损失、未知和停止原因|
|[方法树](METHOD_TREE.md)|停止时的假设、控制权、反例与证据ID；保留原渲染，不将旧节点active状态解读为执行授权|
|[全版本报告](REPORT.md)|各固定版本布局数、尝试数、G360与Q1|
|[事前预测复核](PREDICTION_REVIEW.md)|明确复核40/111张卡、39张可二值判定、22/39满足；不是全研究准确率|
|[停止状态与后续方向](NEXT.md)|尝试额度耗尽，未完成的方法与需新授权的后续工作|
|[停止时面板](NOW.md)|历史状态快照；资源和进程读数不代表现在|
|[原研究恢复入口](../START_HERE.md)|在保留原环境和本机证据的机器上核查状态|
|[操作规则](../PLAYBOOK.md)|输入权限、评分、准入、预算与工具规则|
|[控制器说明](../CONTROLLERS.md)|独立首球控制的实现与适用限制|
|[domain27最终报告](../../domain27/published/FINAL_REPORT.md)|上一轮已停止研究的公开历史证据|

## 已公开代码

|入口|用途|
|---|---|
|[全部skill27候选](../../../../research/work/skill27/B/rep1/)|保留成功、失败及探索分支；代码存在不等于实测有效|
|[v41抓取支撑修补](../../../../research/work/skill27/B/rep1/lower_support_v41/policy.py)|独立腕、手指及交接控制；Q03为8/10+6/10，未通过准入|
|[v44运输目标重建](../../../../research/work/skill27/B/rep1/transport_position_v44/policy.py)|单个旧开发布局1702由未知变为Q1通过；新布局与能力保留未测|
|[研究工具](../../../../b2d/lab/skill27/)|运行、登记适配、评分、方法树、考核与恢复|
|[回归测试](../../../../tests/research/skill27/)|策略加载、评分、准入、预算及恢复约束|
|[配置与版本锁](../../../../configs/research/skill27/)|静态配置与独立工具文件哈希|
|[动作执行路径](../../../ACTION_PATH.md)|策略命令进入官方仿真的路径|
|[来源说明](../../SOURCES.md)|既有知识与代码来源|

源码在发布这些副本之前已同步到 `2b613ce71d3900d4a0e98b1f73bb8fc6f3c8ceff`。本次工具锁从 `skill27-v0.17` 独立派生 `skill27-v0.18-docs-publication`，父锁SHA256为 `06e50a09533f1d4d73e5c08ca6aa4adee710aaa41062685505078db605b455ad`；原锁字节归档于本机 `runs/lab/studies/skill27/tool_versions/`。原有25项受锁文件哈希不变，仅新增本目录7份Markdown，未改变策略或运行配置。

## 来源完整性与公开范围

下列SHA256针对本机原始文件字节。发布副本添加发布说明、修正Markdown链接、将未公开证据改为明确的本机路径，并改用相对仓库的状态核查说明；最终报告的同步段注明后续发布。表格数据、阴性结论与未知项保持原样。方法树没有重新生成。面板加上停止时快照标记。

|本机来源（仓库根目录相对路径）|SHA256|
|---|---|
|`runs/lab/studies/skill27/FINAL_REPORT.md`|`3688d0c5442b03076a8d585a139934f5fd6a34aacbbca73c0964ced2a8286c0f`|
|`runs/lab/studies/skill27/METHOD_TREE.md`|`234e8b94ae0539c93defcc6649b998dc72cada28ad092f731b8327ecabf8b540`|
|`runs/lab/studies/skill27/REPORT.md`|`111b597d2081dab44621ebe57f665f139b8c6b61a615e35faf873cc3ffaf957b`|
|`runs/lab/studies/skill27/PREDICTION_REVIEW.md`|`d01f8a679975e19efdbbbb10995aad418fa95e5bc0bf657a2ed2efdca75d99dd`|
|`runs/lab/studies/skill27/NEXT.md`|`6d64f1e00e617b8bc0ed965ff7da1f622375b925f9d5f40ebe0b976e1868d76a`|
|`runs/lab/studies/skill27/NOW.md`|`aa351b7b9233bd2d282c57ae364af13b6921cead1a4a76981928b588644ac693`|

原始JSON/CSV/JSONL、实验卡全集、日志、机器环境、数据、权重、视频与图像留本机。正文标为“仅本机”的路径不是GitHub下载链接。克隆仓库不足以复核全部物理结论；原执行证据仍需实验机。Q1使用保守名义几何代理，不是接触力测量；没有整局成功、sim-to-real或工作流优越性结论。

## 停止研究的只读核查

恢复口令为“继续 skill27”。先读 `docs/research/skill27/START_HERE.md` 和本机 `runs/lab/studies/skill27/NOW.md`，按原登记器核对已耗尽的额度。下列命令只核查状态，不重开旧研究或重置计数：

```bash
# 在保留原环境与记录的 bench 仓库根目录执行
source scripts/activate.sh
python -m b2d.lab.skill27 status
```

[GitHub同步规范](../../GITHUB_SYNC.md)继续适用于源码与静态配置；本目录是本次用户特别要求的Markdown发布副本，未改变原始实验的本地保留规则。
