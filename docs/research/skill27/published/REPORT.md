# skill27 研究报告

> 发布副本：研究已因180次非训练尝试耗尽而停止。保留停止时证据与结论；文中方法节点状态不构成继续执行授权。来源及未公开证据范围见[发布索引](README.md)。

当前目标：第一球稳定交付，未过两批考核不得推进。Q1独立审计使用保守名义碰撞几何代理，未知不通过。完整四球成绩只在1190拍或原生完整早停时评估。

## 原始分子与分母

|版本|独立布局|尝试|G360通过/尝试|Q1通过/尝试|未知/未评估|
|---|---:|---:|---:|---:|---:|
|P0 official|3|4|1/4|1/4|0|
|independent_v1 ab1d78ec|1|1|0/1|0/1|0|
|independent_v2 76d08b37|1|1|0/1|0/1|0|
|independent_v3 281a487b|2|2|0/2|0/2|0|
|independent_v4 ba65e3fc|2|2|0/2|0/2|0|
|slowcarry_v5 b2518642|2|2|1/2|1/2|0|
|fullrelease_v6 2c152cc8|7|7|4/7|4/7|0|
|boxmodel_v7 a7cba6f1|2|2|0/2|0/2|0|
|multiview_v8 28c515c3|3|3|2/3|2/3|0|
|supportframe_v9 0b0d8659|3|3|0/3|0/3|0|
|monitor_A10 7ef33d65|1|1|1/1|1/1|0|
|monitor_A10_fixed 64867860|2|2|1/2|1/2|0|
|recover_B10_fixed 22737f0e|2|2|1/2|1/2|0|
|shape_recover_v11 f88db834|6|6|2/6|2/6|0|
|guarded_descent_v12 4a646d75|8|8|2/8|2/8|0|
|visual_cavity_v13 6019c92c|3|3|0/3|0/3|0|
|preclose_support_v14 48828077|3|3|3/3|3/3|0|
|open_cavity_v15 91463bf7|2|2|0/2|0/2|0|
|settled_approach_v16 cf55297c|2|2|0/2|0/2|0|
|tracked_box_v17 5788c627|4|6|1/6|1/6|1|
|away_box_v18 7322c34f|3|3|0/3|0/3|0|
|identity_guard_v20 5323a84d|2|2|0/2|0/2|0|
|stationary_box_v21 9e1e5012|4|4|0/4|0/4|0|
|closing_servo_v22 0185f690|2|2|0/2|0/2|0|
|thumb_access_v23 76f45f95|3|3|1/3|1/3|0|
|observation_pool_v24 05b0a6ee|2|2|0/2|0/2|0|
|active_left_view_v25 0d03f7e1|2|2|0/2|0/2|0|
|line_box_v26 ecf35da0|3|3|1/3|1/3|0|
|reacquire_identity_v27 e2755db4|9|9|6/9|6/9|0|
|stereo_surface_v30 3d13420f|2|2|0/2|0/2|0|
|stereo_pregrasp_v33 92f58272|2|2|0/2|0/2|0|
|clearance_transport_v32 7f9a7de4|8|8|4/8|4/8|0|
|stereo_identity_v36 d142d435|2|2|0/2|0/2|0|
|initial_box_belief_v38 70ffcd84|18|18|14/18|14/18|0|
|visibility_age_v37 787cf6a8|2|2|0/2|0/2|0|
|scale_prior_v39 505d583d|19|19|15/19|15/19|0|
|crossview_box_v40 88074238|3|3|1/3|1/3|0|
|lower_support_v41 66163817|29|29|23/29|22/29|1|
|edge_wrist_v42 6967f257|1|1|0/1|0/1|0|
|scale_window_v43 8cab576b|1|1|0/1|0/1|0|
|transport_position_v44 37f808f6|1|1|1/1|1/1|0|

重复A/A为重复尝试，不增加独立布局分母。详见逐局表（仅本机：`runs/lab/studies/skill27/episodes.csv`）、实验卡（仅本机：`runs/lab/studies/skill27/EXPERIMENTS.md`）、[方法树](METHOD_TREE.md)、录像索引（仅本机：`runs/lab/studies/skill27/video_index.json`）、[当前行动](NOW.md)。

## 最新首故障与动作

1691定位153/399→328/399仍不闭合；1706箱体误关联637mm；不能把重见、抓住或IK成功当成交付

下一步：180/180已执行，停止新仿真；保留原预算。下一有效研究是新布局保留能力与观测/接近交接重建，需要新的执行授权
