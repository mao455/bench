# skill27 方法树

> 发布副本：研究已因180次非训练尝试耗尽而停止。保留停止时证据与结论；文中方法节点状态不构成继续执行授权。来源及未公开证据范围见[发布索引](README.md)。

当前路径：FIRST_DELIVERY → H_INDEPENDENT_DELIVERY → H_TRANSPORT_TASK_VS_IK_CONVERGENCE

最强反例：1691定位153/399→328/399仍不闭合；1706箱体误关联637mm；不能把重见、抓住或IK成功当成交付

## H_TRANSPORT_TASK_VS_IK_CONVERGENCE

- **id**："H_TRANSPORT_TASK_VS_IK_CONVERGENCE"
- **parent**："H_INDEPENDENT_DELIVERY"
- **source**："Agent: completedQ031/1702 original measuredq and legal target; independent support audit"
- **status**："single_layout_physical_handover_progress_not_admitted"
- **control**："transport objective and task-relative release admission; currentv41 unchanged"
- **x**："measured wrist/goal error, posture residual, observed ball/container relationship"
- **b**：{"existing_arrival_mm": 15}
- **error_band**："position tracking noise separately measured; task perception may be90mm biased"
- **minimal_counterexample**："optimizer success flag while measured pose stays outside handover tolerance"
- **observed**："S113/1702 error14.34mm,release265(13.25s),Q1pass; parentunknown due support. Prefixq0.402rad,branch3ticks mismatch: no same-state causal claim."
- **prediction**："a feasible task-relative transport objective may reach release, but changed orientation can lose grasp; solver feasibility alone cannot establish holding or handover"
- **alternative**："new-layout preservation tests and active container/ball identity before any deployment; no attempt capacity remains"
- **evidence**：["Q03_1702_transport_solver_audit.json", "Q03_1702_release_state_audit.json", "S113", "S113_physical_handover_audit.json"]

## H_INDEPENDENT_DELIVERY

- **id**："H_INDEPENDENT_DELIVERY"
- **parent**："FIRST_DELIVERY"
- **source**："Agent new combined method, historical legal sparse posture prior"
- **status**："active_parent"
- **control**："right wrist and20finger joints, all stage starts/ends; no ACT"
- **x**："fresh ball center, measured palm arrival, observed lift/relative drift"
- **b**：{"arrival_mm": 12, "lift_mm": 25}
- **error_band_mm**：25
- **minimum_counterexample**："arrived closed hand yet fresh RGB ball stays on table"
- **alternative**："rebuild approach or contact geometry according to earliest failed event"
- **evidence**：["S003", "S004"]

## FIRST_DELIVERY

- **id**："FIRST_DELIVERY"
- **parent**："TASK"
- **status**："active"
- **purpose**："first ball released and retained"
- **source**："user"
- **alternatives**：["independent closed-loop capture/transport/release", "ACT baseline"]
- **minimal_counterexample**："stable scoring while hand supports ball"
- **x**："observed center/palm/box relation before action"
- **b**："method-specific physical boundary, not sample median"
- **uncertainty**："calibration/association must be measured"

## H_REPEAT

- **id**："H_REPEAT"
- **parent**："FIRST_DELIVERY"
- **source**："user request; measured new A/A"
- **status**："measured"
- **control**："unchanged official ACT"
- **x**："prefix max q/command discrepancy"
- **b**：0.03
- **units**："rad"
- **error_band**："zero additional allowance"
- **minimum_counterexample**："identical initial layout diverges before intervention"
- **observed**："first40 decisions qmax0.00792rad; first80 qmax0.19760rad"
- **decision**："only matching histories causal; do not relax tolerance"
- **evidence**：["S001", "S002", "aa_repeatability.json"]

## H_VISIBLE_CONTAINER_GATE

- **id**："H_VISIBLE_CONTAINER_GATE"
- **parent**："H_INDEPENDENT_DELIVERY"
- **source**："Agent observed deterministic control deadlock"
- **status**："repaired"
- **control**："approach stage admission"
- **x**："ball visible; box occluded"
- **b**："not numerical"
- **error_band**："not applicable"
- **minimum_counterexample**："fresh target but no wrist command due unrelated downstream gate"
- **observed**："S003 observe only;S004 arm moved and reached approach"
- **alternative**："require box only before transport"
- **evidence**：["S003", "S004"]

