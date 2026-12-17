# domain27 方法树

> 发布副本：依据用户随后“重要的md文件和代码文件上传github”的要求整理。原文件及研究冻结记录保留；原始日志、录像和结构化结果仅以本机相对路径注明。来源与校验值见[发布索引](README.md)。 本树保留验证前冻结状态，节点中的待验证表述不是最终结论；验证结果见[最终报告](FINAL_REPORT.md)。

四球按运行时指令次序稳定装箱且保留箱和已完成目标；区分工程成绩与可反证定义域。

根约束：{"task": 27, "input": "q, instruction, five RGB, own history", "policy_steps": 1190, "Hz": [60, 20], "K": 1, "Full": true, "extra_noise": 0, "extra_delay": 0, "tau": 0.75, "tau_rationale": "exploratory handoff requirement; small bins cannot establish calibrated probability", "strict_window_samples": 10}

## TASK — 有序完成且最终留箱

来源：人给的任务与锁定上游；父节点：None；状态：immutable


## REACH — 第一目标到达可控捕获区且下游可接手

来源：Agent按历史证据提出；父节点：TASK；状态：active

- **handoff**：first ball stable ten-sample native predicate within 360 decisions; retained at horizon separately
- **methods**：["ACT", "rgb_enclosure_v2", "alternative to be chosen after legal-observation audit"]

## H_ACT — 沿用ACT接近与闭合能将球送入可捕获区

来源：历史方法假设；本轮待检验；父节点：REACH；状态：active

- **x**：preaction target-to-palm relative motion / q tracking; baseline observational
- **boundary**：not identified yet
- **delta**：unknown until measurement audit
- **inside_prediction**：visible target remains capturable before closure; first-ball handoff by 360
- **outside_prediction**：unconfirmed motion/overextension predicts first-ball handoff failure
- **unknown_action**：unchanged ACT control
- **competitor**：vision association or contact mechanics, not occlusion, causes earliest miss
- **window**：360
- **minimal_counterexample**：ball moves out before closure despite visible inputs
- **tools**：["official ACT", "independent offline native evaluator"]
- **scope**：all actuated joints; ACT decides wrist, closure, lift and switching

## H_CONTACT — 径向指尖目标足以保证试抬保持

来源：solve27历史假设；父节点：REACH；状态：refuted

- **historical_local_stop**：true
- **evidence**：["solve27 capture_skill_v1 lift failures", "tracked_contact_v1 1307 regression", "rgb_enclosure_v2 1619 full regression"]
- **retained**：bounded geometry solvable is numerical evidence only
- **withdrawn**：small fingertip error implies held object

## H_OCC — 短时缺测时球随掌刚性运动

来源：人给的优先假设；旧代码实现；父节点：REACH；状态：pending_audit

- **boundary**：use visible pre-hide relative velocity; no truth in features
- **minimal_counterexample**：table-supported ball with moving palm
- **alternative**：world stationary/velocity support model; fresh-vision verification

## H_A_domain — 历史径向优化器作为固定对照，测试其适用范围

来源：历史知识；原样对照不恢复修补预算；父节点：REACH；状态：active

- **reason**：保留旧分支以区分既有成功与改动损失；不假定指尖几何足够
- **scope**：ACT腕、闭合时机、搬运；仅六个右手指关节优化
- **tools**：["nominal FK", "two-wrist RGB triangulation", "bounded least squares"]
- **x**：world-fixed versus hand-fixed visible motion residual before loss
- **boundary**：zero signed residual with ±10mm band over4decisions
- **window**：360
- **handoff**：first-ball ten-sample stable window then retention
- **inside_prediction**：no automatic claim of success from geometry
- **outside_prediction**：table-supported moving-wrist regime makes palm-rigid propagation inaccurate
- **unknown_action**：historical A kept unchanged for control
- **minimal_counterexample**：lower geometric residual but slip before native transfer
- **optimization**：radial surface distance plus proximal/distal regularization
- **code**：[research/work/domain27/B/rep1/enclosure_A/policy.py](../../../../research/work/domain27/B/rep1/enclosure_A/policy.py)

## H_SUPPORT — 重新定位并包围后闭合，比沿用接近时序更能形成可搬运状态

来源：Agent新提出的父节点重建；父节点：REACH；状态：frozen

