> 静态公开副本，发布于 2026-12-18。原始执行证据留在实验机；仅本机路径不是 GitHub 下载链接。研究已停止，历史“当前/待执行”措辞不代表后台仍在运行。最终结论以[最终报告](FINAL_REPORT.md)为准。

# reach27 实验卡与判决摘要

115张预登记卡、111张已运行判决、4张启动前取消但保留计费。下列内容从不可变登记记录提取；不上传原始轨迹、机器环境或快照目录。所有预测保留原文，字面满足不代表机制触发。

## R001 · GEOMETRY_BASELINE

版本 `baseline_v41`；类别 `AA_first`；布局 `[1713]`；每局 `400` 拍；run `20261217_234229_6c42777f`；内容哈希 `66163817816e8a64a502e0290cf57a53651348f5d4ed21249035180890fdc24e`。

父决策：policy.py clearance→approach direction selection before incremental local IK
改变自由度：unchanged baseline A/A。改动：原样复制v41，内容哈希相同；先量A/A漂移，不把旧成绩移入新研究
H1：固定方位与局部解支导致旧轨迹自相交，在新布局也会出现
H2：旧记录或特定布局现象，新布局不会相交；A/A差异可能破坏同状态比较
事前预测：`{"metric": "intersection_episodes", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.offline plan
判决：`{"verdict": "refuted", "metric": "intersection_episodes", "observed": 0, "predicted": {"metric": "intersection_episodes", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "Q1_count": 0, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 0, "closed_episodes": 0, "released_episodes": 0, "visible_decisions": 18}`。

## R002 · GEOMETRY_BASELINE

版本 `baseline_v41`；类别 `AA_repeat`；布局 `[1713]`；每局 `400` 拍；run `20261217_234229_30da0488`；内容哈希 `66163817816e8a64a502e0290cf57a53651348f5d4ed21249035180890fdc24e`。

父决策：policy.py clearance→approach direction selection before incremental local IK
改变自由度：unchanged baseline A/A。改动：原样复制v41，内容哈希相同；先量A/A漂移，不把旧成绩移入新研究
H1：固定方位与局部解支导致旧轨迹自相交，在新布局也会出现
H2：旧记录或特定布局现象，新布局不会相交；A/A差异可能破坏同状态比较
事前预测：`{"metric": "intersection_episodes", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.offline plan
判决：`{"verdict": "supported", "metric": "intersection_episodes", "observed": 1, "predicted": {"metric": "intersection_episodes", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "Q1_count": 0, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 1, "closed_episodes": 0, "released_episodes": 0, "visible_decisions": 9}`。

## R003 · JOINT_ROUTE

版本 `route_v1`；类别 `paired_candidate_first`；布局 `[1714]`；每局 `400` 拍；run `20261217_234956_8dab8da2`；内容哈希 `649127b48cd0f5b4c77f87a243967e4664afb7c36f89e95401c0d230ef35c864`。

父决策：policy.py clearance: choose a complete joint branch before issuing local IK increments
改变自由度：complete path and IK branch; same grasp yaw first; finite yaw alternatives only if no full nominal route。改动：规划实测起点→预抓→下降→试抬→运输的名义自碰撞可行分支；执行首段限速关节路线，其余v41保持；真值不进策略
H1：局部限速单初值选择导致自相交；同姿不同完整路径可减少M失败
H2：同姿解支仍失败或物体观测/抓持误差主导，几何改善不会带来Q1交付
事前预测：`{"metric": "intersection_episodes", "op": "==", "value": 0}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.offline plan
判决：`{"verdict": "supported", "metric": "intersection_episodes", "observed": 0, "predicted": {"metric": "intersection_episodes", "op": "==", "value": 0}}`。
实际汇总：`{"episodes": 1, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 359}`。

## R004 · JOINT_ROUTE

版本 `baseline_v41`；类别 `paired_parent_second`；布局 `[1714]`；每局 `400` 拍；run `20261217_234957_ff5af43e`；内容哈希 `66163817816e8a64a502e0290cf57a53651348f5d4ed21249035180890fdc24e`。

父决策：policy.py clearance: choose a complete joint branch before issuing local IK increments
改变自由度：complete path and IK branch; same grasp yaw first; finite yaw alternatives only if no full nominal route。改动：规划实测起点→预抓→下降→试抬→运输的名义自碰撞可行分支；执行首段限速关节路线，其余v41保持；真值不进策略
H1：局部限速单初值选择导致自相交；同姿不同完整路径可减少M失败
H2：同姿解支仍失败或物体观测/抓持误差主导，几何改善不会带来Q1交付
事前预测：`{"metric": "intersection_episodes", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.offline plan
判决：`{"verdict": "supported", "metric": "intersection_episodes", "observed": 1, "predicted": {"metric": "intersection_episodes", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "Q1_count": 1, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 1, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 360}`。

## R005 · JOINT_ROUTE

版本 `baseline_v41`；类别 `paired_parent_first`；布局 `[1715]`；每局 `400` 拍；run `20261217_234957_e1bce6a1`；内容哈希 `66163817816e8a64a502e0290cf57a53651348f5d4ed21249035180890fdc24e`。

父决策：policy.py clearance: choose a complete joint branch before issuing local IK increments
改变自由度：complete path and IK branch; same grasp yaw first; finite yaw alternatives only if no full nominal route。改动：规划实测起点→预抓→下降→试抬→运输的名义自碰撞可行分支；执行首段限速关节路线，其余v41保持；真值不进策略
H1：局部限速单初值选择导致自相交；同姿不同完整路径可减少M失败
H2：同姿解支仍失败或物体观测/抓持误差主导，几何改善不会带来Q1交付
事前预测：`{"metric": "intersection_episodes", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.offline plan
判决：`{"verdict": "supported", "metric": "intersection_episodes", "observed": 1, "predicted": {"metric": "intersection_episodes", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "Q1_count": 1, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 1, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 373}`。

## R006 · JOINT_ROUTE

版本 `route_v1`；类别 `paired_candidate_second`；布局 `[1715]`；每局 `400` 拍；run `20261217_234957_0ce96d4e`；内容哈希 `649127b48cd0f5b4c77f87a243967e4664afb7c36f89e95401c0d230ef35c864`。

父决策：policy.py clearance: choose a complete joint branch before issuing local IK increments
改变自由度：complete path and IK branch; same grasp yaw first; finite yaw alternatives only if no full nominal route。改动：规划实测起点→预抓→下降→试抬→运输的名义自碰撞可行分支；执行首段限速关节路线，其余v41保持；真值不进策略
H1：局部限速单初值选择导致自相交；同姿不同完整路径可减少M失败
H2：同姿解支仍失败或物体观测/抓持误差主导，几何改善不会带来Q1交付
事前预测：`{"metric": "intersection_episodes", "op": "==", "value": 0}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.offline plan
判决：`{"verdict": "supported", "metric": "intersection_episodes", "observed": 0, "predicted": {"metric": "intersection_episodes", "op": "==", "value": 0}}`。
实际汇总：`{"episodes": 1, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 389}`。

## R007 · ROUTE_DOMAIN

版本 `route_v1`；类别 `five_new_basis`；布局 `[1716, 1717, 1718, 1719, 1720]`；每局 `400` 拍；run `20261217_235719_ab7bd686`；内容哈希 `649127b48cd0f5b4c77f87a243967e4664afb7c36f89e95401c0d230ef35c864`。

父决策：complete nominal joint path before approach; preserve v41 capture and release
改变自由度：unchanged route_v1 prospective five-layout basis。改动：不改代码、配置、权重与M；连续5新paired布局，候选先执行，逐局可见性/名义路径条件先记录再对结果
H1：同姿完整路线的实测几何与交付改进可在至少4/5连续新布局保留
H2：感知/接近边界或动态跟随造成至少2局Q1且M不通过
事前预测：`{"metric": "Q1_and_M_count", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "supported", "metric": "Q1_and_M_count", "observed": 5, "predicted": {"metric": "Q1_and_M_count", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 5, "Q1_count": 5, "M_count": 5, "Q1_and_M_count": 5, "intersection_episodes": 0, "closed_episodes": 5, "released_episodes": 5, "visible_decisions": 1836}`。

## Q011 · FIRST_BALL_ASSESSMENT

版本 `route_v1`；类别 `assessment`；布局 `[1721, 1722, 1723, 1724, 1725, 1726, 1727, 1728, 1729, 1730]`；每局 `400` 拍；run `20261218_000436_c66825b8`；内容哈希 `649127b48cd0f5b4c77f87a243967e4664afb7c36f89e95401c0d230ef35c864`。

父决策：frozen route/capture/transport policy
改变自由度：unchanged full controller and scoring。改动：锁定代码、配置、权重、布局、Q1/M，20新布局分10+10，中途不调参
H1：同版每批10新布局至少8次Q1且M
H2：感知、保持或几何边界使该批至少3个不通过
事前预测：`{"metric": "Q1_and_M_count", "op": ">=", "value": 8}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "supported", "metric": "Q1_and_M_count", "observed": 8, "predicted": {"metric": "Q1_and_M_count", "op": ">=", "value": 8}}`。
实际汇总：`{"episodes": 10, "Q1_count": 8, "M_count": 8, "Q1_and_M_count": 8, "intersection_episodes": 0, "closed_episodes": 9, "released_episodes": 8, "visible_decisions": 3376}`。

## Q012 · FIRST_BALL_ASSESSMENT

版本 `route_v1`；类别 `assessment`；布局 `[1731, 1732, 1733, 1734, 1735, 1736, 1737, 1738, 1739, 1740]`；每局 `400` 拍；run `20261218_000436_52fc4154`；内容哈希 `649127b48cd0f5b4c77f87a243967e4664afb7c36f89e95401c0d230ef35c864`。

父决策：frozen route/capture/transport policy
改变自由度：unchanged full controller and scoring。改动：锁定代码、配置、权重、布局、Q1/M，20新布局分10+10，中途不调参
H1：同版每批10新布局至少8次Q1且M
H2：感知、保持或几何边界使该批至少3个不通过
事前预测：`{"metric": "Q1_and_M_count", "op": ">=", "value": 8}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "supported", "metric": "Q1_and_M_count", "observed": 8, "predicted": {"metric": "Q1_and_M_count", "op": ">=", "value": 8}}`。
实际汇总：`{"episodes": 10, "Q1_count": 8, "M_count": 8, "Q1_and_M_count": 8, "intersection_episodes": 0, "closed_episodes": 8, "released_episodes": 8, "visible_decisions": 3152}`。

## R008 · LATER_SKILL_HANDOFF

版本 `act_handoff_v2`；类别 `full_handoff_candidate`；布局 `[1741]`；每局 `1190` 拍；run `20261218_005043_be8febbc`；内容哈希 `b53bd3fb3a4159f053bc2d2022796570fcc40312fc5076ac18d95431d11dea5e`。

父决策：retain after400 with measured open hand and legal recent sphere/box relation
改变自由度：downstream controller ownership from actual state; first400 unchanged。改动：同一新布局正常Full1190拍；候选在首球实测撤手后接管，不重置、不注入演示状态；父版本原样全预算对照
H1：已交付首球的实测状态与当前RGB足以让冻结ACT在剩余预算接管高尔夫球及后续动作
H2：关节分支/观测历史分布失配会导致无效动作、几何拒绝或无法交付第二球
事前预测：`{"metric": "max_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "max_ordered_stages", "observed": 1, "predicted": {"metric": "max_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 787, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 394}`。

## R009 · LATER_SKILL_HANDOFF

版本 `route_v1`；类别 `full_same_layout_parent`；布局 `[1741]`；每局 `1190` 拍；run `20261218_005043_eb43bae3`；内容哈希 `649127b48cd0f5b4c77f87a243967e4664afb7c36f89e95401c0d230ef35c864`。

父决策：retain after400 with measured open hand and legal recent sphere/box relation
改变自由度：downstream controller ownership from actual state; first400 unchanged。改动：同一新布局正常Full1190拍；候选在首球实测撤手后接管，不重置、不注入演示状态；父版本原样全预算对照
H1：已交付首球的实测状态与当前RGB足以让冻结ACT在剩余预算接管高尔夫球及后续动作
H2：关节分支/观测历史分布失配会导致无效动作、几何拒绝或无法交付第二球
事前预测：`{"metric": "max_ordered_stages", "op": "==", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "supported", "metric": "max_ordered_stages", "observed": 1, "predicted": {"metric": "max_ordered_stages", "op": "==", "value": 1}}`。
实际汇总：`{"episodes": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 0, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 1181}`。

## R010 · EMPTY_HAND_HANDOFF_BRIDGE

版本 `bridge_handoff_v3`；类别 `full_handoff_pair`；布局 `[1742]`；每局 `1190` 拍；run `20261218_011719_8a994733`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：controller.py retain→ACT ownership; replace direct learned transition by measured-arrival continuous empty-hand route
改变自由度：empty-hand pre-handoff posture and full path; first400 unchanged。改动：candidate empty-hand bridge versus immutable act_handoff_v2, full1190; no reset or state injection
H1：名义避箱桥接使接管后前150拍箱移位不超过20mm并在1190拍内至少交付第二球
H2：桥接可减少早期箱移动但ACT阶段/释放分布仍失配，不能交付第二球；则转到后续抓持运输控制的更上游
事前预测：`{"metric": "max_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R010
判决：`{"verdict": "refuted", "metric": "max_ordered_stages", "observed": 1, "predicted": {"metric": "max_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 723, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 356}`。

## R011 · EMPTY_HAND_HANDOFF_BRIDGE

版本 `act_handoff_v2`；类别 `full_handoff_pair`；布局 `[1742]`；每局 `1190` 拍；run `20261218_011719_e6f52723`；内容哈希 `b53bd3fb3a4159f053bc2d2022796570fcc40312fc5076ac18d95431d11dea5e`。

父决策：controller.py retain→ACT ownership; replace direct learned transition by measured-arrival continuous empty-hand route
改变自由度：empty-hand pre-handoff posture and full path; first400 unchanged。改动：candidate empty-hand bridge versus immutable act_handoff_v2, full1190; no reset or state injection
H1：名义避箱桥接使接管后前150拍箱移位不超过20mm并在1190拍内至少交付第二球
H2：桥接可减少早期箱移动但ACT阶段/释放分布仍失配，不能交付第二球；则转到后续抓持运输控制的更上游
事前预测：`{"metric": "max_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R011
判决：`{"verdict": "refuted", "metric": "max_ordered_stages", "observed": 1, "predicted": {"metric": "max_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 787, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 354}`。

## R012 · EMPTY_HAND_HANDOFF_BRIDGE

版本 `act_handoff_v2`；类别 `full_handoff_reverse_pair`；布局 `[1743]`；每局 `1190` 拍；run `20261218_012421_e28295e2`；内容哈希 `b53bd3fb3a4159f053bc2d2022796570fcc40312fc5076ac18d95431d11dea5e`。

父决策：controller.py retain→ACT ownership; replace direct learned transition by measured-arrival continuous empty-hand route
改变自由度：empty-hand pre-handoff posture and full path; first400 unchanged。改动：new-layout reverse-order boundary replication; no parameter changes; R010 proxy improved but golf capture failed
H1：桥接减少移箱且第二球入箱的前瞻条件在新布局仍待检验；路径通过不代表抓持成功
H2：R010的稳定空手接管不能修复ACT抓持误差；第二次仍无下游收益则撤销继续桥接调参的默认资格
事前预测：`{"metric": "max_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R012
判决：`{"verdict": "refuted", "metric": "max_ordered_stages", "observed": 1, "predicted": {"metric": "max_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 304, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 346}`。

## R013 · EMPTY_HAND_HANDOFF_BRIDGE

版本 `bridge_handoff_v3`；类别 `full_handoff_reverse_pair`；布局 `[1743]`；每局 `1190` 拍；run `20261218_012421_5f3f2740`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：controller.py retain→ACT ownership; replace direct learned transition by measured-arrival continuous empty-hand route
改变自由度：empty-hand pre-handoff posture and full path; first400 unchanged。改动：new-layout reverse-order boundary replication; no parameter changes; R010 proxy improved but golf capture failed
H1：桥接减少移箱且第二球入箱的前瞻条件在新布局仍待检验；路径通过不代表抓持成功
H2：R010的稳定空手接管不能修复ACT抓持误差；第二次仍无下游收益则撤销继续桥接调参的默认资格
事前预测：`{"metric": "max_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R013
判决：`{"verdict": "supported", "metric": "max_ordered_stages", "observed": 3, "predicted": {"metric": "max_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 721, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 346}`。

## R014 · SECOND_SPHERE_VISUAL_CONTROL

版本 `golf_visual_v4`；类别 `full_new_skill_pair`；布局 `[1744]`；每局 `1190` 拍；run `20261218_013224_57081ecd`；内容哈希 `7dab346d4f5233a4c55daa28d746f1fbca79499ec7f9e6194257515e88fd4579`。

父决策：bridge measured arrival→downstream action ownership in controller.py; replace frozen ACT continuation by observed target and trial-lift event
改变自由度：downstream grasp/transport action space and event feedback; first400 frozen。改动：same first400 and bridge; separate second-sphere visual controller with legal historical nominal tip cavity versus unchanged bridge+ACT
H1：在线小白球定位与实测试抬门控能纠正ACT空手运输并在1190拍内交付第二球
H2：名义空腔/视觉尺度仍不足以建立承重；虽路线可行仍会闭合或试抬失败，须回抓持几何或定位
事前预测：`{"metric": "max_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R014
判决：`{"verdict": "refuted", "metric": "max_ordered_stages", "observed": 1, "predicted": {"metric": "max_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 401}`。

## R015 · SECOND_SPHERE_VISUAL_CONTROL

版本 `bridge_handoff_v3`；类别 `full_new_skill_pair`；布局 `[1744]`；每局 `1190` 拍；run `20261218_013224_ec476a16`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：bridge measured arrival→downstream action ownership in controller.py; replace frozen ACT continuation by observed target and trial-lift event
改变自由度：downstream grasp/transport action space and event feedback; first400 frozen。改动：same first400 and bridge; separate second-sphere visual controller with legal historical nominal tip cavity versus unchanged bridge+ACT
H1：在线小白球定位与实测试抬门控能纠正ACT空手运输并在1190拍内交付第二球
H2：名义空腔/视觉尺度仍不足以建立承重；虽路线可行仍会闭合或试抬失败，须回抓持几何或定位
事前预测：`{"metric": "max_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R015
判决：`{"verdict": "refuted", "metric": "max_ordered_stages", "observed": 1, "predicted": {"metric": "max_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 724, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 398}`。

## R016 · SECOND_OBSERVATION_REPRESENTATION

版本 `golf_visual_v4`；类别 `full_observation_pair`；布局 `[1745]`；每局 `1190` 拍；run `20261218_014627_36e6e3eb`；内容哈希 `7dab346d4f5233a4c55daa28d746f1fbca79499ec7f9e6194257515e88fd4579`。

父决策：before ACT-specific bridge and before circle top30 truncation; preserve available post-withdrawal view and compare all geometric candidates
改变自由度：second-skill entry posture and visual candidate representation; first400 frozen; same nominal grasp and release controller。改动：v5 combines support-plane RGB geometry, all circle proposals and direct independent handover; v4 immutable control; closed-loop not geometric replay
H1：取消不必要桥接并由RGB双目支撑面/圆边联合定位，在1190拍内完成第二球稳定入箱；对照可能继续等看见或错认
H2：即使定位和闭合提前，名义抓持空腔或小球承重仍会使试抬失败；回抓持而非继续可见率调参
事前预测：`{"metric": "max_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R016
判决：`{"verdict": "refuted", "metric": "max_ordered_stages", "observed": 1, "predicted": {"metric": "max_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 396}`。

## R017 · SECOND_OBSERVATION_REPRESENTATION

版本 `golf_observe_v5`；类别 `full_observation_pair`；布局 `[1745]`；每局 `1190` 拍；run `20261218_014628_e21e003e`；内容哈希 `407dfe4e7649155566d6c529fcfecb94d7d7ba61fc65209ebdf281ff5504fc11`。

父决策：before ACT-specific bridge and before circle top30 truncation; preserve available post-withdrawal view and compare all geometric candidates
改变自由度：second-skill entry posture and visual candidate representation; first400 frozen; same nominal grasp and release controller。改动：v5 combines support-plane RGB geometry, all circle proposals and direct independent handover; v4 immutable control; closed-loop not geometric replay
H1：取消不必要桥接并由RGB双目支撑面/圆边联合定位，在1190拍内完成第二球稳定入箱；对照可能继续等看见或错认
H2：即使定位和闭合提前，名义抓持空腔或小球承重仍会使试抬失败；回抓持而非继续可见率调参
事前预测：`{"metric": "max_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R017
判决：`{"verdict": "refuted", "metric": "max_ordered_stages", "observed": 1, "predicted": {"metric": "max_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 786, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 875}`。

## R018 · GOAL_SET_BEFORE_SINGLE_IK_TARGET

版本 `golf_goalset_v6`；类别 `full_goalset_pair`；布局 `[1746]`；每局 `1190` 拍；run `20261218_020125_42296bff`；内容哈希 `7d077279342c8ca411f06339fb6e07007ee72972f16508593b06ffd8aac046fc`。

父决策：golf_vision.orange max(out) and fixed-identity local IK; retain legal RGB goal set through support, robot visibility and full-route screening
改变自由度：joint goal and feasible route choice instead of one image argmax; missing observation cannot silently select a distant identity。改动：v6 legal goal-set selection versus immutable v5; same first400, grasp prior, task physics, command constraints and scoring
H1：当前RGB候选集合经支撑面/机器人遮挡/完整路线筛选后，可避免远处亮斑唯一目标，并在1190拍内交付第二球
H2：目标及路线改善仍不足以形成抓持；到闭合后若试抬或运输失败，返回抓持空腔与执行反馈
事前预测：`{"metric": "max_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R018
判决：`{"verdict": "refuted", "metric": "max_ordered_stages", "observed": 1, "predicted": {"metric": "max_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 786, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 428}`。

## R019 · GOAL_SET_BEFORE_SINGLE_IK_TARGET

版本 `golf_observe_v5`；类别 `full_goalset_pair`；布局 `[1746]`；每局 `1190` 拍；run `20261218_020125_36e5adc9`；内容哈希 `407dfe4e7649155566d6c529fcfecb94d7d7ba61fc65209ebdf281ff5504fc11`。

父决策：golf_vision.orange max(out) and fixed-identity local IK; retain legal RGB goal set through support, robot visibility and full-route screening
改变自由度：joint goal and feasible route choice instead of one image argmax; missing observation cannot silently select a distant identity。改动：v6 legal goal-set selection versus immutable v5; same first400, grasp prior, task physics, command constraints and scoring
H1：当前RGB候选集合经支撑面/机器人遮挡/完整路线筛选后，可避免远处亮斑唯一目标，并在1190拍内交付第二球
H2：目标及路线改善仍不足以形成抓持；到闭合后若试抬或运输失败，返回抓持空腔与执行反馈
事前预测：`{"metric": "max_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R019
判决：`{"verdict": "refuted", "metric": "max_ordered_stages", "observed": 1, "predicted": {"metric": "max_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 786, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 533}`。

## R020 · NATIVE_ACT_COORDINATION

版本 `bridge_handoff_v3`；类别 `full_native_action_pair`；布局 `[1747]`；每局 `1190` 拍；run `20261218_021334_00ebf601`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：handoff_base.py per-joint projection of native ACT arm/finger targets after measured bridge arrival
改变自由度：remove artificial independent slew projection; preserve native learned coordination, runtime limits and full nominal segment check。改动：same admitted first400 and same checked bridge; direct frozen ACT absolute targets instead of added0.04/0.08 per-joint slew; nominal interpolation<=0.03rad and runtime joint limits remain
H1：附加逐关节投影打乱ACT动作协调；解除后同布局最终仍留箱的有序球数比父版至少多1，并至少达到2球
H2：主要瓶颈在观测/抓持或实际接触；即使命令投影差异被消除，最终留箱任务数不增加
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R020
判决：`{"verdict": "unknown", "metric": "max_retained_ordered_stages", "reason": "Native cameras missing in all five startup attempts; policy never executed and no trajectory/terminal score exists"}`。
实际汇总：`{"episodes": 1, "max_retained_ordered_stages": 0, "max_ordered_stages": 0, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 0, "geometry_unknown_count": 1, "Q1_count": 0, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 0, "closed_episodes": 0, "released_episodes": 0, "visible_decisions": 0}`。
原记录判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 0, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`；按只追加纠正账 review_corrections.jsonl 改为未知，缺原生轨迹不能当实测反例。

## R021 · NATIVE_ACT_COORDINATION

版本 `native_handoff_v7`；类别 `full_native_action_pair`；布局 `[1747]`；每局 `1190` 拍；run `20261218_021335_c7bda3b0`；内容哈希 `9126a9047f1e7b6c755ab9634bc548be5644d96e20692ad341322ff0d49b5e74`。

父决策：handoff_base.py per-joint projection of native ACT arm/finger targets after measured bridge arrival
改变自由度：remove artificial independent slew projection; preserve native learned coordination, runtime limits and full nominal segment check。改动：same admitted first400 and same checked bridge; direct frozen ACT absolute targets instead of added0.04/0.08 per-joint slew; nominal interpolation<=0.03rad and runtime joint limits remain
H1：附加逐关节投影打乱ACT动作协调；解除后同布局最终仍留箱的有序球数比父版至少多1，并至少达到2球
H2：主要瓶颈在观测/抓持或实际接触；即使命令投影差异被消除，最终留箱任务数不增加
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R021
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 376}`。

## R022 · NATIVE_ACT_COORDINATION

版本 `bridge_handoff_v3`；类别 `full_startup_retry`；布局 `[1747]`；每局 `1190` 拍；run `20261218_023026_26a5a752`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：handoff_base.py per-joint projection of native ACT arm/finger targets after measured bridge arrival
改变自由度：remove artificial independent slew projection; preserve native learned coordination, runtime limits and full nominal segment check。改动：Original parent candidate retried after native camera startup failed before any policy action; five-camera validation remains enabled and unchanged; new attempt precharged
H1：附加逐关节投影打乱ACT动作协调；解除后同布局最终仍留箱的有序球数比父版至少多1，并至少达到2球
H2：主要瓶颈在观测/抓持或实际接触；即使命令投影差异被消除，最终留箱任务数不增加
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R022
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 369}`。

## R023 · FULL_HANDOFF_CONFIGURATION

版本 `hand_ready_v8`；类别 `full_hand_ready_pair`；布局 `[1748]`；每局 `1190` 拍；run `20261218_023430_8af38576`；内容哈希 `2ccca0fc02302c3b0aa72b41eb0e697d3b74b3deb0767c423a0f7ee6522ccf33`。

父决策：bridge.py plan target initialized with runtime initial fingers while only historical arms are copied; task release does not require fingers to stay open at next-skill entry
改变自由度：complete empty-hand handoff posture instead of arms-only posture; original ACT slew retained。改动：copy complete legal historical hand posture into checked bridge target; compare immutable arms-only bridge_v3; first400, ACT weights, original slew, physics and scoring unchanged
H1：手指姿态及相机遮挡是ACT接管条件的一部分；连续到达合法历史双臂双手姿态后，至少2球按序稳定且最终留箱
H2：即使接管实测q接近历史完整姿态，当前视觉/抓持分布仍不匹配；无交付收益则不继续微调固定接管姿态
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R023
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 723, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 396}`。

## R024 · FULL_HANDOFF_CONFIGURATION

版本 `bridge_handoff_v3`；类别 `full_hand_ready_pair`；布局 `[1748]`；每局 `1190` 拍；run `20261218_023430_98a574a9`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：bridge.py plan target initialized with runtime initial fingers while only historical arms are copied; task release does not require fingers to stay open at next-skill entry
改变自由度：complete empty-hand handoff posture instead of arms-only posture; original ACT slew retained。改动：copy complete legal historical hand posture into checked bridge target; compare immutable arms-only bridge_v3; first400, ACT weights, original slew, physics and scoring unchanged
H1：手指姿态及相机遮挡是ACT接管条件的一部分；连续到达合法历史双臂双手姿态后，至少2球按序稳定且最终留箱
H2：即使接管实测q接近历史完整姿态，当前视觉/抓持分布仍不匹配；无交付收益则不继续微调固定接管姿态
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R024
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 723, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 396}`。

## R025 · WHOLE_PREFIX_COMPOSITION

版本 `P0`；类别 `full_P0_composition_pair`；布局 `[1749]`；每局 `1190` 拍；run `20261218_024024_2ae4c80e`；内容哈希 `official_ACT_unmodified`。

父决策：replace entire first-ball controller and reintroduce ACT only at400; full legal history and object/box arrangement may matter beyond current arm/hand pose
改变自由度：entire first-ball execution and continuous ACT history versus independently controlled prefix with checked bridge; official P0 remains wholly unchanged。改动：unmodified official ACT from original reset versus admitted first-ball plus original bridge_v3; development paired layouts only,1190 original full budget
H1：后续失配由组合后的视觉/物体状态和历史造成；原P0在相同新布局的最终有序留箱进度优于桥接组合
H2：原P0也在相同高尔夫抓取条件失败，说明瓶颈更可能是学习策略对当前布局的适用条件，而非只有接管姿态
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R025
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 0, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 0, "max_ordered_stages": 0, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 0, "geometry_unknown_count": 0, "Q1_count": 0, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 0, "closed_episodes": 0, "released_episodes": 0, "visible_decisions": 0}`。

## R026 · WHOLE_PREFIX_COMPOSITION

版本 `bridge_handoff_v3`；类别 `full_P0_composition_pair`；布局 `[1749]`；每局 `1190` 拍；run `20261218_024024_484139a2`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：replace entire first-ball controller and reintroduce ACT only at400; full legal history and object/box arrangement may matter beyond current arm/hand pose
改变自由度：entire first-ball execution and continuous ACT history versus independently controlled prefix with checked bridge; official P0 remains wholly unchanged。改动：unmodified official ACT from original reset versus admitted first-ball plus original bridge_v3; development paired layouts only,1190 original full budget
H1：后续失配由组合后的视觉/物体状态和历史造成；原P0在相同新布局的最终有序留箱进度优于桥接组合
H2：原P0也在相同高尔夫抓取条件失败，说明瓶颈更可能是学习策略对当前布局的适用条件，而非只有接管姿态
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R026
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 0, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 0, "max_ordered_stages": 0, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 0, "geometry_unknown_count": 0, "Q1_count": 0, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 0, "visible_decisions": 916}`。

## R027 · WHOLE_PREFIX_COMPOSITION

版本 `bridge_handoff_v3`；类别 `full_P0_composition_pair`；布局 `[1750]`；每局 `1190` 拍；run `20261218_024024_756a5352`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：replace entire first-ball controller and reintroduce ACT only at400; full legal history and object/box arrangement may matter beyond current arm/hand pose
改变自由度：entire first-ball execution and continuous ACT history versus independently controlled prefix with checked bridge; official P0 remains wholly unchanged。改动：unmodified official ACT from original reset versus admitted first-ball plus original bridge_v3; development paired layouts only,1190 original full budget
H1：后续失配由组合后的视觉/物体状态和历史造成；原P0在相同新布局的最终有序留箱进度优于桥接组合
H2：原P0也在相同高尔夫抓取条件失败，说明瓶颈更可能是学习策略对当前布局的适用条件，而非只有接管姿态
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R027
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 392}`。

## R028 · WHOLE_PREFIX_COMPOSITION

版本 `P0`；类别 `full_P0_composition_pair`；布局 `[1750]`；每局 `1190` 拍；run `20261218_024024_2c70b94e`；内容哈希 `official_ACT_unmodified`。

父决策：replace entire first-ball controller and reintroduce ACT only at400; full legal history and object/box arrangement may matter beyond current arm/hand pose
改变自由度：entire first-ball execution and continuous ACT history versus independently controlled prefix with checked bridge; official P0 remains wholly unchanged。改动：unmodified official ACT from original reset versus admitted first-ball plus original bridge_v3; development paired layouts only,1190 original full budget
H1：后续失配由组合后的视觉/物体状态和历史造成；原P0在相同新布局的最终有序留箱进度优于桥接组合
H2：原P0也在相同高尔夫抓取条件失败，说明瓶颈更可能是学习策略对当前布局的适用条件，而非只有接管姿态
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R028
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 0, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 0, "closed_episodes": 0, "released_episodes": 0, "visible_decisions": 0}`。

## R029 · ACT_VISUAL_TENNIS_CAPTURE

版本 `bridge_handoff_v3`；类别 `full_tennis_visual_pair`；布局 `[1751]`；每局 `1190` 拍；run `20261218_030427_e85acd6b`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：handoff_base.Policy.act accepts the learned left-arm proposal as capture alignment without checking the currently observed palm/sphere relation
改变自由度：preserve ACT orientation and finger sequence; replace left palm position during the legally observed tennis approach with bounded visual correction。改动：only after downstream ACT proposal enters current tennis vicinity: bounded left-palm RGB feedback; first400/bridge/ACT weights and fingers fixed
H1：低位抓取时掌球关系偏离合法历史承托区；当前RGB修正会改变左臂实际动作并使网球抬升，至少一局整局四球原生且严格成功
H2：失败由手指接触拓扑、遮挡或执行时间造成；修正掌球关系仍不抬球/不留箱，下一步回到抓持与恢复动作所有权，禁止继续调位置增益
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R029
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 723, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 386}`。

## R030 · ACT_VISUAL_TENNIS_CAPTURE

版本 `tennis_capture_v10`；类别 `full_tennis_visual_pair`；布局 `[1751]`；每局 `1190` 拍；run `20261218_030427_d897417a`；内容哈希 `5e6b4ce84e8c4696dffcd1a1fa6344e28ba640e0e9c20477e6136de941a45ede`。

父决策：handoff_base.Policy.act accepts the learned left-arm proposal as capture alignment without checking the currently observed palm/sphere relation
改变自由度：preserve ACT orientation and finger sequence; replace left palm position during the legally observed tennis approach with bounded visual correction。改动：only after downstream ACT proposal enters current tennis vicinity: bounded left-palm RGB feedback; first400/bridge/ACT weights and fingers fixed
H1：低位抓取时掌球关系偏离合法历史承托区；当前RGB修正会改变左臂实际动作并使网球抬升，至少一局整局四球原生且严格成功
H2：失败由手指接触拓扑、遮挡或执行时间造成；修正掌球关系仍不抬球/不留箱，下一步回到抓持与恢复动作所有权，禁止继续调位置增益
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R030
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 723, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 780}`。

## R031 · ACT_VISUAL_TENNIS_CAPTURE

版本 `tennis_capture_v10`；类别 `full_tennis_visual_pair`；布局 `[1752]`；每局 `1190` 拍；run `20261218_030427_db04ed3b`；内容哈希 `5e6b4ce84e8c4696dffcd1a1fa6344e28ba640e0e9c20477e6136de941a45ede`。

父决策：handoff_base.Policy.act accepts the learned left-arm proposal as capture alignment without checking the currently observed palm/sphere relation
改变自由度：preserve ACT orientation and finger sequence; replace left palm position during the legally observed tennis approach with bounded visual correction。改动：only after downstream ACT proposal enters current tennis vicinity: bounded left-palm RGB feedback; first400/bridge/ACT weights and fingers fixed
H1：低位抓取时掌球关系偏离合法历史承托区；当前RGB修正会改变左臂实际动作并使网球抬升，至少一局整局四球原生且严格成功
H2：失败由手指接触拓扑、遮挡或执行时间造成；修正掌球关系仍不抬球/不留箱，下一步回到抓持与恢复动作所有权，禁止继续调位置增益
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R031
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 723, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 728}`。

## R032 · ACT_VISUAL_TENNIS_CAPTURE

版本 `bridge_handoff_v3`；类别 `full_tennis_visual_pair`；布局 `[1752]`；每局 `1190` 拍；run `20261218_030427_3a55e915`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：handoff_base.Policy.act accepts the learned left-arm proposal as capture alignment without checking the currently observed palm/sphere relation
改变自由度：preserve ACT orientation and finger sequence; replace left palm position during the legally observed tennis approach with bounded visual correction。改动：only after downstream ACT proposal enters current tennis vicinity: bounded left-palm RGB feedback; first400/bridge/ACT weights and fingers fixed
H1：低位抓取时掌球关系偏离合法历史承托区；当前RGB修正会改变左臂实际动作并使网球抬升，至少一局整局四球原生且严格成功
H2：失败由手指接触拓扑、遮挡或执行时间造成；修正掌球关系仍不抬球/不留箱，下一步回到抓持与恢复动作所有权，禁止继续调位置增益
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R032
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 723, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 393}`。

## R033 · TENNIS_ACTION_OWNERSHIP

版本 `tennis_skill_v11`；类别 `full_tennis_ownership_pair`；布局 `[1753]`；每局 `1190` 拍；run `20261218_032150_9a82e7af`；内容哈希 `8e8a07cd191673fd1315c733ee053a64c857eafd0fc78b993e9fd9c50c8872a2`。

父决策：handoff_base.Policy.act gives ACT concurrent authority over approach, finger closure, lift and release; v10 only changes palm position while this timing remains fixed
改变自由度：transfer left grasp and transport state transitions to measured alignment, explicit closure dwell, visual trial lift, current RGB box target and measured release gate; preserve first400 and preapproach ACT。改动：independent tennis skill owns left arm/fingers after measured approach, right open pose held; no trained updates, no truth, no layout branch
H1：取消掌位修正后仍按ACT时间推进闭合/放手的限制，可在当前视觉接近处先对准再承托、运输留箱；至少一局4球有序最终留箱
H2：同一局部抓姿或指间承托仍不适用；实测对准后试抬失败或路径停滞将回到抓取族/解支，不继续调局部增益
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R033
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 484}`。

## R034 · TENNIS_ACTION_OWNERSHIP

版本 `bridge_handoff_v3`；类别 `full_tennis_ownership_pair`；布局 `[1753]`；每局 `1190` 拍；run `20261218_032150_4bf42f2c`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：handoff_base.Policy.act gives ACT concurrent authority over approach, finger closure, lift and release; v10 only changes palm position while this timing remains fixed
改变自由度：transfer left grasp and transport state transitions to measured alignment, explicit closure dwell, visual trial lift, current RGB box target and measured release gate; preserve first400 and preapproach ACT。改动：independent tennis skill owns left arm/fingers after measured approach, right open pose held; no trained updates, no truth, no layout branch
H1：取消掌位修正后仍按ACT时间推进闭合/放手的限制，可在当前视觉接近处先对准再承托、运输留箱；至少一局4球有序最终留箱
H2：同一局部抓姿或指间承托仍不适用；实测对准后试抬失败或路径停滞将回到抓取族/解支，不继续调局部增益
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R034
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 397}`。

## R035 · TENNIS_ACTION_OWNERSHIP

版本 `bridge_handoff_v3`；类别 `full_tennis_ownership_pair`；布局 `[1754]`；每局 `1190` 拍；run `20261218_032150_de973e86`；内容哈希 `a1872580ee6ee3f2d08b070105bcc2607a921b5e2e3020daed26b9e7476f44d2`。

父决策：handoff_base.Policy.act gives ACT concurrent authority over approach, finger closure, lift and release; v10 only changes palm position while this timing remains fixed
改变自由度：transfer left grasp and transport state transitions to measured alignment, explicit closure dwell, visual trial lift, current RGB box target and measured release gate; preserve first400 and preapproach ACT。改动：independent tennis skill owns left arm/fingers after measured approach, right open pose held; no trained updates, no truth, no layout branch
H1：取消掌位修正后仍按ACT时间推进闭合/放手的限制，可在当前视觉接近处先对准再承托、运输留箱；至少一局4球有序最终留箱
H2：同一局部抓姿或指间承托仍不适用；实测对准后试抬失败或路径停滞将回到抓取族/解支，不继续调局部增益
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R035
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 2, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 2, "max_ordered_stages": 2, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 365}`。

## R036 · TENNIS_ACTION_OWNERSHIP

版本 `tennis_skill_v11`；类别 `full_tennis_ownership_pair`；布局 `[1754]`；每局 `1190` 拍；run `20261218_032150_ba0d73be`；内容哈希 `8e8a07cd191673fd1315c733ee053a64c857eafd0fc78b993e9fd9c50c8872a2`。

父决策：handoff_base.Policy.act gives ACT concurrent authority over approach, finger closure, lift and release; v10 only changes palm position while this timing remains fixed
改变自由度：transfer left grasp and transport state transitions to measured alignment, explicit closure dwell, visual trial lift, current RGB box target and measured release gate; preserve first400 and preapproach ACT。改动：independent tennis skill owns left arm/fingers after measured approach, right open pose held; no trained updates, no truth, no layout branch
H1：取消掌位修正后仍按ACT时间推进闭合/放手的限制，可在当前视觉接近处先对准再承托、运输留箱；至少一局4球有序最终留箱
H2：同一局部抓姿或指间承托仍不适用；实测对准后试抬失败或路径停滞将回到抓取族/解支，不继续调局部增益
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R036
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 362}`。

## R037 · TENNIS_PREGRASP_CLEARANCE

版本 `tennis_skill_v11`；类别 `full_tennis_preopen_pair`；布局 `[1755]`；每局 `1190` 拍；run `20261218_033112_2939795d`；内容哈希 `8e8a07cd191673fd1315c733ee053a64c857eafd0fc78b993e9fd9c50c8872a2`。

父决策：tennis_skill_v11 constructs a held-cavity palm target with a separately copied pregrasp hand pose; controller.py changes hand shape and advances palm simultaneously
改变自由度：choose a nominally clear pregrasp thumb configuration, wait for measured finger opening before palm advance; confirm sphere near RGB support before opening。改动：registered open-hand left thumb joint1 replaced by runtime initial target; measured preopen phase before align; RGB support check; other v11 phases and first400 retained
H1：原开手拇指侵入目标球腔体导致边接近边推球；先实测开拇指再接近会减少闭合前球位移并进入试抬，最终新增四球交付
H2：名义拇指空隙不足以解释实际接触，其他掌指或抓姿仍推球；若实际仍推球或未承托，回到接近侧/整个抓取族，不继续增大开度或延长等待
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R037
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 723, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 391}`。

## R038 · TENNIS_PREGRASP_CLEARANCE

版本 `tennis_preopen_v12`；类别 `full_tennis_preopen_pair`；布局 `[1755]`；每局 `1190` 拍；run `20261218_033112_70a3804c`；内容哈希 `925ded2f262850a1d220117280fe9a189d4ecf68c9afbc7ccdeb8318d1bcd532`。

父决策：tennis_skill_v11 constructs a held-cavity palm target with a separately copied pregrasp hand pose; controller.py changes hand shape and advances palm simultaneously
改变自由度：choose a nominally clear pregrasp thumb configuration, wait for measured finger opening before palm advance; confirm sphere near RGB support before opening。改动：registered open-hand left thumb joint1 replaced by runtime initial target; measured preopen phase before align; RGB support check; other v11 phases and first400 retained
H1：原开手拇指侵入目标球腔体导致边接近边推球；先实测开拇指再接近会减少闭合前球位移并进入试抬，最终新增四球交付
H2：名义拇指空隙不足以解释实际接触，其他掌指或抓姿仍推球；若实际仍推球或未承托，回到接近侧/整个抓取族，不继续增大开度或延长等待
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R038
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 723, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 390}`。

## R039 · RIGHT_GOLF_ENCLOSURE

版本 `golf_enclose_v13`；类别 `full_golf_enclosure_pair`；布局 `[1756]`；每局 `1190` 拍；run `20261218_035029_a98273c6`；内容哈希 `e2a9eca17db4282e916cb4c85f991a61378981085cb63a7d34826da88cc7c01e`。

父决策：handoff_base ACT arm and thumb advance together during first low right-hand grasp; thumb can push sphere before opposing fingers enclose it
改变自由度：sustained measured thumb lag triggers arm/thumb hold while other fingers enclose, then thumb closure; ACT stays on current RGB/q and resumes after bounded24ticks。改动：after unchanged first400 and bridge, modify only first low right-hand capture sequencing based on past command/measured q and current-RGB support; tennis_preopen_v12 retained
H1：在首个低位右手抓取中，中断拇指持续推球并先形成对侧包围，可使第二球实际脱手留箱并让后继接手
H2：成功可能需要拇指拨入或更早的横向定位；相同接触信号下停臂/包围会无益或损失旧成功。无实际物体响应则回抓取位置/拓扑，不延长同一停留
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R039
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 391}`。

## R040 · RIGHT_GOLF_ENCLOSURE

版本 `tennis_preopen_v12`；类别 `full_golf_enclosure_pair`；布局 `[1756]`；每局 `1190` 拍；run `20261218_035030_b40e44b6`；内容哈希 `925ded2f262850a1d220117280fe9a189d4ecf68c9afbc7ccdeb8318d1bcd532`。

父决策：handoff_base ACT arm and thumb advance together during first low right-hand grasp; thumb can push sphere before opposing fingers enclose it
改变自由度：sustained measured thumb lag triggers arm/thumb hold while other fingers enclose, then thumb closure; ACT stays on current RGB/q and resumes after bounded24ticks。改动：after unchanged first400 and bridge, modify only first low right-hand capture sequencing based on past command/measured q and current-RGB support; tennis_preopen_v12 retained
H1：在首个低位右手抓取中，中断拇指持续推球并先形成对侧包围，可使第二球实际脱手留箱并让后继接手
H2：成功可能需要拇指拨入或更早的横向定位；相同接触信号下停臂/包围会无益或损失旧成功。无实际物体响应则回抓取位置/拓扑，不延长同一停留
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R040
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 634}`。

## R041 · TRANSPORT_PROGRESS_REFERENCE

版本 `tennis_preopen_v12`；类别 `full_transport_progress_pair`；布局 `[1757]`；每局 `1190` 拍；run `20261218_040353_c028cc8b`；内容哈希 `925ded2f262850a1d220117280fe9a189d4ecf68c9afbc7ccdeb8318d1bcd532`。

父决策：v12 starts its no-progress history before the final box goal has been constructed, comparing the small old trial-lift residual with a different transport goal
改变自由度：measure real motion toward one stable final goal, reset after fresh-goal construction or>20mm goal change; preserve genuine20interval/2mm stall rejection。改动：only transport progress accounting versus v12; no golf cage, no changed first400, no relaxed release or collision conditions
H1：修正目标切换后的错误停滞判定，将保留实际承托并继续运输，新增四球最终有序留箱
H2：错误停滞掩盖了真实路径/跟随/球手保持/箱位问题；继续运输后若丢球或碰箱，回这些上游决策，不继续放宽释放或停滞阈值
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R041
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 723, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 601}`。

## R042 · TRANSPORT_PROGRESS_REFERENCE

版本 `tennis_transport_v14`；类别 `full_transport_progress_pair`；布局 `[1757]`；每局 `1190` 拍；run `20261218_040353_0015b72f`；内容哈希 `9119abdc3b0403cdb1c7740f34b40aa964c355beb44ce1982f9836b768592f09`。

父决策：v12 starts its no-progress history before the final box goal has been constructed, comparing the small old trial-lift residual with a different transport goal
改变自由度：measure real motion toward one stable final goal, reset after fresh-goal construction or>20mm goal change; preserve genuine20interval/2mm stall rejection。改动：only transport progress accounting versus v12; no golf cage, no changed first400, no relaxed release or collision conditions
H1：修正目标切换后的错误停滞判定，将保留实际承托并继续运输，新增四球最终有序留箱
H2：错误停滞掩盖了真实路径/跟随/球手保持/箱位问题；继续运输后若丢球或碰箱，回这些上游决策，不继续放宽释放或停滞阈值
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R042
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 600}`。

## R043 · RAISED_TRANSPORT_BOX_IDENTITY

版本 `tennis_box_v15`；类别 `full_raised_box_pair`；布局 `[1758]`；每局 `1190` 拍；run `20261218_042507_c8b1a73b`；内容哈希 `afb4235d4793d929fe9fea59c5340cfe49ac5c46487fccc080126aa7fddf4746`。

父决策：v14 moves diagonally toward a point target while hand remains below box rim and treats any elevated color footprint as current box identity
改变自由度：raise vertically before horizontal transport; exclude measured robot projection from stereo box fit; validate footprint and revise confirmed position changes; bounded stationary memory only with hand clearance。改动：combined vertical clearance and robot-masked box belief versus v14; first400, grasp, joint step limit, physical model and original scoring retained
H1：去掉低位横移和机器人污染的箱目标后，实际箱位变化<=20mm，估计XY误差<=40mm，持球运输能进入实测放手并完成四球
H2：手以外的臂段仍推箱，或遮挡/目标身份/持物仍不满足后继；按最早实测失败回路径分支或观察，不延长陈旧箱位期限
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R043
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 2, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 2, "max_ordered_stages": 2, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 299, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 388}`。

## R044 · RAISED_TRANSPORT_BOX_IDENTITY

版本 `tennis_transport_v14`；类别 `full_raised_box_pair`；布局 `[1758]`；每局 `1190` 拍；run `20261218_042507_bc4f72dc`；内容哈希 `9119abdc3b0403cdb1c7740f34b40aa964c355beb44ce1982f9836b768592f09`。

父决策：v14 moves diagonally toward a point target while hand remains below box rim and treats any elevated color footprint as current box identity
改变自由度：raise vertically before horizontal transport; exclude measured robot projection from stereo box fit; validate footprint and revise confirmed position changes; bounded stationary memory only with hand clearance。改动：combined vertical clearance and robot-masked box belief versus v14; first400, grasp, joint step limit, physical model and original scoring retained
H1：去掉低位横移和机器人污染的箱目标后，实际箱位变化<=20mm，估计XY误差<=40mm，持球运输能进入实测放手并完成四球
H2：手以外的臂段仍推箱，或遮挡/目标身份/持物仍不满足后继；按最早实测失败回路径分支或观察，不延长陈旧箱位期限
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R044
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 388}`。

## R045 · ACT_ARM_PROGRESS

版本 `tennis_box_v15`；类别 `full_arm_progress_pair`；布局 `[1759]`；每局 `1190` 拍；run `20261218_045221_b55095da`；内容哈希 `afb4235d4793d929fe9fea59c5340cfe49ac5c46487fccc080126aa7fddf4746`。

父决策：handoff_base.Policy.act accepts one synchronous ACT increment for both arms/fingers, otherwise freezes all joints and revokes after3 failures
改变自由度：hold existing finger commands and search unequal continuous left/right arm progress, checking the whole sampled nominal path from measured q。改动：v15 versus v16 unequal arm progress on nominal collision; same first400, ACT artifacts, tennis controller and physical settings
H1：在同步提案被拒的条件下，至少一个保抓持异步臂动作可行，实测动作继续并使第三球交付；同版前三球能力保留
H2：碰撞来自更早的抓姿/承托位置或目标错误，所有进度选择仍失败或仅动作进展没有物体交付；回到双手接近与持物策略，不放宽几何
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R045
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 499}`。

## R046 · ACT_ARM_PROGRESS

版本 `act_progress_v16`；类别 `full_arm_progress_pair`；布局 `[1759]`；每局 `1190` 拍；run `20261218_045222_67e9f7e0`；内容哈希 `1e71e0fc7de85effca3a77e5f2beadb8230d998134006ef0666f2e0a2c0c05ac`。

父决策：handoff_base.Policy.act accepts one synchronous ACT increment for both arms/fingers, otherwise freezes all joints and revokes after3 failures
改变自由度：hold existing finger commands and search unequal continuous left/right arm progress, checking the whole sampled nominal path from measured q。改动：v15 versus v16 unequal arm progress on nominal collision; same first400, ACT artifacts, tennis controller and physical settings
H1：在同步提案被拒的条件下，至少一个保抓持异步臂动作可行，实测动作继续并使第三球交付；同版前三球能力保留
H2：碰撞来自更早的抓姿/承托位置或目标错误，所有进度选择仍失败或仅动作进展没有物体交付；回到双手接近与持物策略，不放宽几何
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R046
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 491}`。

## R047 · TRANSPORT_TIME_ALLOCATION

版本 `timed_transport_v17`；类别 `full_transport_timing_pair`；布局 `[1760]`；每局 `1190` 拍；run `20261218_050132_2b17919c`；内容哈希 `bb4a8a46a47413d9ace82b0b8155c7af619b4bbd927755190eaeddeb23ae2b32`。

父决策：controller.Policy.skill_act advances every post-grasp reference by exactly5mm independent of remaining path, execution budget and measured tracking
改变自由度：allocate continuous reference speed from observed route length and remaining1190 ticks, reserving release/withdraw/settle and limiting acceleration, measured following and held-state feedback。改动：v17 budgeted held-transport reference versus v15 fixed5mm; first400, frozenACT, capture, geometry, rate-of-joint-command and measured release gate retained
H1：视觉试抬后球箱估计可用且箱稳定时，剩余时间分配会让实测掌球到达放手区并完成四球；原固定参考在同类晚到条件下耗尽时限
H2：增加参考速率造成实测跟随不足、失持或几何失败，或更早的球未交付；按最早反例回抓持/后继状态，不放宽放手
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R047
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 724, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 374}`。

## R048 · TRANSPORT_TIME_ALLOCATION

版本 `tennis_box_v15`；类别 `full_transport_timing_pair`；布局 `[1760]`；每局 `1190` 拍；run `20261218_050133_5f2d22d6`；内容哈希 `afb4235d4793d929fe9fea59c5340cfe49ac5c46487fccc080126aa7fddf4746`。

父决策：controller.Policy.skill_act advances every post-grasp reference by exactly5mm independent of remaining path, execution budget and measured tracking
改变自由度：allocate continuous reference speed from observed route length and remaining1190 ticks, reserving release/withdraw/settle and limiting acceleration, measured following and held-state feedback。改动：v17 budgeted held-transport reference versus v15 fixed5mm; first400, frozenACT, capture, geometry, rate-of-joint-command and measured release gate retained
H1：视觉试抬后球箱估计可用且箱稳定时，剩余时间分配会让实测掌球到达放手区并完成四球；原固定参考在同类晚到条件下耗尽时限
H2：增加参考速率造成实测跟随不足、失持或几何失败，或更早的球未交付；按最早反例回抓持/后继状态，不放宽放手
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R048
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 724, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 368}`。

## R049 · TENNIS_IDENTITY_SELECTION

版本 `timed_transport_v17`；类别 `full_identity_context_pair`；布局 `[1761]`；每局 `1190` 拍；run `20261218_051053_95981ff0`；内容哈希 `bb4a8a46a47413d9ace82b0b8155c7af619b4bbd927755190eaeddeb23ae2b32`。

父决策：controller.locate chooses a green color/scale explanation at first ACT query, stores tennis_C, and later200mm association gate excludes the true sphere before the hand approaches
改变自由度：before ownership associate fresh RGB sphere candidates with the current proposed left-palm capture region, not an unrelated early color lock; preserve actual held-object history after takeover。改动：v18 versus v17: pre-capture fresh association near current proposed hand only; first400, ACT weights, post-capture tracking, timing, physical model and release checks retained
H1：在双绿色干扰且旧关联不对应接近目标时，新的合法动作上下文使网球估计误差<=40mm并进入实测预开手/捕获，随后完成四球
H2：当前ACT接近区域本身错误或新局多视/尺度证据仍不足，错误关联/未捕获/更早交付失败；按独立误差和最早失败返回观察或上游接近，不放宽身份门
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R049
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 392}`。

## R050 · TENNIS_IDENTITY_SELECTION

版本 `tennis_identity_v18`；类别 `full_identity_context_pair`；布局 `[1761]`；每局 `1190` 拍；run `20261218_051054_a0f71a70`；内容哈希 `512c006990d5209c834d8987892f36c88a6665434bd14342f4d38e7abd7e3d78`。

父决策：controller.locate chooses a green color/scale explanation at first ACT query, stores tennis_C, and later200mm association gate excludes the true sphere before the hand approaches
改变自由度：before ownership associate fresh RGB sphere candidates with the current proposed left-palm capture region, not an unrelated early color lock; preserve actual held-object history after takeover。改动：v18 versus v17: pre-capture fresh association near current proposed hand only; first400, ACT weights, post-capture tracking, timing, physical model and release checks retained
H1：在双绿色干扰且旧关联不对应接近目标时，新的合法动作上下文使网球估计误差<=40mm并进入实测预开手/捕获，随后完成四球
H2：当前ACT接近区域本身错误或新局多视/尺度证据仍不足，错误关联/未捕获/更早交付失败；按独立误差和最早失败返回观察或上游接近，不放宽身份门
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R050
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 393}`。

## R051 · OBSERVED_NONCARRIED_APPROACH

版本 `observed_support_v19`；类别 `full_observed_support_pair`；布局 `[1762]`；每局 `1190` 拍；run `20261218_052137_98ae2d16`；内容哈希 `dffd808b9d66552986211825ac85510cd31b1d44d846f6df6eb6ec13031c5edf`。

父决策：controller.Policy.act requires a sphere height from mixed nominal camera coordinates to lie near the stereo support plane before any capture, even when current RGB/q show a stationary sphere while the hand approaches
改变自由度：retain valid plane evidence but allow continuous observed stationary/noncarried relative motion to establish a pre-open approach condition; do not enlarge height threshold or permit opening during rigid carry。改动：v19 versus v18 noncarried-motion alternative for preopen eligibility; original support-plane route, first400, ACT, vision identity, grasp and release checks retained
H1：在球静止而手相对前进、旧高度门拒绝时，新动作条件实际触发预开手并抓起网球，运输与实测放手完成第四球
H2：相对运动受错误视觉/遮挡影响，或预开手后抓持/运输不成立；发生假阳性则撤销该条件，回到目标身份、接近或手型
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R051
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 597}`。

## R052 · OBSERVED_NONCARRIED_APPROACH

版本 `tennis_identity_v18`；类别 `full_observed_support_pair`；布局 `[1762]`；每局 `1190` 拍；run `20261218_052137_e51ce9dd`；内容哈希 `512c006990d5209c834d8987892f36c88a6665434bd14342f4d38e7abd7e3d78`。

父决策：controller.Policy.act requires a sphere height from mixed nominal camera coordinates to lie near the stereo support plane before any capture, even when current RGB/q show a stationary sphere while the hand approaches
改变自由度：retain valid plane evidence but allow continuous observed stationary/noncarried relative motion to establish a pre-open approach condition; do not enlarge height threshold or permit opening during rigid carry。改动：v19 versus v18 noncarried-motion alternative for preopen eligibility; original support-plane route, first400, ACT, vision identity, grasp and release checks retained
H1：在球静止而手相对前进、旧高度门拒绝时，新动作条件实际触发预开手并抓起网球，运输与实测放手完成第四球
H2：相对运动受错误视觉/遮挡影响，或预开手后抓持/运输不成立；发生假阳性则撤销该条件，回到目标身份、接近或手型
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R052
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 521}`。

## R053 · PREOPEN_CAPTURE_SPACE

版本 `observed_support_v19`；类别 `full_capture_space_pair`；布局 `[1763]`；每局 `1190` 拍；run `20261218_053353_da1bfa6c`；内容哈希 `dffd808b9d66552986211825ac85510cd31b1d44d846f6df6eb6ec13031c5edf`。

父决策：controller.skill_act accepts only one historical20-joint open posture within0.1rad, even when the measured shape provides a clear next capture corridor
改变自由度：replace exact posture equality with settled measured fingers and both measured/commanded sphere-to-cavity corridors clear by15mm; keep same open commands and reject original blocked thumb shape。改动：v20 versus v19 preopen readiness family; first400, ACT, target identity, support, finger commands, grasp and release retained
H1：实测手型虽偏离登记角度但完整捕获通道足够时，新判据进入对准并实际抓持交付，保护旧开手成功
H2：名义通道或视觉球心不足以描述实际接触，进入对准后仍推球、抓不住或后继失败；回抓姿/接近路径，不能再放宽关节阈值
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R053
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 724, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 393}`。

## R054 · PREOPEN_CAPTURE_SPACE

版本 `capture_space_v20`；类别 `full_capture_space_pair`；布局 `[1763]`；每局 `1190` 拍；run `20261218_053353_df196dba`；内容哈希 `71d5fd612f30e211a64498b560574180ec8d7db98db5db329bd10feed17fac83`。

父决策：controller.skill_act accepts only one historical20-joint open posture within0.1rad, even when the measured shape provides a clear next capture corridor
改变自由度：replace exact posture equality with settled measured fingers and both measured/commanded sphere-to-cavity corridors clear by15mm; keep same open commands and reject original blocked thumb shape。改动：v20 versus v19 preopen readiness family; first400, ACT, target identity, support, finger commands, grasp and release retained
H1：实测手型虽偏离登记角度但完整捕获通道足够时，新判据进入对准并实际抓持交付，保护旧开手成功
H2：名义通道或视觉球心不足以描述实际接触，进入对准后仍推球、抓不住或后继失败；回抓姿/接近路径，不能再放宽关节阈值
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.capture_audit R054
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 723, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 393}`。

## R055 · MEASURED_FIRST_BALL_HANDOFF

版本 `measured_handoff_v22`；类别 `five_new_basis`；布局 `[1764, 1765, 1766, 1767, 1768]`；每局 `400` 拍；run `20261218_055538_6983f7f1`；内容哈希 `4f6d555272e7b4f40ef92dd7774cbec88449a9a38529141e718eba4ebcb8c4a8`。

父决策：handoff_base.act waits unconditionally until400 before checking already satisfied measured retain/open/visual conditions
改变自由度：handoff begins after actual first-ball withdrawal and3 current readiness observations, then original checked bridge; first400 changes and must earn separate admission。改动：v22 combines finite later approach with earlier measured handoff; preserve official1190/60Hz/20Hz/K1/Full and Q1 H360+40; original admission not transferred
H1：同版连续5新布局至少4次原Q1且M，同时把实测空手桥接启动提前，给后续保留更多1190预算
H2：提前桥接/ACT会移动箱或破坏首球留箱/几何，任一门槛失败则回交接观察与路线，不能借旧准入
事前预测：`{"metric": "Q1_and_M_count", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "supported", "metric": "Q1_and_M_count", "observed": 4, "predicted": {"metric": "Q1_and_M_count", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 5, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 82, "geometry_unknown_count": 0, "Q1_count": 4, "M_count": 4, "Q1_and_M_count": 4, "intersection_episodes": 0, "closed_episodes": 5, "released_episodes": 4, "visible_decisions": 1613}`。

## Q021 · FIRST_BALL_ASSESSMENT

版本 `measured_handoff_v22`；类别 `assessment`；布局 `[1769, 1770, 1771, 1772, 1773, 1774, 1775, 1776, 1777, 1778]`；每局 `400` 拍；run `20261218_060441_2a94c2ef`；内容哈希 `4f6d555272e7b4f40ef92dd7774cbec88449a9a38529141e718eba4ebcb8c4a8`。

父决策：frozen route/capture/transport policy
改变自由度：unchanged full controller and scoring。改动：锁定代码、配置、权重、布局、Q1/M，20新布局分10+10，中途不调参
H1：同版每批10新布局至少8次Q1且M
H2：感知、保持或几何边界使该批至少3个不通过
事前预测：`{"metric": "Q1_and_M_count", "op": ">=", "value": 8}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "supported", "metric": "Q1_and_M_count", "observed": 8, "predicted": {"metric": "Q1_and_M_count", "op": ">=", "value": 8}}`。
实际汇总：`{"episodes": 10, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 156, "geometry_unknown_count": 0, "Q1_count": 8, "M_count": 8, "Q1_and_M_count": 8, "intersection_episodes": 0, "closed_episodes": 8, "released_episodes": 8, "visible_decisions": 2813}`。

## Q022 · FIRST_BALL_ASSESSMENT

版本 `measured_handoff_v22`；类别 `assessment`；布局 `[1779, 1780, 1781, 1782, 1783, 1784, 1785, 1786, 1787, 1788]`；每局 `400` 拍；run `20261218_060441_bce882be`；内容哈希 `4f6d555272e7b4f40ef92dd7774cbec88449a9a38529141e718eba4ebcb8c4a8`。

父决策：frozen route/capture/transport policy
改变自由度：unchanged full controller and scoring。改动：锁定代码、配置、权重、布局、Q1/M，20新布局分10+10，中途不调参
H1：同版每批10新布局至少8次Q1且M
H2：感知、保持或几何边界使该批至少3个不通过
事前预测：`{"metric": "Q1_and_M_count", "op": ">=", "value": 8}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "supported", "metric": "Q1_and_M_count", "observed": 9, "predicted": {"metric": "Q1_and_M_count", "op": ">=", "value": 8}}`。
实际汇总：`{"episodes": 10, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 175, "geometry_unknown_count": 0, "Q1_count": 9, "M_count": 9, "Q1_and_M_count": 9, "intersection_episodes": 0, "closed_episodes": 9, "released_episodes": 9, "visible_decisions": 2655}`。

## R056 · EARLIER_MEASURED_HANDOFF_FULL

版本 `measured_handoff_v22`；类别 `full_early_handoff_pair`；布局 `[1789]`；每局 `1190` 拍；run `20261218_063255_3a0fdb48`；内容哈希 `4f6d555272e7b4f40ef92dd7774cbec88449a9a38529141e718eba4ebcb8c4a8`。

父决策：handoff_base.Policy.act imposes unconditional400tick wait before already observed retain/open/box conditions
改变自由度：identical finite tennis approach/controller; only remove first-ball fixed400 wait in v22。改动：two fresh full1190 layouts paired v22/v21 in alternating order; only handoff time differs in runtime source
H1：v22 measured handoff saves>=40ticks when first-ball retain precedes360; earlier ACT/tennis ownership permits real fourth-ball release and stable delivery
H2：time is not dominant: gain does not reach capture or delivery, or earlier ACT loses previously delivered balls; return to earliest observed capture/transport loss
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 0, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 0, "max_ordered_stages": 0, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 0, "geometry_unknown_count": 0, "Q1_count": 0, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 0, "closed_episodes": 0, "released_episodes": 0, "visible_decisions": 88}`。

## R057 · EARLIER_MEASURED_HANDOFF_FULL

版本 `approach_feasible_v21`；类别 `full_early_handoff_pair`；布局 `[1789]`；每局 `1190` 拍；run `20261218_063255_5d6d1c31`；内容哈希 `9d2cb6904072d7f8b976d750e64b5c80919a8774634374279b4125df3a037513`。

父决策：handoff_base.Policy.act imposes unconditional400tick wait before already observed retain/open/box conditions
改变自由度：identical finite tennis approach/controller; only remove first-ball fixed400 wait in v22。改动：two fresh full1190 layouts paired v22/v21 in alternating order; only handoff time differs in runtime source
H1：v22 measured handoff saves>=40ticks when first-ball retain precedes360; earlier ACT/tennis ownership permits real fourth-ball release and stable delivery
H2：time is not dominant: gain does not reach capture or delivery, or earlier ACT loses previously delivered balls; return to earliest observed capture/transport loss
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 0, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 0, "max_ordered_stages": 0, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 0, "geometry_unknown_count": 0, "Q1_count": 0, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 0, "closed_episodes": 0, "released_episodes": 0, "visible_decisions": 3}`。

## R058 · EARLIER_MEASURED_HANDOFF_FULL

版本 `approach_feasible_v21`；类别 `full_early_handoff_pair`；布局 `[1790]`；每局 `1190` 拍；run `20261218_063255_5c3fe6f7`；内容哈希 `9d2cb6904072d7f8b976d750e64b5c80919a8774634374279b4125df3a037513`。

父决策：handoff_base.Policy.act imposes unconditional400tick wait before already observed retain/open/box conditions
改变自由度：identical finite tennis approach/controller; only remove first-ball fixed400 wait in v22。改动：two fresh full1190 layouts paired v22/v21 in alternating order; only handoff time differs in runtime source
H1：v22 measured handoff saves>=40ticks when first-ball retain precedes360; earlier ACT/tennis ownership permits real fourth-ball release and stable delivery
H2：time is not dominant: gain does not reach capture or delivery, or earlier ACT loses previously delivered balls; return to earliest observed capture/transport loss
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 2, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 2, "max_ordered_stages": 2, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 722, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 890}`。

## R059 · EARLIER_MEASURED_HANDOFF_FULL

版本 `measured_handoff_v22`；类别 `full_early_handoff_pair`；布局 `[1790]`；每局 `1190` 拍；run `20261218_063255_a835f789`；内容哈希 `4f6d555272e7b4f40ef92dd7774cbec88449a9a38529141e718eba4ebcb8c4a8`。

父决策：handoff_base.Policy.act imposes unconditional400tick wait before already observed retain/open/box conditions
改变自由度：identical finite tennis approach/controller; only remove first-ball fixed400 wait in v22。改动：two fresh full1190 layouts paired v22/v21 in alternating order; only handoff time differs in runtime source
H1：v22 measured handoff saves>=40ticks when first-ball retain precedes360; earlier ACT/tennis ownership permits real fourth-ball release and stable delivery
H2：time is not dominant: gain does not reach capture or delivery, or earlier ACT loses previously delivered balls; return to earliest observed capture/transport loss
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 0, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 4}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 0, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 798, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 493}`。

## R060 · PROSPECTIVE_CAPTURE_OWNERSHIP

版本 `prospective_capture_v25`；类别 `full_prospective_capture_pair`；布局 `[1791]`；每局 `1190` 拍；run `20261218_065944_3dbd727a`；内容哈希 `5977f5caeb4eb6a7c8a56a3828391932afcdd6e932bb5d21aef025d2e661332e`。

父决策：controller.Policy.act grants ownership after nominal robot IK/path viability but before checking whether the sphere can enter selected full-open hand
改变自由度：after400 only, require nominal full-open capture corridor before interrupting ACT; otherwise ACT can choose another actual approach posture。改动：after400 prospective full-open sphere corridor gate; same15mm margin and measured preopen gate; no first400 change, no new grasp tolerance, no official/physics changes
H1：When current palm approach is incompatible with the ball corridor, rejecting early ownership preserves ACT third-ball opportunity and later accepts a different posture; new version can retain all4
H2：Observed failure is downstream following, grasp or box motion; nominal guard may never accept or ACT may still lose previously delivered balls, so no full delivery gain
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 812, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 270}`。

## R061 · PROSPECTIVE_CAPTURE_OWNERSHIP

版本 `measured_handoff_v22`；类别 `full_prospective_capture_pair`；布局 `[1791]`；每局 `1190` 拍；run `20261218_065944_d8a0356e`；内容哈希 `4f6d555272e7b4f40ef92dd7774cbec88449a9a38529141e718eba4ebcb8c4a8`。

父决策：controller.Policy.act grants ownership after nominal robot IK/path viability but before checking whether the sphere can enter selected full-open hand
改变自由度：after400 only, require nominal full-open capture corridor before interrupting ACT; otherwise ACT can choose another actual approach posture。改动：after400 prospective full-open sphere corridor gate; same15mm margin and measured preopen gate; no first400 change, no new grasp tolerance, no official/physics changes
H1：When current palm approach is incompatible with the ball corridor, rejecting early ownership preserves ACT third-ball opportunity and later accepts a different posture; new version can retain all4
H2：Observed failure is downstream following, grasp or box motion; nominal guard may never accept or ACT may still lose previously delivered balls, so no full delivery gain
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 813, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 258}`。

## R062 · PROSPECTIVE_CAPTURE_OWNERSHIP

版本 `measured_handoff_v22`；类别 `full_prospective_capture_pair`；布局 `[1792]`；每局 `1190` 拍；run `20261218_065944_90067591`；内容哈希 `4f6d555272e7b4f40ef92dd7774cbec88449a9a38529141e718eba4ebcb8c4a8`。

父决策：controller.Policy.act grants ownership after nominal robot IK/path viability but before checking whether the sphere can enter selected full-open hand
改变自由度：after400 only, require nominal full-open capture corridor before interrupting ACT; otherwise ACT can choose another actual approach posture。改动：after400 prospective full-open sphere corridor gate; same15mm margin and measured preopen gate; no first400 change, no new grasp tolerance, no official/physics changes
H1：When current palm approach is incompatible with the ball corridor, rejecting early ownership preserves ACT third-ball opportunity and later accepts a different posture; new version can retain all4
H2：Observed failure is downstream following, grasp or box motion; nominal guard may never accept or ACT may still lose previously delivered balls, so no full delivery gain
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 806, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 312}`。

## R063 · PROSPECTIVE_CAPTURE_OWNERSHIP

版本 `prospective_capture_v25`；类别 `full_prospective_capture_pair`；布局 `[1792]`；每局 `1190` 拍；run `20261218_065944_8956cfcd`；内容哈希 `5977f5caeb4eb6a7c8a56a3828391932afcdd6e932bb5d21aef025d2e661332e`。

父决策：controller.Policy.act grants ownership after nominal robot IK/path viability but before checking whether the sphere can enter selected full-open hand
改变自由度：after400 only, require nominal full-open capture corridor before interrupting ACT; otherwise ACT can choose another actual approach posture。改动：after400 prospective full-open sphere corridor gate; same15mm margin and measured preopen gate; no first400 change, no new grasp tolerance, no official/physics changes
H1：When current palm approach is incompatible with the ball corridor, rejecting early ownership preserves ACT third-ball opportunity and later accepts a different posture; new version can retain all4
H2：Observed failure is downstream following, grasp or box motion; nominal guard may never accept or ACT may still lose previously delivered balls, so no full delivery gain
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 796, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 322}`。

## R064 · ACT_FORECAST_RECENCY

版本 `recent_ACT_v26`；类别 `full_ACT_recency_pair`；布局 `[1793]`；每局 `1190` 拍；run `20261218_072652_dd4a5a03`；内容哈希 `83f0edd94e5572764295e06e8326bd2f7dd2ebb3d6e23b7a27f725a4af47dd37`。

父决策：frozen ACT get_action combines forecasts in chronological order; positivek0.2 weights earlier generated predictions before named-joint projection
改变自由度：after400 reverse forecast-age preference at same exponential strength0.2; no cache reset, new weights, action-bound change or physics change。改动：v26 changes candidate ACT temporal_agg_k from+0.2 to-0.2 after400, mathematically same strength prioritizing recent populated forecasts; parentv25 unchanged
H1：Recent legal observations should change actual grasp commands soon enough for retained golf delivery and downstream progress; first-ball and geometric abilities should remain
H2：Early forecasts provide useful stabilization or network perception is wrong; recency may destabilize grasp or yield no retained golf gain
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 816, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 300}`。

## R065 · ACT_FORECAST_RECENCY

版本 `prospective_capture_v25`；类别 `full_ACT_recency_pair`；布局 `[1793]`；每局 `1190` 拍；run `20261218_072653_980b8ca0`；内容哈希 `5977f5caeb4eb6a7c8a56a3828391932afcdd6e932bb5d21aef025d2e661332e`。

父决策：frozen ACT get_action combines forecasts in chronological order; positivek0.2 weights earlier generated predictions before named-joint projection
改变自由度：after400 reverse forecast-age preference at same exponential strength0.2; no cache reset, new weights, action-bound change or physics change。改动：v26 changes candidate ACT temporal_agg_k from+0.2 to-0.2 after400, mathematically same strength prioritizing recent populated forecasts; parentv25 unchanged
H1：Recent legal observations should change actual grasp commands soon enough for retained golf delivery and downstream progress; first-ball and geometric abilities should remain
H2：Early forecasts provide useful stabilization or network perception is wrong; recency may destabilize grasp or yield no retained golf gain
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 579, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 1, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 301}`。

## R066 · ACT_FORECAST_RECENCY

版本 `prospective_capture_v25`；类别 `full_ACT_recency_pair`；布局 `[1794]`；每局 `1190` 拍；run `20261218_072653_c9d86af4`；内容哈希 `5977f5caeb4eb6a7c8a56a3828391932afcdd6e932bb5d21aef025d2e661332e`。

父决策：frozen ACT get_action combines forecasts in chronological order; positivek0.2 weights earlier generated predictions before named-joint projection
改变自由度：after400 reverse forecast-age preference at same exponential strength0.2; no cache reset, new weights, action-bound change or physics change。改动：v26 changes candidate ACT temporal_agg_k from+0.2 to-0.2 after400, mathematically same strength prioritizing recent populated forecasts; parentv25 unchanged
H1：Recent legal observations should change actual grasp commands soon enough for retained golf delivery and downstream progress; first-ball and geometric abilities should remain
H2：Early forecasts provide useful stabilization or network perception is wrong; recency may destabilize grasp or yield no retained golf gain
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 825, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 488}`。