## H_CLEARANCE_REBUILD

- **id**："H_CLEARANCE_REBUILD"
- **parent**："H_INDEPENDENT_DELIVERY"
- **source**："Agent from S004 original execution"
- **status**："under_test"
- **control**："raise before rotation/translation; fresh wrist localization; box shape update"
- **x**："measured palm height/arrival, image-center movement"
- **b**：{"raise_mm": 100, "pregrasp_above_contact_mm": 300}
- **error_band_mm**：25
- **minimum_counterexample**："box swept even after measured clearance, or target mislocalized before closure"
- **prediction**："box displacement reduced;close and testlift become reachable"
- **competitor**："sparse hand posture cannot enclose ball after valid approach"
- **alternative**："rebuild hand geometry if independent observed rise fails"
- **evidence**：["S004_frames.jpg", "S005"]

## H_SELF_CONSISTENT_CAPTURE

- **id**："H_SELF_CONSISTENT_CAPTURE"
- **parent**："H_INDEPENDENT_DELIVERY"
- **source**："Agent fitted legal held-hand FK, confirmed by independent executed lift"
- **status**："partially_supported"
- **control**："right wrist capture goal and aligned hand closure"
- **x**："visual radius and measured five-tip geometry"
- **b**："sphere fit residual; geometric only"
- **error_band_mm**：25
- **minimum_counterexample**："grasp geometry reached but no observed ball rise"
- **evidence**：["S008_lift_audit.json", "S008_frames.jpg"]
- **observed**："1624 real ball rises177.67mm; slips after acceleration before box"

## H_CARRY_ACCELERATION

- **id**："H_CARRY_ACCELERATION"
- **parent**："H_SELF_CONSISTENT_CAPTURE"
- **source**："Agent from measured slip after real held lift"
- **status**："physical_progress_one_layout"
- **control**："wrist motion profile only during carrying"
- **x**："measured wrist acceleration and fresh relative ball drift"
- **b**："5mm per decision,1mm step increment is intervention, not inferred universal physical boundary"
- **error_band**："camera25mm; finite-difference noise reported separately"
- **minimum_counterexample**："gentle motion still loses support without improved retention"
- **alternative**："reorient support/grip after capture; do not keep scanning speeds"
- **evidence**：["S008_lift_audit.json", "S010_carry_audit.json", "S010_frames.jpg"]
- **observed**："S010/1624 ball held through transport to box; center height361.6mm at161, release failed then still held at399"
- **causal_scope**："prefix drift must be checked; layout-level physical improvement not universal causal claim"

## H_RELEASE_NOT_PRESHAPE

- **id**："H_RELEASE_NOT_PRESHAPE"
- **parent**："H_SELF_CONSISTENT_CAPTURE"
- **source**："Agent observed actual ball remaining held after release command"
- **status**："under_test"
- **control**："release hand target and measured-opening handoff only"
- **x**："measured hand error to full-open plus fresh ball/palm separation"
- **b**：0.08
- **units**："rad"
- **error_band**："geometric audit55mm radius+15mm uncertainty; not touch truth"
- **minimum_counterexample**："hand fully opens yet ball remains supported or bounces out"
- **alternative**："rebuild release pose/height if separation succeeds but retention fails"
- **evidence**：["S010", "S012", "S013"]

## H_FIRST_DELIVERY_GENERALIZATION

- **id**："H_FIRST_DELIVERY_GENERALIZATION"
- **parent**："FIRST_DELIVERY"
- **source**："Agent new-layout prediction from independent original successes"
- **status**："under_test"
- **control**："fixed fullrelease_v6 end-to-end first ball"
- **x**："new Full layout legal observations"
- **b**："engineering batch4/5 Q1 before20-layout assessment"
- **error_band**："finite layout uncertainty, no calibrated probability"
- **minimum_counterexample**："new layout fails before same physical handoff despite code unchanged"
- **alternative**："repair earliest event then new assessment; do not advance to golf"
- **evidence**：["S011", "S012", "S014"]

## H_PARTIAL_CONTAINER_MODEL

