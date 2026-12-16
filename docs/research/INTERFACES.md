# 接口与数据

CLI 注册表是工具参数的来源；TOOLS.json 由 `tools --json` 生成。结果包含成功状态、错误类别/重试性、资源、证据与下一步。写入或消耗计算的入口支持 dry-run。

主策略只得到 q、五路 uint8 RGB 和 instruction；reset 清空历史。Session 写入 layout/last_target，t 可读写。记录器挂在决策之前，不包装成只读 layout 属性。输出 float32[1,D]，具名四组绝对关节目标；非法动作拒绝，mimic 仅上游展开。

快照隔离提供可复查版本和独立进程，不是防恶意代码的 OS 安全沙箱。同用户进程仍有文件读取权限；不得声称绝对隔离。策略不能读取审计、seed、状态、环境路径或进程信息推断任务答案。

评测侧按 reset、episode、query、physics_step 分组，保留原生指标。每个策略拍通常三个物理步，不能当作三条 PPO 样本。服务记录 dispatch 延迟；它不等于完整网络 RTT。相机来源由上游 capture hook 校核；无可靠原始 timestamp 时同步性记未测。

RL adapter 重建 action_t 到下一次真实观测的 transition。缺最后观测时标 invalid/truncated，不能拼接下一局；GAE 时间截断 bootstrap，真实终止不 bootstrap。每批只用当前行为版本，checkpoint 保存优化器、固定归一化、RNG、计数与依赖。训练目标为无任务真值的手指预备姿态，仅验证前置子技能训练链。

所有位姿为 SI，T_parent_child 将子坐标变为父坐标，四元数 wxyz。URDF FK 和数值 IK 只提供几何候选；碰撞后端未安装/未接入时明确 unavailable，不能冒充可执行无碰轨迹。

transfer 仅导入用户明确指定的离线 SI 事件日志，按事件时间对齐。synthetic 夹具不是真机证据。

框架工具源码冻结前的调试版本分别保存在各次运行快照中；比较报告必须列出真实 source_hash，不能用最后工作树替代实际加载版本。最终 framework.lock.json 记录验收版本；后续改工具另开版本并重跑相关对照。

会话适配器 sessions.prepare 生成按角色分开的上下文、schema、模型与 CLI 命令；sessions.invoke 遵守冻结协议，当前拒绝额外付费调用。OpenAI 官方 noninteractive 文档确认 --json 与 --output-schema 参数；CLI 事后用量不能提供硬 token/美元中断保证，因此当前版本不启用独立付费路径。