## R067 · ACT_FORECAST_RECENCY

版本 `recent_ACT_v26`；类别 `full_ACT_recency_pair`；布局 `[1794]`；每局 `1190` 拍；run `20261218_072653_87e4b9b2`；内容哈希 `83f0edd94e5572764295e06e8326bd2f7dd2ebb3d6e23b7a27f725a4af47dd37`。

父决策：frozen ACT get_action combines forecasts in chronological order; positivek0.2 weights earlier generated predictions before named-joint projection
改变自由度：after400 reverse forecast-age preference at same exponential strength0.2; no cache reset, new weights, action-bound change or physics change。改动：v26 changes candidate ACT temporal_agg_k from+0.2 to-0.2 after400, mathematically same strength prioritizing recent populated forecasts; parentv25 unchanged
H1：Recent legal observations should change actual grasp commands soon enough for retained golf delivery and downstream progress; first-ball and geometric abilities should remain
H2：Early forecasts provide useful stabilization or network perception is wrong; recency may destabilize grasp or yield no retained golf gain
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 825, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 291}`。

## R068 · MEASURED_ACT_REFERENCE

版本 `measured_reference_v27`；类别 `full_measured_reference_pair`；布局 `[1795]`；每局 `1190` 拍；run `20261218_080006_02667124`；内容哈希 `869d89088219d6b18135ca06ab9bbde1833d0c194942698c867a8bdf4dbca204`。

父决策：handoff_base.Policy.act accumulates ACT arm increments around last_target and samples only0.5/1 of measured-to-command path; after geometry rejection old last_target is treated as stopping despite tracking lag
改变自由度：after400 choose arm reference from actual q as well as last command; preserve finger hold and command slew; densely check whole nominal segment and bounded measured-arm brake。改动：v27 fromv25: arm reference envelope0.08rad about measured q, original0.04rad command slew; unchanged hand commands and ACT; interpolation<=0.02rad; checked arm brake on conflict
H1：removing arm-reference drift will change commands before large following error and reduce actual self-intersection while retaining or improving final golf delivery
H2：contact-dependent arm torque or timing is needed for capture; measured-reference cap will prevent useful progress or merely improve geometric proxies without final delivery
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 812, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 288}`。

