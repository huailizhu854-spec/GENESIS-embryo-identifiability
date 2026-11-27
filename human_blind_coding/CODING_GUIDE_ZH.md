# Independent Coding Guide

## 固定类别与证据规则

十二项报告清单使用四个名义类别：`reported`、`partly_reported`、`unreported`、`not_applicable`。判断限于论文实际报告及相应分析单位：`reported`表示本项所需信息在适用队列中充分、清楚且可定位；`partly_reported`表示部分字段存在但仍有关键缺口或待解释；`unreported`表示本项适用而未报告所需内容；`not_applicable`表示该研究设计不涉及此项。不要把无法找到、无法解析或缺少字段自动编码成“不适用”。

每条状态必须在自己的表中填写证据位置与短引；缺失项可定位最相关方法或数据可得性段落，并解释搜索范围。计数仅用原文直接印出的整数；胚胎、移植次、受体、细胞分开。`unknown_linkage`、`unknown_outcome`、`not_transferred`、`stage_not_reached`、`phenotype_unmeasured` 分开描述。原文与源表不一致时原样记录两边，不决定哪边正确。

| Item | 判断范围 |
|---|---|
| source_and_version | 论文/附表身份、版本、可获取的原件位置是否明确 |
| analysis_unit_and_linkage | 分析单位及跨阶段、结局、来源之间的链接键是否明确 |
| cohort_and_candidate_flow | 初始候选、纳入、排除、未移植、随访及终点分母流程是否明确 |
| group_and_phenotype_rule | 分组与表型定义、阈值、方向、适用阶段是否明确 |
| endpoint_and_observation_window | 终点定义、观察窗口和起止时点是否明确 |
| two_stage_margins | 同一初始胚胎队列的两阶段直接整数边缘及是否有个体配对 |
| linked_and_unlinked_outcomes | 已链接结局与结局已知但组别失联的失败是否分别报告 |
| capacities_and_group_totals | 组总数及失联分配容量约束是否直接报告且分析单位一致 |
| batch_and_clustering | 母体/受体/中心/实验批次及组别×批次整数是否可用 |
| source_reconciliation | 正文、图注和源数据可否就同一量/队列核对，差异是否保留 |
| outcome_by_phenotype_missingness | 成功与失败组的已测/未测表型计数是否分别明确 |
| reproducible_audit_specification | 原始计数、分析定义、代码/数据位置是否足以重复所述分析 |

## 算子适用性

四个主项使用 `applicable`、`not_applicable`、`undetermined`。缺输入与不适用不是同义词：设计适用但计数不全仍为`applicable`，在note逐一列缺口。若连设计或队列口径都无法确定则`undetermined`。不得为了执行算子合并不同队列。

- **A:** 同一队列两阶段/快照边缘存在，个体交集未配对；需要直接N、M、B且两组定义明确。已知累计嵌套必须保留嵌套限制；不能以自由Fréchet交集替代。不同被牺牲取样的队列不能强配。
- **B:** 已知失败事件的组别链接缺失，并需要组内已链接总数、成功数、容量及失联已知失败总数H。结局未知、未移植和受体未妊娠不是可替代的胚胎失联失败。
- **C:** 来源核对或批次/构成分解至少一子模式适用即可。两项独立子模式额外编码，避免只用一个顶层ready标签。源表可核对不表示批次分解可运行。
- **D:** D1为完整两臂整数终点的合成失败标签掩蔽；D2为按结局分层的未测二元表型补全。D1计算不是发现论文真实存在未报告失败；连续组学数值不自动构成D2二元表型。

C两个子项使用`ready`、`applicable_missing_inputs`、`not_applicable`；ready指该子模式有足够源信息。C来源核对中的差异无需被人类终审裁定才能记录；来源核对不能替代批次联合整数。

## D1正向主张资格

使用`eligible`、`ineligible`、`undetermined`。必须分别判断：所选两臂终点是否有直接完整整数、原文主张是否为正向、选定终点是否对应该主张、干预/对照角色是否明确且干预减对照方向是否为正。数字为正不能把阴性RCT、次要终点或预测AUC主张改成正向治疗主张。来源分母/单位尚有无法解决的问题时保留双边证据并在note说明，不能反推分母或代作者裁定。

## 统计说明

每篇含12个清单主项、4个算子适用性主项、D1资格主项，另有2个C子模式项。类别固定，未出现类别也保留在名义类别总数K中。双方空白成对排除，`not_applicable`纳入实际类别。逐项计算原始一致率、Cohen's κ与Gwet's AC1；不把19项混成一个总体κ。

Gwet名义AC1使用 `Pe = sum_k pbar_k (1-pbar_k)/(K-1)`；Cohen使用两名编码员边际概率乘积之和。95%区间按论文整簇有放回抽样4000次，固定种子20261126，保留同一论文各项之间的依赖。12篇小样本、类别稀疏和抽样层中的单篇单位会限制区间解释；报告所有未定义重抽样次数，不提供虚假的精确区间。

方法文献元数据来自已核验的参考文献清单：Cohen, J. A Coefficient of Agreement for Nominal Scales. *Educational and Psychological Measurement* **20**, 37–46 (1960). https://doi.org/10.1177/001316446002000104；Gwet, K. L. Computing inter-rater reliability and its variance in the presence of high agreement. *British Journal of Mathematical and Statistical Psychology* **61**, 29–48 (2008). https://doi.org/10.1348/000711006x126600。这里的论文簇percentile bootstrap为本次预先声明的实现选择，不冒称原论文提供了同一小样本区间设计。
