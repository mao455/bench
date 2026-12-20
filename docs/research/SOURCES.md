# 来源与差异

初始来源摘要及研究要求保存在协议的固定历史版本；现行 `protocol.yaml` 明列父提交、摘要与研发规则修订，科学及安全字段保持原值。当前为离线源码维护，不新增实验、训练或外部模型会话。既有实现按公开机制独立构建，不假定专有代码存在。

| 来源 | 借鉴机制 | 本工程差异与来源状态 |
|---|---|---|
| ASL loop/codex/feedback/check | 阶段、上下文、反馈、预算与版本 | 按用户描述实现；未拉源码，许可证未核验，不复制代码 |
| ASPIRE iterative-debugging/evosearch | 失败证据、最小区分、候选分叉 | 单 worker、保留对照；未拉源码 |
| PyRUA-Dex / GrimoDex | 本体/任务技能分离、结构化失败、冻结部署 | 按描述实现，不依赖专有代码 |
| HARBOR | env/train/eval/render、奖励与恢复 | 原生 REMOTE 相邻观测 PPO，未复制框架 |
| AGenCode | 同场景新旧配对、互补与退化 | 额外事前预测；配对严格检查布局 |
| Bench2Dex | 官方环境、RPC、模型、预算 | SHA ef3bbc61446d3bcd0694ab66641a5e992e59031a，保留已有只读审计补丁，不修改上游 |

复用本地已有依赖，未安装新训练库。环境版本见本机已有 bootstrap 记录；本轮不运行 doctor，不把成功 import 当真实训练。独立 Codex 会话默认关闭，模型实际 ID、推理档位和 token 无法直接测量时为 null；不把推荐模型冒充实际执行模型。

独立会话参数核对来源：[OpenAI 官方非交互运行文档](https://developers.openai.com/codex/noninteractive/)，2026-12-16 读取，原始页面哈希在 runs/lab/official_docs/sources.json；本机 codex-cli 0.145.0。仅实现适配器，本轮未启动独立付费会话。CLI 仅事后报告 token，无法严格预先限制美元/token，因此需要硬上限的协议不能启用该后端。
