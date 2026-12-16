# solve27 单会话发现性实验

用户于 2026-12-16 授权 `solve27-v2`，仅对同名研究替代旧 pilot 的交付目标、开发预算和停止条件。原 `research-v1` 协议、`lab-v1.2-github-sync` 框架锁、上游、旧工程及历史结果均保持不变。

```bash
source scripts/activate.sh
python -m b2d.lab.solve27 status
python -m b2d.lab.solve27 run --name solve27 --task 27 --policy act --split p0 --start-episode EP --episodes 1
python -m b2d.lab.solve27 run --name solve27 --task 27 --policy candidate --candidate research/work/solve27/B/rep1/VERSION --split probe --start-episode EP --episodes 1 --steps PREFIX
```

`EP` 必须来自登记器中相应分区的合法未占用布局；同一研究的同局配对允许不同策略版本。正式区和留出区禁止执行。整局省略 `--steps`，使用原生 Full 的1190次决策与正常早停。候选缺目录报错，不能回退成保持策略。第一次开跑前读取 `runs/lab/studies/solve27/NEXT.md`、`state.json` 与登记器，避免重复启动已有进程。

新入口为旧 runner 的版本化副本，差异记录于 `configs/research/solve27/runner.patch`。复用原命令生成、输入与动作校验、快照、登记器、进程隔离和单 worker 锁；只调整本轮授权预算、状态和离线审计。时间从首次工作起计6小时，最多96个非训练尝试，包含短探测、失败、重试；保留最后16次用于一次冻结后的8个新布局配对。训练线最多60000决策，包含训练评估，不续练旧关节预形奖励。运行单次1800秒上限，原磁盘规则继续有效。

候选位于 `research/work/solve27/B/rep1/`，每个目录是独立可快照版本。初始命令继承合法运行时目标，所有关节按名称输出绝对目标。探索中的包络控制、受阻卸载和视觉滑移反馈均是待验证实现，不代表成功率或已验证定义域。原版 ACT 始终为 P0。候选中的机器人模型仅用于名义 FK；物体状态和审计文件仅由独立评测进程读取。

离线复算用 `python -B b2d/lab/solve27/triage27.py UPSTREAM EPISODE.hdf5`，直接调用锁定上游谓词，按记录的 xyzw 解释姿态。每球独立检查连续10个20Hz采样点，区分起点与确认时刻。严格通过同时要求原生成功、严格首次有序及末10点留箱。短截、缺尾或同时首次稳定导致无法判定时记 unknown，不补帧。`diagnostics` 生成关节、球心与名义 FK 时间线；受控搬运判据明确是代理，不替代接触证据或原生成绩。

运行、预测、反馈、录像、修正审计、预算及研究报告都留在本地 `runs/lab/`。候选只消费合法 RGB、实测关节、指令与本局自身历史。失败记录不删除，先验和离线真值使用登记；不进行独立付费会话、真机或 LLM 能力改善声明。源码发布继续遵循 [GitHub 同步规范](GITHUB_SYNC.md)。
