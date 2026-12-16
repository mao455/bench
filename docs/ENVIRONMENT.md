# 环境与恢复

工程绝对路径 `/home/CNS2025331827/docs/bench`；`B2D_ROOT` 默认 `bench/data`。仅该目录下新增/修改文件。原 `Bench2Dex_Starter.zip` 保留，来源 SHA256 在本地 `starter_provenance.json`（不纳入公开仓库）。上游 checkout 与资产是同级目录，源码不依赖此前单臂实验目录。

| 环境 | 用途 | 实际安装方式 |
|---|---|---|
| `.venv` | 工程 CLI、下载、RPC 自定义服务、HDF5 与视频检查 | Python 3.11 独立 venv，`pyproject.toml` 固定轻量依赖 |
| `.envs/sim` | 原生 Isaac 仿真 | 从已有 5.1 安装复制到本工程后，用记录的 conda 显式包清单补齐独立 Python；替换本地 Isaac Lab 为 v2.3.2，NumPy 1.26.4 |
| `.envs/policy` | ACT / DP 模型服务 | 基于本工程 sim 的系统包只读继承 venv，单独覆盖 dill / diffusers；不依赖旧实验的环境目录 |

核心版本：Python 3.11.15，Isaac Sim 5.1.0.0，Isaac Lab v2.3.2（distribution version 0.54.2，SHA `37ddf626871758333d6ed89cf64ad702aef127d0`），Torch 2.7.0+cu128，torchvision 0.22.0+cu128，NumPy 1.26.4。Bench2Dex SHA `ef3bbc61446d3bcd0694ab66641a5e992e59031a`。详细 freeze 与 conda 显式包清单仅保存在本地 `configs/`，不随源码上传；运行时 doctor 报告记录实际版本及 pip check。

已有 Isaac Lab editable 指向旧目录，复制后已移除无关 assets/tasks/rl/mimic/contrib editable 包，仅从本工程安装核心 Lab。未更新原环境、全局 pip/conda 配置。模型环境只读继承 **本工程** sim 的 Torch/CUDA，隔离模型附加依赖，不为每个任务复制一套环境。

上游参考的 DP conda 文件使用 Python 3.9 / Hydra 1.2；这里的 Python 3.11 使用兼容的 Hydra 1.3.2 / OmegaConf 2.3.0。DP 推理使用官方代码与官方 checkpoint，实际 CUDA 推理结果单列记录，不能把依赖导入成功当作模型运行成功。

`pip check` 仍可能显示 Isaac Sim 官方元数据与该项目推荐组合之间的精确 pin 冲突（例如 NumPy 1.26.0 vs 上游推荐 1.26.4、SymPy 1.13.3 vs Torch 2.7 所需 1.14.0）；没有虚报为零冲突。以锁定环境和实际物理/模型验证共同描述可用性，无需为消除元数据提示破坏官方 Torch/NumPy 组合。所有残余冲突在 doctor 中保留。

实际修复记录：

- HF 继承的登录凭据过期：公开仓库显式 `token=False`，未读取、修改或输出凭据。
- 大文件跨境 Xet/CDN 传输缓慢：保留断点，切换 README 公开列出的官方 ModelScope 镜像。每个文件仍按 **固定 HF revision** 的 LFS SHA256 或 Git blob SHA1 验证字节一致；镜像 URL、实际 SHA256、获取时间写入 `data/mirror_downloads.jsonl`。
- conda 离线克隆缺少包缓存，重试遇到已经复制的 Kit cache 软链接：保留已复制目录，通过 `configs/sim-conda-explicit.txt` 安装同版本 conda 包，之后只修改项目环境。
- flatdict 旧版构建依赖 pkg_resources，新的隔离构建环境不提供：使用现有 setuptools 加 `--no-build-isolation` 安装。
- Isaac 诊断退出等待 Replicator：独立诊断在结果与视频落盘后用官方 `close(wait_for_replicator=False, skip_cleanup=True)`，外层 `b2d.probe` 超时监控并只回收自己创建的进程组。任务 runner 的本地审计补丁不改物理、控制或判据。
- 空载测试初始手指处于硬限位附近会产生微小越界，严格打包器正确拒绝：诊断专用初始化姿态显式设为各手指范围的 15%，写入 calibration_pose.json，随后再执行 0.01 rad 测试；不是静默裁剪策略输出，也未改变正式任务 reset。

以下恢复命令面向已有本地环境和下载清单（不重复创建现有环境）；公开仓库不包含这些生成文件：

```bash
cd /home/CNS2025331827/docs/bench
source scripts/activate.sh
python -m b2d.doctor --output runs/doctor.json
python -m unittest discover -s tests -v
python tests/check_official_rpc.py "$B2D_ROOT/Bench2Dex"
# 镜像只下载已选择清单，并校验与 HF 固定版本逐字节相同
python -m b2d.mirror --root "$B2D_ROOT" --manifest data/selection_assets_three_tasks.json --fetch --workers 16
python -m b2d.mirror --root "$B2D_ROOT" --manifest data/selection_12_27_34_weights.json --fetch --workers 4
python -m b2d.mirror --root "$B2D_ROOT" --manifest data/selection_demo_samples.json --fetch --workers 4
```

全新机器可依照上游 README 建立 Python 3.11 与 Isaac Sim 5.1，再按上述 Torch/Lab/NumPy 版本安装。冻结清单含本机 editable 路径，迁移时必须先将路径改为新 checkout，不应盲目把旧绝对路径当作可移植安装命令。

正式场景默认 custom 首次运行也暴露了零限位测量微小越界。修复为保持原生 homing 的已发命令，测量值原样保留，并为该情况增加回归测试；原始失败日志保留在 runs/20261214_211604_12_custom_55163125。后续新的策略输出仍接受完整严格验证。
