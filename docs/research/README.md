# bench 研究框架

唯一研究协议为 configs/research/protocol.yaml，protocol.lock.json 验证内容哈希；其中保存本轮用户要求的完整来源。旧基础设施文档仍描述 2026-12-14 的交付，本轮允许受限 RL。上游、旧 Python、旧测试和旧结果均保持原样。

```bash
source scripts/activate.sh
python -m b2d.lab doctor
python -m b2d.lab tools --json
python -m b2d.lab spec --task 27
python -m b2d.lab study init --name first27 --task 27 --profile pilot
python -m b2d.lab study plan --name first27
python -m b2d.lab study run --name first27
python -m b2d.lab status --name first27
python -m b2d.lab report --name first27
python -m b2d.lab gc --dry-run
```

同名 study 续接已登记阶段，不覆盖。失败尝试用 `resume --run-id ID --dry-run` 核对后重跑，新 ID 关联原尝试。独立 RL 入口为 `rl train`、`rl resume --checkpoint PATH`、`rl eval --checkpoint PATH`、`rl export --checkpoint PATH`。本轮为 27 单 worker；12/34 只生成计划。

根目录 research/work/<study>/<condition>/<rep>/ 保存候选；candidate.yaml 指定 entry、input_fields、依赖、权重、训练来源、父版本、输出约束。运行从包含未提交文件的内容寻址快照加载，并验证实际模块路径与哈希。框架运行与内容寻址快照不依赖 Git 提交或推送。源码发布另按用户 2026-12-16 的长期要求执行：每轮最终回复前同步 GitHub，具体见 [GitHub 同步规范](GITHUB_SYNC.md)。原始协议中的不推送约束保留为历史记录，由这项后续授权覆盖源码发布部分；实验约束与结果保留规则不变。

结果在 runs/lab/studies/<name>/REPORT.md、episodes.csv、report.json、video_index.json。完整日志和原始录像保持在 manifest 指向的唯一目录。旧 runs 只引用不复制。

新增任务须用户新协议版本、任务配置、独立审计器和计划测试；不能仅加编号绕过三任务范围。新增候选不需要修改公共工具。详见 INTERFACES.md、DESIGN.md、SOURCES.md。

## 本轮可复核状态

研究代码的行为与数值测试合计 33 项，旧 16 项测试与官方 RPC 回环另行保留。实际训练链使用已有 .envs/policy 的 Torch，无需新增环境。默认小试训练 128 拍、恢复训练 128 拍、冻结评估 64 拍，总计 320/1024；均为真实原生 REMOTE 采样。

原版 ACT 是带官方预训练先验的 P0。可编辑候选示例在 research/work/first27/B/rep1/act_adapter_v1；act_recency_control_v1 仅改变时间聚合参数，明确属于调参对照，不是 P1 或新成功域。候选需先做同输入等价/差异检查，再闭环比较。

补充实验可登记在 study 的 continuation.json：每项包含 label 与共享 run 函数参数，study run 自动跳过已经记录的阶段。算法选择放实验卡与候选中，公共工具不向自由调试组投递本轮解法。

`run --samples PATH --protocol configs/research/protocol.yaml --dry-run` 核对明确样本清单；单 worker 同次支持连续索引，多段清单拆为有各自 manifest 的运行。None/Equi/Inv 必须给 `--channel` 与 `--anchor-dir`；现有每题两条 anchor 不足官方50布局，只能登记派生开发样本，不能用换 seed 假造新 None 布局。

`--stress PATH` 接显式注册的单因素配置，限候选组；支持图像延迟1/2拍、转动关节每局固定均匀偏差0.002/0.005rad，移动关节保持不变。应用配置和具体偏差在评测侧保存。名义标定扰动接口尚未接到具体感知候选，报告 unavailable。
