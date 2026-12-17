# domain27 发现性研究报告

> 发布副本：依据用户随后“重要的md文件和代码文件上传github”的要求整理。原文件及研究冻结记录保留；原始日志、录像和结构化结果仅以本机相对路径注明。来源与校验值见[发布索引](README.md)。 本文为机器分析原文的发布副本；包含短前缀的表行不构成完整配对，解释、更正与终局状态以[最终报告](FINAL_REPORT.md)为准。

开始：2026-12-17 14:09:15 Asia/Shanghai；已登记51/96次非训练尝试，训练0/60000决策。

[方法树](METHOD_TREE.md) · [历史逐路径复盘](HISTORY_REVIEW.md) · 逐局表（仅本机：`runs/lab/studies/domain27/episodes.csv`） · 配对表（仅本机：`runs/lab/studies/domain27/pairs.csv`） · 事前实验卡（仅本机：`runs/lab/studies/domain27/experiment_cards.jsonl`） · 原始结果（仅本机：`runs/lab/studies/domain27/results.jsonl`） · 决策改变（仅本机：`runs/lab/studies/domain27/decisions.jsonl`）

工程结果和研究结果分开：原生/严格成功只按完整原执行计数。未触发、命令未改变和失去定位不能算下游物理反例。独立控制接管由policy.log的原始ACT、限位参考、实际命令、实测q、事件和差分共同核查。

|分区/固定方法|独立完整布局|原生|原生且严格|严格未知|第一球G360|G360且末态保持|95% Wilson区间|
|---|---:|---:|---:|---:|---:|---:|---|
|development/act|4|1|1|0|2|2|[0.045586062644636216, 0.6993639475573634]|
|development/associated_A|3|0|0|0|1|1|[0, 0.5615060804490177]|
|development/associated_B|2|0|0|0|0|0|[0, 0.6576280471103807]|
|development/enclosure_A|1|0|0|0|1|1|[0, 0.7934567085261071]|
|development/native_A|1|0|0|0|0|0|[0, 0.7934567085261071]|
|development/reobserve_B|1|0|0|0|0|0|[0, 0.7934567085261071]|
|development/support_B|1|1|1|0|1|1|[0.20654329147389294, 1]|
|development/verification_B|2|0|0|0|0|0|[0, 0.6576280471103807]|
|validation/act|8|0|0|0|2|2|[0, 0.3244156195108769]|
|validation/native_A|8|0|0|0|2|2|[0, 0.3244156195108769]|
|validation/reobserve_B|8|0|0|0|2|2|[0, 0.3244156195108769]|

区间仅描述有限布局二项计数；不是单条历史的精确成功概率。第一球抬升可达与稳定交接分开。短前缀不在完整局分母。

|布局/分区|A|B|整局配对|第一球G360配对|B独立改令拍数|共同前缀可比|
|---|---|---|---|---|---:|---|
|1620/paired|act|enclosure_A|A_only|both_success|0|None|
|1620/paired|act|support_B|both_success|both_success|0|None|
|1620/paired|enclosure_A|support_B|B_only|both_success|0|None|
|1621/paired|associated_A|associated_B|both_failure|both_failure|33|True|
|1318/probe|associated_A|screen_A|both_failure|both_failure|0|False|
|1318/probe|associated_A|associated_B|both_failure|both_failure|25|False|
|1318/probe|associated_A|verification_B|both_failure|both_failure|14|False|
|1318/probe|associated_B|verification_B|both_failure|both_failure|14|False|
|1621/paired|act|associated_A|both_failure|both_failure|0|None|
|1621/paired|act|associated_B|both_failure|both_failure|33|None|
|1318/probe|act|screen_A|both_failure|both_failure|0|None|
|1318/probe|act|associated_A|both_failure|both_failure|0|None|
|1318/probe|act|associated_B|both_failure|both_failure|25|None|
|1318/probe|act|verification_B|both_failure|both_failure|14|None|
|1312/probe|act|screen_A|both_failure|A_only|0|None|
|1312/probe|act|associated_A|both_failure|both_success|0|None|
|1312/probe|act|verification_B|both_failure|A_only|36|None|
|1312/probe|associated_A|screen_A|both_failure|A_only|0|True|
|1312/probe|associated_A|verification_B|both_failure|A_only|36|True|
|1622/paired|native_A|reobserve_B|both_failure|both_failure|11|False|
|2009/validation|act|native_A|both_failure|both_failure|0|None|
|2009/validation|act|reobserve_B|both_failure|both_failure|0|None|
|2009/validation|native_A|reobserve_B|both_failure|both_failure|0|None|
|2010/validation|native_A|reobserve_B|both_failure|both_failure|0|None|
|2010/validation|act|native_A|both_failure|both_failure|0|None|
|2010/validation|act|reobserve_B|both_failure|both_failure|0|None|
|2011/validation|act|reobserve_B|both_failure|both_success|0|None|
|2011/validation|act|native_A|both_failure|both_success|0|None|
|2011/validation|native_A|reobserve_B|both_failure|both_success|0|None|
|2012/validation|act|native_A|both_failure|B_only|0|None|
|2012/validation|act|reobserve_B|both_failure|B_only|0|None|
|2012/validation|native_A|reobserve_B|both_failure|both_success|0|None|
|2013/validation|native_A|reobserve_B|both_failure|both_failure|11|False|
|2013/validation|act|native_A|both_failure|both_failure|0|None|
|2013/validation|act|reobserve_B|both_failure|both_failure|11|None|
|2014/validation|act|reobserve_B|both_failure|A_only|16|None|
|2014/validation|act|native_A|both_failure|A_only|0|None|
|2014/validation|native_A|reobserve_B|both_failure|both_failure|16|False|
|2015/validation|act|native_A|both_failure|both_failure|0|None|
|2015/validation|act|reobserve_B|both_failure|both_failure|16|None|
|2015/validation|native_A|reobserve_B|both_failure|both_failure|16|False|
|2016/validation|native_A|reobserve_B|both_failure|both_failure|20|False|
|2016/validation|act|native_A|both_failure|both_failure|0|None|
|2016/validation|act|reobserve_B|both_failure|both_failure|20|None|

