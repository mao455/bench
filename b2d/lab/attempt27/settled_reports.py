"""Finalize the original attempt27 window without changing results or allocations."""
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo
from b2d.lab.core import PROJECT, LAB, read, write, sha, lines, verify_framework, verify_snapshot
from b2d.lab.reach27.state import live_pids
from .state import SP, status, verify_tools, candidate_hash


def main():
    current = status()
    assert not current['pending'], 'Unsettled allocations'
    assert current['budget']['remaining_wall_s'] < 1800, 'Do not close an available full-run window'
    cards = lines(SP/'experiments.jsonl')
    results = lines(SP/'results.jsonl')
    assert len(cards) == len(results) == 70
    live = {c['id']: live_pids(LAB/'runs'/c['run_id']) for c in cards}
    assert not any(live.values()), 'Simulation process remains'
    locks = dict(framework=verify_framework(), tools=verify_tools())
    snapshots = set()
    for c in cards:
        assert candidate_hash(c['candidate']) == c['candidate_hash'], c['id']
        if c['snapshot'] not in snapshots:
            verify_snapshot(PROJECT/c['snapshot'])
            snapshots.add(c['snapshot'])
    from .status_reports import main as regenerate
    regenerate()
    dest = PROJECT/'docs/research/attempt27/published'
    stamp = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
    metric = ('末态按序稳定级数是按任务顺序、末窗稳定条件确认的前缀，既不是物理箱内球数，也不是首试成功率。'
              'A069该值为0，但最后记录帧乒乓球和足球仍在箱内；乒乓球1181拍速度0.0802075043m/s超过原0.05m/s阈值，'
              '交付后未发生几何出箱。足球1176拍入箱，但1180–1181拍未静止。原生和严格评分均未改动。')
    outcome = '''S012：参考/候选的末态按序稳定级数均[1,1]，各原生且严格0/2，四局Jfull全部失败。候选实际新改令0/2；两对指令/实测首分叉140/141、142/143拍，早于干预，只能作布局比较。

S013：参考末态按序稳定级数[3,3]、候选[3,0]；各原生且严格0/2，四局Q1∩M和J400通过、Jfull全部失败。A068无消融实改令，A069有30拍真实改令，首次416拍右臂六关节改变，最大差为肘关节−0.01189947rad，候选边界重建误差0。两对指令/实测首分叉41/42、138/139拍，早于干预，不能把终局差归因消融；未证明净收益，不满足预注册扩展条件。

S012四局60Hz最大超限依次为A063 0.677683、A064 1.162170、A065 0.190107、A066 0.659300rad；S013依次为A067 1.897283、A068 1.712794、A069 1.088034、A070 1.342554rad。逐关节部位、时长、实测和指令仍在本机各卡safety_execution_review及原60Hz审计，不以峰值替代全过程。
'''
    accounting = ('70项登记已结清，预留83300拍，训练0；其中67项正常执行，A042在1108拍上游fatal episode错误后截断，'
                  'A001启动故障，A002执行前取消；不能称70局完整物理执行。A026/A036原生早停但严格未知，A042截断严格未知，均保留在各自分母。')
    final = f'''# attempt27 最终一页结论

更新时间：{stamp}。**没有得到合规、稳定提高四球交付的方法，首要性能目标未达到。**

本机视频：`runs/lab/studies/choice27/videos/C035_1830_distal_preshape_v8r.mp4`；原片及三段带拍号片段 `runs/lab/studies/attempt27/media/index.html`；对照与失败反例 `runs/lab/studies/attempt27/videos/index.html`。26个媒体入口均已用浏览器点击并验证播放时间前进，原片和日志不上传。

- {accounting} 原计时02:53:08至14:53:08不变，当前无仿真进程、无待执行卡；剩余时间不足登记单次1800秒上限，完成离线结算，不续开窗口。
- S009同版20新布局Q1∩M为16/20（8/10+8/10），但J400仅18/20、Jfull4/20；原生1/20、原生且严格0/20。数量门槛通过不等于合规或四球资格。S011/S012新分支均0/2实改令；S013候选只有A069实改令，仍未显示净交付改善。
- 决策链是首球规划/反馈、ACT、可选平面修正、预形及保护。未找到显式搬箱目标；A041空手退出高尔夫周期后翻箱并丢失首球，不能追认为有意整理。最早可改决定包括目标来源、未验持球的退出和最终指令的实测可执行性。
- C035首次诊断越界为物理1263步右拇指，处于高尔夫接近；后续右/左小指远端峰在1704/2054步，超限2.497433/1.572925rad，不能都归因足球。四格中H₁×B₁、Hₖ×B₁、Hₖ×Bₖ通过，H₁×Bₖ失败；原组合已经通过，静态几何无法解释首次动态失败，不能宣称后来移球挽救了原抓姿或能主动复现收益。
- 推翻了“举手即持球”“命令几何安全即实测安全”和“只扫越界、重复接近及水平移箱就足够”的假设。独立窗口抽查发现长期停滞；全量几何审计发现4例命令端点清楚而实测交叠。真实反例改变资格/下一方法，同一合法输入也产生实际改令；正常闭环未证明净收益。
- S009的11/20局有可选高尔夫平面修正，6局修正时所选点与目标XY相差>50mm；这使下一实验实际改为S013取消该层。位置差仍受运动和观测年龄混杂，不能直接叫身份错误。A069第416拍真实改令提供接口闭环证据，不能弥补配对前缀失配。
- {metric}
- 自检覆盖615条历史与70条当前登记；677/685有原严格审计，8条缺失。发现15条末态稳定确认缺口，其中25个对象阶段没有几何出箱。箱运动扫描补纯竖直和偏航，不把水平当官方目标。检测器按实测运动、进展、持物和后继状态工作，不以C035或用户点名对象作为触发常数。独立布局视频前冻结排序并抽查未报警窗；C035已知、修复后的设计样本不称盲测。

58项回归通过；70项候选哈希、23个快照及父冻结锁复核通过。仍缺合规的C035越界依赖对照、足球时序/动力学鉴别、无移箱整局对照及多视角确认的全量首试率；没有把这些缺口写成成功。详见[实验分母](EXPERIMENTS.md)、[进展及复现](PROGRESS_REPORT.md)、[方法树](METHOD_TREE.md)与[定义域](DOMAIN_REPORT.md)。

本机结果账SHA256：`{sha(SP/'results.jsonl')}`。
'''
    for name in ['FINAL_REPORT.md', 'CURRENT_STATUS.md']:
        (dest/name).write_text(final)
    (SP/'FINAL_REPORT.md').write_text(final)
    for name in ['PROGRESS_REPORT.md', 'EXPERIMENTS.md', 'METHOD_TREE.md', 'DOMAIN_REPORT.md']:
        p = dest/name
        s = p.read_text().replace('研究继续进行，未获得合格稳定四球方法。','本轮已结算，未获得合格稳定四球方法。')
        s = s.replace('均合计10球','两组末态按序稳定级数均合计10；此和不是物理箱内球数')
        s = s.replace('6局在实改令时所选目标离真实目标超过50mm','6局在实改令时所选点与目标XY相差超过50mm（运动与年龄仍混杂，不直接判身份错误）')
        s += '\n## 本轮最终结算（替代先前进行中状态）\n\n' + accounting + '\n\n' + metric + '\n\n' + outcome
        if name == 'PROGRESS_REPORT.md':
            s += '''
新增离线修复：反馈偏差按实际修改的XY统计，旧三维指标和错误遮挡焦距记录保留并另写修订；原始资格与原生/严格判据不变。末态稳定缺口和纯竖直/偏航运动加入自动问题发现。A001–A004已补回活动证据，总覆盖685登记；箱运动当前缓存678条、7条未知。最初681条扫描新增/提前129例；刷新685条后的99次变化还包含重新收割后的旧事件，不能相加作独立新增问题数。

复现最后对照归因：`.envs/policy/bin/python -m b2d.lab.attempt27.golf_ablation_actual A069`；终态复核：`.envs/policy/bin/python -m b2d.lab.attempt27.terminal_state_audit A069`；媒体点击：`.envs/policy/bin/python -m b2d.lab.attempt27.browser_media_check`；全量回归：`.envs/policy/bin/python -m unittest discover -s tests/research/attempt27 -v`。恢复只读原authorization、FINAL_RECEIPT与RECOVERY，禁止重置起时或据旧队列重跑。

A064/A065多视角告警及未报警窗口已抽查；A067/A069新片可播放，但本次没有补称逐窗人工审阅。A069已用于末态指标修复，不能作该修复的盲验证。统计曝光时间戳、接触力和未记录的旧控制层仍未知。

|本机依据|SHA256|
|---|---|
'''
            for n in ['S012_closed_receipt.json','S013_completed_receipt.json','final_execution_accounting.json','terminal_retention_gap_scan.json','optional_feedback_metric_correction.json','browser_media_playback_receipt.json','final_regressions.log']:
                s += f'|`runs/lab/studies/attempt27/{n}`|`{sha(SP/n)}`|\n'
        p.write_text(s)
    (dest/'CANDIDATE_DELTAS.md').write_text('''# 注册候选的外部补充说明

已登记候选及快照未改写，内部继承的PROVENANCE不是新增差异清单。本补充对应S012/S013，登记哈希以原cards和快照为准。

|候选|新增控制差异|保留与实际证据|
|---|---|---|
|phase_reference_v1|复用phase_guard.py，对14个有限臂/手相位角点检查，并选择有界制动|原硬保护保留；同输入可改令，S012新局未改令，均Jfull失败|
|golf_overlay_ablation_v1|复用golf_admission.py，取消400拍后可选高尔夫XY反馈；仍计算原观察器|ACT、预形、限位限速及几何保护保留；A069从416拍起30次实改令，无净收益|

新记录不额外调用ACT；逐层归因采用实际生产控制函数。公共离线报告、末态审计与问题发现器修订未修改冻结候选或原始评分。新helper内容的登记版本见各卡prediction_sources及独立归因回执。
''')
    if not (SP/'RECOVERY_before_settlement.json').exists():
        (SP/'RECOVERY_before_settlement.json').write_bytes((SP/'RECOVERY.json').read_bytes())
    receipt = dict(updated_at=stamp, reason='All allocations settled; remaining original window cannot reserve a 1800-second run; offline review completed with documented scientific gaps', achieved=False, status=current, live_processes=[], locks=locks, checked_cards=len(cards), checked_snapshots=len(snapshots), result_sha256=sha(SP/'results.jsonl'), clock_reset=False, publication_sha=None)
    write(SP/'FINAL_RECEIPT.json', receipt)
    write(SP/'RECOVERY.json', dict(**receipt, next_work='Read-only recovery; original window cannot be renewed without a new user authorization. No pending simulations.', known_limits=['No qualified four-ball improvement','No matched-prefix causal evidence for latest layout comparisons','C035 compliant dependence test absent','Attempt counts remain provisional'], local_evidence=dict(original='runs/lab/studies/choice27/videos/C035_1830_distal_preshape_v8r.mp4', clips='runs/lab/studies/attempt27/media/index.html', comparisons='runs/lab/studies/attempt27/videos/index.html')))
    print('settled',len(results),'allocations; no performance qualification; original deadline unchanged')

if __name__ == '__main__':
    main()
