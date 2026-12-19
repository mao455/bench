# 未准入的高尔夫观测器研究

本目录没有candidate.yaml，不是可运行控制候选。仅接收合法RGB、实测q及既有静态几何/半径先验；离线探针在返回估计后才连接审计真值。

早期calibrated_sphere、stereo_circle、plane_homography、plane_homography_v2与raised_identity的标定仿射链漏掉旋转原点补偿，保留源码与负结果。有效变换为R·p + t + origin − R·origin；registration_transform封装该转换，plane_homography_v3与raised_identity_v2使用修正。

raised_identity_v2用跨视角圆、真实桌面单应、局部立体隆起与支撑环联合筛选；当前36个历史输入仅9个唯一假设，尚不满足在线抓取覆盖与时序准入。stereo_cap减少跨视角依赖，但已有470mm误认反例，不能凭唯一候选宣称身份可靠。

所有原型的误差项、弃判与近似仍须验证；无新增模型调用、训练、仿真、接触真值或局号输入。运行结果留本机runs/lab/studies/golf27。