## R069 · MEASURED_ACT_REFERENCE

版本 `prospective_capture_v25`；类别 `full_measured_reference_pair`；布局 `[1795]`；每局 `1190` 拍；run `20261218_080006_a3a38251`；内容哈希 `5977f5caeb4eb6a7c8a56a3828391932afcdd6e932bb5d21aef025d2e661332e`。

父决策：handoff_base.Policy.act accumulates ACT arm increments around last_target and samples only0.5/1 of measured-to-command path; after geometry rejection old last_target is treated as stopping despite tracking lag
改变自由度：after400 choose arm reference from actual q as well as last command; preserve finger hold and command slew; densely check whole nominal segment and bounded measured-arm brake。改动：v27 fromv25: arm reference envelope0.08rad about measured q, original0.04rad command slew; unchanged hand commands and ACT; interpolation<=0.02rad; checked arm brake on conflict
H1：removing arm-reference drift will change commands before large following error and reduce actual self-intersection while retaining or improving final golf delivery
H2：contact-dependent arm torque or timing is needed for capture; measured-reference cap will prevent useful progress or merely improve geometric proxies without final delivery
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 0, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 0, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 812, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 283}`。

## R070 · MEASURED_ACT_REFERENCE

版本 `prospective_capture_v25`；类别 `full_measured_reference_pair`；布局 `[1796]`；每局 `1190` 拍；run `20261218_080006_5a4522bf`；内容哈希 `5977f5caeb4eb6a7c8a56a3828391932afcdd6e932bb5d21aef025d2e661332e`。

父决策：handoff_base.Policy.act accumulates ACT arm increments around last_target and samples only0.5/1 of measured-to-command path; after geometry rejection old last_target is treated as stopping despite tracking lag
改变自由度：after400 choose arm reference from actual q as well as last command; preserve finger hold and command slew; densely check whole nominal segment and bounded measured-arm brake。改动：v27 fromv25: arm reference envelope0.08rad about measured q, original0.04rad command slew; unchanged hand commands and ACT; interpolation<=0.02rad; checked arm brake on conflict
H1：removing arm-reference drift will change commands before large following error and reduce actual self-intersection while retaining or improving final golf delivery
H2：contact-dependent arm torque or timing is needed for capture; measured-reference cap will prevent useful progress or merely improve geometric proxies without final delivery
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 801, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 267}`。