- **id**："H_PARTIAL_CONTAINER_MODEL"
- **parent**："FIRST_DELIVERY"
- **source**："Agent from1627/1628 original RGB"
- **status**："under_test"
- **control**："box goal observation only"
- **x**："visible region shape/size/color; partial field coverage"
- **b**："oriented rectangle coverage0.66; explicit image-size prior"
- **error_band_mm**：40
- **minimum_counterexample**："positive box detection sends ball to wrong surface"
- **alternative**："active view or alternate box representation"
- **evidence**：["S016", "S017"]

## H_INITIAL_SCALE_FEEDBACK

- **id**："H_INITIAL_SCALE_FEEDBACK"
- **parent**："H_INDEPENDENT_DELIVERY"
- **source**："Agent diagnosed first-frame monocular scale fed back into initial visibility rejection"
- **status**："under_test"
- **control**："observation initialization and multiview center/scale only"
- **x**："coarse overhead detections and independent ray intersections"
- **b**：{"initial_support_error_mm": 50, "ray_gap_mm": 35}
- **error_band**："nominal calibration and silhouette bias; not calibrated probability"
- **minimum_counterexample**："visible target still cannot initiate approach, or incorrect association survives ray check"
- **alternative**："active observation/shape identity before capture; preserve successful delivery branch"
- **evidence**：["S016 observe-only run", "S018", "S019"]

## H_SUPPORT_DIRECTION

- **id**："H_SUPPORT_DIRECTION"
- **parent**："H_SELF_CONSISTENT_CAPTURE"
- **source**："Agent from S019 real carried lift then horizontal slip; legal held-hand FK prior"
- **status**："under_test"
- **control**："grasp/carry palm orientation only; object-relative point preserved"
- **x**："signed fingertip-ball vertical positions and actual orientation"
- **b**："equator0mm for support direction; not sufficiency claim"
- **error_band_mm**：25
- **minimum_counterexample**："support-direction proxy changes but real transport still loses ball"
- **alternative**："preserve capture pose, reorient after measured hold or rebuild contact controller"
- **evidence**：["S019_regression_audit.json", "S020", "S021", "S022"]

## H_LOSS_REGRASP

- **id**："H_LOSS_REGRASP"
- **parent**："FIRST_DELIVERY"
- **source**："Agent from S019 fresh visible dropped ball ignored during empty transport"
- **status**："under_test"
- **control**："carry-to-reapproach decision; same prebranch detector in A/B"
- **x**："fresh ball versus last independently confirmed local hold relation"
- **b**：{"separation_mm": 80, "downward_mm": 50}
- **error_band_mm**：30
- **minimum_counterexample**："true loss detected, new approach executed, but repeated slip/no time for Q1"
- **alternative**："rebuild grasp retention instead of retry duration"
- **evidence**：["S019_regression_audit.json", "S023", "S024", "S025", "S026"]

## H_PREGRASP_IMPACT

- **id**："H_PREGRASP_IMPACT"
- **parent**："FIRST_DELIVERY"
- **source**："Agent new hypothesis; S032 development observations"
- **status**："limited_gain_no_more_speed_scan"
- **control**："right wrist descent speed only; independent hand/open-close/release unchanged"
- **code**："research/work/skill27/B/rep1/guarded_descent_v12/policy.py"
- **x**："pre-action measured q/FK palm displacement and visible sphere motion"
- **b**："5mm target increment/tick; empirical physical effect, not universal boundary"
- **uncertainty**："15mm object motion discernibility; 0.03rad prefix tolerance"
- **prediction**："less preclosure displacement and improved first-attempt held lift if impact dominates"
- **competitor**："closure geometry or visual bias unaffected by speed"
- **minimal_counterexample**："measured descent slows but repeated same capture failure without handover gain"
- **evidence**：["S033:1634rescue", "S034:1636samecapturefailure", "S035:1637loss", "S036:new1/5"]
- **alternative**："rebuild capture contact/closure sequence rather than more speed scans"
- **next**："capture representation and phase-parent reconstruction"

## H_HELD_CAVITY_REACHABLE

