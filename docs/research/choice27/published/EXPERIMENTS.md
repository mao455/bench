# choice27 实验卡摘要

更新：2026-12-18T17:15:16+08:00。未运行或运行中不填零分。

|卡|方法|布局|角色|原生/严格|Q1/M|J400/Jfull|末态保留|run|
|---|---|---:|---|---|---|---|---:|---|
|C001|frozen_v31|1817|AA|False/fail|pass/pass|pass/fail|1|20261218_140316_c877abbe|
|C002|frozen_v31|1817|AA|False/fail|fail/unknown|pass/fail|1|20261218_140317_df239605|
|C003|frozen_v31|1818|frozen_reference|False/fail|pass/pass|pass/fail|3|20261218_141254_eed225ff|
|C004|geometric_capture_v1|1818|intervention|False/fail|pass/pass|pass/fail|1|20261218_141254_3675ea90|
|C005|geometric_capture_v1|1819|intervention|False/fail|pass/pass|pass/fail|0|20261218_141254_abea962e|
|C006|frozen_v31|1819|frozen_reference|True/pass|pass/pass|pass/fail|4|20261218_141255_7e2df612|
|C007|geometric_capture_v1|1820|frozen_reference|False/fail|pass/pass|pass/fail|3|20261218_143338_24ee689f|
|C008|reference_advance_v2|1820|intervention|True/pass|pass/pass|pass/fail|4|20261218_143338_13cbf991|
|C009|reference_advance_v2|1821|intervention|False/unknown|pass/pass|pass/unknown|1|20261218_143338_ade6de62|
|C010|geometric_capture_v1|1821|frozen_reference|False/unknown|pass/pass|pass/unknown|1|20261218_143338_f5a8076c|
|C011|reference_advance_v2r|1821|retry|False/fail|pass/pass|pass/fail|1|20261218_144658_78badc23|
|C012|geometric_capture_v1r|1821|frozen_reference|False/fail|pass/pass|pass/fail|1|20261218_144658_b5751148|
|C013|geometric_capture_v1r|1822|frozen_reference|False/fail|pass/pass|pass/fail|1|20261218_145737_6bc558c4|
|C014|continuous_reference_v3|1822|intervention|False/fail|pass/pass|pass/fail|1|20261218_145737_99c3796d|
|C015|coordinated_capture_v4|1822|intervention|False/fail|pass/pass|pass/fail|1|20261218_145738_70fe6787|
|C016|coordinated_capture_v4|1823|intervention|False/fail|pass/pass|pass/fail|1|20261218_145738_cdab2188|
|C017|continuous_reference_v3|1823|intervention|False/fail|pass/pass|pass/fail|1|20261218_145738_277f0e11|
|C018|geometric_capture_v1r|1823|frozen_reference|False/fail|pass/pass|pass/fail|1|20261218_145738_904e4720|
|C019|frozen_v31|1824|frozen_reference|False/fail|pass/pass|pass/fail|1|20261218_152324_ea791e18|
|C020|residual_brake_v5|1824|intervention|False/fail|pass/pass|pass/fail|1|20261218_152324_5a715624|
|C021|residual_brake_v5|1825|intervention|False/fail|fail/unknown|pass/pass|1|20261218_152324_971c25c8|
|C022|frozen_v31|1825|frozen_reference|False/fail|pass/pass|pass/fail|1|20261218_152324_e2fe8373|
|C023|residual_brake_v5|1826|frozen_reference|True/unknown|pass/pass|pass/fail|3|20261218_154501_423a3c69|
|C024|orientation_brake_v6|1826|intervention|False/fail|pass/pass|pass/fail|1|20261218_154501_cf77107b|
|C025|surface_brake_v7|1826|intervention|False/fail|pass/pass|pass/fail|1|20261218_154501_8c85fd22|
|C026|surface_brake_v7|1827|intervention|False/fail|pass/pass|pass/fail|1|20261218_154501_e244aca2|
|C027|orientation_brake_v6|1827|intervention|False/fail|pass/pass|pass/fail|1|20261218_154502_97ef315d|
|C028|residual_brake_v5|1827|frozen_reference|False/fail|pass/pass|pass/fail|1|20261218_154502_ba3f5996|
|C029|frozen_v31|1828|frozen_reference|False/fail|pass/pass|pass/fail|1|20261218_161836_6dfaf7b8|
|C030|distal_preshape_v8|1828|intervention|False/fail|pass/pass|pass/fail|3|20261218_161836_23c0f057|
|C031|cavity_preshape_v9|1828|intervention|False/fail|pass/pass|pass/pass|1|20261218_161836_4e5fd879|
|C032|cavity_preshape_v9|1829|intervention|False/fail|pass/pass|pass/pass|1|20261218_161836_7d36f4b3|
|C033|distal_preshape_v8|1829|intervention|False/fail|pass/pass|fail/fail|1|20261218_161836_ac3f51fa|
|C034|frozen_v31|1829|frozen_reference|False/fail|pass/pass|pass/fail|1|20261218_161837_6ca54179|
|C035|distal_preshape_v8r|1830|frozen_reference|True/pass|pass/pass|pass/fail|4|20261218_164819_22f517dc|
|C036|absolute_cavity_v10|1830|intervention|False/fail|pass/pass|pass/fail|1|20261218_164819_d6a52740|
|C037|absolute_cavity_v10|1831|intervention|False/unknown|pass/pass|fail/fail|3|20261218_164820_8a917321|
|C038|distal_preshape_v8r|1831|frozen_reference|False/fail|pass/pass|pass/fail|3|20261218_164820_c394bbdd|
|C039|distal_preshape_v8r|1832|frozen_reference|False/fail|fail/unknown|pass/pass|0|20261218_170842_c5156d68|
|C040|thumb_preshape_v11|1832|intervention|待完成|未知|未知|未知|20261218_170843_dcee7437|
|C041|thumb_preshape_v11|1833|intervention|待完成|未知|未知|未知|20261218_170843_5f01f361|
|C042|distal_preshape_v8r|1833|frozen_reference|待完成|未知|未知|未知|20261218_170843_158b2c3e|

