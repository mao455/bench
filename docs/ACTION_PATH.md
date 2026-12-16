# 动作路径与证据边界

上游锁定 `ef3bbc61446d3bcd0694ab66641a5e992e59031a`。下列上游行号以 **git show HEAD:run_policy.py** 原文件为准，本地只读审计补丁见 `upstream_audit.patch`；补丁插入后行号会后移。

| 环节 | 实际入口 | 行为 |
|---|---|---|
| runtime reset | `run_policy.py:1138` | 用 `robot_art.data.joint_names` 调用 `get_active_dof_info_for_runtime`，重新排序主动 DOF |
| 观测 | `run_policy.py:864::_build_remote_policy_obs` | 实测 qpos；原生 RGB；language；不带物体真值作为策略输入 |
| 通信 | `script/policy_rpc.py:78::RemotePolicyClient` | `get_action_chunk` / `update_after_action`；JSON 编解码封装 NumPy |
| 自写决策 | `b2d/remote.py::Session.dispatch` → `b2d/policies/custom.py::Policy.act` | reset 后加载本次实际布局；观测白名单；默认 K=1 延续已有回位目标 |
| 具名打包 | `b2d/control.py::JointLayout.pack` | 四组必须完整，禁止丢关节、重名、NaN、越界和默认补零 |
| 队列 | `run_policy.py:1337` | 仿真侧唯一队列；非空时只更新观测，空时查询策略 |
| 展开及写入 | `run_policy.py:1384` → `robots/active_dof_utils.py::expand_to_full` → `utils/runtime_helpers.py:126::write_articulation_targets` | 仅在仿真端展开 mimic，`set_joint_position_target` 后 `write_data_to_sim` |
| 物理步 | `run_policy.py:741::_step_sim_with_mounted_camera_sync` | 60 Hz 物理，20 Hz 相机/策略，每条动作通常保持 3 步 |

只读钩子在每次 reset 后完成原生 homing 时导出 `audit/layout_episode_*.json` 和当前 `layout.json`，含运行时完整/主动关节名、物理限位、单位、四组映射、mimic、URDF 校验值与上游 SHA。外部策略在每次 reset 核对机器人和 SHA，不根据维数猜顺序。静态 active_dof_maps 只用于核验机器人身份及策略维数，不能当实际布局。

每个物理步 `audit/action_trace.jsonl` 记录 raw_action、完整展开目标、step 后实测 qpos、查询计数和队列长度。`policy_trace.jsonl` 记录自定义策略输入 qpos 与原始输出。`audit/camera_trace.jsonl` 记录实际 frame 来源、形状、dtype 和黑图；相机本身若不提供时间戳则写 None，不能宣称已量测硬件时间同步。RESET seed 仅进入评测侧，Obs 不包含 seed、成功/阶段或物体位置。

该 SHA 的相机列表实际上包括 overhead、双腕、双目；文件中“仅四相机”的旧注释与常量不一致。REMOTE 包的 chest 在没有胸部相机时回退到 overhead；stereo 若缺失也回退 overhead，不能根据包内键存在就声称真实镜头存在。ACT 原生训练名 `cam_right_wrist` / `cam_left_wrist` 会映射到 REMOTE 的 `cam_wrist_right` / `cam_wrist_left`；不重复归一化。

原生 ACT 通过 `script/policy_model_server.py` 和 `script/policy_sessions.py::DefaultRemotePolicySession`，沿用 `policy/ACT/deploy_policy.py::encode_obs`、`ACT.get_action`，temporal_agg=true、k=0.2。DP 沿用同一官方服务，显式固定 12/RH56DFX/bs512_ep300；模型网络与归一化来自 checkpoint 的 cfg/state_dicts，推理窗口配置来自官方 pretrained YAML（n_obs_steps=3，n_action_steps=6）。不能套用默认 Schunk 机器人或 dp_home。实际加载后的模型形状必须再核对。

`b2d.launch` 直接启动官方 Python 服务与 runner，未调用 DP shell 中会扫描并杀掉其他 policy_model_server 的全局清理逻辑。只终止本次创建的子进程组。每轮新建输出目录以隔离上游清空旧录像行为。发现上游捕获 FATAL 异常可能仍以退出码 0 结束，因此启动器额外核验 FATAL 标记和实际 per_episode.jsonl 条数。

`--smoke-steps`、保持、probe、合成图像模型推理都属于基础设施检查，不能计入正式回合或任务成功率。正式回合预算调用 `script/eval_budget.sh`，使用专家时间步 ×1.5 /3 向上取整；不得替换成默认 400。

## 基础设施实测补充

12 号 ACT 的 40 个策略步短时闭环产生 120 个物理步，查询次数 40，末尾队列长度 0，四视角 MP4 解码 40 帧且无缺帧。该录像已经人工查看：俯视可见两手、螺丝刀、锤子、木块与箱子；双目与双腕画面均存在。腕部镜头的圆形鱼眼边缘来自上游镜头模型，不是黑图缺失。该短时预算不构成完整任务评分。

正式有限回合的上游在写出原生结果后通过 os._exit(0) 结束；因此诊断脚本遇到的 SimulationApp.close 等待问题不应被误报为正式 runner 必然挂起。原生记录日志仍可能把失败 HDF5 打印成“Recorded successful episode”；以原生 success 字段和 failure/ 路径为准。

初始保持目标与实测状态严格分开：场景实测发现拇指在物理零限位附近可出现约 -1.2e-5 rad 的负读数，原模板把该测量重新发为命令时被严格范围检查拒绝。现导出原生 homing 控制器已经下发的合法目标作为 initial_hold_target，默认 Policy.act 延续该命令，后续 Session 保存已经校验的 last_target。initial_q 和 obs.q 保留原始测量；没有裁剪动作、放宽限位、修改物理或修改原生模型。此字段是已知启动控制命令，不是任务或物体真值。空载 Probe 仍用其独立诊断姿态。
