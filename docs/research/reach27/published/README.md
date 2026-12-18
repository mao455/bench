# reach27 重要报告与核心代码

**首球按预登记Q1且M通过准入；稳定四球未达标。** v22基准4/5、冻结两批8/10和9/10；完整预算99次，原生2次、独立严格1次、严格未知2次。实验已停止，没有后台仿真。

每次研究汇报前同步重要 Markdown、报告和核心代码；原始数据、权重、日志及视频留本机。规则见[根AGENTS](../../../../AGENTS.md)和[同步规范](../../GITHUB_SYNC.md)。

## 重要文档

|文档|内容|
|---|---|
|[最终报告](FINAL_REPORT.md)|真实成绩、全版本分母、代价、反例、未知与停止理由|
|[方法树](METHOD_TREE.md)|当前结论与上游回溯，保留历史预测|
|[早期方法树](METHOD_TREE_HISTORY.md)|v30以前的历史节点和证据来源|
|[实验卡与判决](EXPERIMENTS.md)|115张卡的原预测、改变项、111张实际判决及4张取消|
|[预测复核](PREDICTION_REVIEW.md)|可判110、满足25、反驳85、未知1，机制未到达另列|
|[停止面板](NOW.md)|历史状态快照，资源读数不是现在的余额|
|[几何诊断纠正](GEOMETRY_CORRECTION.md)|保留被撤回的距离解释与独立重算说明|
|[控制器说明](../CONTROLLERS.md)|RGB/q、路径、手指、ACT及后续控制分工|
|[恢复入口](../START_HERE.md)|原授权起时不重置；恢复先核本机记录|

## 已公开核心代码

|入口|用途|
|---|---|
|[研究工具](../../../../b2d/lab/reach27/)|登记、运行、独立审计、恢复与评分|
|[全部候选](../../../../research/work/reach27/B/rep1/)|保留实际比较、失败和未验证分支|
|[首球准入v22](../../../../research/work/reach27/B/rep1/measured_handoff_v22/)|已通过规定首球准入的控制器|
|[首次严格四球成功v31](../../../../research/work/reach27/B/rep1/golf_history_v31/)|单次成功，不能外推稳定四球|
|[最新候选v38](../../../../research/work/reach27/B/rep1/held_reference_v38/)|持球参考更新；真实新布局均未触发|
|[回归测试](../../../../tests/research/reach27/)|已记录151项通过；此次只发布文档|
|[静态配置与工具锁](../../../../configs/research/reach27/)|M定义及父版本哈希|

## 来源与发布边界

发布前源码HEAD：`ac41bd8ee8cb729afb24c04b9eb04479d60789ad`。公开副本调整链接、移除机器绝对路径、为未公开证据标注“仅本机”；原始成绩、未知及阴性结论保留。实验卡为明确字段摘要，原卡和逐帧证据未改写。

|本机来源（仓库相对路径）|SHA256|
|---|---|
|`runs/lab/studies/reach27/FINAL_REPORT.md`|`528ebec5a3bcfe20b05f1b83a973de4976f3bd85d7a3b6e6f1085b6b638bc756`|
|`runs/lab/studies/reach27/METHOD_TREE.md`|`a2fb845ad86ffcbc3fc71c4a8b7a9733816df4845c8dc507e1999ad03503dfab`|
|`runs/lab/studies/reach27/NOW.md`|`3a6d102004afac1d4a573621ddbab3496eef9ba0536325367148b934dfede682`|
|`runs/lab/studies/reach27/golf_support_geometry_correction.md`|`2ed1ea79f64c6e9c29eea8072138ad0868bf9d73195e60797fe26bda9b3f7a37`|
|`runs/lab/studies/reach27/method_tree_history_before_v30.md`|`e7c00543a09fbfaaaed6957614f581d4527bb701808b2df2e9c5754aed68b9f2`|
|`runs/lab/studies/reach27/experiments.jsonl`|`0562da23de6d3fff08bf54263f62e6fd526ab0aa7f0e9fc5a937de71212698e6`|
|`runs/lab/studies/reach27/results.jsonl`|`bfbca784b1c9014751c917eff26930cd2d6f2783244d919dcb1223989482e756`|
|`runs/lab/studies/reach27/dispositions.jsonl`|`117e5582ca90c120761f63d0075a6fc4dee7fc40168abb1d544dc67fa1f53fe7`|
|`runs/lab/studies/reach27/mechanism_reviews.jsonl`|`0ad0cb83cfd50d1b10faa88e66e27cda4a96c06df69943bfd7efe6696ec45ff4`|
|`runs/lab/studies/reach27/held_batch_R108_R111_review.json`|`01852278bc1dda719e86ef85fecb7c7e93cc96e665b778851b75cf065c934ae6`|
|`runs/lab/studies/reach27/review_corrections.jsonl`|`a9580c4f710bcbf00c1431e9836a69d7dd866c76c9a757351c5b001a9bed18d2`|

本目录仅含小体积Markdown报告，不包含JSONL原账、HDF5轨迹、图像、视频、权重或机器环境。公开源码可检查实现；独立复核真实物理结论仍需实验机上的原始记录。M只覆盖锁定的几何及首球撤离，不是关节限位或真机安全认证。