- **reason**：历史持续几何接触失败，改为先独立完成包围再闭合及试抬，保留实测验证
- **scope**：right arm and all20 right-hand joints; ACT only background proposal; own takeover, surround,close,lift,return events
- **optimization**：five equatorial contact directions, thumb opposition, estimated support clearance, orientation regularization; bounded incremental commands
- **sufficiency_assumption**：observable surround plus closure response predicts fresh visual carry; explicitly NOT guaranteed by numerical residual
- **minimal_counterexample**：solver converges and measured surround reached but fresh RGB shows no held rise
- **x**：minimum ACT-proposal fingertip height minus visually inferred support, at first takeover gate
- **b**：0
- **delta**：0.02
- **units**：m
- **inside_prediction**：negative clearance: B better first-ball handoff; positive clearance: A avoids unnecessary intervention
- **outside_prediction**：opposite sign advantage; uncertainty band not routed
- **unknown_action**：fixed B exploratory mode with uncertain forecast; no probability fabrication
- **window**：360
- **handoff**：fresh visual ball rise>30mm and relative drift<25mm for5 frames, followed by stable first-ball container predicate by360
- **competition**：["visual association wrong", "geometric surround insufficient", "ACT phase mismatch after intervention"]
- **paired_intervention**：A unchanged versus B independent support-aware approach; same prefix until branch, only right-arm/hand controller replaced
- **local_budget**：{"versions": 1, "first_full_pairs": 2, "stop": "two triggered new-layout physical failures without improved G or reproducible success loss => freeze subtree"}
- **code**：[research/work/domain27/B/rep1/support_B/policy.py](../../../../research/work/domain27/B/rep1/support_B/policy.py)
- **tools**：["nominal FK", "multiview RGB", "bounded nonlinear least squares"]
- **failure_modes**：["stale/misassociated center", "IK local minimum", "contact objective insufficient", "large ACT handback mismatch"]
- **method_states**：{"associated_B": "frozen_after_two_repeated_geometry_loss_runs", "verification_B": "one_predeclared_upstream_observation_repair_under_test"}
- **boundary_revision**：Signed proposed-tip clearance alone did not identify a successful handoff: high-side1621 and low-side1318 both failed G360; numerical surround reached but observation failed before carry verification.
- **evidence**：[{"run": "20261217_142449_835b6629", "layout": 1621, "independent_steps": 33, "G360": false, "failure": "fresh_geometry_lost; later ball lifted after ACT return but no box entry"}, {"run": "20261217_143646_8a489f83", "layout": 1318, "independent_steps": 25, "G360": false, "failure": "fresh_geometry_lost after surround"}]
- **withdrawn_scope**：Signed clearance does not suffice to select a controller with downstream handoff; two geometry-loss failures; local mono repair failed on2newlayouts.

## H_ASSOC_REACH — 先恢复合法定位覆盖，才能检验下游控制

来源：旧tracked_contact_v1估计器复用；Agent发现1620未触发；父节点：REACH；状态：active

- **reason**：1620 A只有4次定位且0次指令修改；B不能作为接触失败负样本。原色块最大区域选择受橙黄背景干扰。
- **retained**：existing frozen multihypothesis association only; no claim grasp becomes sufficient
- **rejected**：single maximum orange region is reliably target
- **methods**：["associated_A", "associated_B"]
- **scope**：common upstream observation estimator, identical in both arms of comparison
- **x**：positive-depth ray pair consistency and legal history
- **minimal_counterexample**：valid geometry tracks background or no extra coverage
- **unknown_action**：ACT through fixed baseline
- **window**：360

## H_FRESH_MONO — 双目缺测时新鲜单目尺度观测能继续验证，避免把遮挡当丢球

来源：Agent由1621先观察到的定位失败提出；一次局部修补；父节点：H_SUPPORT；状态：frozen

