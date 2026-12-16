# bench 工程约束

## GitHub 同步：长期执行要求

用户于 2026-12-16 明确要求：“写入md，每次给我回话，都要把目前的代码更新github”。每轮最终回复前，必须将当前 bench 中尚未发布的可公开源码、Markdown 和必要静态配置提交并推送到公开仓库 [mao455/bench](https://github.com/mao455/bench)，核对本地 HEAD 与远端分支 SHA 一致。没有新变更时仅核验同步状态，不创建空提交。进度消息不单独触发提交；本轮结束前完成同步。此授权持续有效，无需每轮再次询问。

执行细则见 [GitHub 同步规范](docs/research/GITHUB_SYNC.md)。数据、权重、环境、上游 checkout、日志、视频及生成的实验结果保持本地，不纳入提交。不得强推或删除历史实验；同步失败必须在最终回复说明具体阻塞，不得声称已上传。

只在本工程及其 data/.envs/runs 内写入。保留其它研究工程、权重和进程；只在仿真中执行。先读 Codex_Bench2Dex.md。此句所述基础设施范围属于上一阶段。当前研究工作按下方研究入口及用户本轮授权执行。

基线使用锁定的上游机器人、物理、随机化、判据和官方预算。修改上游只能是有版本校验的最小只读审计钩子，并保留 diff。所有下载先生成 revision/路径/字节数清单；选择性下载，保留断点，不能删除旧实验腾空间。Full 评测前必须完成随机化所需的全部资产集合，不能用不完整纹理目录改变抽样分布。

新策略改 b2d/policies/custom.py::Policy.act。动作按运行时名称而不是固定维数映射。严格检查非法值。初始保持和合成模型输入不能冒充任务闭环成功。每次运行独立输出目录，保留失败记录。执行测试、官方 RPC 回环和真实仿真验证，交付时区分已实现、已实际验证及待完成。

<!-- research-v1 boundary -->
## 研究入口

本轮用户授权新增可复现实验框架和受限 RL；协议为 configs/research/protocol.yaml（校验 protocol.lock.json），入口 `python -m b2d.lab`，规范见 docs/research/README.md。旧阶段待办不自动延续。

只新增 b2d/lab、configs/research、docs/research、tests/research、research 与 runs/lab；根文档仅本区入口。上游及已有 Python/脚本/测试、历史结果保持冻结。后续策略开发仅编辑 research/work/<study>/<condition>/<rep>/ 候选；公共工具变更需独立基础设施版本与回归。

只在仿真执行；正式协议/留出/额外付费会话默认不启动。源码发布按上方 GitHub 同步要求执行；它取代早期“不推送仓库”的限制，不改变冻结研究协议的内容、输入权限、分区和实验预算。运行、错误、阴性证据与资源都登记，禁止用短时检查替代完整任务或把夹具当训练。
<!-- end research-v1 boundary -->
