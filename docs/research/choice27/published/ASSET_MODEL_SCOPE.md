# 四球模型适用范围

以下质量是USD的mass字段，尺寸和中心来自网格包围盒及场景尺度；不是实测质心、有效受载质量或真实球材料。原件仅本机ball_asset_audit.json。

|球|USD质量 kg|实例尺度|包围盒中心相对根 mm (x,y,z)|包围盒全尺寸 mm|原加载资产（本机相对路径）|
|---|---:|---:|---|---|---|
|乒乓球|0.200|0.05|0.0000,46.6254,0.0000|91.875,93.251,94.210|data/dex2bench_dataset/Objects/144_table-tennis/usd_decomposition_linux/base1.usd|
|高尔夫球|0.046|1.0|-6.5395,-30.4375,20.9435|42.679,42.721,42.375|data/dex2bench_dataset/Objects/058_golf_ball/usd_decomposition_linux/textured.usd|
|迷你足球|0.180|1.2|-7.4058,13.2354,74.7246|153.668,153.404,150.704|data/dex2bench_dataset/Objects/053_mini_soccer_ball/usd_decomposition_linux/textured.usd|
|网球|0.058|1.0|8.2115,-44.2780,33.1315|66.975,67.030,66.457|data/dex2bench_dataset/Objects/056_tennis_ball/usd_decomposition_linux/textured.usd|

四个资产均带PhysicsRigidBodyAPI，碰撞网格开启PhysicsCollisionAPI并用convexDecomposition；没有形变自由度证据。物体装配沿原RigidObject路径；动态对象覆盖16位置/1速度迭代、最大退穿速度5m/s。USD的centerOfMass=(-inf,-inf,-inf)是自动计算哨兵，不是有效质心坐标。未独立转储实际刚体质心、默认摩擦/恢复系数及接触力，保持未知；可视材质Shader不能当作物理材质证据。

根到几何中心偏移必须先随物体四元数旋转，再转换到掌坐标。空手避障采用名义机器人/附件碰撞几何；合围采用球体尺寸及观测误差带；闭合、试抬和运输保留掌内滑移不确定性；释放沿原15mm门槛，不能把历史中心当新测量。刚体表示不代表球相对手掌固定。高尔夫中心偏移已改变R104的解释：视觉变化25.448mm，真掌内变化1.616mm，不足以归为形变或同量滑移。

现实中网球和足球可具有材料柔顺性，当前仿真仍为以上固定碰撞模型；不通过修改原材料证明方法有效。对更大球延用高尔夫手形可能减少有效开口，S012已事前记录该反例，按球阶段与最终保留分别验收。

证据SHA256：`dd35720d9aef4bf9d25b9fbdaecede45f5723128d24a0649223faada220b7e9c`。原物理和历史证据没有改变。
