# attempt27 实验与完整分母

|批次|方法|已结束/分配|保留球数|原生且严格|Q1∩M|J400通过|Jfull通过|
|---|---|---:|---|---:|---:|---:|---:|
|S001|distal_preshape_v8r|2/2|[0, None]|0|0|0|0|
|S002|distal_preshape_v8r|2/2|[0, 0]|0|0|1|1|
|S003|distal_preshape_v8r|2/2|[3, 1]|0|2|2|0|
|S003|surface_domain_v1|2/2|[1, 1]|0|2|2|1|
|S004|tracking_wait_v26|2/2|[1, 1]|0|1|1|0|
|S004|source_contract_v1|2/2|[1, 3]|0|1|1|0|
|S005|surface_domain_v1|2/2|[3, 1]|0|2|2|1|
|S005|verified_cycle_v1|2/2|[2, 1]|0|2|2|1|
|S006|distal_preshape_v8r|2/2|[1, 3]|0|2|1|0|
|S006|consensus_surface_v1|2/2|[1, 2]|0|2|2|0|
|S007|distal_preshape_v8r|5/5|[3, 3, 3, 1, 0]|0|4|5|2|
|S007|support_source_v1|5/5|[4, 1, 3, 1, 1]|1|5|5|0|
|S008|consensus_surface_v1|2/2|[1, 0]|0|1|2|1|
|S008|joint_interior_v1|2/2|[1, 1]|0|2|1|0|
|S009|support_source_v1|20/20|[0, 3, 1, 1, 1, 1, 0, 3, 0, 3, 0, 1, 1, 3, 1, 2, 3, 3, 0, 1]|0|16|18|4|
|S010|consensus_surface_v1|2/2|[1, 1]|0|2|2|1|
|S010|static_support_v1|2/2|[1, 1]|0|2|2|0|
|S011|consensus_surface_v1|2/2|[1, 1]|0|1|2|1|
|S011|preparation_exit_v1|2/2|[1, 1]|0|2|2|0|
|S012|consensus_surface_v1|2/2|[1, 1]|0|2|2|0|
|S012|phase_reference_v1|2/2|[1, 1]|0|2|2|0|
|S013|support_source_v1|0/2|[]|0|0|0|0|
|S013|golf_overlay_ablation_v1|0/2|[]|0|0|0|0|

故障、取消、未触发和截断均保留；None为未知。A026原生成功、严格未知，末态独立审计只确认3球，不升级为严格成功。重复布局与连续帧不作为独立样本。没有同版合格四球结论。首球准入、整局交付与关节合规分开。前缀容差仍为0.03rad与2拍；失配只作布局比较。

本机结果账SHA256：`fe5bba7f8abf25bba01b29d97b092e0e577d38d3144756d27a9ceb0c443ee65d`。
