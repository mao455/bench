# 研究框架

现役说明见 [golf27](golf27/README.md)。当前为 G100 后获准的连续仿真研究；固定截止和剩余额度见本轮独立收据与[当前状态](golf27/published/AUTO_CURRENT.md)。旧离线重构与已封存会话不授予新运行权限。`python -m b2d.lab.golf27` 显示帮助；`python -m b2d.lab.golf27 current --session independent-20261220` 只读已封存账本。`current --publish` 仅原子更新公开摘要，不写旧本机 CURRENT、收据、账本或结果。旧命令不构成授权。

## 调用与控制权

唯一研究执行链为 `golf27.__main__ → auto → state/runner → lab.runner.run_plan → golf27.service → LabSession → controller`。串行 worker 只执行已授权且已登记工作；研究判决只提出建议。控制器负责物理恢复，研究者读判决决定回退到入口、执行或接触假设。当前不加载 ACT；官方 P0 仍是独立公共能力。

线上只读取 RGB、实测 q、指令、合法历史和公开模型。最终动作经过原关节、路径与跟随检查。`audit/decisions.jsonl` 是新运行唯一最终发令记录，含保护前提案、最终目标及实测 q。离线 `segment_analysis → review → decisions` 读取原始轨迹作归属与研究判断；真值不进入控制器或训练。

## 版本与恢复

协议原路径升级为 `research-v2-maintained-source`；实验实质字段逐项保持，旧文本来自固定提交。仅 `framework.lock.json` 是当前公共框架锁，覆盖真实公共依赖；普通文档、测试和候选不再嵌套冻结。官方锁原字节不变。

登记检查开发树；快照冻结公共执行文件、候选源码、合法静态资源、公开模型、入口和参数。源码未提交也按实际字节纳入。新卡绑定快照 ID 与执行/协议版本；派发、服务与心跳检查快照，不回查候选开发目录。缺锁、替换、路径逃逸、参数漂移和工作树模块污染均拒绝。旧卡只能在匹配 Git/原快照下隔离读取，不能获得新执行权限。

活跃实现原地修改，参数变化不复制目录。真实研究先确认授权、租约、布局占用和最早截止；失败和取消仍计预占，暂停不重置。当前非学习串行入口只接受 paired；RL 的公共数值、采样、恢复和导出接口保留，实际训练仍需单独有效授权和通道，不能借普通候选吞掉 mode。

## 离线验证

在 policy 环境运行 `python -B -m unittest discover -s tests/research/golf27 -v`。所有写入夹具使用临时目录；测试不启动仿真、采样、训练或真实动作。缺失真实轨迹只跳过相关用例。正式评分始终使用 60 Hz / 20 Hz / K=1 / 1190 上限和原生早停；正式关节容差 1e-4 rad，0.005 仅诊断，二球确认包括第 3c−1 步。

[公共接口](INTERFACES.md) · [工具说明](TOOLS.json) · [来源](SOURCES.md) · [同步规范](GITHUB_SYNC.md)。历史研究树及独有反例从 [审计基线](https://github.com/mao455/bench/tree/9e7d80f609e15d1b53d089f79141084b42b2e7d8/docs/research) 查阅；不再作为默认待办。
