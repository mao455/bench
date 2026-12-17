# domain27 研究文档与代码发布索引

按用户“重要的md文件和代码文件上传github”的要求，发布原本仅留本机的重要Markdown副本。策略、研究工具、回归测试与静态配置已随提交`b37c8f3d9f08a4ba46fa1f133614d9102ace8177`公开；本次新增文档索引和报告副本，未改动实验代码或冻结记录。

研究已停止：51次非训练尝试，一次冻结验证为8个新布局×3个固定方法，三者均为0/8原生且严格整局成功。未识别可部署的互补成功域，未完成满足共同历史容差的完整双侧因果证据链。失败、能力损失和未知项均保留。

## 重要文档

|文档|内容与阅读顺序|
|---|---|
|[最终报告](FINAL_REPORT.md)|先读：控制变化、反例、收益与损失、冻结验证和未测范围|
|[方法树](METHOD_TREE.md)|验证前冻结的假设、控制权与停止规则；终局解释以最终报告为准|
|[历史执行路径复盘](HISTORY_REVIEW.md)|ACT、接触修正与独立控制的分工及历史证据|
|[机器分析报告与配对表](REPORT.md)|分层计数、配对表、前缀限制和本机录像索引|
|[停止状态与只读恢复](NEXT.md)|研究已停止，沿用原记录，不重开验证|
|[原研究工具说明](../README.md)|历史工具入口与版本约束；发布范围以后续本索引为准|
|[动作执行路径](../../../ACTION_PATH.md)|策略动作如何进入官方仿真|
|[solve27研究说明](../../SOLVE27.md)|上一研究的背景与方法|
|[资料来源](../../SOURCES.md)|已有知识与代码来源|
|[GitHub同步规范](../../GITHUB_SYNC.md)|仓库常规发布规则；本目录是本次用户特别要求的Markdown发布副本|

## 代码入口

|入口|用途|
|---|---|
|[本轮所有候选](../../../../research/work/domain27/B/rep1/)|包含已停止分支，保留实验演化|
|[最终替代策略 reobserve_B](../../../../research/work/domain27/B/rep1/reobserve_B/policy.py)|失测后根据合法历史退开、张手、重见及回交|
|[固定对照 native_A](../../../../research/work/domain27/B/rep1/native_A/policy.py)|带限位与初拍保持的ACT适配器|
|[研究工具](../../../../b2d/lab/domain27/)|登记、方法树、选样、运行、审计、冻结和报告|
|[回归测试](../../../../tests/research/domain27/)|预算、前缀、准入和冻结约束|
|[静态配置与工具锁](../../../../configs/research/domain27/)|本轮运行配置及版本锁|
|[通用策略入口](../../../../b2d/policies/custom.py)|基础策略接口；本轮候选位于上方独立目录|

## 副本来源与本机证据

原始文件位于`runs/lab/studies/domain27/`。本目录仅新增发布副本，保留原文实验数据与结论；调整了发布说明、跨文件链接、机器绝对路径和恢复命令。方法树仍来自原`method_tree.json`的冻结渲染，未在发布时重新生成或改写假设状态。下列SHA256针对本机原始文件字节，不是经排版调整后的发布文件。

|本机来源（仓库根目录相对路径）|SHA256|
|---|---|
|`runs/lab/studies/domain27/FINAL_REPORT.md`|`d66988008e351338dba1472081b76fda75f3d3e55f021ef4d0e1d4e855b74196`|
|`runs/lab/studies/domain27/METHOD_TREE.md`|`44017ad80f40441fdcd2f2a0e1d5dd1a60cfe1006e70139659a50c40ad244d10`|
|`runs/lab/studies/domain27/HISTORY_REVIEW.md`|`82deebf58c85717b3c9dfc1691e03820b086c41463e7edcfe25c683d68b4f8de`|
|`runs/lab/studies/domain27/REPORT.md`|`10f6ab9c6b61287d31e025f8e06caf4d75b3acdd2eb44cbb42146611afb7ca23`|
|`runs/lab/studies/domain27/NEXT.md`|`3956e6a05b444b4003dca248f9fc1f053bc02190009256343d04ca1cb92da730`|

文中“仅本机”路径指向未发布的原始JSON/CSV/JSONL、实验快照或视频；GitHub副本不包含这些文件。完整原执行证据仍在实验机，克隆仓库本身不足以复核所有实验数值。代码与文档公开不改变这一证据范围。

原研究冻结锁、协议、候选源码和本机证据未修改，也未启动新仿真。只读复核命令须在保留原环境、权重和记录的实验机仓库根目录执行：

```bash
source scripts/activate.sh
python -m b2d.lab.domain27 status
python -c "from b2d.lab.domain27.freeze import verify; print(verify()['episodes'])"
python -c "from b2d.lab.domain27.state import verify_tools; print(verify_tools())"
```