- **id**："H_HELD_CAVITY_REACHABLE"
- **parent**："FIRST_DELIVERY"
- **source**："Agent reconstruction from legal observed held poses; no truth prior"
- **control**："first-ball capture wrist target, all independent phase controls retained"
- **code**："research/work/skill27/B/rep1/visual_cavity_v13/policy.py"
- **x**："current RGB sphere center/radius and measured palm pose before approach"
- **b**："held local cavity [87.5,62.9,103.1]mm; prior, not claimed physical boundary"
- **uncertainty**："20mm nominal geometry/vision"
- **prediction**："capture reaches deeper observed held configuration and survives first lift"
- **competitor**："held state cannot be approached with current open-hand geometry"
- **minimal_counterexample**："sphere pushed away before cavity arrival on two distinct layouts"
- **evidence**：["S037:realheldlift,boxunknownforcesrelease", "S038:heldthroughtransport,releaseatstalebox", "S039:approachstuck"]
- **alternative**："replace approach orientation/open-hand sequence/contact formation"
- **status**："capture_improved_downstream_unresolved"
- **next**："open access and orientation settling, not a repeated radial-fit scan"

## H_PRECONTACT_SUPPORT_PHASE

- **id**："H_PRECONTACT_SUPPORT_PHASE"
- **parent**："FIRST_DELIVERY"
- **source**："Agent hypothesis from completed S036/1640 original execution"
- **status**："not_triggered_in_first_two_repeats"
- **control**："independent right wrist hold and closure transition during descent"
- **code**："research/work/skill27/B/rep1/preclose_support_v14/policy.py"
- **x**："six fresh observed centers and measured palm positions; center lift, palm motion and relative-motion residual"
- **b**："lift>25mm,palm motion>10mm,residual<15mm"
- **uncertainty**："nominal vision error; motion-coupling is support hypothesis, not grasp proof"
- **prediction**："arrest moving-target pursuit and enter close/test lift"
- **competitor**："transient support cannot survive closure"
- **minimal_counterexample**："valid coupling triggers wrist arrest but retained lift/delivery fails"
- **evidence**：["S040:Q1pass,nointervention", "S041:Q1pass,nointervention"]
- **alternative**："rebuild support/contact geometry"
- **next**："no causal credit; retain for direct event test when history reaches it"

## H_OPEN_ACCESS_TO_CAVITY

- **id**："H_OPEN_ACCESS_TO_CAVITY"
- **parent**："H_HELD_CAVITY_REACHABLE"
- **source**："Agent"
- **status**："paused_in_current_vertical_approach"
- **control**："approach finger opening"
- **code**："research/work/skill27/B/rep1/open_cavity_v15/policy.py"
- **prediction**："full opening permits held cavity approach with less sphere pushing"
- **alternative**："rebuild approach direction"
- **uncertainty**："15mm motion discernibility, runtime measured q; nominal FK only"
- **minimal_counterexample**："effective action change without predicted physical handover improvement"
- **evidence**：["S043", "S044"]
- **finding**："measured wrist remained above requested capture pose; neither reached closure; no holding negative"

## H_POSITION_ONLY_HANDOVER

- **id**："H_POSITION_ONLY_HANDOVER"
- **parent**："FIRST_DELIVERY"
- **source**："Agent from measured q/FK"
- **status**："insufficient_alone"
- **control**："approach-to-descent gate"
- **code**："research/work/skill27/B/rep1/settled_approach_v16/policy.py"
- **prediction**："settle wrist angular error before descending protects box from sweep"
- **alternative**："change approach direction or geometry"
- **uncertainty**："15mm motion discernibility, runtime measured q; nominal FK only"
- **minimal_counterexample**："effective action change without predicted physical handover improvement"
- **evidence**：["S045", "S046"]
- **finding**："orientation gate achieved but S046 box still moved224mm; need different approach direction"

## H_CONTAINER_HANDOVER_VALIDITY

- **id**："H_CONTAINER_HANDOVER_VALIDITY"
- **parent**："FIRST_DELIVERY"
- **source**："Agent: original S037/S038"
- **status**："tested_scope_limited"
- **control**："container RGB estimate and held-ball handover"
- **code**："research/work/skill27/B/rep1/tracked_box_v17"
- **prediction**："update moving container; preserve holding when target unknown"
- **evidence**：["S047:late release383", "S048:await_box106"]
- **minimal_counterexample**："fresh correct box but released to stale center"
- **alternative**："protect container before grasp or change observation view"

## H_APPROACH_SIDE_CONTAINER_CLEARANCE

