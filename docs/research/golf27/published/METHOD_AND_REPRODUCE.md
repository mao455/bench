# 执行、冻结与复现

> 此页保留首次离线准备时的状态；当前授权、执行和结果见 [AUTO_STATUS.md](AUTO_STATUS.md) 与本机 CURRENT.md。下文“未授权”不代表当前状态。

当前状态：无独立仿真授权，未登记、未运行、无新视频。运行入口不会借用 attempt27/handoff27 的旧预算。旧拒绝逻辑仍在原文件。

|预定槽位|布局预览（未占用）|候选|状态|
|---|---:|---|---|
|1|1927|A support_source_v1|未授权、未登记|
|2|1927|B shape_entry_ablation_v1|未授权、未登记|
|3|1928|B shape_entry_ablation_v1|未授权、未登记|
|4|1928|A support_source_v1|未授权、未登记|

取得明确新授权后，登记器重新读取真实占用，取两个连续空闲paired开发布局，一次冻结AB、BA四项。布局预览不构成预留。新授权记录必须属于golf27，包含用户授权原文/引用、独立授权ID、最大局数/策略步/连续墙钟秒数、单局上限≤1800秒、单worker、paired、训练0。没有默认续开12小时。记录写入本机 `runs/lab/studies/golf27/authorization.json`；本轮该文件保持 `simulation_authorized:false`。

登记先持久化四项分配意图，再使用原reserve及快照；取消、失败和部分登记占用全部保留。时钟只在第一项通过全部执行检查并将进入原执行器时建立，后续读取相同起点和截止；授权或时钟不一致拒绝恢复。运行使用全局worker锁，原资产/上游/协议/源码锁，原RPC，原生早停，1190拍、60/20Hz、K1。`execution-v1.2.json` 单独冻结golf27与依赖，任何旧研究锁不能作为新执行锁。

本机仓库根目录执行：

```bash
.envs/policy/bin/python -m b2d.lab.golf27 prepare
.envs/policy/bin/python -m b2d.lab.golf27 status
.envs/policy/bin/python -m b2d.lab.golf27.joints
.envs/policy/bin/python -m b2d.lab.golf27.replay
.envs/policy/bin/python -m b2d.lab.golf27.artifacts
.envs/policy/bin/python -m unittest discover -s tests/research/golf27 -v
.envs/policy/bin/python -m unittest discover -s tests/research/handoff27 -v
```

仅在新的明确授权已经记录后，才可使用以下执行入口；在当前状态执行register将拒绝，且不占用布局或启动时钟：

```bash
.envs/policy/bin/python -m b2d.lab.golf27 register
.envs/policy/bin/python -m b2d.lab.golf27 run G001
.envs/policy/bin/python -m b2d.lab.golf27 run G002
.envs/policy/bin/python -m b2d.lab.golf27 run G003
.envs/policy/bin/python -m b2d.lab.golf27 run G004
.envs/policy/bin/python -m b2d.lab.golf27 review G001
```

每局自动收割。中断先status核PID；已有run仅收割，不重跑。`harvest Gxxx`可补齐原评分完成后尚缺的关节审计；四条记录齐备才生成一份批次审查。旧研究没有平行手填账。审查一旦冻结不可覆盖，证据变更须另立明确修订。后续实验的具体登记须在首批证据后进行，本版只准备H001。

采集继续保存原五路RGB、q、ACT原输出/等价角/裁剪及动作层。新增 `audit/golf27_layers.jsonl`记录原预形输入、原预形输出、共享boundary返回值、保护拒绝原因与最终发令。实际调用一次原函数；没有额外ACT、IK或视觉调用。若后续层又覆盖受改关节，不把局部提案差认作最终改令。记录包装的输出等同性已由历史实际候选类回放检验；新增日志耗时在闭环中是否改变时间敏感求解仍需实跑检验。

预注册阈值在 [observations-v1.json](../../../../configs/research/golf27/observations-v1.json)。正式1e−4rad、诊断0.005rad各自检查；确认拍c截至物理步3c−1（包含），同时验初态q。前缀沿用0.03rad、2拍并检查五路图像、估计与控制历史、ACT提案。RGB在干预前不同则只做布局级结果；不通过平移时间或重复回放制造反事实。真实实动阈值≥0.03rad，同时大于该对干预前差异+0.005rad，持续3物理步，至少提前6步。A/A初始0–8拍这些手指q差0但RGB第0拍已分叉，不能拿它声称有有效的闭环噪声标定；阈值只是保守分辨门槛，不能替代足够接触作用的证据。

预计四局预分配4760策略步，单局最大1800秒、四局上限7200秒；旧S009墙钟只能作成本参考，不能保证新时钟充足。无预算时仅上述离线命令可执行。当前原始视频不存在新增项，不能拿旧录像作新A/B闭环证据。

[入口代码](../../../../b2d/lab/golf27/state.py) · [执行器](../../../../b2d/lab/golf27/runner.py) · [收割与回溯](../../../../b2d/lab/golf27/decisions.py) · [测试](../../../../tests/research/golf27/test_execution.py)。


补充ACT对齐窗口可由已生成记录复算；它按真实接管拍对齐，并不声称两个开局前缀匹配：

```bash
.envs/policy/bin/python - <<'PYCODE'
import numpy as np
from b2d.lab.core import read, LAB
p=LAB/'studies/golf27'
records=read(p/'focused_context.json')['records']
for ref in records[:3]:
    for control in records[3:]:
        if ref['ACT_entry'] is None or control['ACT_entry'] is None:continue
        r=read(p/'joint_records'/f"{control['card']}.json")
        layout=read(LAB/'runs'/r['run']/f"audit/layout_episode_{r['layout']:06d}.json")
        x=np.load(p/'joint_records'/f"{control['card']}.npz")
        j=layout['active_joint_names'].index('right_finger1_joint2')
        start=3*control['ACT_entry']
        end=min(len(x['ex60']),3*(control['ACT_entry']+ref['golf_confirm']-ref['ACT_entry']))
        e=x['ex60'][start:end,j]
        print(ref['card'],control['card'],start,end-1,float(e.max()),float((e>1e-4).sum()/60),float((e>.005).sum()/60))
PYCODE
```