## R071 · MEASURED_ACT_REFERENCE

版本 `measured_reference_v27`；类别 `full_measured_reference_pair`；布局 `[1796]`；每局 `1190` 拍；run `20261218_080006_74d975d6`；内容哈希 `869d89088219d6b18135ca06ab9bbde1833d0c194942698c867a8bdf4dbca204`。

父决策：handoff_base.Policy.act accumulates ACT arm increments around last_target and samples only0.5/1 of measured-to-command path; after geometry rejection old last_target is treated as stopping despite tracking lag
改变自由度：after400 choose arm reference from actual q as well as last command; preserve finger hold and command slew; densely check whole nominal segment and bounded measured-arm brake。改动：v27 fromv25: arm reference envelope0.08rad about measured q, original0.04rad command slew; unchanged hand commands and ACT; interpolation<=0.02rad; checked arm brake on conflict
H1：removing arm-reference drift will change commands before large following error and reduce actual self-intersection while retaining or improving final golf delivery
H2：contact-dependent arm torque or timing is needed for capture; measured-reference cap will prevent useful progress or merely improve geometric proxies without final delivery
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 801, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 556}`。

## R072 · CAPTURE_MOTION_DOMAIN

版本 `capture_motion_v28`；类别 `full_capture_motion_pair`；布局 `[1797]`；每局 `1190` 拍；run `20261218_080833_13fd39d9`；内容哈希 `76663d6347a4d2ab063034da49eaf696e517526a7eefbf56a50a8b1bf1a069d8`。

父决策：controller.Policy.skill_act trial_lift requires observed sphere local center within40mm of one historic held-center prior even after a different actual stable grasp lifts the sphere
改变自由度：allow a separate observed sphere-palm common-motion witness to hand over a currently held sphere; do not loosen the old40mm gate; transport receives current measured visual local center。改动：v28 adds an alternative hold witness after400 to measured_reference_v27:5to8 contiguous frames, sphere/palm vertical motion>=20mm, local spread<=12mm, observed total lift>25mm and local radius<200mm,3confirmations. Old positive gate retained.
H1：when legal sphere/palm motion is coherent but fixed-prior gate fails, motion witness will trigger real transport earlier and permit retained fourth-ball delivery
H2：apparent common motion is visual identity error or nonpersistent grasp; transport will drop the sphere, misplace it, or lack remaining time despite proxy lift
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 797, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 1, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 479}`。