- **id**："H_APPROACH_SIDE_CONTAINER_CLEARANCE"
- **parent**："FIRST_DELIVERY"
- **source**："Agent: settled orientation still pushed container"
- **status**："running"
- **control**："capture wrist yaw/path from observed sphere-container vector"
- **code**："research/work/skill27/B/rep1/away_box_v18"
- **prediction**："box displacement decreases>=30mm with retained first lift"
- **x**："sphere-container relation before approach"
- **b**："wrist offset opposite box direction; not sample percentile"
- **uncertainty**："nominal visual position40mm, displacement test30mm with15mm measurement band"
- **evidence**：["S049", "S050", "S051", "S052", "S053"]
- **minimal_counterexample**："effective yaw but same collision or lost support on two new layouts"
- **alternative**："rebuild hand allocation/contact path"

## H_STALE_IDENTITY_LOCK

- **id**："H_STALE_IDENTITY_LOCK"
- **parent**："H_INDEPENDENT_DELIVERY"
- **source**："Agent new hypothesis from S069/S071 original RGB and offline truth"
- **status**："supported_in_development_not_generalized"
- **control**："ball observation acceptance and approach target"
- **x**："five current-image proposals, each within25mm of previous"
- **b**：25
- **units**："mm"
- **error_band_mm**：25
- **minimal_counterexample**："consistent wrong object/depth replaces correct old identity"
- **prediction**："fresh current sphere estimate breaks indefinite retry wait"
- **alternative**："spherical silhouette or stereo geometry rebuild"
- **evidence**：["S069_views.jpg", "S071", "S074", "S075", "S076", "S071_S074_prefix.json", "S075_delivery.jpg"]
- **observed**："S074/1647,S075/1646均Q1；S074第31拍111.8mm竖直估计纠正，闭合误差约6.5mm；组合观察器收益未隔离"

## H_WRIST_ARRIVAL_NOT_HANDOVER

- **id**："H_WRIST_ARRIVAL_NOT_HANDOVER"
- **parent**："H_INDEPENDENT_DELIVERY"
- **source**："Agent new hypothesis from original S073 and S074-S076 state logs"
- **status**："prospectively_testing"
- **control**："release phase start and wrist hold during opening"
- **x**："fresh sphere-box horizontal/vertical relation and independently supported held relation"
- **b**：{"horizontal_mm": 55, "above_rim_mm": [80, 260]}
- **error_band_mm**：{"ball": 25, "box": 40}
- **minimal_counterexample**："image-estimated release window opens outside actual box"
- **prediction**："explicit measured opening without exact wrist target improves delivery latency"
- **alternative**："rebuild container geometry; do not scan release threshold"
- **evidence**：["S073_box_track.jpg", "S079", "S080", "S081"]

## H_COLOR_COMPONENT_NOT_OBJECT

- **id**："H_COLOR_COMPONENT_NOT_OBJECT"
- **parent**："H_INDEPENDENT_DELIVERY"
- **source**："Agent new hypothesis from fresh1650 original RGB; nominal stereo geometry from locked upstream"
- **status**："prospectively_testing"
- **control**："initial target observation only; existing independent controller thereafter"
- **x**："RGB-derived disparity height above robust estimated support"
- **b**：{"surface_mm": [25, 150], "initialization_budget_ticks": 20}
- **error_band_mm**：35
- **minimal_counterexample**："texture-matching disparity produces false elevated sphere"
- **prediction**："geometry separates object from similarly colored table, enabling meaningful commands"
- **alternative**："rebuild association/calibration or active view if disparity unreliable"
- **evidence**：["S078_1650_initial.jpg", "stereo_surface_initial_probe.json", "S082", "S083"]

## H_OBSERVER_STAGE_GAP

- **id**："H_OBSERVER_STAGE_GAP"
- **parent**："H_COLOR_COMPONENT_NOT_OBJECT"
- **control**："pregrasp observation support"
- **x**："unknown original observer; stereo height above estimated plane"
- **b**：{"height_mm": [25, 150]}
- **error_band_mm**：35
- **minimal_counterexample**："fresh stereo center still physically unreachable"
- **prediction**："same estimator follows table ball until closure"
- **alternative**："geometry or association rebuild"
- **evidence**：["S082", "S084", "S085"]
- **source**："Agent new hypothesis from original skill27 execution"
- **status**："prospectively_testing"

## H_TRANSPORT_PHYSICAL_CLEARANCE

