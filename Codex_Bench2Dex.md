# 把 Bench2Dex 的三项双臂任务接入本地策略工程

你是这个工程的执行者。请实际下载、安装、写代码、运行仿真、检查录像并交付可复现入口。只在仿真中工作。读完后直接执行，遇到可修的依赖或路径问题就自行修复。若机器缺 GPU 或不能联网，继续做其余能做的工作，记录具体失败命令、已完成项和恢复命令。

**我希望最后能打开 `b2d/policies/custom.py`，只改 `Policy.act(obs)`，就能让双臂和双手在原版 Bench2Dex 里执行我的动作、录视频、产出官方成绩。** 先用官方模型跑通闭环，再把这个可编辑入口交给我。首轮目标是打通环境和动作路径，暂不训练大模型或从零训练双臂 RL。

## 1. 目标范围

本次移植的对象是我们的策略接口、日志和实验入口。保留上游的机器人、物理、随机化、评测预算、成功判据和时钟。使用独立目录或模块，复用已有工程中合适的配置、录像、日志工具。先查看当前目录、项目说明、git 状态、空闲 GPU、驱动、磁盘、已有 Isaac 安装及数据缓存。已有 Play2Perfect、ManiLadder、单臂抓取代码、权重和运行中进程均保留。若当前目录为空，建立 `bench2dex_agent/`。不上传结果或私有代码。

| 顺序 | 官方场景名 | 机器人键 | 要跑的官方模型 | 重点 |
|---|---|---|---|---|
| 1 | `12_screwdriver_box_and_hammer` | `multi_ur5_rh56dfx_with_flange` | ACT + DP | 两把螺丝刀装箱，取锤敲木块并收锤。验证长程工具操作和动作接口 |
| 2 | `27_ball_box_loading` | `multi_ur5_wuji_with_flange` | ACT | 四种球装箱。检查 Wuji 的手指映射、承重和脱手 |
| 3 | `34_fridge_wine_interhand_pour` | `multi_ur5_rh5dg2_with_flange` | ACT | 开冰箱、取瓶、换手、倾倒、交回、放回并关门。验证真实协作 |

这三项分别承担接口复现、多指抓取、双手交接。只接三项，先把 12 做到可运行，再复用同一套接口跑 27 和 34。不要为每个任务复制一套环境或固定关节下标。

## 2. 下载与目录