相同布局指纹不是相同历史；前缀容差q和动作最大差0.03rad，分支时刻差另报。渲染哈希不等时保留其差异，不能用JPEG精确重放ACT。超容差的配对只算布局级工程比较，不能冒充同状态干预。

## 原执行视频

- act / 1620 / native=True strict=pass：原录像（仅本机：`runs/lab/runs/20261217_141157_f8f98575/videos/success/episode_001620.mp4`），run=20261217_141157_f8f98575，snapshot=0d0b70fba3317c791cc41239043b20649d8b301816b6e4eff3e800d2efe8d5a2。
- support_B / 1620 / native=True strict=pass：原录像（仅本机：`runs/lab/runs/20261217_141835_1a99d6e9/videos/success/episode_001620.mp4`），run=20261217_141835_1a99d6e9，snapshot=c81d6ad1e215767a53f8d6039b9c87a9e83ac78dddd9a9e78e97820d9022e296。
- associated_B / 1621 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_142449_835b6629/videos/failure/episode_001621.mp4`），run=20261217_142449_835b6629，snapshot=9db1c7ff8c99e294bb5ed010f4a596e4f1f32fb7492220ffa0f8b0fe1c40506b。
- associated_B / 1318 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_143646_8a489f83/videos/failure/episode_001318.mp4`），run=20261217_143646_8a489f83，snapshot=82cfc4876fd6206b28245334343a9f6728276e3c73b06a2fda0c94064e589d1f。
- verification_B / 1318 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_144009_ae7409cb/videos/failure/episode_001318.mp4`），run=20261217_144009_ae7409cb，snapshot=d6f5e3520d2782b6f501b44028912b7cc8a81fead1261ff1955a93860a461ccc。
- verification_B / 1312 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_145710_77a9c60d/videos/failure/episode_001312.mp4`），run=20261217_145710_77a9c60d，snapshot=c9f7e36f277d3ffebd5d98a7cf670e19d13dc6ceb8aa7921035caef7e4b42957。
- reobserve_B / 1622 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_150410_7cc982d6/videos/failure/episode_001622.mp4`），run=20261217_150410_7cc982d6，snapshot=4df875abb533ef3601a994217709b62536595d4ac37df1d32216755c4eae3fe6。
- act / 2009 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_151014_5651dc58/videos/failure/episode_002009.mp4`），run=20261217_151014_5651dc58，snapshot=7bb38d3ce3d2f218be92ca4302ae297819771a26d32cceb9739b793453166767。
- native_A / 2009 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_151335_88edabca/videos/failure/episode_002009.mp4`），run=20261217_151335_88edabca，snapshot=3ecc057c4dfe15a1c8a08e62dff103f9a979095005bd1fcd830e87a1f6197cae。
- reobserve_B / 2009 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_151703_d826a2b8/videos/failure/episode_002009.mp4`），run=20261217_151703_d826a2b8，snapshot=95e5e0dd7f288901b6083b4d10125e699885e20ce43db47ea2be668595f85c44。
- native_A / 2010 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_152026_b7de9a3f/videos/failure/episode_002010.mp4`），run=20261217_152026_b7de9a3f，snapshot=3ecc057c4dfe15a1c8a08e62dff103f9a979095005bd1fcd830e87a1f6197cae。
- reobserve_B / 2010 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_152351_5a2a0cfe/videos/failure/episode_002010.mp4`），run=20261217_152351_5a2a0cfe，snapshot=95e5e0dd7f288901b6083b4d10125e699885e20ce43db47ea2be668595f85c44。
- act / 2010 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_152731_9c41f779/videos/failure/episode_002010.mp4`），run=20261217_152731_9c41f779，snapshot=7bb38d3ce3d2f218be92ca4302ae297819771a26d32cceb9739b793453166767。
- reobserve_B / 2011 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_153055_a04789a2/videos/failure/episode_002011.mp4`），run=20261217_153055_a04789a2，snapshot=95e5e0dd7f288901b6083b4d10125e699885e20ce43db47ea2be668595f85c44。
- act / 2011 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_153437_f4c77ec5/videos/failure/episode_002011.mp4`），run=20261217_153437_f4c77ec5，snapshot=7bb38d3ce3d2f218be92ca4302ae297819771a26d32cceb9739b793453166767。
- native_A / 2011 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_153752_524a1036/videos/failure/episode_002011.mp4`），run=20261217_153752_524a1036，snapshot=3ecc057c4dfe15a1c8a08e62dff103f9a979095005bd1fcd830e87a1f6197cae。
- act / 2012 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_154123_7fd23a2e/videos/failure/episode_002012.mp4`），run=20261217_154123_7fd23a2e，snapshot=7bb38d3ce3d2f218be92ca4302ae297819771a26d32cceb9739b793453166767。
- native_A / 2012 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_154442_a1ddaa28/videos/failure/episode_002012.mp4`），run=20261217_154442_a1ddaa28，snapshot=3ecc057c4dfe15a1c8a08e62dff103f9a979095005bd1fcd830e87a1f6197cae。
- reobserve_B / 2012 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_154806_eb9cf3f4/videos/failure/episode_002012.mp4`），run=20261217_154806_eb9cf3f4，snapshot=95e5e0dd7f288901b6083b4d10125e699885e20ce43db47ea2be668595f85c44。
- native_A / 2013 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_155139_16bd2cc6/videos/failure/episode_002013.mp4`），run=20261217_155139_16bd2cc6，snapshot=3ecc057c4dfe15a1c8a08e62dff103f9a979095005bd1fcd830e87a1f6197cae。
- reobserve_B / 2013 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_155514_02516d0f/videos/failure/episode_002013.mp4`），run=20261217_155514_02516d0f，snapshot=95e5e0dd7f288901b6083b4d10125e699885e20ce43db47ea2be668595f85c44。
- act / 2013 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_155836_e39cb03a/videos/failure/episode_002013.mp4`），run=20261217_155836_e39cb03a，snapshot=7bb38d3ce3d2f218be92ca4302ae297819771a26d32cceb9739b793453166767。
- reobserve_B / 2014 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_160156_0f5558ca/videos/failure/episode_002014.mp4`），run=20261217_160156_0f5558ca，snapshot=95e5e0dd7f288901b6083b4d10125e699885e20ce43db47ea2be668595f85c44。
- act / 2014 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_160522_9fac51b0/videos/failure/episode_002014.mp4`），run=20261217_160522_9fac51b0，snapshot=7bb38d3ce3d2f218be92ca4302ae297819771a26d32cceb9739b793453166767。
- native_A / 2014 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_160848_1bcabc43/videos/failure/episode_002014.mp4`），run=20261217_160848_1bcabc43，snapshot=3ecc057c4dfe15a1c8a08e62dff103f9a979095005bd1fcd830e87a1f6197cae。
- act / 2015 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_161215_0705d0ed/videos/failure/episode_002015.mp4`），run=20261217_161215_0705d0ed，snapshot=7bb38d3ce3d2f218be92ca4302ae297819771a26d32cceb9739b793453166767。
- native_A / 2015 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_161531_1471d92a/videos/failure/episode_002015.mp4`），run=20261217_161531_1471d92a，snapshot=3ecc057c4dfe15a1c8a08e62dff103f9a979095005bd1fcd830e87a1f6197cae。
- reobserve_B / 2015 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_161859_67d5e53d/videos/failure/episode_002015.mp4`），run=20261217_161859_67d5e53d，snapshot=95e5e0dd7f288901b6083b4d10125e699885e20ce43db47ea2be668595f85c44。
- native_A / 2016 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_162218_cde5cebe/videos/failure/episode_002016.mp4`），run=20261217_162218_cde5cebe，snapshot=3ecc057c4dfe15a1c8a08e62dff103f9a979095005bd1fcd830e87a1f6197cae。
- reobserve_B / 2016 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_162609_40c13971/videos/failure/episode_002016.mp4`），run=20261217_162609_40c13971，snapshot=95e5e0dd7f288901b6083b4d10125e699885e20ce43db47ea2be668595f85c44。
- act / 2016 / native=False strict=fail：原录像（仅本机：`runs/lab/runs/20261217_162926_53f639fc/videos/failure/episode_002016.mp4`），run=20261217_162926_53f639fc，snapshot=7bb38d3ce3d2f218be92ca4302ae297819771a26d32cceb9739b793453166767。

## 适用范围与未知项

只在任务27原生Full开发和一次冻结验证分区执行。无official/holdout，无真机，无RL续训。名义标定、颜色关联、支撑面估计与相机遮挡仍有误差；没有真实接触力。四球后段未到达不能当成后段方法失败样本。未测反事实和未实现路由保持未知。

没有F/H/B独立工作流对照，不能声称本次B会话或LLM方法优越。仿真结果不构成sim-to-real。

## 恢复

```bash
# 在本地 bench 仓库根目录执行；需保留原研究记录与运行环境
source scripts/activate.sh
python -m b2d.lab.domain27 status
python -m b2d.lab.domain27.report
# 只恢复NEXT.md列出的未完成卡；不要重建study或重开验证
```
