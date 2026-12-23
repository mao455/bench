# Task 27 四球依次入箱

[P4 主报告与 G274–333 结算](https://github.com/mao455/policyik-ur5-wuji/blob/main/p4/REPORT.md) · [高尔夫抓取对照](https://github.com/mao455/policyik-ur5-wuji/blob/main/p4/golf_grasp_comparison.md) · [四球控制器](../../../research/work/golf27/B/rep1/mesh_cartesian_v2/controller.py)

P4 覆盖 16 个开发布局，四项同局确认通过 0/60。此目录公开的控制器源码与 G315 和 G333 的执行快照一致，两次执行绑定的参数不同。G327–333 遗漏了 G315 的箱沿识别开关。具体分母、截断记录和配置差异见主报告。原始数据和执行记录仅保存在实验机。

[G265 及以前的结算](published/FINAL_REPORT.md) · [方法与反证](published/METHOD_TREE.md) · [指定账本状态](published/AUTO_CURRENT.md) · [项目约束](../../../AGENTS.md)

顺序为乒乓球、高尔夫球、迷你足球、网球。Full 从正常开局至原生早停或 1,190 策略拍。评判同时看首次稳定入箱顺序、终局保留、原生、严格审计、全程关节和 60 Hz，容差 1e-4 rad。开发复跑不计独立验证。旧会话、公开余额和自动建议不授予执行权。人员安排与总额度按当次用户授权。执行器只支持单 worker 的非学习 paired 仿真。

G210–265 已按原时钟封存，56 局已收割。[G261](published/FINAL_REPORT.md#g261-首次足球闭合与空抬) 走到足球闭合和试抬，仍未抬起。[合并结算](published/FINAL_REPORT.md#g210g265-合并结算)区分授权开手、意外落箱与独立终局。恢复未封存轮次时核对 activity、进程及已扣额。运行中的卡可能暂列中断。空队列需要先登记新计划才有下一批，单独 resume 只处理已有工作。

## 从仓库根目录操作

`SESSION` 仅在本机从当次有效收据取值，公开页已脱敏。查询封存账本可单独指定历史会话。无参数只显示帮助，未指定会话和环境变量的 `current` 读最早的旧根账本。

```bash
P=.envs/policy/bin/python
export PYTHONDONTWRITEBYTECODE=1
"$P" -m b2d.lab.golf27
"$P" -m b2d.lab.golf27 current --session "$SESSION"
```

上面是只读查询。另加 `--publish` 会写公开状态。按[同步规范](../GITHUB_SYNC.md)替换私有标识和路径，查询命令改用变量，保留生成的数字和建议。离线分析原快照也须禁写字节码。未登记的缓存会触发 [verify_snapshot](../../../b2d/lab/core.py) 拒绝，不能改清单、锁或历史目录。

以下命令按需要单独调用。仅对当次获准的本机研究设置执行身份。`PLAN` 是本次 plans 目录中带扩展名的文件名，`BATCH` 是登记生成的批次号。卡号和批次号是两套序列。

```bash
export B2D_GOLF27_AUTHORIZATION_ID="$SESSION"
S="runs/lab/studies/golf27/sessions/$SESSION"
# 登记会冻结输入、占用原分区和扣完整额度
"$P" -m b2d.lab.golf27 register "$S/plans/$PLAN"
# 可派发全部已登记待执行卡，也会等待或收割
"$P" -m b2d.lab.golf27 resume
# 写指定已完成批次的复核及历史，不派发
"$P" -m b2d.lab.golf27 review "$BATCH"
```

- [state.py](../../../b2d/lab/golf27/state.py) 校验身份、原起止时间、协议、分区、证据及候选哈希。计划写明机制、选择、替代方法、可推翻预测、候选参数和 slots。每局预占 1,190 拍，失败不退款。原 paired 分区已满时，只有获准的 [development_replay](../../../configs/research/protocol.yaml) 可用。收据和 slot 同时绑定原卡相对路径和 SHA256，验原快照、Full 种子和原登记。不得用复跑卡接力或借其他分区。
- [准入](../../../b2d/lab/golf27/stop_policy.py) 取最早截止。每局上限 900 秒时，登记 n 局至少余 960n + 180 秒，[派发](../../../b2d/lab/golf27/runner.py)单局至少 1,020 秒。另留研究结算和同步时间。每次决策调用仍受上游 RPC 超时约束。
- 中断先对照 `batches/`、`experiments.jsonl`、`results.jsonl`、`timeline.jsonl`、时钟、租约与按创建时间匹配的存活 PID。未完成登记只用原计划补齐。已有驱动只监看。驱动退出后，[resume](../../../b2d/lab/golf27/auto.py) 会等存活进程，已有运行目录只收割。检查孤立子进程及原单局时限。不得重开收据、重发或改状态补全成绩。
- `cards/` 绑定参数、原来源、运行和真实快照。按卡取 `runs/lab/runs/<run_id>/` 下的 manifest、policy.log、audit/decisions.jsonl、audit/action_trace.jsonl 和原生结果。决策日志含保护后发令，动作轨迹含各物理步实测记录。独立评审看会话内 `records/`、`signals/`、`series/`、`batch_reviews/` 和 `auto_history/`。人工判读见会话根目录 `G*_manual_review.json`。G210–265 查 `evidence/event_check_<卡号数字>.json` 与原始记录。旧局另有 `evidence/lift_G<卡号数字>.json`。终局不全时保留未知，自动建议不决定派发。

## 观测和动作

[唯一现役控制器](../../../research/work/golf27/B/rep1/mesh_cartesian_v2/controller.py) 继承同目录 `first_ball.py`。策略服务按实际具名布局提供五路 RGB、实测 q、原指令和公开模型，允许因果历史和自发命令。当前不加载 ACT，不使用学习。审计真值、接触、种子和布局不能流入在线控制、奖励或标签。决策为 20 Hz、K=1、绝对关节目标，最终指令经过关节、碰撞及路径保护。负载未知不得运输或授权释放。

参数名在 [candidate.yaml](../../../research/work/golf27/B/rep1/mesh_cartesian_v2/candidate.yaml)，值域和默认值看 `Policy.configure`，实际值以卡及快照 binding 为准。下列为当前选项。新假设可修改现役实现并重验保障。

|环节|参数与实现|
|---|---|
|手型|[`grasp_index`](../../../research/work/golf27/B/rep1/mesh_cartesian_v2/mesh_nominal_grasps.json) 0 为两指，1 为原三指，2 为 419 号三指初值，须用 support 重拟合。`grasp_objective` 选 travel 或 support，后者可用 `support_preload_m` 与 `support_depth_fraction`。几何可行性不能证明施力|
|定位|`entry_route` 选 direct 或 observe，`refinement_mode` 选 wrist、cross_view 或 stereo_anchor。后者使用双目水平位置、已观测支持面和腕图身份复核。二球开手进场还查[跨臂区间间隙](published/FINAL_REPORT.md#跨入口的路线发令和余时)|
|闭合|`closure_mode` 选 linear、surface_sync、current_surface_sync、current_surface_endpoint 或 current_chain_endpoint。后两种均需 support，按当前腕图重拟合必要手指并复核剩余路线。最后一种在复测后按整指最近面定时，末段手指限 0.045 rad/拍。发令、实测、持球单独判读|
|运输|`transport_route` 选 direct 或 box_visible。`transport_arm_step` 单位 rad/拍。后者分两次调用，第二次必须重观测。图搜索只产生候选，执行前复核整段。当前箱位可见路线先试等偏航的两个折点，运输速度渐变最多 7 拍。开手下降和试抬最多 3 拍。在线还须当前箱位、支持、首球与负载证据|

历史完整交付 G155、G173、G184 使用相同的三指参数组合，预压分别为 1.75、2.00、1.65 mm。其余参数为 `grasp_index=1`、`grasp_objective=support`、`support_depth_fraction=0.35`、`entry_route=observe`、`refinement_mode=stereo_anchor`、`closure_mode=current_surface_endpoint`、`transport_route=box_visible`、`transport_arm_step=0.017`。预压在卡上以 m 计。版本间另有代码差异，不能只换预压复原旧卡。G189–190 的测距融合已撤回，原版本仅由快照恢复。

G209 参数同 G184，现役增加进场区间检查、速度渐变、食指拟合、折点和判持制动。419 号取上段定位与运输选项，换成 `grasp_index=2`、`support_preload_m=0.0016`、`support_depth_fraction=0.2`、`closure_mode=current_chain_endpoint`。这组参数源自[手模搜索](published/FINAL_REPORT.md#固定掌姿和改变掌姿的区别)，实跑 G191 已发生滑落，仅保留作为节时对照。G199 用过的 296 号和单独中指预压已撤掉，旧卡只查原快照。未改默认参数。

[二球执行](../../../research/work/golf27/B/rep1/mesh_cartesian_v2/cartesian_skill.py)从实测闭合进入试抬，只有获得当前共动证据才进入运输。失去证据时停止推进。已有判持参考时，掌内位移超过 10.5 mm 也暂停推进和新释放，仍按原条件判失或超时。释放前核对当前持有、箱位和落球通道，撤手时用[留箱观测](../../../research/work/golf27/B/rep1/mesh_cartesian_v2/next_ball.py)复核实测开手与箱内球。交接后用当前足球三路轮廓和支持定位建立[固定参考](../../../research/work/golf27/B/rep1/mesh_cartesian_v2/soccer_silhouette.py)，避开网球，再进入[双臂路线](../../../research/work/golf27/B/rep1/mesh_cartesian_v2/bimanual.py)。G261 使用 G184 同组参数名，预压 0.00195 m、运输 0.018 rad/拍。现役实现允许在前拍仍持有且手未打开时继续查当拍腕图，授权与否查 `mesh27_control.release_authorized` 和保护后手指发令。撤手的 `golf_retention.source` 区分整圆、上弧与偏心球。足球开手接近时可用当前顶视圆补证及同步测得的箱沿偏差。路径检查使用实测关节，`third_control` 在发令前写入，实际执行要对照 decisions。足球试抬后仍无实测运输，释放后确认和网球交付尚未实现。三帧、失观时限、闭合误差等参数属于相应实现，改法需验证观测与安全性质。正式容差、评分和数据边界不随之改变。

在仓库根目录可运行 `env -u B2D_GOLF27_AUTHORIZATION_ID "$P" -B -m unittest discover -s tests/research/golf27 -v`，先检查新增测试无派发和真实登记副作用。完整实验结果与撤回说明集中在上方链接，旧 G101–G130 工作流见[固定版本](https://github.com/mao455/bench/blob/f41eac32cfdfbd39d98146b905fa4f40f9809245/docs/research/golf27/README.md)。

## 退役与恢复

历史重构审计基线为 [`9e7d80f609e15d1b53d089f79141084b42b2e7d8`](https://github.com/mao455/bench/tree/9e7d80f609e15d1b53d089f79141084b42b2e7d8)。以下目录的受跟踪原字节均由该提交恢复；不是把全部独有功能称为重复。支持面配准迁至现役 `support_registration.py`；布局/进程检测、执行计划分别归 state/storage 与公共 runner；严格审计、关节窗口、事件/几何和研究回退归当前 golf27 模块。用户未跟踪探针、配置与 pair_geometry_probe_v1 原样保留，未纳入生产、快照或发布。

|旧范围|当前来源|退役原因与历史|
|---|---|---|
|research/work/golf27 除现役目录的18包|现役目录及参数|[原树](https://github.com/mao455/bench/tree/9e7d80f609e15d1b53d089f79141084b42b2e7d8/research/work/golf27)，停止复制候选|
|research/work/first27、solve27、domain27、skill27、reach27、choice27、attempt27、handoff27|必要函数已迁移；原实验只读|[原树](https://github.com/mao455/bench/tree/9e7d80f609e15d1b53d089f79141084b42b2e7d8/research/work)，历史实现由 Git/原快照负责|
|b2d/lab 的上述旧研究入口|公共 runner/geometry/evaluation/storage 与 golf27|[原模块](https://github.com/mao455/bench/tree/9e7d80f609e15d1b53d089f79141084b42b2e7d8/b2d/lab)，去除专属 runner、状态、探针与分派|
|golf27 auto/current/review/runner 版本文件|无版本后缀入口|[原模块](https://github.com/mao455/bench/tree/9e7d80f609e15d1b53d089f79141084b42b2e7d8/b2d/lab/golf27)，合并授权、截止与恢复|
|旧执行锁与旧研究配置|framework.lock.json + 每次执行快照|[原配置](https://github.com/mao455/bench/tree/9e7d80f609e15d1b53d089f79141084b42b2e7d8/configs/research)，不再递归打开旧锁|
|旧测试、任务书、批次页、研究说明|当前定向测试、METHOD_TREE、FINAL_REPORT|[原文档](https://github.com/mao455/bench/tree/9e7d80f609e15d1b53d089f79141084b42b2e7d8/docs/research)，独有历史事实保留在固定版本|

原卡精确执行输入取卡绑定快照。历史 Git 可用 `git show 9e7d80f609e15d1b53d089f79141084b42b2e7d8:docs/research/golf27/README.md` 隔离查阅。重构对照、历史验证及局限见[重构记录](https://github.com/mao455/bench/blob/f41eac32cfdfbd39d98146b905fa4f40f9809245/docs/research/golf27/README.md#历史离线验收与差异)。
