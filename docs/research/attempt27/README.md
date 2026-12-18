# attempt27

用户新授权的独立研究。起时北京时间2026-12-19 02:53:08，截止14:53:08；恢复不重置。单仿真worker，单次1800秒；Full正常开局1190拍、60/20Hz、K=1。训练、official、holdout均未授权。旧reach27、choice27只读。

继承choice27登记器、reserve、快照、进程锁与独立评分；版本化入口`python -m b2d.lab.attempt27`。新增工具只在本研究模块。`select`写入chosen之前必须读取实测问题证据并生成候选问题。源码冻结对照从C035封存一致的v8r复制；仪表层只包围原调用，不额外调用ACT。

本机恢复点：`runs/lab/studies/attempt27/authorization.json`、`experiments.jsonl`、`results.jsonl`。先status、PID和预算，再收割；不重新分配已登记卡。最终公开报告放本目录published，原视频和轨迹仅本机。
