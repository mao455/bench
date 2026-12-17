# skill27：先交付第一球

目标：正常Full开局将乒乓球入箱、释放、实测撤手并留箱；先解决第一球，再做第二球。
放行：同一版本在预定20个全新paired布局，两批分别Q1≥8/10；失败回开发。
不能停：单次成功/反例、工具完成、分支暂停或首球考核失败都不结束研究。
停止：用户叫停、8小时/180尝试资源不足、合规整局终测完成，或已穷尽替代的硬阻塞。
恢复口令：**继续 skill27**。禁止恢复已结束的domain27。

```bash
source scripts/activate.sh
python -m b2d.lab.skill27 status
```

恢复先读本文件与 `runs/lab/studies/skill27/NOW.md`，核对登记器和实际PID。
正在运行则监控；完成但未收割则先补审计；没有进程才执行面板第10行。

## 约束与证据

[执行规则与评分](PLAYBOOK.md)；策略位于 `research/work/skill27/B/rep1/`。
本机动态资料都在 `runs/lab/studies/skill27/`：NOW、METHOD_TREE、EXPERIMENTS、REPORT。
首次时刻固定在session_start.json；重入不重置预算。单worker、每局1800秒。
在线只有五路RGB、实测q、指令及合法历史；离线真值不进策略。
原协议、上游与旧研究冻结不改；新工具独立封锁，新候选独立快照。
Q1需H=360拍加40拍观察；短局不记整局失败。撤手证据不足为未知。
开发优先，不预留固定终测次数。考核不是全局冻结。