- **family**：support_geometry_observation
- **local_patch_allowance**：1
- **reason**：1621在62拍达到包围，73拍因双目缺测回ACT；83拍目标相同但实测关节差0.598rad；离线首球升431mm却未入箱，不能把缺测直接标签为未抓住
- **retained**：same support-aware controller and exact transition thresholds; fresh measured vision required
- **withdrawn**：no two-view solution implies no usable observation
- **x**：monocular extent-derived uncertainty versus last triangulated radius
- **b**：0.045
- **delta**：0.015
- **units**：m
- **inside_prediction**：consistent full silhouette with recent triangulated scale supplies fresh center and reaches lift verification
- **outside_prediction**：occluded/split silhouette or scale uncertainty yields unknown and conservative return
- **unknown_action**：existing return branch unchanged; no guessed carry
- **window**：360
- **handoff**：same fresh observed carry then first stable by360
- **minimal_counterexample**：fresh single-view estimate remains consistent but ball slips or handoff misses box
- **competition**：["partial silhouette corrupts size", "contact objective still inadequate", "return-to-ACT phase mismatch"]
- **code**：[research/work/domain27/B/rep1/verification_B](../../../../research/work/domain27/B/rep1/verification_B)
- **tools**：["frozen multi-region detector", "nominal wrist FK", "angular-size range with legal estimated radius"]
- **local_stop**：two new triggered layouts same failure without G improvement: freeze repair; never tune sizes or timeouts again
- **evidence**：[{"run": "20261217_144009_ae7409cb", "layout": ["probe", 1318], "G360": false, "independent_steps": 14, "branch": {"tick": 82, "x_m": -0.04368740034523841, "boundary_m": 0.0, "delta_m": 0.02, "prediction": "B", "reason": "negative support clearance predicts native contact interference; B repositions before closing", "window": 360, "preaction": true}}, {"run": "20261217_145710_77a9c60d", "layout": ["probe", 1312], "G360": false, "independent_steps": 36, "branch": {"tick": 37, "x_m": 0.1567647325377759, "boundary_m": 0.0, "delta_m": 0.02, "prediction": "A", "reason": "negative support clearance predicts native contact interference; B repositions before closing", "window": 360, "preaction": true}}]
- **withdrawn_scope**：1318 and1312 both executed independent commands but again lost fresh geometry before verified carry; no G360 improvement;1312 loses A/P0 first-ball stable entry. One local repair exhausted.
- **stop_counter**：{"triggered_failure_layouts": 2, "not_physical_impossibility": true}

## H_REOBS — 先退开恢复可见接近，再让原生策略重抓

来源：Agent依据两布局几何缺测失败上溯至动作顺序节点；父节点：REACH；状态：exploratory_frozen_for_validation

- **reason**：独立包围/闭合在缺测后反复失去可验收交接，停止改接触权重；改为观测不足时主动退开并重建接近条件
- **scope**：right wrist Cartesian retreat and full right-hand reopening, measured-arrival/fresh-vision termination; native ACT task policy outside recovery
- **optimization**：bounded wrist IK preserving orientation; reopen toward runtime initial target; no sphere-contact optimizer action
- **assumption**：球在桌面附近且基座系运动小、掌系相对运动大时，退开可恢复可见区域而不是破坏已持球状态
- **minimal_counterexample**：fresh reobservation occurs but reapproach cannot resume, or real held ball is dropped despite table-supported visual classification
- **x**：world displacement minus palm-relative displacement in last3–6visible steps before2missing steps
- **b**：0
- **delta**：0.015
- **units**：m
- **inside_prediction**：x<−15mm and no visible lift: recovery improves3-frame reobservation within40steps; G360 benefit exploratory
- **outside_prediction**：hand-co-moving or lifted case: keep original native method
- **unknown_action**：native ACT; no synthetic grasp confirmation
- **window**：{"reobserve": 40, "task_handoff": 360}
- **handoff**：fresh valid geometry3observations and measured palm arrival within12mm; return also checks measured arm error<.04rad
- **competing_explanations**：["segmentation failure persists after retreat", "native phase cannot recover", "table classification wrong"]
- **code**：[research/work/domain27/B/rep1/reobserve_B](../../../../research/work/domain27/B/rep1/reobserve_B)
- **source_distinction**：human provided occlusion prior; historical relative-motion evidence; Agent new retreat decision; no experimental confirmation yet
- **local_budget**：{"versions": 1, "first_pair": 1, "followup": "only if discriminating; no same-family parameter scan"}
- **evidence**：[{"layout": 1622, "run": "lookup comparison.json reobserve_B1622", "actual_independent_steps": 11, "reobserved_tick": 165, "takeover_tick": 159, "handoff_tick": 170, "measured_arm_error_rad": 0.01056, "G360": false, "full": false, "prefix_comparable": false, "claim": "actual fresh reobservation and measured arrival; no causal or whole-task improvement claim"}]