## R073 · CAPTURE_MOTION_DOMAIN

版本 `measured_reference_v27`；类别 `full_capture_motion_pair`；布局 `[1797]`；每局 `1190` 拍；run `20261218_080833_5e382834`；内容哈希 `869d89088219d6b18135ca06ab9bbde1833d0c194942698c867a8bdf4dbca204`。

父决策：controller.Policy.skill_act trial_lift requires observed sphere local center within40mm of one historic held-center prior even after a different actual stable grasp lifts the sphere
改变自由度：allow a separate observed sphere-palm common-motion witness to hand over a currently held sphere; do not loosen the old40mm gate; transport receives current measured visual local center。改动：v28 adds an alternative hold witness after400 to measured_reference_v27:5to8 contiguous frames, sphere/palm vertical motion>=20mm, local spread<=12mm, observed total lift>25mm and local radius<200mm,3confirmations. Old positive gate retained.
H1：when legal sphere/palm motion is coherent but fixed-prior gate fails, motion witness will trigger real transport earlier and permit retained fourth-ball delivery
H2：apparent common motion is visual identity error or nonpersistent grasp; transport will drop the sphere, misplace it, or lack remaining time despite proxy lift
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 795, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 267}`。

## R074 · CAPTURE_MOTION_DOMAIN

版本 `measured_reference_v27`；类别 `full_capture_motion_pair`；布局 `[1798]`；每局 `1190` 拍；run `20261218_080833_a76faa82`；内容哈希 `869d89088219d6b18135ca06ab9bbde1833d0c194942698c867a8bdf4dbca204`。

父决策：controller.Policy.skill_act trial_lift requires observed sphere local center within40mm of one historic held-center prior even after a different actual stable grasp lifts the sphere
改变自由度：allow a separate observed sphere-palm common-motion witness to hand over a currently held sphere; do not loosen the old40mm gate; transport receives current measured visual local center。改动：v28 adds an alternative hold witness after400 to measured_reference_v27:5to8 contiguous frames, sphere/palm vertical motion>=20mm, local spread<=12mm, observed total lift>25mm and local radius<200mm,3confirmations. Old positive gate retained.
H1：when legal sphere/palm motion is coherent but fixed-prior gate fails, motion witness will trigger real transport earlier and permit retained fourth-ball delivery
H2：apparent common motion is visual identity error or nonpersistent grasp; transport will drop the sphere, misplace it, or lack remaining time despite proxy lift
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
未执行：R072 measured right thumb versus left palm intersection at1151/1152 after motion-witness handover; revoke fixed-center transport branch pending upstream region/path repair; original reservations remain charged；原预分配保留计费。

## R075 · CAPTURE_MOTION_DOMAIN

版本 `capture_motion_v28`；类别 `full_capture_motion_pair`；布局 `[1798]`；每局 `1190` 拍；run `20261218_080833_eb48faa7`；内容哈希 `76663d6347a4d2ab063034da49eaf696e517526a7eefbf56a50a8b1bf1a069d8`。

父决策：controller.Policy.skill_act trial_lift requires observed sphere local center within40mm of one historic held-center prior even after a different actual stable grasp lifts the sphere
改变自由度：allow a separate observed sphere-palm common-motion witness to hand over a currently held sphere; do not loosen the old40mm gate; transport receives current measured visual local center。改动：v28 adds an alternative hold witness after400 to measured_reference_v27:5to8 contiguous frames, sphere/palm vertical motion>=20mm, local spread<=12mm, observed total lift>25mm and local radius<200mm,3confirmations. Old positive gate retained.
H1：when legal sphere/palm motion is coherent but fixed-prior gate fails, motion witness will trigger real transport earlier and permit retained fourth-ball delivery
H2：apparent common motion is visual identity error or nonpersistent grasp; transport will drop the sphere, misplace it, or lack remaining time despite proxy lift
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
未执行：R072 measured right thumb versus left palm intersection at1151/1152 after motion-witness handover; revoke fixed-center transport branch pending upstream region/path repair; original reservations remain charged；原预分配保留计费。

## R076 · SPHERE_ROUTE_PARTNER_RETREAT

版本 `sphere_transport_v29`；类别 `full_sphere_route_pair`；布局 `[1799]`；每局 `1190` 拍；run `20261218_083839_10f5dd8d`；内容哈希 `6a329da890396e1213db00d935eaf86d8d01bf4c329f8c2830965de21cf376ab`。

父决策：controller.skill_act freezes the right arm at skill ownership, fixes left palm orientation and converts a box-center target using that expected orientation; completed grasp lacks a valid onward path
改变自由度：after real observed lift jointly move partner arm upward preserving finger commands, optimize actual FK-held-sphere center without fixed palm orientation, search safe landing region/height and full paths/drop within remaining budget。改动：v29 replaces postcapture raise/transport with sphere_route finite joint path and partner18cmretreat; dense nominal self checks plus15mmcrosshand margin,55mmbox clearance, checked fall path, actual sphere release gate. Capturing and first400 unchanged.
H1：a held sphere can move into release region when the partner arm vacates it and the sphere target no longer assumes fixed palm orientation; full original/strict delivery improves with no measured selfintersection
H2：the new rotated grasp slips, nominal path timing is insufficient, box estimate drifts, or geometry/box clearance rejects all routes; endpointIK alone cannot improve delivery
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 813, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 304}`。

