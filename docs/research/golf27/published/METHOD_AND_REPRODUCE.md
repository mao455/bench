# golf27 当前复现与历史恢复

当晚仿真授权已到有效截止；不延长旧时钟、不改卡号重新计额。当前只刷新状态：

```bash
.envs/policy/bin/python -m b2d.lab.golf27.current_v3 --publish
```

执行/登记入口为 `python -m b2d.lab.golf27.auto`，实现集中在 auto_v3；auto_v2保留兼容转发。当前状态实现为 current_v3，来源为本机账本，公开页不包含授权原文或机器信息。v17是本次基础设施迁移锁，没有任何卡使用它重新登记。已分配卡继续指向旧锁和快照，旧框架的全部隔离执行迁移尚未完成。不要将v17覆盖进旧卡。

离线回归：`.envs/policy/bin/python -m unittest discover -s tests/research/golf27 -v`。本次另通过reach27的151项和choice27的48项回归。恢复和删项清单见[目录与历史恢复](../README.md)，阶段结论见[报告](FINAL_REPORT.md)。

旧H001起步、ACT对齐窗口及历史命令保留在[固定提交](https://github.com/mao455/bench/blob/b09e3cffcdd81e0b7227f20107058079a346922d/docs/research/golf27/published/METHOD_AND_REPRODUCE.md)，不再构成默认待办或新授权。历史成绩不得因本次源码整理而改变。