每次1190决策拍预分配，原生早停保留。失败、截断和重试均计费；S004不是新的独立布局。无训练、official或holdout。

## 证据校验（原件仅本机）

|文件（相对研究目录）|SHA256|
|---|---|
|`results.jsonl`|`6892f39747b55209878efed6aaf3bc0dba48474539f93d44c20e8d8719065bb0`|
|`historical_audit.json`|`954de0872d8675739bee6a09ec657a0ce3ff17ae2f387e79335286fed181794c`|
|`AA_review.json`|`38247e946abc3001b84cd0809de14dff16df3a531802b5832d035b8a787c9dfb`|
|`C009_runtime_error.json`|`9029c1dac82a498fa16fb9b102ccc748e666ef8e2e0c5b2772f3e2b39f9d251e`|
|`C009_closure_probe.json`|`b78781202e298ba9f206c4527fe7ec030ad558a94e33c5e3c9d082dddfbe692e`|
|`C010_closure_probe.json`|`b2febde38dce453af0999258d9ca49b0f114f62f59ea9e83dda6e6b19e53c7be`|
|`batch_reviews/S002.json`|`1294626fa7995d749693f33510bf32c89b6c5ae3478612fb66d56837159e00b6`|
|`batch_reviews/S003.json`|`02c630bf963623e0d123215766d6ea078da03093b44e853d1082d0ada7efc378`|
|`batch_reviews/S004.json`|`f4e6789f482b288696e0ada6d9df3b811f05792c60d6b1889be481f0a302db81`|
|`batch_reviews/S005.json`|`f16ea7381051fcf1071f58e15ca6dee82a8f0c1bb38b7d8c52d6fe608a26b889`|
|`batch_reviews/S006.json`|`003acddb51e387bb50de2835aee7f58513a94c4b0b9df279280967d827cc6230`|
|`batch_reviews/S007.json`|`d810c7805da9f8d14598fc1794163e9b5543ee895831349d0a10b81278e57b9d`|
|`batch_reviews/S008.json`|`c5ae5fa9b4fb7c2f0cff99442e1278aff5153b148c6ce6b07a3b8eb627a06001`|
|`batch_reviews/S009.json`|`b68d32fdf899123d5e1626c9d6c2460d2ad90f31c5fd671757b58c250d6a92a2`|
|`C035_preshape_cutoff.json`|`a1d2f6fb816e179f9f1858f2eda8c3c0cec196be1bf319dfc9e7860adafe116c`|
|`C035_preshape_phase_probe.json`|`e96aa5e785f63d6edee388ae964837bb833da19080faebb09f997ca48c2ee8f5`|
|`C006_cavity_reference_probe.json`|`8395fafdf5af8267725d2d2e0c9e17c5dadc7144f49b472e59bc55da637de700`|
|`C031_cavity_reference_probe.json`|`85eab1292936753a879fb102088199c366f4af16284c40061199b5f8970ce588`|
|`resource_review_quarter1.json`|`e234defec6f5572d696d56f01302fe6ffe725c9f6c3b99b18cf2c0ad0bfb6ee4`|
|`C020_floor_assumption_probe.json`|`527200c2d27365384835153910c96fcc89e2efdad2118a6a82175122412b9425`|
|`residual_boundary_development.json`|`06865c0396717e71543d41eb5e485c6a88a1a9df6b2d28b4d323a5116328ddaa`|
|`residual_brake_v5_divergence.json`|`0e704cf688b5de731ceb1a8baa6c5ec8cb6363b29b2a101a48675acd35da6e18`|