## R077 · SPHERE_ROUTE_PARTNER_RETREAT

版本 `capture_motion_v28`；类别 `full_sphere_route_pair`；布局 `[1799]`；每局 `1190` 拍；run `20261218_083839_8cfa8c44`；内容哈希 `76663d6347a4d2ab063034da49eaf696e517526a7eefbf56a50a8b1bf1a069d8`。

父决策：controller.skill_act freezes the right arm at skill ownership, fixes left palm orientation and converts a box-center target using that expected orientation; completed grasp lacks a valid onward path
改变自由度：after real observed lift jointly move partner arm upward preserving finger commands, optimize actual FK-held-sphere center without fixed palm orientation, search safe landing region/height and full paths/drop within remaining budget。改动：v29 replaces postcapture raise/transport with sphere_route finite joint path and partner18cmretreat; dense nominal self checks plus15mmcrosshand margin,55mmbox clearance, checked fall path, actual sphere release gate. Capturing and first400 unchanged.
H1：a held sphere can move into release region when the partner arm vacates it and the sphere target no longer assumes fixed palm orientation; full original/strict delivery improves with no measured selfintersection
H2：the new rotated grasp slips, nominal path timing is insufficient, box estimate drifts, or geometry/box clearance rejects all routes; endpointIK alone cannot improve delivery
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 813, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 304}`。

## R078 · SPHERE_ROUTE_PARTNER_RETREAT

版本 `capture_motion_v28`；类别 `full_sphere_route_pair`；布局 `[1800]`；每局 `1190` 拍；run `20261218_084304_b9ca83ee`；内容哈希 `76663d6347a4d2ab063034da49eaf696e517526a7eefbf56a50a8b1bf1a069d8`。

父决策：controller.skill_act freezes the right arm at skill ownership, fixes left palm orientation and converts a box-center target using that expected orientation; completed grasp lacks a valid onward path
改变自由度：after real observed lift jointly move partner arm upward preserving finger commands, optimize actual FK-held-sphere center without fixed palm orientation, search safe landing region/height and full paths/drop within remaining budget。改动：v29 replaces postcapture raise/transport with sphere_route finite joint path and partner18cmretreat; dense nominal self checks plus15mmcrosshand margin,55mmbox clearance, checked fall path, actual sphere release gate. Capturing and first400 unchanged.
H1：a held sphere can move into release region when the partner arm vacates it and the sphere target no longer assumes fixed palm orientation; full original/strict delivery improves with no measured selfintersection
H2：the new rotated grasp slips, nominal path timing is insufficient, box estimate drifts, or geometry/box clearance rejects all routes; endpointIK alone cannot improve delivery
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 818, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 294}`。

## R079 · SPHERE_ROUTE_PARTNER_RETREAT

版本 `sphere_transport_v29`；类别 `full_sphere_route_pair`；布局 `[1800]`；每局 `1190` 拍；run `20261218_084304_81c2eee6`；内容哈希 `6a329da890396e1213db00d935eaf86d8d01bf4c329f8c2830965de21cf376ab`。

父决策：controller.skill_act freezes the right arm at skill ownership, fixes left palm orientation and converts a box-center target using that expected orientation; completed grasp lacks a valid onward path
改变自由度：after real observed lift jointly move partner arm upward preserving finger commands, optimize actual FK-held-sphere center without fixed palm orientation, search safe landing region/height and full paths/drop within remaining budget。改动：v29 replaces postcapture raise/transport with sphere_route finite joint path and partner18cmretreat; dense nominal self checks plus15mmcrosshand margin,55mmbox clearance, checked fall path, actual sphere release gate. Capturing and first400 unchanged.
H1：a held sphere can move into release region when the partner arm vacates it and the sphere target no longer assumes fixed palm orientation; full original/strict delivery improves with no measured selfintersection
H2：the new rotated grasp slips, nominal path timing is insufficient, box estimate drifts, or geometry/box clearance rejects all routes; endpointIK alone cannot improve delivery
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.report
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 818, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 294}`。

## R080 · GOLF_OBSERVED_PLANAR_APPROACH

版本 `golf_lateral_v30`；类别 `full_golf_lateral_pair`；布局 `[1801]`；每局 `1190` 拍；run `20261218_085513_9b2ee3c2`；内容哈希 `3345cbbeaa20b6c026221f68bbe88dfa4e4c1f823c996dd1e3922e1fe0c85513`。

父决策：handoff_base.Policy.act keeps the frozen ACT arm endpoint as the only later-golf approach; RGB consistency is not allowed to move that endpoint
改变自由度：current plane-conditioned overhead sphere observation changes right-arm XY approach while retaining parent fingers, partner arm and vertical reference。改动：v30 adds bounded40mm XY correction at3mm/tick during first low ACT cycle; accept only checked arm-only changes, decay if missing; first400 unchanged
H1：consistent observation of a displaced supported golf ball can move the actual capture region before closure and yield at least two finally eligible ordered stages
H2：sparse or biased observations, wrong grasp-anchor or contact timing dominate; planar correction does not yield second-ball delivery or loses previous capture
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R080
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 787, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 336}`。

## R081 · GOLF_OBSERVED_PLANAR_APPROACH

版本 `sphere_transport_v29`；类别 `full_golf_lateral_pair`；布局 `[1801]`；每局 `1190` 拍；run `20261218_085514_4c39669d`；内容哈希 `6a329da890396e1213db00d935eaf86d8d01bf4c329f8c2830965de21cf376ab`。

父决策：handoff_base.Policy.act keeps the frozen ACT arm endpoint as the only later-golf approach; RGB consistency is not allowed to move that endpoint
改变自由度：current plane-conditioned overhead sphere observation changes right-arm XY approach while retaining parent fingers, partner arm and vertical reference。改动：v30 adds bounded40mm XY correction at3mm/tick during first low ACT cycle; accept only checked arm-only changes, decay if missing; first400 unchanged
H1：consistent observation of a displaced supported golf ball can move the actual capture region before closure and yield at least two finally eligible ordered stages
H2：sparse or biased observations, wrong grasp-anchor or contact timing dominate; planar correction does not yield second-ball delivery or loses previous capture
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R080
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 792, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 330}`。

## R082 · GOLF_OBSERVED_PLANAR_APPROACH

版本 `sphere_transport_v29`；类别 `full_golf_lateral_pair`；布局 `[1802]`；每局 `1190` 拍；run `20261218_085514_fd3b0d07`；内容哈希 `6a329da890396e1213db00d935eaf86d8d01bf4c329f8c2830965de21cf376ab`。

父决策：handoff_base.Policy.act keeps the frozen ACT arm endpoint as the only later-golf approach; RGB consistency is not allowed to move that endpoint
改变自由度：current plane-conditioned overhead sphere observation changes right-arm XY approach while retaining parent fingers, partner arm and vertical reference。改动：v30 adds bounded40mm XY correction at3mm/tick during first low ACT cycle; accept only checked arm-only changes, decay if missing; first400 unchanged
H1：consistent observation of a displaced supported golf ball can move the actual capture region before closure and yield at least two finally eligible ordered stages
H2：sparse or biased observations, wrong grasp-anchor or contact timing dominate; planar correction does not yield second-ball delivery or loses previous capture
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R080
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 809, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 268}`。

## R083 · GOLF_OBSERVED_PLANAR_APPROACH

版本 `golf_lateral_v30`；类别 `full_golf_lateral_pair`；布局 `[1802]`；每局 `1190` 拍；run `20261218_085514_6e79ad17`；内容哈希 `3345cbbeaa20b6c026221f68bbe88dfa4e4c1f823c996dd1e3922e1fe0c85513`。

父决策：handoff_base.Policy.act keeps the frozen ACT arm endpoint as the only later-golf approach; RGB consistency is not allowed to move that endpoint
改变自由度：current plane-conditioned overhead sphere observation changes right-arm XY approach while retaining parent fingers, partner arm and vertical reference。改动：v30 adds bounded40mm XY correction at3mm/tick during first low ACT cycle; accept only checked arm-only changes, decay if missing; first400 unchanged
H1：consistent observation of a displaced supported golf ball can move the actual capture region before closure and yield at least two finally eligible ordered stages
H2：sparse or biased observations, wrong grasp-anchor or contact timing dominate; planar correction does not yield second-ball delivery or loses previous capture
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R080
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 809, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 262}`。

## R084 · GOLF_HISTORY_OBSERVATION_WINDOW

版本 `golf_history_v31`；类别 `full_golf_lateral_pair`；布局 `[1803]`；每局 `1190` 拍；run `20261218_091100_43390c50`；内容哈希 `36c7178c9e13f4e2ca097b00bd219f51679fb5defe55da13cfe347e1e06d6de9`。

父决策：v30.controller.act refuses all pre400 observations and PlaneGolf rejects supported centers using full3D distance to a still elevated palm; earlier visible history cannot affect approach
改变自由度：observe supported sphere before approach; keep multiple corrigible tracks,3sample15mm consistency,expire20ticks; select in current planar capture region。改动：v31 keeps v30 arm correction but expands observation history; never permanent identity lock,20tick expiry and current planar selection; no first400 action changes
H1：earlier legal scene history survives short hand occlusion, triggers a real planar command before closure and improves final eligible ordered stages>=2
H2：observation bias or wrong held-center/contact timing dominates; additional detections and motion alone do not improve delivery
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R084
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 2, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 2, "max_ordered_stages": 2, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 812, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 863}`。

