# golf27 当前一页状态

研究仍在继续，授权golf27-auto-01原连续时钟不变。已完成H001–H007，共28局、33320拍；合规二球0/28（未知0），合规四球0。正式关节容差仍为1e−4rad，0.005rad仅诊断。

最新H007：A/B各2局；合规高尔夫入口A0、B2；高尔夫确认均0；B新增来源改令0。原生且独立严格四球0/4。B首球2/2不能归因为从未触发的来源修复。原审查保留，按批次截止的派生审查已将机制判决改为未知。

当前没有活动仿真或待执行卡。新的完整抓取控制尚未准入，正在做可执行的观测与抓姿重建。几何圆观测器在四个未参与设计的布局上只得到1/32个唯一假设，且错约330mm，已拒绝部署。有限三指抓姿搜索也未找到满足当前条件的方案，不代表任务无解。下一方法需要改变身份观察或接触分配；不得再用完整开局替代缺失的改令证据。

[完整四局表、跨批选择与负结果](AUTO_CURRENT.md)。首批四局表位于该报告开头。本机CURRENT从原账生成：runs/lab/studies/golf27/CURRENT.md。原始轨迹、授权和视频未发布。

后续登记使用scoped_admission，并引用decision_scopes_v2及同输入生产控制的及时改令证明，再由原auto resume执行已登记批次。仅调用resume不会设计或登记新实验。

```bash
.envs/policy/bin/python -m b2d.lab.golf27.auto current
.envs/policy/bin/python -m b2d.lab.golf27.decision_scope_v2 G007
.envs/policy/bin/python -m b2d.lab.golf27.scoped_admission runs/lab/studies/golf27/plans/NEW_PLAN.json
.envs/policy/bin/python -m b2d.lab.golf27.auto resume
```

NEW_PLAN是尚未生成的下一计划占位，不是可直接执行的已有计划。原总预算剩余68个分配名额、80920拍，还须服从实际布局和原墙钟截止；查看CURRENT获得实时秒数。既有宿主普通回合续跑已发生，未验证机器崩溃恢复。
