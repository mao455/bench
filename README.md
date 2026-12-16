# bench：独立双臂灵巧操作实验基础设施

本轮建设环境、选择性资源管理、官方模型推理入口、具名动作桥接、真实空载动作验证和录像验收。完整研究要求保留在 [Codex_Bench2Dex.md](Codex_Bench2Dex.md)，实际交付状态记录在本地 `docs/acceptance_report.zh-CN.txt`（不随公开源码上传）。本轮不训练、不开展 20 回合正式复现。

公开仓库包含 Python 代码、脚本、测试、Markdown 文档、静态任务配置及上游审计补丁。数据集、模型权重、上游 checkout、隔离环境、日志、视频、运行时布局、本机环境快照和生成的验收报告均留在本地。克隆仓库后，需按 [环境说明](docs/ENVIRONMENT.md) 准备环境与所需资源。

原实验项目根目录为 `/home/CNS2025331827/docs/bench`，文中本机路径在其它机器上需替换为实际 checkout。之前的实验、权重、压缩包和运行进程保留。`data/` 保存上游及大文件，`.envs/` 保存隔离环境，`runs/` 保存唯一运行记录；都不进入源码仓库。

```bash
cd /home/CNS2025331827/docs/bench
source scripts/activate.sh
python -m unittest discover -s tests -v
python tests/check_official_rpc.py "$B2D_ROOT/Bench2Dex"
python -m b2d.doctor --output runs/doctor.json
```

用户优先修改 **[b2d/policies/custom.py](b2d/policies/custom.py) 的 `Policy.act(obs)`**。`obs.q` 是实测主动关节位置，`obs.rgb` 是 RGB，`obs.instruction` 是指令。动作必须按本轮运行时名字打包为绝对关节目标 `float32[1,D]`；四组均显式给目标。默认延续原生回位控制器已下发且经过限位验证的初始目标，仅用于测试接口。首帧实测姿态仍保存在 initial_q；测量可能在硬限位附近出现微小越界，不能直接当成新指令。打包器仍严格拒绝非法策略输出，不静默裁剪。

```python
def act(self, obs):
    targets = self.layout.unpack(self.last_target)
    # 按名字改变 targets['left_arm'][关节名] 或其它组。
    # 后续多阶段策略应保存上次完整目标，避免把已完成动作拉回初态。
    return self.layout.pack(targets)[None, :]
```

运行前可查看计划，不加载 Isaac：

```bash
python -m b2d.launch --task 12 --policy act --channel full --episodes 5 --dry-run
python -m b2d.launch --task 12 --policy dp --channel full --episodes 5 --dry-run
python -m b2d.launch --task 27 --policy act --channel full --episodes 5 --dry-run
python -m b2d.launch --task 34 --policy act --channel full --episodes 5 --dry-run
```

正式评测时去掉 `--dry-run`，需要录像加 `--video`。预算从官方 `script/eval_budget.sh` 读取：任务 12 / 27 / 34 分别为 1149 / 1190 / 1080 个策略步；20 Hz 策略、60 Hz 物理。Full 对应 `inv_cov`；None/Equi/Inv 必须给 `--anchor-dir`。指定机器人、ACT 目录与 DP checkpoint，不自动挑选其它手型。

自定义短时检查和单独空载四组验证：

```bash
python -m b2d.launch --task 12 --policy custom --channel full --episodes 1 --smoke-steps 40 --video
python -m b2d.probe --task 12
python -m b2d.probe --task 27
python -m b2d.probe --task 34
```

`b2d.probe` 从官方 spawner 加载机器人，在无物体的诊断场景显式初始化手指到限位范围内部，然后通过**独立自定义服务 + 官方 RPC + 主动/联动展开 + 实际控制器**，分别让四组中一个关节平滑往返 0.01 rad，检查其余主动目标差分、实测跟踪相关性和视频解码。该初始化仅用于空载诊断，不修改正式任务。每次输出 `probe_results.json`、`calibration_pose.json`、`audit/layout.json`、`audit/action_trace.jsonl`、MP4 和解码验收 JSON。