- **id**："H_TRANSPORT_PHYSICAL_CLEARANCE"
- **parent**："H_INDEPENDENT_DELIVERY"
- **control**："transport wrist target"
- **x**："measured hand down-extent and confirmed RGB-held local relation"
- **b**：{"hand_rim_clearance_mm": 60, "ball_bottom_mm": 40}
- **error_band_mm**：40
- **minimal_counterexample**："lower cleared path still hits rim or cannot release"
- **prediction**："reachable low path improves handover"
- **alternative**："container relation/active view"
- **evidence**：["S078", "S086", "S087", "S088", "S086_explicit_delivery.jpg"]
- **source**："Agent new hypothesis from original skill27 execution"
- **status**："supported_development_new_cohort_pending"
- **observation**："Q1 3/3; two parent-relative layout rescues, one retained; explicit timely release2/3; no broad generalization claim"

## H_INITIAL_BOX_BELIEF

- **id**："H_INITIAL_BOX_BELIEF"
- **parent**："H_TRANSPORT_PHYSICAL_CLEARANCE"
- **source**："Agent new model after raw new-cohort box motion audit"
- **status**："development_continues_after_assessment_failure"
- **control**："container target belief and initial measurement, not hand controller"
- **x**："three initial current-RGB stereo surface box estimates"
- **b**：{"initial_agreement_mm": 35, "box_motion_error_band_mm": 40}
- **error_band_mm**：40
- **minimal_counterexample**："box actually moved or initial stereo identified wrong object"
- **prediction**："static measured target beats visually drifting target in stationary-container domain"
- **alternative**："active container reobservation when motion hypothesis fails"
- **evidence**：["new_cohort_box_motion.json", "S091", "S092", "S093", "S094", "v38_anchor_audit.json", "v38_observation_conflicts.json", "S097", "S097_1662_capture_failure.jpg"]
- **observed**："Q1 3/3, explicit timely release3/3, initial XY error6–15mm, actual box motion<40mm3/3"
- **new_layout_result**："S097 fixed new5: Q1 4/5;1662 failed first capture, not a container handover negative"
- **assessment**："Q01 first10 Q1 7/10, second10 unexecuted; not admitted, not globally frozen"

## H_CONSTANT_OBJECT_SCALE

- **id**："H_CONSTANT_OBJECT_SCALE"
- **parent**："H_INDEPENDENT_DELIVERY"
- **source**："Agent new hypothesis;50mm prior registered earlier from historical legal RGB estimates"
- **status**："partial_capture_progress_assessment_Q02_failed"
- **control**："potential monocular distance estimate; assessment controller unchanged"
- **x**："adaptive radius versus historical RGB prior using the same visible silhouette"
- **b**：{"prior_radius_mm": 50}
- **error_band_mm**：3
- **minimum_counterexample**："fixed scale worsens accurate captures or actual native target size varies"
- **prediction**："1662 high monocular target follows underestimated radius; same-image prior reduces Z bias>=10mm without harming4good cases"
- **observed**："S098-S101 Q1 4/4:1662/1668/1670 rescued and1658 retained.1662 closeZ error16.1→2.0mm, first-attempt lift4.8→163mm; no carry-loss events in repaired runs"
- **alternative**："contact geometry or calibration if numeric improvement fails physically"
- **evidence**：["OFF_RADIUS_01", "scale_prior_offline_probe.json", "Q01_failure_triage.json", "S098", "S099", "S100", "S101", "S098", "S099", "S100", "S101", "S105"]
- **new_layout_result**："S105 fixed5 Q1 4/5;1674 correctly located then slipped at transport; Q02 source fixed"
- **assessment**："Q02 first10 Q1 7/10, second10 unexecuted; subsequent observed holding failures prompted support-goal rebuild"

## H_BOX_CROSSVIEW_IDENTITY

- **id**："H_BOX_CROSSVIEW_IDENTITY"
- **parent**："H_INITIAL_BOX_BELIEF"
- **source**："Agent from closed Q01/1664 false initial identity, independent camera representations"
- **status**："not_selected_for_deployment"
- **control**："initial box identity before existing fixed-pose hypothesis"
- **x**："XY disagreement between current stereo and overhead box proposals"
- **b**：80
- **units**："mm"
- **error_band_mm**：40
- **minimal_counterexample**："both visual representations accept same wrong object"
- **prediction**："reject distant consistent false object without losing correct initial box"
- **alternative**："robot self-geometry mask or active initial view"
- **evidence**：["Q01_failure_triage.json", "Q01_1664_initial_box_pool.json", "S102", "S103", "S104"]
- **observed**："1664 distant anchor rejected but no replacement anchor formed; capture/holding then failed. Admission to usable container belief remains upstream bottleneck."
- **decision**："Do not combine gate just because it rejects wrong targets; return to active initial observation/identity if this failure limits next assessment"

