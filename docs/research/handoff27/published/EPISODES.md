# 逐局复核：正式越界与第二球确认

以下物理步为60Hz零基编号；20Hz确认拍c对应已完成物理步3c−1。当前指令在3t开始发出，不能用t+1的命令解释该段。原J为旧20Hz判据，60Hz另列。None/unknown不静默当失败或成功。

|研究/卡|布局|原生/严格状态|Q1/M|原J400/Jfull|60Hz Jfull|首正式步/关节|首诊断步|峰值rad|第二球确认拍|首球保留至确认|联合事件|状态|
|---|---:|---|---|---|---|---|---:|---:|---:|---|---|---|
|attempt27/A001|1883|None/unknown|unknown/unknown|unknown/unknown|unknown|None|None|None|None|None|None|missing_recording_or_startup_failure|
|attempt27/A002|1883|None/unknown|unknown/unknown|unknown/unknown|unknown|None|None|None|None|None|None|canceled_before_execution|
|attempt27/A003|1883|False/fail|fail/unknown|pass/pass|pass|None|None|None|None|None|False|complete|
|attempt27/A004|1883|False/fail|fail/unknown|fail/fail|fail|417/right_finger2_joint3|417|0.379027|None|None|False|complete|
|attempt27/A005|1884|False/fail|pass/pass|pass/fail|fail|1683/right_finger2_joint3|1683|1.945155|649|True|False|complete|
|attempt27/A006|1884|False/fail|pass/pass|pass/fail|fail|2395/left_finger3_joint1|2397|0.028479|None|None|False|complete|
|attempt27/A007|1885|False/fail|pass/pass|pass/pass|fail|1263/right_finger1_joint2|None|0.000116|None|None|False|complete|
|attempt27/A008|1885|False/fail|pass/pass|pass/fail|fail|1260/right_finger1_joint2|1724|2.550481|None|None|False|complete|
|attempt27/A009|1886|False/fail|pass/pass|pass/fail|fail|1656/right_finger1_joint2|1689|2.131015|None|None|False|complete|
|attempt27/A010|1886|False/fail|pass/pass|pass/fail|fail|1623/right_finger1_joint2|1736|1.678466|None|None|False|complete|
|attempt27/A011|1887|False/fail|fail/unknown|fail/fail|fail|435/right_finger2_joint3|435|1.545732|738|True|False|complete|
|attempt27/A012|1887|False/fail|fail/unknown|fail/fail|fail|438/right_finger2_joint3|438|0.222145|None|None|False|complete|
|attempt27/A013|1888|False/fail|pass/pass|pass/fail|fail|1266/right_finger1_joint2|2112|1.018586|657|True|False|complete|
|attempt27/A014|1888|False/fail|pass/pass|pass/fail|fail|1263/right_finger1_joint2|2129|0.854|636|True|False|complete|
|attempt27/A015|1889|False/fail|pass/pass|pass/pass|pass|None|None|None|None|None|False|complete|
|attempt27/A016|1889|False/fail|pass/pass|pass/pass|pass|None|None|None|None|None|False|complete|
|attempt27/A017|1890|False/fail|pass/pass|pass/fail|fail|1221/right_finger1_joint2|1701|1.663302|None|None|False|complete|
|attempt27/A018|1890|False/fail|pass/pass|pass/fail|fail|1218/right_finger1_joint2|None|0.003174|None|None|False|complete|
|attempt27/A019|1891|False/fail|pass/pass|pass/fail|fail|1264/right_finger1_joint2|1956|0.021844|498|True|False|complete|
|attempt27/A020|1891|False/fail|pass/pass|fail/fail|fail|389/right_finger1_joint1|390|1.972322|497|True|False|complete|
|attempt27/A021|1892|False/fail|pass/pass|pass/fail|fail|1285/right_finger1_joint2|1326|1.004898|530|True|False|complete|
|attempt27/A022|1892|True/pass|pass/pass|pass/fail|fail|1283/right_finger1_joint2|1326|1.834932|530|True|False|complete|
|attempt27/A023|1893|False/fail|pass/pass|pass/fail|fail|1268/right_finger1_joint2|1674|2.549953|None|None|False|complete|
|attempt27/A024|1893|False/fail|pass/pass|pass/fail|fail|1290/right_finger1_joint2|1677|2.549883|631|True|False|complete|
|attempt27/A025|1894|False/fail|pass/pass|pass/fail|fail|1681/right_finger1_joint2|1700|1.756053|647|True|False|complete|
|attempt27/A026|1894|True/unknown|pass/pass|pass/fail|fail|1675/right_finger1_joint2|1700|1.81442|646|True|False|complete|
|attempt27/A027|1895|False/fail|pass/pass|pass/fail|fail|1692/right_finger1_joint2|3333|0.039503|None|None|False|complete|
|attempt27/A028|1895|False/fail|pass/pass|pass/pass|fail|1686/right_finger1_joint2|None|0.000217|None|None|False|complete|
|attempt27/A029|1896|False/fail|fail/unknown|pass/pass|pass|None|None|None|None|None|False|complete|
|attempt27/A030|1896|False/fail|pass/pass|pass/fail|fail|1771/right_finger2_joint3|1771|1.686067|None|None|False|complete|
|attempt27/A031|1897|False/fail|pass/pass|pass/fail|fail|1871/right_finger1_joint2|1912|2.021381|None|None|False|complete|
|attempt27/A032|1897|False/fail|pass/pass|pass/fail|fail|2287/right_finger2_joint3|2287|1.282694|None|None|False|complete|
|attempt27/A033|1898|False/fail|pass/pass|fail/fail|fail|435/right_finger1_joint1|436|0.007011|None|None|False|complete|
|attempt27/A034|1898|False/fail|fail/unknown|pass/pass|pass|None|None|None|None|None|False|complete|
|attempt27/A035|1899|False/fail|fail/unknown|pass/pass|pass|None|None|None|None|None|False|complete|
|attempt27/A036|1900|True/unknown|pass/pass|fail/fail|fail|440/right_finger2_joint3|440|0.297626|527|True|False|complete|
|attempt27/A037|1901|False/fail|pass/pass|pass/fail|fail|1243/right_finger1_joint2|1247|2.531667|None|None|False|complete|
|attempt27/A038|1902|False/fail|pass/pass|pass/fail|fail|1349/right_finger1_joint2|1367|1.747966|None|None|False|complete|
|attempt27/A039|1903|False/fail|pass/pass|pass/fail|fail|1766/right_finger2_joint3|1766|1.687451|None|None|False|complete|
|attempt27/A040|1904|False/fail|pass/pass|fail/fail|fail|410/right_finger1_joint1|411|1.317327|None|None|False|complete|
|attempt27/A041|1905|False/fail|pass/pass|pass/fail|fail|1257/right_finger5_joint3|1257|1.195184|None|None|False|complete|
|attempt27/A042|1906|False/unknown|pass/pass|pass/fail|fail|1291/right_finger1_joint2|1719|0.991082|653|True|False|truncated|
|attempt27/A043|1907|False/fail|fail/unknown|pass/pass|pass|None|None|None|None|None|False|complete|
|attempt27/A044|1908|False/fail|pass/pass|pass/fail|fail|1898/right_finger2_joint3|1898|1.689052|723|True|False|complete|
|attempt27/A045|1909|False/fail|fail/unknown|pass/pass|pass|None|None|None|None|None|False|complete|
|attempt27/A046|1910|False/fail|pass/pass|pass/fail|fail|1761/right_finger1_joint2|1775|1.582651|None|None|False|complete|
|attempt27/A047|1911|False/fail|pass/pass|pass/fail|fail|1711/right_finger2_joint3|1711|2.560507|None|None|False|complete|
|attempt27/A048|1912|False/fail|pass/pass|pass/fail|fail|1860/right_finger2_joint3|1860|1.063328|686|True|False|complete|
|attempt27/A049|1913|False/fail|pass/pass|pass/fail|fail|1275/right_finger1_joint2|1698|2.541014|None|None|False|complete|
|attempt27/A050|1914|False/fail|pass/pass|pass/fail|fail|1273/right_finger1_joint2|1318|1.809519|538|True|False|complete|
|attempt27/A051|1915|False/fail|pass/pass|pass/fail|fail|1686/right_finger1_joint2|1699|1.439452|643|True|False|complete|
|attempt27/A052|1916|False/fail|pass/pass|pass/fail|fail|1697/right_finger2_joint3|1697|2.030021|658|True|False|complete|
|attempt27/A053|1917|False/fail|fail/unknown|pass/pass|pass|None|None|None|None|None|False|complete|
|attempt27/A054|1918|False/fail|pass/pass|pass/fail|fail|1740/right_finger1_joint2|1767|1.145093|None|None|False|complete|
|attempt27/A055|1919|False/fail|pass/pass|pass/pass|pass|None|None|None|None|None|False|complete|
|attempt27/A056|1919|False/fail|pass/pass|pass/fail|fail|1788/right_finger1_joint2|None|0.001693|None|None|False|complete|
|attempt27/A057|1920|False/fail|pass/pass|pass/fail|fail|1301/right_finger1_joint2|2301|0.151878|None|None|False|complete|
|attempt27/A058|1920|False/fail|pass/pass|pass/fail|fail|1306/right_finger1_joint2|None|0.003127|None|None|False|complete|
|attempt27/A059|1921|False/fail|unknown/unknown|pass/pass|pass|None|None|None|None|None|False|complete|
|attempt27/A060|1921|False/fail|pass/pass|pass/fail|fail|1288/right_finger1_joint2|1646|1.750862|None|None|False|complete|
|attempt27/A061|1922|False/fail|pass/pass|pass/fail|fail|1695/right_finger1_joint2|2662|0.582365|None|None|False|complete|
|attempt27/A062|1922|False/fail|pass/pass|pass/fail|fail|1684/right_finger1_joint2|2315|0.342501|None|None|False|complete|
|attempt27/A063|1923|False/fail|pass/pass|pass/fail|fail|1282/right_finger1_joint2|1690|0.677683|None|None|False|complete|
|attempt27/A064|1923|False/fail|pass/pass|pass/fail|fail|1287/right_finger1_joint2|1776|1.16217|None|None|False|complete|
|attempt27/A065|1924|False/fail|pass/pass|pass/fail|fail|1265/right_finger1_joint2|2738|0.190107|None|None|False|complete|
|attempt27/A066|1924|False/fail|pass/pass|pass/fail|fail|1268/right_finger1_joint2|2564|0.6593|None|None|False|complete|
|attempt27/A067|1925|False/fail|pass/pass|pass/fail|fail|1332/right_finger1_joint2|1335|1.897283|642|True|False|complete|
|attempt27/A068|1925|False/fail|pass/pass|pass/fail|fail|1702/right_finger1_joint2|1705|1.712794|642|True|False|complete|
|attempt27/A069|1926|False/fail|pass/pass|pass/fail|fail|1709/right_finger1_joint2|1753|1.088034|None|None|False|complete|
|attempt27/A070|1926|False/fail|pass/pass|pass/fail|fail|1748/right_finger2_joint3|1748|1.342554|826|True|False|complete|
|choice27/C035|1830|True/pass|pass/pass|pass/fail|fail|1250/right_finger1_joint2|1263|2.497433|506|True|False|complete|
|choice27/C036|1830|False/fail|pass/pass|pass/fail|fail|1253/right_finger1_joint2|1267|1.81168|None|None|False|complete|

