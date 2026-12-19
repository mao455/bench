# 控制、成本与复现

[共享实际控制边界](../../../../b2d/lab/handoff27/shape_admission.py) · [候选目录](../../../../research/work/handoff27/B/rep1/shape_entry_ablation_v1) · [自动流程](../../../../b2d/lab/handoff27/recompute.py)

仅改变首次可选预形的接受决定；原生产控制器、候选类与离线回放共用boundary函数。先由原控制器计算并检验，再对取消可选修改后的最终提案验证限位、限速和原路径检查。继承ACT和视觉，不额外调用ACT；缺记录或保护拒绝不伪造改令。S011取消条件未到达的负证据、S008余量失败及原预形研究失败不清空。候选尚未登记或实跑。

S009四条未到达为A035/A043/A045/A053；A036/A040的首故障在400拍以前，当前预形候选无法补救。加A022共21条离线输入，17条真实首分叉、15条在故障前至少2拍，生产父指令最大误差0。实际候选类逐帧与共享边界输出一致。正提前量仅表示时间机会，候选在此期间是否产生足够实动和改善仍未知。

H001已冻结可推翻预测：真实早改令后同类首故障仍在，或者第二球交付丢失，转到接近/抓姿选择；不能继续微调取消门槛。未触发、前缀失配、记录缺失或实际运动不足为弃判，不当新判别。不以局号、真值、接触、未来或评分控制策略。

若另获预算，最小布局级对照为2个新开发布局、AB/BA共4个Full，先固定分配，不按预测挑局。预留4760拍、单次1800s上限共7200s；历史S009单局墙钟中位数230.7s，范围211.7–295.9s，仅作成本参考。若另加2次A/A，预留上限10800s。当前新仿真授权/分配均0，不新起时钟，不启用状态分支诊断、训练、真机、official或holdout。

A003/A004同snapshot、同布局配置，首0拍RGB已不同，q首差10拍（1e−7rad）、命令首差9拍；18/19拍分别过0.03rad。第9拍都选择yaw0/seed0，但端点不同。两次均检查7个候选，用时0.3354/0.3417s，未达到25s墙钟上限；路由代码用固定候选种子、每端点90次求值、总25s墙钟；全局RNG/渲染状态没有完整记录。ACT没有在该早期分叉前被调用，不能把它当首分叉解释。边界新增路径检查的本机温态离线测量中位数1.615ms、最大观察值3.999ms（17条输入各5次），不含ACT/图像解码/仿真，不是真实时限保证。

复现（均离线；不要调用旧研究harvest或更改旧账）：

```bash
.envs/policy/bin/python -m b2d.lab.handoff27.audit
.envs/policy/bin/python -m b2d.lab.handoff27.recompute
.envs/policy/bin/python -m b2d.lab.handoff27.aa_audit
.envs/policy/bin/python -m b2d.lab.handoff27.geometry_screen
.envs/policy/bin/python -m b2d.lab.handoff27.shape_replay
.envs/policy/bin/python -m b2d.lab.handoff27.propose
.envs/policy/bin/python -m b2d.lab.handoff27.artifacts
.envs/policy/bin/python -m b2d.lab.handoff27.publish
.envs/policy/bin/python -m unittest discover -s tests/research/handoff27 -v
```

原账、图像、关节及视频均仅本机。来源摘要：

|本机文件|SHA256|
|---|---|
|`runs/lab/studies/attempt27/results.jsonl`|`8b3e71683405a7295aef6b3dd2ae479882ebbbaa0f40c973a0a6ccd3b37f55d4`|
|`runs/lab/studies/attempt27/evidence.jsonl`|`24d477c16e3c810027aa5ef41c627ba75147c37acf5876e8f44fb426b7274286`|
|`runs/lab/studies/handoff27/input_manifest.json`|`d85aef7e7eb4441903a77e5e98b7ce4782fe191b808ca8bd85c786ea6e0405a7`|
|`runs/lab/studies/handoff27/audit_summary.json`|`89da7d03c97244639bafd5b787fee2f4284212f40423983ae3468d5022f8348d`|
|`runs/lab/studies/handoff27/historical_decision_differences.json`|`198f23e73fb0d1134df0a8138e3f6a8806f7c1b74493e65428ec17c14509c4cb`|
|`runs/lab/studies/handoff27/shape_replay_coverage.json`|`00d63f81dac2b244d73d6b8a0fa11ee1afddb7bff8c37ee968d9283ef76934cf`|
|`runs/lab/studies/handoff27/soccer_timing_comparison.json`|`216947731f5df664cb9f40bde90d74b1d6088b2ec43255db726b546bf1052189`|
|`runs/lab/studies/handoff27/C035_cross_geometry_center_translation.json`|`588545d39963b3aa1fdf401d4f0f8aa2c28931b1170fbbdb02afa751878c5b29`|

23项回归通过，含最终替代指令路径被拒后保持父指令的检查。7段本机视频已点击验证播放。新仿真授权/分配0，旧预算未重开。
