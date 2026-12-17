# skill27 近期预测复核

> 发布副本：研究已因180次非训练尝试耗尽而停止。保留停止时证据与结论；文中方法节点状态不构成继续执行授权。来源及未公开证据范围见[发布索引](README.md)。

明确复核 40/111 张执行卡；其中 39 张可二值判定，满足 22/39；1 张部分成立或机制未知。全部所复核卡事前登记=True。同批同文预测可能跨卡重复，不当作独立统计样本，不代表全研究预测准确率。

## 原预测与判定

|卡|事前目标复核|满足|证据|
|---|---|---|---|
|S074|closure_before180_and_Q1|True|closed130,Q1pass|
|S075|closure_before180_and_Q1|True|closed141,Q1pass|
|S076|retain_Q1|True|Q1pass|
|S078|new5_Q1_atleast4|False|2/5|
|S082|initialize_and_reach_capture|False|initialization/approach reached; closure not reached|
|S083|retain_Q1|False|Q1fail|
|S084|close_before200|False|no closure|
|S085|retain_Q1|False|Q1fail|
|S086|rescue_Q1_and_explicit_release|True|Q1pass,release261|
|S087|Q1 improvement and explicit release; causal role of release separately unknown|None|Q1pass after earlier loss/slip;release367 after stable308. Original card did not require releasebefore310; previous stricter review criterion revoked.|
|S088|retain_Q1|True|Q1pass|
|S089|close_before200|False|no closure; distant identity repair alone insufficient|
|S090|retain_Q1|False|Q1fail|
|S091|new5_Q1_atleast4|False|1/5|
|S092|rescue_Q1_stationarity_within40mm|True|Q1pass,stationary|
|S093|rescue_Q1_stationarity_within40mm|True|Q1pass,stationary|
|S094|retain_Q1|True|Q1pass|
|S095|reach_fresh_closure|False|no closure|
|S096|retain_Q1|False|Q1fail|
|S097|new5_Q1_atleast4|True|4/5|
|Q011|Q1_atleast8of10|False|7/10|
|S098|lift25_before200_and_rescue_Q1|True|lift161,Q1pass|
|S099|lift25_before200_and_rescue_Q1|True|lift165,Q1pass|
|S100|rescue_Q1_holding_probe|True|Q1pass|
|S101|retain_Q1|True|Q1pass|
|S102|correct_initial_box_and_rescue_Q1|False|no usable anchor formed,Q1fail|
|S103|retain_Q1|True|Q1pass|
|S104|retain_Q1|False|Q1fail|
|S105|new5_Q1_atleast4|True|4/5|
|Q021|Q1_atleast8of10|False|7/10|
|S106|lower_measured_support_and_Q1|True|1683Q1pass;tip2down;pre-release drift1.97mm|
|S107|lower_measured_support_and_Q1|True|1679Q1pass;tip2down;pre-release drift1.98mm|
|S108|lower_measured_support_and_Q1|True|1684Q1pass;tip2down;pre-release drift2.43mm|
|S109|retain_Q1|True|1678Q1pass|
|S110|new5_Q1_atleast4|True|4/5|
|Q031|Q1_atleast8of10|True|8/10 with1unknown retained|
|Q032|Q1_atleast8of10|False|6/10|
|S111|closure_before200_and_Q1|False|no closure,Q1fail|
|S112|closure_before200_and_Q1|False|no closure,Q1fail|
|S113|measured_error_under15_release_beforeH_Q1|True|14.34mm;release265;Q1pass;causal prefix mismatch separately limits attribution|