参考 [上游仓库](https://github.com/Bench2Dex/Bench2Dex)、[模型评测文档](https://bench2dex.github.io/doc/)、[原论文及附录](https://arxiv.org/html/2609.15726v1)。选用空闲的数据盘，将 `B2D_ROOT` 设为其下独立目录的绝对路径。下列名称是上游预期的同级目录。已有共享资产可用软链接复用。

| 路径 | 内容 |
|---|---|
| `$B2D_ROOT/Bench2Dex/` | 官方 checkout，记录 Git SHA。首选独立子进程从这个目录启动 |
| `$B2D_ROOT/dex2bench_dataset/` | [Bench2Dex/Assets](https://huggingface.co/datasets/Bench2Dex/Assets/tree/main)，保留目录结构 |
| `$B2D_ROOT/teleopdata/` | [Bench2Dex/teleopdata](https://huggingface.co/datasets/Bench2Dex/teleopdata/tree/main/dataset)，只取三项 |
| `$B2D_ROOT/policy_ckpt/` | [Bench2Dex/policy_ckpt](https://huggingface.co/Bench2Dex/policy_ckpt/tree/main)，只取下列文件 |
| `$B2D_ROOT/bench2dex_agent/` | 自身工程，可位于别处。源码与大文件分离 |

使用官方 README 的匹配版本。已查到的参考组合为 Python 3.11、Isaac Sim 5.1.0、Isaac Lab v2.3.2、Torch 2.7.0 和 torchvision 0.22.0 的 cu128 构建、NumPy 1.26.4、Flask、h5py。按锁定版本核验，隔离仿真和模型依赖。无需安装遥操作手套或手机采集软件。

先列远端文件和预计空间，优先复用与断点续传。以下相对路径以各自 HF 仓库根目录为起点。

- 示范取 `dataset/<完整场景名>/replay-generalization/`，包含 HDF5、主文件、相应的 `_1` 变体和索引。27 跳过 `replay-generalization-old`。缺少必要元数据时再按需补同任务 origin。
- ACT 取 `<编号>/<机器人键>/<ACT目录>/policy_best.ckpt` 和同目录的 `dataset_stats.pkl`。12、34 的目录叫 `act_active`，27 叫 `act`。需要其他配置时按锁定版本补齐。
- DP 只取 `12/multi_ur5_rh56dfx_with_flange/dp/checkpoints/bs512_ep300.ckpt`，核对训练配置、归一化与推理代码。不要把文档示例里的其他机器人或 `dp_home` 直接套用。
- 记录各仓 revision、相对路径、实际字节数及权重校验值。上游目录若变化，列出差异并相应更新下载脚本。HF 不可用可核实官方 ModelScope 镜像，保留版本来源。禁止退化为拉全库。

如果收到配套起步包，进入包内含 `b2d/` 的工程目录，用独立 Python 环境安装 NumPy 和 huggingface_hub。仅收到本文件时自行实现相同功能。下列 `--probe` 查询清单、固定版本但不下载大文件，`--fetch` 才下载。每条命令完成后核实结果。

```bash
: "${B2D_ROOT:?先设定数据盘目录}"
mkdir -p "$B2D_ROOT"
# 仅在目标目录尚不存在时克隆
if [ ! -e "$B2D_ROOT/Bench2Dex" ]; then
  git clone https://github.com/Bench2Dex/Bench2Dex.git "$B2D_ROOT/Bench2Dex"
fi
git -C "$B2D_ROOT/Bench2Dex" rev-parse HEAD
python -m b2d.fetch --root "$B2D_ROOT" --tasks 12 --probe
python -m b2d.fetch --root "$B2D_ROOT" --tasks 12 --fetch
# 12 完成首次闭环后，沿用已核实的公共资产
python -m b2d.fetch --root "$B2D_ROOT" --tasks 27 34 --skip-assets --probe
python -m b2d.fetch --root "$B2D_ROOT" --tasks 27 34 --skip-assets --fetch
```

磁盘紧张时先保留 12、公共资产及三项轻量策略入口，分批拉其余任务。不要删除旧实验腾空间。资源足够时继续完成全部三项。

## 3. 先弄清动作怎样到达仿真

读锁定版本的 [run_policy.py](https://github.com/Bench2Dex/Bench2Dex/blob/main/run_policy.py)、[script/policy_rpc.py](https://github.com/Bench2Dex/Bench2Dex/blob/main/script/policy_rpc.py)、`robots/active_dof_utils.py`、`utils/policy_timing.py`、`utils/runtime_helpers.py` 和官方 ACT、DP 启动脚本。把最终实际调用链、各文件函数名和行号写进 `docs/ACTION_PATH.md`。下列是已核对的 main 版本线索，若本地 SHA 有差异，跟踪本地真实执行分支。

| 顺序 | 位置 | 需要验证的行为 |
|---|---|---|
| 1 | `run_policy.py::_run_episode`、`_build_remote_policy_obs` | 图像、本体和指令打成观测包。仿真进程自己管理相机、物理和评分 |
| 2 | `script/policy_rpc.py::RemotePolicyClient.get_action` | 发送 `get_action_chunk`。服务端读 `request["observation"]`，调用自定义策略 |
| 3 | **`b2d/policies/custom.py::Policy.act`** | 写闭环决策、阶段切换和双手目标。策略只收干净观测，输出一段绝对位置目标 |
| 4 | `b2d/control.py::JointLayout.pack` | 按运行时主动关节名打包，检查形状、数值、范围，返回 `float32[K,D_active]` |
| 5 | `run_policy.py::_run_episode` 的 `_queued_actions` | 按策略时钟逐个取目标。队列未空时发送 `update_after_action`，仅更新观测历史 |
| 6 | `expand_to_full`、`write_articulation_targets`、`_step_sim_with_mounted_camera_sync` | 展开联动关节，写入 Isaac，推进物理并计算原生指标 |

**先用 K=1**，使每次取到新观测后都能重新决定下一步。当前上游策略和相机 20 Hz，物理及目标写入 60 Hz，每条目标通常持续 3 个物理步。核对实际时间戳、查询次数和队列长度。移植双策略时尤其注意，旧动作块尚未消耗完时，新策略无法立即接管。不要同时在服务端和仿真端各维护一个待执行队列。

### 观测与动作约定

- 首轮自定义输入只用官方开放的 RGB、实测关节位置、指令、既往自发命令及从这些量计算的历史特征。允许已知机器人结构及 FK。关节读数看 `packet["joint_action"]["qpos"]` 或 `["vector"]`，它们是实测值。旧字段 `left_arm/right_arm` 只在特定 14 维输入下填充。上次发出的目标要另存。
- REMOTE 的相机取 `packet["observation"][camera_id]["rgb"]`，先核对 HWC、uint8 和相机身份。检查腕部、顶视、双目等实际启用列表。上游可能用顶视代替缺失视角或返回黑图。记录真实来源、缺帧率及时间戳。所需视角缺失要显式报告。官方 ACT、DP 沿用各自原生预处理，避免重复归一化。
- 不把物体真值位姿、网格、碰撞对、成功标志、阶段真值、seed、示范未来帧喂给策略。仅在评测侧使用这些量诊断。当前普通 REMOTE 包没有原生触觉输入，先跑通 RGB。触觉扩展另设实验标记，不能将指尖距离图当实测力。
- 从本次 reset 后的 `robot_art.data.joint_names` 和 `get_active_dof_info_for_runtime` 提取顺序。为每个机器人导出 `active_joint_names`、同顺序的 `lower/upper`、按名称划分的 `groups`，含 `left_arm`、`left_hand`、`right_arm`、`right_hand`。另记 full 顺序、mimic 来源、单位和 SHA。外部策略进程默认收不到关节名，需用启动器或最小只读钩子导出并在每次运行验证，不能凭维数猜。
- 转动关节按弧度，若含移动关节核对其原生单位。输出绝对关节位置。双臂双手在同一时刻合成一条指令，另一侧不动作时显式保持已有目标。不要对半切左右手、把维度写死为 36、把未指定关节填 0，或重复展开 mimic。普通 REMOTE 使用运行时顺序，不要套用 `GR00T_XE` 特殊重排。
- 打包形状错误、NaN、越界、名称冲突及漏关节须报错。检查目标实际写入，避免维度不符时仿真沿用旧目标。原生基线保留原实现。自定义验证单独记录异常，不要静默改值或删除失败回合。

## 4. 自己的代码放在哪里

下面以自建工程根目录为基准。若已有相同职责模块，可沿用并在交付里列出等价入口。保持简单，不要求提前实现第二阶段算法。

| 文件 | 职责 |
|---|---|
| `b2d/fetch.py` | 任务清单、选择性下载、断点重试、版本记录 |
| `b2d/launch.py` | 新增统一命令，分进程启动原生模型或自定义策略与官方 runner，检查端口、环境、目录和退出状态 |
| `b2d/remote.py` | 官方 RPC 解包、reset、历史、发回动作，不写任务逻辑 |
| `b2d/control.py` | 观测白名单、命名关节映射、动作校验。之后可在 `kinematics.py` 接双臂 IK |
| **`b2d/policies/custom.py`** | **用户首选编辑处**。把视觉、实测关节和历史映射成左右双臂及双手的绝对目标 |
| `b2d/policies/probe.py` | 仅仿真中的单关节小幅往返测试，与正式策略隔离 |
| `b2d/policies/skills/` | 后续需要时再拆抓取、持物、交接等技能。由 custom 统一协调，不在各技能里分别推进物理 |
| `configs/robots/`、`configs/tasks/` | 从上游核实后生成的机器人映射、任务名、镜头与预算引用 |
| `tests/`、`docs/`、`runs/<run_id>/` | 测试、如何换策略的说明、每轮唯一日志和录像目录 |

自定义动作写法如下。示例从初始实测姿态构造保持动作。真正的抓取目标由你的策略、IK 或网络产生。

```python
def act(self, obs):
    targets = self.layout.unpack(self.initial_q)
    # targets["left_arm"][左臂关节名] = 左臂目标角
    # targets["left_hand"][左手关节名] = 左手目标角
    # targets["right_arm"][右臂关节名] = 右臂目标角
    # targets["right_hand"][右手关节名] = 右手目标角
    return self.layout.pack(targets)[None, :]
```

如有配套包，`Policy.observe` 已在 `act` 前锁存首帧。若只收到本文件，实现等价的 `reset / observe / act` 和具名打包器。保持初始姿态只验证链路。后续按上次发出的完整目标更新局部关节，避免每帧将已完成的动作拉回初始姿态。

### RPC 接入和一次最小实跑

直接复用上游 `script.policy_rpc.recv_message/send_message`。服务只监听本地回环地址。处理 `reset`、`get_action_chunk`、`update_after_action`、`close`，常规回复用 `{"result": value}`，错误用 `{"error": message}`。每回合清空状态、图像历史、动作队列和上次目标。上游 `run_policy.py` 导入时会解析命令行并启动 Isaac，应作为子进程执行。

在自建工程中先跑纯 Python 测试，再用真实上游客户端与编解码做本地回环验证。起步包的服务进程仅接一个评测连接，每次重启评测器都要重新启动服务。

```bash
python -m unittest discover -s tests -v
python tests/check_official_rpc.py "$B2D_ROOT/Bench2Dex"
python -m b2d.remote --upstream "$B2D_ROOT/Bench2Dex" --port 9000
```

另一个进程使用 Isaac 环境。下面仅做 12 号 Full 的短时保持测试，验证可改动作入口，**不得作为正式成绩**。先核对当前 checkout 的脚本参数、场景 YAML 和机器人键。每次使用唯一输出目录。

```bash
cd "$B2D_ROOT/Bench2Dex"
mkdir -p "$B2D_ROOT/runs"
OUT="$(mktemp -d "$B2D_ROOT/runs/12_hold_XXXXXXXX")"
python run_policy.py --headless --enable-rgb --enable-generalization \
  --task scenes/12_screwdriver_box_and_hammer.yaml \
  --robot-key multi_ur5_rh56dfx_with_flange --active-dof \
  --policy-type REMOTE --policy-name local_hold \
  --remote-host 127.0.0.1 --remote-port 9000 \
  --generalization-profile inv_cov --num-episodes 1 --episode-steps 40 \
  --output-dir "$OUT/metrics"
```

验证实际运行时布局后，再用 `--layout <布局JSON> --probe-joint <空载转动关节名>` 启动策略端，给该关节一个平滑约 0.01 rad 的往返目标。仅在仿真空载、无碰撞空间中操作。分别测左臂、左手、右臂、右手各一个主动关节，记录原始动作、展开后目标、实测关节变化和其余组的目标差分。联动关节随动是正常现象。要证明没有左右串线和空指令。验证后移除 probe 开关，保留可编辑模板。

## 5. 跑通原生基线并验收

按下列顺序完成实跑。优先使第一个任务尽快出现可复核的闭环轨迹，别等全部资产下载好才开始测试。

1. **数据核验。** 每项查看至少一条 HDF5 的键、相机、帧号、关节顺序及单位。对照 `action/commanded`、`robot/qpos`、`time/sim_step`、`frame_valid`。原始记录先发命令再录 post-step 观测。训练前检查 loader 的时间配对，防止用动作产生的图像预测该动作。用 `meta/homing_start_sim_step` 剔除末尾回位动作及其归一化样本。保持原文件不变。
2. **官方基线。** 先跑 12 的 ACT 和 DP，再跑 27、34 的 ACT。对照 `policy/ACT/eval_double_env.sh`、`policy/DP/eval_double_env.sh` 及其实际下游脚本，核对各自相机、权重、统计量、动作块、temporal aggregation、配置与回合预算。不要照抄默认 400 步。使用有限的 `--num-episodes`，0 是无限。每次 `--record-dir` 用新目录，上游启动时可能清除旧录像。
3. **小规模闭环。** 每个任务和模型组合先做 1 个完整回合。确认无异常后，按相同任务的相同原生样本索引补到各 5 个 Full 回合，共 20 个有效闭环回合。保留首轮有效记录，不重复计数。Full 对应 `inv_cov`，与其他通道独立采样。None、Equi、Inv 需要 `--anchor-dir` 或 `--anchor-hdf5`。不要靠常量初态、换成功判据或挑种子提高成绩。
4. **自定义路径。** 三项各跑一次自定义保持、单关节验证和至少一次真正依赖实时观测的策略。可将已验证的 ACT 推理封装为自定义策略，原版 ACT 对照不改。以同一个输入包、相同模型初态和预处理对比原版与桥接版的首帧及一段同历史输出，记录最大绝对误差。随后从匹配初态闭环执行并比较前几步。出现偏差先定位相机、归一化、关节顺序、时钟和缓存。不要用静态保持或预录动作冒充闭环。
5. **分清证据。** `replay.py` 是记录状态的重建，`tools/replay/replay_commanded.py` 是通过控制器的动作回放，策略闭环需要逐步使用新观测。三者分开标注。某策略 0/5 时要检查画面、指令、实际运动和阶段进度。小样本零成功不能单独判定接口失效，也不能声称复现论文成功率。
6. **保留原生评测。** 记录 SR、阶段完成率 LSCR 和可用的效率指标，保存 `per_episode.jsonl`、`summary.json` 等原始文件。34 号另从录像或独立离线记录检查两次真实交接，标注接方独立持瓶、掉落和证据不足，勿把“两个策略切换”和“两个手换物”混为一谈。12、27、34 使用不同灵巧手，任务间差异不能单独解释为跨手泛化。

## 6. 交付给我

实现以下易用命令或同等功能，写入 README 并给出实际用过的命令。以下是你要实现的自建启动器接口，不是上游自带参数。服务和仿真由启动器配对启停，超时、异常、重新运行和端口冲突有清楚日志。

```bash
python -m b2d.launch --task 12 --policy act --channel full --episodes 5
python -m b2d.launch --task 12 --policy dp --channel full --episodes 5
python -m b2d.launch --task 27 --policy act --channel full --episodes 5
python -m b2d.launch --task 34 --policy act --channel full --episodes 5
python -m b2d.launch --task 27 --policy custom --channel full --episodes 1 --video
```

最终回复按任务列出已下载资源、可用策略、有效回合数、成功数、失败类型、速度、显存、原始日志和视频路径。每项至少保留一段可播放的完整闭环 MP4，能同时看到双手、工具或物体和目标区域。若有成功和失败，两种都各留一条。提供本地版本清单、关节布局与测试结果，以及“以后我只改哪几个文件、怎样看到我的动作真的下发”的最短操作说明。

把“下载完成、官方策略跑通、自写动作有效、任务成功”分列。遇到实际阻塞写明未完成部分与恢复命令。做完这轮基础移植再讨论训练，不自行启动大规模实验。