## 阶段分母及暴露

这是按严格交付顺序的阶段机会窗，非首试抓取率；后续无交付者完整计入暴露，早停/截断保留。进入时合规使用从开局以来的60Hz前缀；正常整局失败不能倒推前段依赖越界。异常发作率为所有观测窗中的越界连续段数/物理秒，和“首次越界”计数分别列。

|阶段|阶段机会|进入仍合规|完成交付|合规进入后完成（期间可能越界）|合规进入后新首越界|总暴露s|发作/秒|未完成|截断|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|1|68|68|60|60|7|1388.40|0.011524|8|0|
|2|60|54|21|18|50|2065.60|0.132165|39|0|
|3|21|0|18|0|0|266.30|0.383027|3|0|
|4|18|0|1|0|0|299.70|0.176844|17|1|

每局物理接近、命令闭合代理、随掌抬升/滑脱代理、释放名义间隙、实际入箱、末窗状态和后继均见本机`records/<study>_<card>.json`。未发生、前段未交付、未到达、截断与缺记录各自保留。代理未通过不能据此宣布抓取不可能；原生接触力未知。局部过程是否为预计划整理或空手运输，缺有效所有权/物体证据时仍未知。

|S009 20个新布局|原Jfull通过|原Jfull失败|
|---|---:|---:|
|Q1与M均通过|0|16|
|其余|4|0|