## R085 · GOLF_HISTORY_OBSERVATION_WINDOW

版本 `golf_lateral_v30`；类别 `full_golf_lateral_pair`；布局 `[1803]`；每局 `1190` 拍；run `20261218_091100_17134080`；内容哈希 `3345cbbeaa20b6c026221f68bbe88dfa4e4c1f823c996dd1e3922e1fe0c85513`。

父决策：v30.controller.act refuses all pre400 observations and PlaneGolf rejects supported centers using full3D distance to a still elevated palm; earlier visible history cannot affect approach
改变自由度：observe supported sphere before approach; keep multiple corrigible tracks,3sample15mm consistency,expire20ticks; select in current planar capture region。改动：v31 keeps v30 arm correction but expands observation history; never permanent identity lock,20tick expiry and current planar selection; no first400 action changes
H1：earlier legal scene history survives short hand occlusion, triggers a real planar command before closure and improves final eligible ordered stages>=2
H2：observation bias or wrong held-center/contact timing dominates; additional detections and motion alone do not improve delivery
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R084
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 2, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 2, "max_ordered_stages": 2, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 814, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 864}`。

## R086 · GOLF_HISTORY_OBSERVATION_WINDOW

版本 `golf_lateral_v30`；类别 `full_golf_lateral_pair`；布局 `[1804]`；每局 `1190` 拍；run `20261218_091100_120172ba`；内容哈希 `3345cbbeaa20b6c026221f68bbe88dfa4e4c1f823c996dd1e3922e1fe0c85513`。

父决策：v30.controller.act refuses all pre400 observations and PlaneGolf rejects supported centers using full3D distance to a still elevated palm; earlier visible history cannot affect approach
改变自由度：observe supported sphere before approach; keep multiple corrigible tracks,3sample15mm consistency,expire20ticks; select in current planar capture region。改动：v31 keeps v30 arm correction but expands observation history; never permanent identity lock,20tick expiry and current planar selection; no first400 action changes
H1：earlier legal scene history survives short hand occlusion, triggers a real planar command before closure and improves final eligible ordered stages>=2
H2：observation bias or wrong held-center/contact timing dominates; additional detections and motion alone do not improve delivery
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R084
未执行：R084 actual right hand begins lifting third ball at624; tennis takeover627 freezes that ongoing task, preopen fails657 and holds to1190. R085 repeats takeover625. Return to partner-task ownership before more observation-only layouts; reserved charge/layout retained.；原预分配保留计费。

## R087 · GOLF_HISTORY_OBSERVATION_WINDOW

版本 `golf_history_v31`；类别 `full_golf_lateral_pair`；布局 `[1804]`；每局 `1190` 拍；run `20261218_091100_45170d95`；内容哈希 `36c7178c9e13f4e2ca097b00bd219f51679fb5defe55da13cfe347e1e06d6de9`。

父决策：v30.controller.act refuses all pre400 observations and PlaneGolf rejects supported centers using full3D distance to a still elevated palm; earlier visible history cannot affect approach
改变自由度：observe supported sphere before approach; keep multiple corrigible tracks,3sample15mm consistency,expire20ticks; select in current planar capture region。改动：v31 keeps v30 arm correction but expands observation history; never permanent identity lock,20tick expiry and current planar selection; no first400 action changes
H1：earlier legal scene history survives short hand occlusion, triggers a real planar command before closure and improves final eligible ordered stages>=2
H2：observation bias or wrong held-center/contact timing dominates; additional detections and motion alone do not improve delivery
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R084
未执行：R084 actual right hand begins lifting third ball at624; tennis takeover627 freezes that ongoing task, preopen fails657 and holds to1190. R085 repeats takeover625. Return to partner-task ownership before more observation-only layouts; reserved charge/layout retained.；原预分配保留计费。

## R088 · PARTNER_TASK_OWNERSHIP

版本 `partner_activity_v32`；类别 `full_partner_activity_pair`；布局 `[1805]`；每局 `1190` 拍；run `20261218_092028_780ebd10`；内容哈希 `80b201e322b7714832fd3e6e2e102808e41951e185dc2a95012353fdb898822b`。

父决策：transport_base.Parent.act maps low right proximal-finger mean to empty hand, then owned=True freezes right arm immediately although another object transport may already be active
改变自由度：defer taking both arms while measured partner motion/tracking/finger changes or proposed ACT arm motion remains active; let ACT continue existing transport。改动：v32 adds measured five-tick partner activity gate after original full capture feasibility, before three-tick owner confirmation; no simulator reset, no force/score inputs
H1：right ongoing transport reaches third-ball delivery before left skill ownership; finally eligible ordered stages>=3 without new selfintersection
H2：motion gate rejects useful handoffs, fails to distinguish holding/empty, or ACT itself cannot deliver; no final-stage improvement or lost prior tennis capture
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R088
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 818, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 287}`。

## R089 · PARTNER_TASK_OWNERSHIP

版本 `golf_history_v31`；类别 `full_partner_activity_pair`；布局 `[1805]`；每局 `1190` 拍；run `20261218_092028_bef9bb8e`；内容哈希 `36c7178c9e13f4e2ca097b00bd219f51679fb5defe55da13cfe347e1e06d6de9`。

父决策：transport_base.Parent.act maps low right proximal-finger mean to empty hand, then owned=True freezes right arm immediately although another object transport may already be active
改变自由度：defer taking both arms while measured partner motion/tracking/finger changes or proposed ACT arm motion remains active; let ACT continue existing transport。改动：v32 adds measured five-tick partner activity gate after original full capture feasibility, before three-tick owner confirmation; no simulator reset, no force/score inputs
H1：right ongoing transport reaches third-ball delivery before left skill ownership; finally eligible ordered stages>=3 without new selfintersection
H2：motion gate rejects useful handoffs, fails to distinguish holding/empty, or ACT itself cannot deliver; no final-stage improvement or lost prior tennis capture
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R088
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 4, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 4, "max_ordered_stages": 4, "full_native_count": 1, "full_strict_count": 1, "later_policy_decisions": 780, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 431}`。

## R090 · PARTNER_TASK_OWNERSHIP

版本 `golf_history_v31`；类别 `full_partner_activity_pair`；布局 `[1806]`；每局 `1190` 拍；run `20261218_092028_8b33d0f0`；内容哈希 `36c7178c9e13f4e2ca097b00bd219f51679fb5defe55da13cfe347e1e06d6de9`。

父决策：transport_base.Parent.act maps low right proximal-finger mean to empty hand, then owned=True freezes right arm immediately although another object transport may already be active
改变自由度：defer taking both arms while measured partner motion/tracking/finger changes or proposed ACT arm motion remains active; let ACT continue existing transport。改动：v32 adds measured five-tick partner activity gate after original full capture feasibility, before three-tick owner confirmation; no simulator reset, no force/score inputs
H1：right ongoing transport reaches third-ball delivery before left skill ownership; finally eligible ordered stages>=3 without new selfintersection
H2：motion gate rejects useful handoffs, fails to distinguish holding/empty, or ACT itself cannot deliver; no final-stage improvement or lost prior tennis capture
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R088
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 811, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 628}`。

## R091 · PARTNER_TASK_OWNERSHIP

版本 `partner_activity_v32`；类别 `full_partner_activity_pair`；布局 `[1806]`；每局 `1190` 拍；run `20261218_092028_799696c5`；内容哈希 `80b201e322b7714832fd3e6e2e102808e41951e185dc2a95012353fdb898822b`。

父决策：transport_base.Parent.act maps low right proximal-finger mean to empty hand, then owned=True freezes right arm immediately although another object transport may already be active
改变自由度：defer taking both arms while measured partner motion/tracking/finger changes or proposed ACT arm motion remains active; let ACT continue existing transport。改动：v32 adds measured five-tick partner activity gate after original full capture feasibility, before three-tick owner confirmation; no simulator reset, no force/score inputs
H1：right ongoing transport reaches third-ball delivery before left skill ownership; finally eligible ordered stages>=3 without new selfintersection
H2：motion gate rejects useful handoffs, fails to distinguish holding/empty, or ACT itself cannot deliver; no final-stage improvement or lost prior tennis capture
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R088
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 3}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 812, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 618}`。

## R092 · FINGER_BLOCKAGE_PALM_REFERENCE

版本 `finger_feedback_v34`；类别 `full_finger_feedback_pair`；布局 `[1807]`；每局 `1190` 拍；run `20261218_093811_1278d271`；内容哈希 `aa5da26ccc41cc4c09f4b3a70b1b0e24e5cc6b096a95506ee623aff48e36d418`。

父决策：handoff_base ACT target continues lowering palm while measured fingertips stall and actual finger joints deviate from legal command; arm-only tracking guard misses finger execution constraint
改变自由度：replace further downward right-palm reference by measured palm+10mm unloading when legal q/command history detects stalled fingertips under descent; keep parent fingers,XY and orientation。改动：v34 new feedback condition5ticks palm drop>=5mm and fingertip span<=2mm, finger error>0.12rad with downward reference; latch minimum palm reference+10mm until measured+commanded lift; first400 unchanged
H1：unloading decreases measured finger-limit excess and preserves grasp/transport to full native+strict delivery; a bounded command alone was insufficient
H2：stall is normal grasp contact or detection is too late; unloading loses grasp, fails to reduce actual excess, or prevents task progression
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R092
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 808, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 301}`。

## R093 · FINGER_BLOCKAGE_PALM_REFERENCE

版本 `golf_history_v31`；类别 `full_finger_feedback_pair`；布局 `[1807]`；每局 `1190` 拍；run `20261218_093811_92d5cb85`；内容哈希 `36c7178c9e13f4e2ca097b00bd219f51679fb5defe55da13cfe347e1e06d6de9`。

父决策：handoff_base ACT target continues lowering palm while measured fingertips stall and actual finger joints deviate from legal command; arm-only tracking guard misses finger execution constraint
改变自由度：replace further downward right-palm reference by measured palm+10mm unloading when legal q/command history detects stalled fingertips under descent; keep parent fingers,XY and orientation。改动：v34 new feedback condition5ticks palm drop>=5mm and fingertip span<=2mm, finger error>0.12rad with downward reference; latch minimum palm reference+10mm until measured+commanded lift; first400 unchanged
H1：unloading decreases measured finger-limit excess and preserves grasp/transport to full native+strict delivery; a bounded command alone was insufficient
H2：stall is normal grasp contact or detection is too late; unloading loses grasp, fails to reduce actual excess, or prevents task progression
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R092
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 807, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 300}`。

## R094 · FINGER_BLOCKAGE_PALM_REFERENCE

版本 `golf_history_v31`；类别 `full_finger_feedback_pair`；布局 `[1808]`；每局 `1190` 拍；run `20261218_093812_985a9337`；内容哈希 `36c7178c9e13f4e2ca097b00bd219f51679fb5defe55da13cfe347e1e06d6de9`。

父决策：handoff_base ACT target continues lowering palm while measured fingertips stall and actual finger joints deviate from legal command; arm-only tracking guard misses finger execution constraint
改变自由度：replace further downward right-palm reference by measured palm+10mm unloading when legal q/command history detects stalled fingertips under descent; keep parent fingers,XY and orientation。改动：v34 new feedback condition5ticks palm drop>=5mm and fingertip span<=2mm, finger error>0.12rad with downward reference; latch minimum palm reference+10mm until measured+commanded lift; first400 unchanged
H1：unloading decreases measured finger-limit excess and preserves grasp/transport to full native+strict delivery; a bounded command alone was insufficient
H2：stall is normal grasp contact or detection is too late; unloading loses grasp, fails to reduce actual excess, or prevents task progression
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R092
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 806, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 630}`。

## R095 · FINGER_BLOCKAGE_PALM_REFERENCE

版本 `finger_feedback_v34`；类别 `full_finger_feedback_pair`；布局 `[1808]`；每局 `1190` 拍；run `20261218_093812_fcd97870`；内容哈希 `aa5da26ccc41cc4c09f4b3a70b1b0e24e5cc6b096a95506ee623aff48e36d418`。

父决策：handoff_base ACT target continues lowering palm while measured fingertips stall and actual finger joints deviate from legal command; arm-only tracking guard misses finger execution constraint
改变自由度：replace further downward right-palm reference by measured palm+10mm unloading when legal q/command history detects stalled fingertips under descent; keep parent fingers,XY and orientation。改动：v34 new feedback condition5ticks palm drop>=5mm and fingertip span<=2mm, finger error>0.12rad with downward reference; latch minimum palm reference+10mm until measured+commanded lift; first400 unchanged
H1：unloading decreases measured finger-limit excess and preserves grasp/transport to full native+strict delivery; a bounded command alone was insufficient
H2：stall is normal grasp contact or detection is too late; unloading loses grasp, fails to reduce actual excess, or prevents task progression
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R092
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 806, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 309}`。

## R096 · BILATERAL_BLOCKAGE_AND_PARTNER

版本 `bilateral_feedback_v35`；类别 `full_bilateral_feedback_pair`；布局 `[1809]`；每局 `1190` 拍；run `20261218_095749_826c5180`；内容哈希 `6e312604fc0ec476a2ad0f3fd2c1143e44d52e61a554b7ab2755987867819507`。

父决策：v34 applies execution feedback only to right ACT arm while new maximum measured violation occurs on left; both-arm ownership can also interrupt an active right transport
改变自由度：allow same measured blockage feedback on either ACT hand and defer both-arm takeover during measured partner activity; preserve every parent finger command and checked arm continuity。改动：v35 combines bilateral feedback with tested v32 partner activity condition. Compare net controller effect; no claim of single-factor isolation. Right-only feedback retained as fallback if both proposal rejected.
H1：left constraint now changes actual left palm before prolonged bending, decreases global400–700 measured limit excess and creates or preserves four-ball delivery
H2：left stall is normal grasp or occurs too late; unloading/reordering loses grasp or still leaves capture corridor inaccessible, no final benefit
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R096
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 805, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 303}`。

## R097 · BILATERAL_BLOCKAGE_AND_PARTNER

版本 `finger_feedback_v34`；类别 `full_bilateral_feedback_pair`；布局 `[1809]`；每局 `1190` 拍；run `20261218_095749_bd07521d`；内容哈希 `aa5da26ccc41cc4c09f4b3a70b1b0e24e5cc6b096a95506ee623aff48e36d418`。

父决策：v34 applies execution feedback only to right ACT arm while new maximum measured violation occurs on left; both-arm ownership can also interrupt an active right transport
改变自由度：allow same measured blockage feedback on either ACT hand and defer both-arm takeover during measured partner activity; preserve every parent finger command and checked arm continuity。改动：v35 combines bilateral feedback with tested v32 partner activity condition. Compare net controller effect; no claim of single-factor isolation. Right-only feedback retained as fallback if both proposal rejected.
H1：left constraint now changes actual left palm before prolonged bending, decreases global400–700 measured limit excess and creates or preserves four-ball delivery
H2：left stall is normal grasp or occurs too late; unloading/reordering loses grasp or still leaves capture corridor inaccessible, no final benefit
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R096
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 0, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 807, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 301}`。

## R098 · BILATERAL_BLOCKAGE_AND_PARTNER

版本 `finger_feedback_v34`；类别 `full_bilateral_feedback_pair`；布局 `[1810]`；每局 `1190` 拍；run `20261218_095749_6b7b466f`；内容哈希 `aa5da26ccc41cc4c09f4b3a70b1b0e24e5cc6b096a95506ee623aff48e36d418`。

父决策：v34 applies execution feedback only to right ACT arm while new maximum measured violation occurs on left; both-arm ownership can also interrupt an active right transport
改变自由度：allow same measured blockage feedback on either ACT hand and defer both-arm takeover during measured partner activity; preserve every parent finger command and checked arm continuity。改动：v35 combines bilateral feedback with tested v32 partner activity condition. Compare net controller effect; no claim of single-factor isolation. Right-only feedback retained as fallback if both proposal rejected.
H1：left constraint now changes actual left palm before prolonged bending, decreases global400–700 measured limit excess and creates or preserves four-ball delivery
H2：left stall is normal grasp or occurs too late; unloading/reordering loses grasp or still leaves capture corridor inaccessible, no final benefit
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R096
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 815, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 440}`。

