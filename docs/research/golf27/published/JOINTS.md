# 历史逐关节复核摘要

原始60Hz发令与实测直接重算，20Hz物体/名义间隙取当拍发令前状态，未用未来命令解释越界。下表保留正式1e−4rad标准。完整52关节及所有分段在本机 `runs/lab/studies/golf27/joint_records/` 与 `joint_windows.csv`。

|局|首改令拍|首次正式物理步|首关节|提前物理步|
|---|---:|---:|---|---:|
|A037|400|1243|right_finger1_joint2|43|
|A038|400|1349|right_finger1_joint2|149|
|A039|400|1766|right_finger2_joint3|566|
|A041|400|1257|right_finger5_joint3|57|
|A042|400|1291|right_finger1_joint2|91|
|A044|416|1898|right_finger2_joint3|650|
|A046|401|1761|right_finger1_joint2|558|
|A047|400|1711|right_finger2_joint3|511|
|A048|400|1860|right_finger2_joint3|660|
|A049|400|1275|right_finger1_joint2|75|
|A050|400|1273|right_finger1_joint2|73|
|A051|400|1686|right_finger1_joint2|486|
|A052|400|1697|right_finger2_joint3|497|
|A054|400|1740|right_finger1_joint2|540|

A042截断保留；提前量来自父历史，只说明可能影响首故障的时间机会，不是B的实动。

|局|窗口|关节|最大超出rad|方向|总时长s|恢复物理步|
|---|---|---|---:|---|---:|---|
|A013|确认后|right_finger2_joint1|0.134272620|lower|1.516667|2477, 2549|
|A013|确认后|right_finger3_joint1|0.360933423|upper|6.550000|2786|
|A013|确认后|right_finger4_joint1|0.202540636|upper|0.866667|2418, 2591, 2726, 2735|
|A013|确认前|right_finger1_joint2|0.003348738|lower|1.566667|1318, 1721|
|A013|确认后|right_finger1_joint2|0.036335930|lower|1.416667|2931, 2942, 2968, 3039|
|A013|确认后|right_finger2_joint2|0.004895180|upper|0.816667|2998, 3039|
|A013|确认后|left_finger3_joint1|0.103917241|upper|0.383333|2131, 2759, 2777|
|A013|确认后|left_finger4_joint1|0.133003950|upper|0.166667|2132|
|A013|确认后|left_finger5_joint1|0.199239016|upper|0.383333|2133, 2236|
|A013|确认后|left_finger1_joint2|0.062063001|lower|0.333333|2136, 2221, 2228, 2231, 2244, 3315, 3331|
|A013|确认后|left_finger2_joint3|1.018585533|lower|0.433333|2250|
|A013|确认后|left_finger2_joint4|0.594673246|lower|0.250000|2240|
|A013|确认后|left_finger3_joint4|0.321896970|lower|0.133333|2135|
|A013|确认后|left_finger4_joint4|0.516304553|lower|0.216667|2137|
|A013|确认后|left_finger5_joint4|0.816431552|lower|0.616667|2142, 2240|
|A014|确认后|right_finger2_joint1|0.530635700|lower|2.733333|2571, 2786|
|A014|确认前|right_finger1_joint2|0.003358990|lower|1.183333|1317, 1693|
|A014|确认后|left_finger2_joint1|0.726490408|lower|2.216667|2568|
|A014|确认后|left_finger3_joint1|0.111912370|upper|0.083333|2146|
|A014|确认后|left_finger4_joint1|0.149035096|upper|0.166667|2147|
|A014|确认后|left_finger5_joint1|0.214711785|upper|0.300000|2148|
|A014|确认后|left_finger1_joint2|0.000115097|lower|0.016667|2151|
|A014|确认后|left_finger3_joint4|0.429382920|lower|0.166667|2151|
|A014|确认后|left_finger4_joint4|0.605701506|lower|0.250000|2154|
|A014|确认后|left_finger5_joint4|0.854000360|lower|0.483333|2158|
|A019|确认后|right_finger3_joint1|0.021843791|upper|0.216667|1971|
|A019|确认前|right_finger1_joint2|0.003809899|lower|1.116667|1324, 1452|
|A019|确认后|right_finger1_joint2|0.005626544|lower|1.683333|1995, 2035, 2109, 2144|
|A019|确认后|left_finger4_joint1|0.019829392|upper|0.033333|2103|
|A019|确认后|left_finger1_joint2|0.001960151|lower|22.316667|2229, 2241, 末尾截断|

首次正式事件的当前合法命令均可追到原动作层；每个关节首次正式和首次诊断事件分别保存q、a、跟随误差、速度、左右手全部q/a、名义间隙、物体中心、观测年龄事件、ACT调用与控制权。缺失年龄/力/相机曝光时间保持未知。

本机图：`runs/lab/studies/golf27/plots/A013_timeline.png`、`A014_timeline.png`、`A019_timeline.png`，另有A008/A017/A018/A023/A027失败或反例对照。同一坐标与横轴包含命令、实测、越界、球位移与腕转；这些图不上传原始轨迹或视频。

|证据文件（仅本机）|SHA256|
|---|---|
|runs/lab/studies/golf27/targeted_summary.json|34d395387cb1cae7d8f5774a4de016b2cbbe66f1faa5d2b7381e393cb22c7e21|
|runs/lab/studies/golf27/focused_context.json|82a37d85420ad562ead14af34d46291e9e976263510d04ec7349ee610c8a8225|
|runs/lab/studies/golf27/shape_replay_coverage.json|5afd60f82f68707d1a2600276100ba014e8b68d9aaed197bcc94a935935f49b8|
|runs/lab/studies/golf27/joint_windows.csv|a83e26a8cca4c5113b94c49fda46c070f39e1f108b55a3ad3048a47a4dedca6d|
|runs/lab/studies/golf27/candidate_difference.json|a23e8e679238a356d22576f4ae24c01620f50c92ea631d353b44cd242c8b65da|

按各局真实ACT接管对齐、截取与A013接管至确认相同的284拍窗口：A008/A017的拇指峰值分别0.029186189/0.253878161rad，诊断带外0.416667/0.966667s，均未交付高尔夫；A018峰值0.003174111rad无诊断越界，A027此窗峰值仅0.000125751rad，整局更大峰值发生更晚。后两者作为反例保留，不能按整局峰值替代局部窗口。完整匹配表仅本机 `runs/lab/studies/golf27/phase_matched_controls.json`。