## H_LOWER_HEMISPHERE_SUPPORT

- **id**："H_LOWER_HEMISPHERE_SUPPORT"
- **parent**："H_INDEPENDENT_DELIVERY"
- **source**："Agent new hypothesis from closedQ02 nominal measured-hand geometry; not contact truth"
- **status**："holding_gain_without_first_ball_admission"
- **control**："capture wrist vertical target, same closed finger targets"
- **x**："measured nominal opposition-tip vertical relation to fresh observed sphere"
- **b**：{"capture_shift_mm": -10}
- **error_band_mm**：15
- **minimal_counterexample**："actual lower approach pushes ball or fails to prevent confirmed slip"
- **prediction**："lower contact band supports ball after testlift instead of only enclosing its upper region"
- **alternative**："rebuild opposition geometry or carry direction/acceleration"
- **evidence**：["Q02_contact_geometry.json", "S106", "S107", "S108", "S109", "v41_support_physical_audit.json", "Q031", "Q032", "Q03_failure_triage.json", "Q03_execution_identity.json"]
- **observed**："S106-S109 Q1 4/4: three Q02 failures rescued,1678 retained. Opposing-tip at raise+3 becomes -20.5/-20.9/-22.2mm versus parent -3.7/-13.6/-10.7mm; pre-release max ball/palm drift1.97/1.98/2.43mm. Nominal geometry proxy, no contact-force evidence."
- **new_layout_result**："S110 fixed new5 Q1 4/5;1691 did not reach closure, not a support/holding negative"
- **assessment**："Q03 fixed20:Q1 8/10+6/10, G3609/10+6/10,unknown1; no admission; development continued"

## H_WRIST_BOUNDARY_VS_COLOR

- **id**："H_WRIST_BOUNDARY_VS_COLOR"
- **parent**："H_INDEPENDENT_DELIVERY"
- **source**："Agent from completedS110/1691 originalRGB; independent postrun truth labels only for offline scoring"
- **status**："no_capture_handover_in_same_layout_tests"
- **control**："wrist visual center proposals; same v41 capture and delivery"
- **x**："circular boundary-to-interior gradient ratio and orange interior fraction"
- **b**：{"gradient_ratio": 2.5, "orange_fraction": 0.8}
- **error_band**："offline center12.35mm median on8observations; no online error guarantee"
- **prediction**："new current localization in1691 where color-component observer returns unknown; actual fresh target must change wrist command and reach capture"
- **minimal_counterexample**："valid looking boundary gives displaced center or new center remains unused by approach"
- **alternative**："active wrist view or support-plane constrained target"
- **evidence**：["OFF_WRIST_BOUNDARY_01", "wrist_boundary_offline_probe.json", "OFF_WRIST_BOUNDARY_02", "wrist_boundary_Q031_probe.json", "OFF_WRIST_SCALE_WINDOW_01", "wrist_scale_window_probe.json", "S111", "S112", "S111_S112_action_audit.json"]
- **observed**："1691 recovered8/13,median12.35mm;1696 recovered1/13,44.53mm. Both coverage>=70percent predictions false. Successful controls1688/1693 unchanged. Do not claim general occlusion solution."
- **local_repairs**：1
- **repair_result**："projected-size search:1691 coverage13/13,error16.04mm;1696 coverage8/13 but error61.78mm, accuracy prediction false. Controls remain unchanged. This exposes a geometric/identity ambiguity; do not keep scanning circle thresholds."
- **decision**："No further same-family offline tuning. If first-ball assessment fails, perform a physical test of previously prepared limited fallback, or rebuild multiview/active observation parent according to earliest failed event."
- **observed_physical**："1691 visible23/399→153/399→328/399(v41/v42/v43); min descent error86.1→75.2→52.6mm; all no closure andQ1fail. Partial observation/approach progress without handover."
- **stop_scope**："one local proposal repair tested; same layout twice does not satisfy two-new-layout freeze rule. No physical impossibility claim; budget exhaustion stops new executions."