## R099 · BILATERAL_BLOCKAGE_AND_PARTNER

版本 `bilateral_feedback_v35`；类别 `full_bilateral_feedback_pair`；布局 `[1810]`；每局 `1190` 拍；run `20261218_095749_cf144370`；内容哈希 `6e312604fc0ec476a2ad0f3fd2c1143e44d52e61a554b7ab2755987867819507`。

父决策：v34 applies execution feedback only to right ACT arm while new maximum measured violation occurs on left; both-arm ownership can also interrupt an active right transport
改变自由度：allow same measured blockage feedback on either ACT hand and defer both-arm takeover during measured partner activity; preserve every parent finger command and checked arm continuity。改动：v35 combines bilateral feedback with tested v32 partner activity condition. Compare net controller effect; no claim of single-factor isolation. Right-only feedback retained as fallback if both proposal rejected.
H1：left constraint now changes actual left palm before prolonged bending, decreases global400–700 measured limit excess and creates or preserves four-ball delivery
H2：left stall is normal grasp or occurs too late; unloading/reordering loses grasp or still leaves capture corridor inaccessible, no final benefit
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R096
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 816, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 567}`。

## R100 · GOLF_CONTACT_ORDER

版本 `contact_order_v36`；类别 `full_contact_order_pair`；布局 `[1811]`；每局 `1190` 拍；run `20261218_101613_6ddbf67f`；内容哈希 `3ff691c8ac789d9b22366ca75b6605ab0e67fb9245118cc6d9893c7581915634`。

父决策：ACT first later-grasp thumb opposition closes before opposing fingers reach sphere; v35 changes palm reference after blockage while retaining that earlier contact order
改变自由度：change thumb opposition timing before contact, preserve parent bilateral feedback arms and every other finger。改动：v36 adds only early thumb-opposition delay to locked v35; measured opposing closure or lift ends it permanently; no reopen after closure or observation loss
H1：early lone thumb proximity pushes ball out before opposition; delayed thumb permits opposing capture, actual golf lift and retained second-stage delivery without losing parent stages
H2：palm location or complete grasp family dominates, delay misses useful contact and no second-stage delivery follows
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R100
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 800, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 313}`。

## R101 · GOLF_CONTACT_ORDER

版本 `bilateral_feedback_v35`；类别 `full_contact_order_pair`；布局 `[1811]`；每局 `1190` 拍；run `20261218_101613_882f46c6`；内容哈希 `6e312604fc0ec476a2ad0f3fd2c1143e44d52e61a554b7ab2755987867819507`。

父决策：ACT first later-grasp thumb opposition closes before opposing fingers reach sphere; v35 changes palm reference after blockage while retaining that earlier contact order
改变自由度：change thumb opposition timing before contact, preserve parent bilateral feedback arms and every other finger。改动：v36 adds only early thumb-opposition delay to locked v35; measured opposing closure or lift ends it permanently; no reopen after closure or observation loss
H1：early lone thumb proximity pushes ball out before opposition; delayed thumb permits opposing capture, actual golf lift and retained second-stage delivery without losing parent stages
H2：palm location or complete grasp family dominates, delay misses useful contact and no second-stage delivery follows
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R100
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 805, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 308}`。

## R102 · GOLF_CONTACT_ORDER

版本 `bilateral_feedback_v35`；类别 `full_contact_order_pair`；布局 `[1812]`；每局 `1190` 拍；run `20261218_101613_7cccb70b`；内容哈希 `6e312604fc0ec476a2ad0f3fd2c1143e44d52e61a554b7ab2755987867819507`。

父决策：ACT first later-grasp thumb opposition closes before opposing fingers reach sphere; v35 changes palm reference after blockage while retaining that earlier contact order
改变自由度：change thumb opposition timing before contact, preserve parent bilateral feedback arms and every other finger。改动：v36 adds only early thumb-opposition delay to locked v35; measured opposing closure or lift ends it permanently; no reopen after closure or observation loss
H1：early lone thumb proximity pushes ball out before opposition; delayed thumb permits opposing capture, actual golf lift and retained second-stage delivery without losing parent stages
H2：palm location or complete grasp family dominates, delay misses useful contact and no second-stage delivery follows
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R100
判决：`{"verdict": "supported", "metric": "max_retained_ordered_stages", "observed": 3, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 3, "max_ordered_stages": 3, "full_native_count": 1, "full_strict_count": 0, "later_policy_decisions": 630, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 321}`。

## R103 · GOLF_CONTACT_ORDER

版本 `contact_order_v36`；类别 `full_contact_order_pair`；布局 `[1812]`；每局 `1190` 拍；run `20261218_101613_457c435f`；内容哈希 `3ff691c8ac789d9b22366ca75b6605ab0e67fb9245118cc6d9893c7581915634`。

父决策：ACT first later-grasp thumb opposition closes before opposing fingers reach sphere; v35 changes palm reference after blockage while retaining that earlier contact order
改变自由度：change thumb opposition timing before contact, preserve parent bilateral feedback arms and every other finger。改动：v36 adds only early thumb-opposition delay to locked v35; measured opposing closure or lift ends it permanently; no reopen after closure or observation loss
H1：early lone thumb proximity pushes ball out before opposition; delayed thumb permits opposing capture, actual golf lift and retained second-stage delivery without losing parent stages
H2：palm location or complete grasp family dominates, delay misses useful contact and no second-stage delivery follows
事前预测：`{"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R100
判决：`{"verdict": "refuted", "metric": "max_retained_ordered_stages", "observed": 1, "predicted": {"metric": "max_retained_ordered_stages", "op": ">=", "value": 2}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "later_policy_decisions": 790, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 321}`。

## R104 · SPLIT_ARM_OWNERSHIP

版本 `split_ownership_v37`；类别 `full_split_ownership_pair`；布局 `[1813]`；每局 `1190` 拍；run `20261218_103952_1af27b80`；内容哈希 `740184b4d73ab2916ac3e57207e6df993e2c72b02feb9c6c8e3e20771fba443e`。

父决策：transport_base.Parent.act makes left capture take both arms and requires right inactivity; R101 has14viable approaches rejected, while R084 actual right carry was frozen by old unrestricted takeover
改变自由度：left observed capture and right ACT own different named joints; combined full path checked before sending; shared sphere transport waits original right-quiet condition。改动：v37 fromv35 changes arm ownership only when parent would defer left capture for active right arm; right ACT plus feedback continues and combined geometry is checked; original strict and native scores unchanged
H1：parallel left capture retains right transport instead of freezing it or missing the left opportunity, actual tennis lift follows and four-ball strict delivery increases
H2：left capture itself or later shared path is limiting; mixed command coupling blocks the hand, loses earlier task progress, or grasp finishes too late
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R104
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "full_strict_unknown_count": 0, "later_policy_decisions": 820, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 800}`。

## R105 · SPLIT_ARM_OWNERSHIP

版本 `bilateral_feedback_v35`；类别 `full_split_ownership_pair`；布局 `[1813]`；每局 `1190` 拍；run `20261218_103952_83bd8b9c`；内容哈希 `6e312604fc0ec476a2ad0f3fd2c1143e44d52e61a554b7ab2755987867819507`。

父决策：transport_base.Parent.act makes left capture take both arms and requires right inactivity; R101 has14viable approaches rejected, while R084 actual right carry was frozen by old unrestricted takeover
改变自由度：left observed capture and right ACT own different named joints; combined full path checked before sending; shared sphere transport waits original right-quiet condition。改动：v37 fromv35 changes arm ownership only when parent would defer left capture for active right arm; right ACT plus feedback continues and combined geometry is checked; original strict and native scores unchanged
H1：parallel left capture retains right transport instead of freezing it or missing the left opportunity, actual tennis lift follows and four-ball strict delivery increases
H2：left capture itself or later shared path is limiting; mixed command coupling blocks the hand, loses earlier task progress, or grasp finishes too late
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R104
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "full_strict_unknown_count": 0, "later_policy_decisions": 820, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 298}`。

## R106 · SPLIT_ARM_OWNERSHIP

版本 `bilateral_feedback_v35`；类别 `full_split_ownership_pair`；布局 `[1814]`；每局 `1190` 拍；run `20261218_103952_29410126`；内容哈希 `6e312604fc0ec476a2ad0f3fd2c1143e44d52e61a554b7ab2755987867819507`。

父决策：transport_base.Parent.act makes left capture take both arms and requires right inactivity; R101 has14viable approaches rejected, while R084 actual right carry was frozen by old unrestricted takeover
改变自由度：left observed capture and right ACT own different named joints; combined full path checked before sending; shared sphere transport waits original right-quiet condition。改动：v37 fromv35 changes arm ownership only when parent would defer left capture for active right arm; right ACT plus feedback continues and combined geometry is checked; original strict and native scores unchanged
H1：parallel left capture retains right transport instead of freezing it or missing the left opportunity, actual tennis lift follows and four-ball strict delivery increases
H2：left capture itself or later shared path is limiting; mixed command coupling blocks the hand, loses earlier task progress, or grasp finishes too late
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R104
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "full_strict_unknown_count": 0, "later_policy_decisions": 617, "geometry_unknown_count": 0, "Q1_count": 0, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 492}`。

## R107 · SPLIT_ARM_OWNERSHIP

版本 `split_ownership_v37`；类别 `full_split_ownership_pair`；布局 `[1814]`；每局 `1190` 拍；run `20261218_103952_f631a5f4`；内容哈希 `740184b4d73ab2916ac3e57207e6df993e2c72b02feb9c6c8e3e20771fba443e`。

父决策：transport_base.Parent.act makes left capture take both arms and requires right inactivity; R101 has14viable approaches rejected, while R084 actual right carry was frozen by old unrestricted takeover
改变自由度：left observed capture and right ACT own different named joints; combined full path checked before sending; shared sphere transport waits original right-quiet condition。改动：v37 fromv35 changes arm ownership only when parent would defer left capture for active right arm; right ACT plus feedback continues and combined geometry is checked; original strict and native scores unchanged
H1：parallel left capture retains right transport instead of freezing it or missing the left opportunity, actual tennis lift follows and four-ball strict delivery increases
H2：left capture itself or later shared path is limiting; mixed command coupling blocks the hand, loses earlier task progress, or grasp finishes too late
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R104
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "full_strict_unknown_count": 0, "later_policy_decisions": 609, "geometry_unknown_count": 0, "Q1_count": 0, "M_count": 0, "Q1_and_M_count": 0, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 498}`。

## R108 · MEASURED_HELD_REFERENCE

版本 `held_reference_v38`；类别 `full_held_reference_pair`；布局 `[1815]`；每局 `1190` 拍；run `20261218_110328_a0640f5f`；内容哈希 `7903a3170890a049dfd6eaf7d161fe225d61830f1906e58e128149198bf0539c`。

父决策：trial_lift freezes one estimated palm-local sphere point; joint waypoint completion then sends unchanged commands despite persistent measured sphere-goal error
改变自由度：update a stable measured held-reference and replan the complete route from actual state, preserving all release thresholds and existing partner goal。改动：v38 updates reference after20settled intervals; last10 local points spread<=10mm, old/new difference5–40mm, original full release15mm and all drop/clearance/stability predicates retained. At most2 shared replans; no information exits unchanged loop.
H1：initial sphere observation bias persists in the frozen local point; fresh stable palm-relative estimate changes the actual route and enables release/retention
H2：new visual estimate is biased or the changed route loses grasp/earlier progress; extra motion gives no strict delivery benefit. Large physical slip explanation was refuted onR104.
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R108
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 2, "max_ordered_stages": 2, "full_native_count": 0, "full_strict_count": 0, "full_strict_unknown_count": 0, "later_policy_decisions": 808, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 309}`。
末批机制复核：v38两个新布局参考更新与新干预命令均为0；机制未到达，阶段差不能归因于持点更新。

## R109 · MEASURED_HELD_REFERENCE

版本 `split_ownership_v37`；类别 `full_held_reference_pair`；布局 `[1815]`；每局 `1190` 拍；run `20261218_110328_48446d65`；内容哈希 `740184b4d73ab2916ac3e57207e6df993e2c72b02feb9c6c8e3e20771fba443e`。

父决策：trial_lift freezes one estimated palm-local sphere point; joint waypoint completion then sends unchanged commands despite persistent measured sphere-goal error
改变自由度：update a stable measured held-reference and replan the complete route from actual state, preserving all release thresholds and existing partner goal。改动：v38 updates reference after20settled intervals; last10 local points spread<=10mm, old/new difference5–40mm, original full release15mm and all drop/clearance/stability predicates retained. At most2 shared replans; no information exits unchanged loop.
H1：initial sphere observation bias persists in the frozen local point; fresh stable palm-relative estimate changes the actual route and enables release/retention
H2：new visual estimate is biased or the changed route loses grasp/earlier progress; extra motion gives no strict delivery benefit. Large physical slip explanation was refuted onR104.
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R108
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "full_strict_unknown_count": 0, "later_policy_decisions": 808, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 309}`。
末批机制复核：v38两个新布局参考更新与新干预命令均为0；机制未到达，阶段差不能归因于持点更新。

## R110 · MEASURED_HELD_REFERENCE

版本 `split_ownership_v37`；类别 `full_held_reference_pair`；布局 `[1816]`；每局 `1190` 拍；run `20261218_111205_129b7fee`；内容哈希 `740184b4d73ab2916ac3e57207e6df993e2c72b02feb9c6c8e3e20771fba443e`。

父决策：trial_lift freezes one estimated palm-local sphere point; joint waypoint completion then sends unchanged commands despite persistent measured sphere-goal error
改变自由度：update a stable measured held-reference and replan the complete route from actual state, preserving all release thresholds and existing partner goal。改动：v38 updates reference after20settled intervals; last10 local points spread<=10mm, old/new difference5–40mm, original full release15mm and all drop/clearance/stability predicates retained. At most2 shared replans; no information exits unchanged loop.
H1：initial sphere observation bias persists in the frozen local point; fresh stable palm-relative estimate changes the actual route and enables release/retention
H2：new visual estimate is biased or the changed route loses grasp/earlier progress; extra motion gives no strict delivery benefit. Large physical slip explanation was refuted onR104.
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R111
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "full_strict_unknown_count": 0, "later_policy_decisions": 801, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 319}`。
末批机制复核：v38两个新布局参考更新与新干预命令均为0；机制未到达，阶段差不能归因于持点更新。

## R111 · MEASURED_HELD_REFERENCE

版本 `held_reference_v38`；类别 `full_held_reference_pair`；布局 `[1816]`；每局 `1190` 拍；run `20261218_111205_4524ce82`；内容哈希 `7903a3170890a049dfd6eaf7d161fe225d61830f1906e58e128149198bf0539c`。

父决策：trial_lift freezes one estimated palm-local sphere point; joint waypoint completion then sends unchanged commands despite persistent measured sphere-goal error
改变自由度：update a stable measured held-reference and replan the complete route from actual state, preserving all release thresholds and existing partner goal。改动：v38 updates reference after20settled intervals; last10 local points spread<=10mm, old/new difference5–40mm, original full release15mm and all drop/clearance/stability predicates retained. At most2 shared replans; no information exits unchanged loop.
H1：initial sphere observation bias persists in the frozen local point; fresh stable palm-relative estimate changes the actual route and enables release/retention
H2：new visual estimate is biased or the changed route loses grasp/earlier progress; extra motion gives no strict delivery benefit. Large physical slip explanation was refuted onR104.
事前预测：`{"metric": "full_strict_count", "op": ">=", "value": 1}`。
反驳后的动作：.envs/policy/bin/python -m b2d.lab.reach27.handoff_diagnostic R111
判决：`{"verdict": "refuted", "metric": "full_strict_count", "observed": 0, "predicted": {"metric": "full_strict_count", "op": ">=", "value": 1}}`。
实际汇总：`{"episodes": 1, "native_evidence_missing_count": 0, "max_retained_ordered_stages": 1, "max_ordered_stages": 1, "full_native_count": 0, "full_strict_count": 0, "full_strict_unknown_count": 0, "later_policy_decisions": 801, "geometry_unknown_count": 0, "Q1_count": 1, "M_count": 1, "Q1_and_M_count": 1, "intersection_episodes": 0, "closed_episodes": 1, "released_episodes": 1, "visible_decisions": 320}`。
末批机制复核：v38两个新布局参考更新与新干预命令均为0；机制未到达，阶段差不能归因于持点更新。
