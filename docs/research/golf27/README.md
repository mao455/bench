# golf27 入口与历史恢复

当前公开进展只从 [AUTO_CURRENT](published/AUTO_CURRENT.md) 阅读；本机以原子生成的 runs/lab/studies/golf27/CURRENT.md 为准。2026-12-19 晚间已停止新仿真，既有授权不续时、不叠加新额度。

只刷新状态和公开摘要：` .envs/policy/bin/python -m b2d.lab.golf27.current_v3 --publish `。串行生产 CLI 为 `python -m b2d.lab.golf27.auto`，兼容入口 auto_v2 委托同一 auto_v3；状态生产实现为 current_v3。历史 H001 的 current.py 仍保留读取兼容，尚未完成全框架迁移。

优先原地修复；每个能力保留一个活跃实现，变体用参数；删除必须先证明可恢复，失败实现及时退出默认路径。ACT 若使用只能给具名双臂建议，手指与闭合时机独立决定；当前旧策略尚未达到这项验收。

本次未将 mesh_cartesian_v2 晋级为合规候选。完整依赖闭包、旧卡隔离执行与 ACT 解耦仍待完成，禁止把新 execution-auto-v17 套写到已分配旧卡。旧协议、使用过的执行锁、轨迹、权重和快照均保留。

|退役路径|原提交|文件数|内容集合 SHA256|当前入口与原因|
|---|---|---:|---|---|
|`research/work/choice27/B/rep1/shape_identity_v18`|[b09e3cf](https://github.com/mao455/bench/blob/b09e3cffcdd81e0b7227f20107058079a346922d/research/work/choice27/B/rep1/shape_identity_v18)|56|`b216a7807435bde8bcdfb6fcb6523598ff2b953117a49bbcff33f91d12a78314`|无生产替代；未登记的旧探索包，重复基础代码，无当前受跟踪代码/锁消费者。历史本机探针需先恢复。|
|`research/work/reach27/B/rep1/capture_servo_v9`|[b09e3cf](https://github.com/mao455/bench/blob/b09e3cffcdd81e0b7227f20107058079a346922d/research/work/reach27/B/rep1/capture_servo_v9)|25|`00b88a6d994dea8de9e74d4789ed493b7e95682c0654272c721a5bdc5e36d33d`|无生产替代；未登记的旧探索包，重复基础代码，无当前受跟踪代码/锁消费者。历史本机探针需先恢复。|
|`research/work/reach27/B/rep1/orange_families_v23`|[b09e3cf](https://github.com/mao455/bench/blob/b09e3cffcdd81e0b7227f20107058079a346922d/research/work/reach27/B/rep1/orange_families_v23)|29|`6edffd1c1cf1baae3a62b922fb9f3d27c182c6393d80b2eab922eade4042e459`|无生产替代；未登记的旧探索包，重复基础代码，无当前受跟踪代码/锁消费者。历史本机探针需先恢复。|
|`research/work/reach27/B/rep1/scale_identity_v24`|[b09e3cf](https://github.com/mao455/bench/blob/b09e3cffcdd81e0b7227f20107058079a346922d/research/work/reach27/B/rep1/scale_identity_v24)|29|`281afa2a3f2e517348732e0e9101b8eb273684b16e1fcd8fecc7658dfa83890d`|无生产替代；未登记的旧探索包，重复基础代码，无当前受跟踪代码/锁消费者。历史本机探针需先恢复。|

上述四包没有关联实验卡或候选快照。删除前逐文件比对 Git 字节、SHA256，在 runs 下隔离恢复，并通过生产相同的 YAML 权限检查、entry 导入和 Policy() 构造；没有加载 ACT 或启动仿真。此项没有覆盖完整动作 I/O 等价验证。逐文件清单只在本机 refactor_20261219/retirement.json。

恢复到新建的仓库外临时目录，保留原路径：

```bash
restore_dir=/tmp/bench-history-recovery
mkdir -p "$restore_dir"
git archive b09e3cffcdd81e0b7227f20107058079a346922d research/work/choice27/B/rep1/shape_identity_v18 research/work/reach27/B/rep1/capture_servo_v9 research/work/reach27/B/rep1/orange_families_v23 research/work/reach27/B/rep1/scale_identity_v24 | tar -x -C "$restore_dir"
```

已逐文件验证 G001、G041、G044 原快照，ID 分别为 `efa03b17d32170e85b590150862e18c9355eed126fad32aff3c8d1f8d3f4a6ef`、`066ae60763de114b56ddcf66f983d904318391d2e11a6f9617e96ab9050caa33`、`dc9919e93dc4ba2faea97ffc5ae2cb615cb4ea4db3f1409382128289e56c3584`。G041 原缺 candidate.yaml 的部署失败必须保留；校验通过不等于其部署可成功。

[阶段性结算](published/FINAL_REPORT.md) · [方法树](published/METHOD_TREE.md) · [复现](published/METHOD_AND_REPRODUCE.md)。