正式 runner 的 `runs/<id>/` 包含 `commands.json`、`status.json`、`policy.log`、`simulator.log`、原生 `metrics/`、`recordings/`、四视角 `videos/` 以及只读 `audit/`。通过 `policy_trace.jsonl` 的原始输出与 `audit/action_trace.jsonl` 的展开目标、实测 qpos 判断动作是否真正下发。详见 [ACTION_PATH.md](docs/ACTION_PATH.md)。

每轮使用唯一目录，拒绝端口冲突，服务 ready 后才启动仿真；超时/失败仅清理本次进程组。任务启动前检查公共资产是否齐全，避免缺少纹理使原生随机化抽样分布变化。原生 runner 退出码 0 还必须通过 FATAL 与回合日志条数检查，才能记为完成。

下载分三类，全部有版本与文件级校验：

| 清单 | 范围 |
|---|---|
| `data/selection_assets_three_tasks.json` | 三种机器人、三场景对象与配置中的干扰物，以及完整公共随机化资源；14840 文件，约 8.788 GB |
| `data/selection_12_27_34_weights.json` | 三个 ACT 的 best + stats，及 12/RH56DFX DP bs512_ep300；7 文件，约 2.583 GB |
| `data/selection_demo_samples.json` | 每任务首条 replay-generalization 主文件及 `_1`；6 文件，约 1.070 GB；仅基础设施样本，未声称完整示范集已下载 |

`selection_12.json` 是原起步包的远端完整**盘点**结果（约 37.7 GB），未按此清单拉取全库。`python -m b2d.plan_assets --root data --inventory data/selection_12.json` 可重建受限资产清单。下载不碰其它研究目录，空间不足保留原文件并报错。

优先使用已验证的官方镜像续传，传输后仍按固定 HF 内容 hash 验证：

```bash
python -m b2d.mirror --root data --manifest data/selection_assets_three_tasks.json --fetch --workers 16
python -m b2d.mirror --root data --manifest data/selection_12_27_34_weights.json --fetch --workers 4
python -m b2d.mirror --root data --manifest data/selection_demo_samples.json --fetch --workers 4
# HF 原始入口同样可用：先 probe，再 fetch 指定 manifest。
python -m b2d.fetch --root data --tasks 27 34 --only weights --probe
```

检查官方模型 CUDA 推理（输入是明确标记的合成观测，不计任务成绩）：

```bash
.envs/policy/bin/python scripts/check_model.py --task 12 --policy act --output "$PWD/runs/inference_12_act.json"
.envs/policy/bin/python scripts/check_model.py --task 12 --policy dp --output "$PWD/runs/inference_12_dp.json"
.envs/policy/bin/python scripts/check_model.py --task 27 --policy act --output "$PWD/runs/inference_27_act.json"
.envs/policy/bin/python scripts/check_model.py --task 34 --policy act --output "$PWD/runs/inference_34_act.json"
```

[ENVIRONMENT.md](docs/ENVIRONMENT.md) 记录版本、隔离方式、真实遇到的问题和恢复命令；`configs/*-pip-freeze.txt` 与 `configs/sim-conda-explicit.txt` 保存本机安装快照（仅在本地，不纳入公开仓库）。正式完整闭环、五回合统计、ACT 自定义封装等价性与 34 号真实双次交接，属于后续阶段，不能以本轮短检查替代。

<!-- research-v1 boundary -->
## 本轮研究框架

上文保留基础设施阶段的历史交付。本轮已授权受限 RL 和可复现实验框架；使用 [研究入口](docs/research/README.md)，统一命令 `python -m b2d.lab`。正式协议、输入权限、分区和预算锁定在 `configs/research/protocol.yaml`。本轮研究目录的结果不推送。按用户 2026-12-16 的长期要求，每轮最终回复前同步当前可公开源码、Markdown 和必要静态配置到 [mao455/bench](https://github.com/mao455/bench)，并核对远端提交；详见 [GitHub 同步规范](docs/research/GITHUB_SYNC.md)。

```bash
source scripts/activate.sh
python -m b2d.lab study init --name first27 --task 27 --profile pilot
python -m b2d.lab study plan --name first27
python -m b2d.lab study run --name first27
python -m b2d.lab report --name first27
```
<!-- end research-v1 boundary -->
