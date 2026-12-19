# golf27 当前复现与历史恢复

12 月 20 日独立任务 24 局额度已用满，所有卡已收割，不能再启动仿真。当前只刷新这一本机账本：

```bash
B2D_GOLF27_AUTHORIZATION_ID=independent-20261220 .envs/policy/bin/python -m b2d.lab.golf27.current_v3 --publish
```

执行/登记入口为 `python -m b2d.lab.golf27.auto`，实现集中在 auto_v3；auto_v2 保留兼容转发。状态实现为 current_v3；显式会话 ID 选择独立收据、截止与账本，无 ID 的旧 12 月 19 日任务仍已停止。`auto resume` 只供有权限且有未完成卡时使用，本轮没有待派发卡。公开页由账本生成，不含授权原文。新卡使用带父版本来源的 execution-independent-v1；旧卡继续指向其原锁与快照，不重新登记。v17 是 12 月 19 日历史迁移锁，不覆盖进旧卡。

本轮完成后，状态页修复只改变 current_v3 的哈希；后继清单 execution-independent-v2 已按 v1 SHA 和这一项预期差异验证，v1 原文同时保存在本机 framework_versions。v2 没有分配卡或重开时钟；旧卡仍从原快照核对。

交付回归：`.envs/policy/bin/python -m pytest -q tests/research/golf27`，165 项通过。其中真实 RGB/q 反例需要本机保留数据，缺数据时明确跳过。当前候选测试隔离同名历史模块；服务测试验证一次实际调用与保护后动作来源。正确使用仓库环境，系统 Python 缺少依赖。控制包通过生产快照导入、构造与真实 TCP/RPC 冒烟后才用于实验；这些离线检查不是物理成功。12 月 19 日的 337 项不是本轮新增结果。恢复和删项清单见[目录与历史恢复](../README.md)，阶段结论见[报告](FINAL_REPORT.md)。

下列证据仅在本机 `runs/lab/studies/golf27/sessions/independent-20261220/` 保留；哈希对应此次公开结论。最后一次离线生产加载快照为 `189efd0554f25ee676a76e9fe9b31264cb2de08846350a4d3dc7e9ff576bdbca`，源模块和服务模块均来自该快照，TCP 两次合法 K=1 分派通过，未加载 ACT 权重，未启动仿真。之后只更新结算文档和后继状态清单，控制与执行源码不变。

|证据文件|SHA256|
|---|---|
|stage_summary_final.json|`fda542d06bb56486273ac7fc0165f137839b161ce72ec1ca98f604b39f530f9f`|
|G068_physics.json|`c5b0a06c48c3de1a4b18c3184b7d515823b62b78d0cd60f70393ad3ac4a593c2`|
|control_validation.json|`e4ce5c7f11d7a09ebece405fd5cc802d39d83961d272d9201348f3ee7e6b324f`|
|size_final.json|`7de8ae11f3e379c6f97f1bbed2bfb707ab6c348d7d2c8a9fee12b7fe78e83917`|

旧H001起步、ACT对齐窗口及历史命令保留在[固定提交](https://github.com/mao455/bench/blob/b09e3cffcdd81e0b7227f20107058079a346922d/docs/research/golf27/published/METHOD_AND_REPRODUCE.md)，不再构成默认待办或新授权。历史成绩不得因本次源码整理而改变。
