# reach27：实测改变动作

1. 第一球可靠脱手留箱，机器人几何经复核，随后同局完成后续任务。
2. 先看上批实测再改代码；成功也找反例；异常可能由更早决策造成。
3. IK卡住、绕行或代理改善无交付时，退回仍有选择的位置并实跑不同选择。
4. 算法开放；任务、合法信息、官方物理、执行约束和原评分固定。
5. 每批保留预测→实测→保留/推翻→可执行动作；有价值的合法实验继续。

根目录 `/home/CNS2025331827/docs/bench`。恢复先读 [NOW](../../../runs/lab/studies/reach27/NOW.md)，再 `source scripts/activate.sh; python -m b2d.lab.reach27 resume`。起时与12小时截止只读 `runs/lab/studies/reach27/authorization.json`，重进不重置。旧skill27只读，不运行其status/next。

不可改：官方、旧协议/框架/工具锁、旧证据；仅新reach27命名空间。候选在 `research/work/reach27/B/rep1/`；动态证据在 `runs/lab/studies/reach27/`。详见 [PLAYBOOK](PLAYBOOK.md)。

首球原准入：同版连续5新布局≥4 Q1，再锁20全新paired、两批各≥8 Q1；工程同时按Q1且M。完整终测需同版6新完整局≥4原生且严格、后续已执行，才一次8新validation×P0/候选。首球不算四球。

仅用户叫停、合规终测完成、合法资源无法支持有意义工作或排查替代后硬阻塞才停。平台中断保存进度，不声称完成。恢复口令：继续 reach27。

重要报告公开入口：[报告与核心代码](published/README.md)。每次汇报前更新公开静态报告并核对远端SHA，原始数据和视频留本机。
