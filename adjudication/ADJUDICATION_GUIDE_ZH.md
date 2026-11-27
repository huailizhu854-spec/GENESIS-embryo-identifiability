# 源表与内部报告差异人工终审工作台

## 状态与适用范围

本工作台从 53 份正式审计逐条读取 `source_discrepancies`，保留已签收第 2 轮的 25 条记录，并纳入第 3 轮的 8 条记录，共 33 条，涉及 24 篇论文。PMC11718296 的分歧数保持为 0。这里统计的是待复核记录，既不是独立错误事件数，也不是已裁定错误的论文数或流行率。

所有 `human_final_verdict`、`human_reviewer_id` 与 `signed_date` 均为空。四类建议由 AI 根据双边原文与分析范围提出，仅用于分流人工复核；不代表作者已确认、已联系原作者或已做独立双盲裁定。

## 文件与证据读取

`adjudication_workbench.csv` 为签字工作表，`adjudication_workbench.json` 为保留完整结构的同源副本。每条记录保存原审计相对路径、JSON Pointer、原审计哈希、原记录规范化哈希、原字段值和完整原记录；53 份审计原文均未改动。`reports/adjudication_workbench_validation.json` 是离线验证回执。

每侧 `verbatim_anchor` 加其他 `quote_blocks` 的引用总量不超过 25 个英文空白分词。每一短引均用 ElementTree/原生 OOXML 与 lxml/openpyxl 两套独立读取器回放。源表范围通过 `scope_evidence` 记录；其 `source_cell_snapshot` 保留空格为 null、保留原公式，不把工作表行数或空值转换为观察人数。哈希以冻结源件或独立补抓清单为准。CSV 中所有路径均相对于发布包根目录。

`direct_source_literal` 指原文直接印出的数值或定义。`direct_source_components_for_audit_sum`、`audit_calculations` 等字段指前向算术检查的原始组成项，不能当作作者报告的新 N。`source_row_labels_for_audit_cardinality_not_reported_embryo_N` 和 `source_classification_rows_for_audit_cardinality_not_reported_N` 特别标记行数统计与论文直接样本量的区别。计算只用于比较已印出的组成项，不从百分比反推整数。

## 四级建议分类

| AI 初步分类 | 待复核记录数 |
|---|---:|
| Cat_A_Cohort_Or_Scope_Difference | 8 |
| Cat_B_Arithmetic_Or_Data_Inconsistency | 11 |
| Cat_C_Definition_Or_Unit_Wording | 9 |
| Cat_D_Needs_Author_Clarification | 5 |

- `Cat_A_Cohort_Or_Scope_Difference`：优先核对分析集、阶段、质控、纳排或样本覆盖范围；不能先判定为错误。
- `Cat_B_Arithmetic_Or_Data_Inconsistency`：印刷数字、明示总和或公式范围存在需要核对的数值关系；只有在同队列、同分析单位及相同定义得到确认后，才可能作算术或数据不一致终审。
- `Cat_C_Definition_Or_Unit_Wording`：分析单位、组标签、终点定义或观察窗文字不同；先取得一一映射。
- `Cat_D_Needs_Author_Clarification`：配对、身份、指代或共享数据等关键关系无法从当前材料唯一确定，应保留未决或向原作者求证。

这些分类的条数只描述复核工作量，类别不对应错误严重程度，也不能进入“已裁定错误流行率”。

## 人工复核与签字流程

1. 复制 CSV 作为人工工作副本，先核对 `record_id`、原审计 Pointer 与源文件 SHA-256。打开两侧完整表格或段落，不能只读短引。
2. 分别确认分析单位（胚胎、细胞、移植次、受体、窝或患者）、结局、观察窗、组标签及纳排范围。判断双方是否确属同一队列与同一估计对象。
3. 若需要算术核对，只从印出的整数、公式或明确组成项前向计算。空格不等于零；同一行不自动意味着同一胚胎；多个图中的共享对照不自动属于重复数据错误。
4. 在 `human_final_verdict` 填写结论及理由，可使用“范围差异已解释”“数值不一致已确认”“定义或单位已澄清”“证据不足继续未决”等明确文字。若联系原作者，在人工保管的核对记录中保留其答复与日期。
5. 仅由实际复核人填写 `human_reviewer_id` 和 ISO 日期 `signed_date`。此生成器检测到任一人类栏已填时会拒绝覆盖；以后重建应使用新的输出目录，保留已签版本。
6. 人工完成后另行定义论文级/记录级统计分母与可进入统计的最终类别；当前工作台不计算已裁定错误比例。双盲清单编码应先于向编码员披露本工作台，避免 AI 提示影响独立编码。

## 需要特别保留的限定

- PMC13168238 原记录曾提出 12/35 的替代分子解释；PMC13680382 原记录曾用 28/34 解释印刷率。这些文字仅在 `original_record_json` 中作为已签收历史记录保留，当前工作台不把它们当作原文直接计数，不采用其反推结果。
- PMC9643329 的 73 是旧审计对非 N/A 行的计数；PMC12807875 的相关源表行数也不是原文直接给出的胚胎 N。它们与正文 N 的关系须通过样本身份、重复测量和质控规则核实。
- PMC9636173 的旧记录将 Rep9–Rep11 概括为与 Rep1–Rep3 重复。新工作台逐格核对限定：Rep9/10 在 B:G 分别与 Rep1/2 相同；Rep11 仅 C:G 与 Rep3 相同，B23=46、B31=40。原审计不回改，此处不宣布已裁定错误。B32 的原公式是 `=SUM(B21:B31)`，C32:G32 各自使用第 21–25 行；公式范围差异与是否错误仍需人工确认。
- PMC11881891 的 B4=6 与“% of dams”表头并存，不直接改写成 6/6。PMC11906357 的同一行两列缺少胚胎 ID，不将未经确认的逐行对齐视作已知配对。
- 所有未决事项保留双边数字；本工作台没有选择“正确”一侧，也没有把 source reconciliation 的完成替代 batch decomposition 的可执行性。

## 逐条人工问题

| 记录 | AI 初步分类 | 需核问题 |
|---|---|---|
| PMC10866708:C:01 | Cat_D_Needs_Author_Clarification | 请作者说明是否预设共享对照、重复展示或独立观测，并提供胚胎标识。 |
| PMC11176042:C:01 | Cat_C_Definition_Or_Unit_Wording | 对照原始受体记录确认两条给药路径各自的直接 n/N；不要仅按百分比重分配。 |
| PMC11700900:C:01 | Cat_C_Definition_Or_Unit_Wording | 说明每周期移植枚数及活产率的分析单位。 |
| PMC11711444:C:01 | Cat_B_Arithmetic_Or_Data_Inconsistency | 先核对各模型是否采用同一总体，再确定是否为数字笔误。 |
| PMC11711444:C:02 | Cat_A_Cohort_Or_Scope_Difference | 提供完整病例筛选规则及每个模型的分析样本数，区分队列差异与误植。 |
| PMC11759129:C:01 | Cat_B_Arithmetic_Or_Data_Inconsistency | 确认 singleton 与 twin 的单位、互斥性及是否涵盖总计。 |
| PMC11881891:C:01 | Cat_C_Definition_Or_Unit_Wording | 确认 B4 是数量还是百分比，并核对其与图注 4/6 是否同一终点与队列。 |
| PMC11881891:C:02 | Cat_B_Arithmetic_Or_Data_Inconsistency | 确认纳入窝的定义及剔除范围；源表行数不能代替直接窝数。 |
| PMC11906357:C:01 | Cat_D_Needs_Author_Clarification | 先确认 C45 与 E45 属于同一胚胎，再判断是否满足子集关系。 |
| PMC11906357:C:02 | Cat_D_Needs_Author_Clarification | 先确认 C52 与 E52 属于同一胚胎，再判断是否满足子集关系。 |
| PMC12769442:C:01 | Cat_C_Definition_Or_Unit_Wording | 核实 Table 3 实际采用的终点定义；不要据此改写 live-birth 审计输入。 |
| PMC12807875:C:01 | Cat_A_Cohort_Or_Scope_Difference | 核对每行是否独立胚胎、是否技术重复及分析前剔除。 |
| PMC12807875:C:02 | Cat_A_Cohort_Or_Scope_Difference | 核实 Morula、E4.5、质控后样本及同一胚胎重复行的范围。 |
| PMC12828018:C:01 | Cat_B_Arithmetic_Or_Data_Inconsistency | 确认移植总数与活产率采用同一风险集；禁止由 35.00% 反推一个替代分母。 |
| PMC12848059:C:01 | Cat_A_Cohort_Or_Scope_Difference | 逐终点明确实际分母及移植前妊娠处理，不能自行相减“修正”。 |
| PMC13009206:C:01 | Cat_D_Needs_Author_Clarification | 请作者明确 three 指 gRNA1、其他 gRNA 还是不同色素分类。 |
| PMC13009206:C:02 | Cat_A_Cohort_Or_Scope_Difference | 确认正文该比例是否意指整个 Supplementary Table 1；保留跨基因合并范围，不把范围差异先裁定为算术错误。 |
| PMC13013832:C:01 | Cat_A_Cohort_Or_Scope_Difference | 确认 58 与 52 是否属于同一风险集，保留直接 6/52 而不按百分比反推。 |
| PMC13065755:C:01 | Cat_B_Arithmetic_Or_Data_Inconsistency | 以样本键和训练集定义核对分组；源表支持一侧不构成人类最终裁定。 |
| PMC13065755:C:02 | Cat_B_Arithmetic_Or_Data_Inconsistency | 确认概率条件方向并逐一核对 S7/S10；保留训练集 34/27 与 33/28 的独立未决记录及数值 C 的质量暂缓。 |
| PMC13168238:C:01 | Cat_A_Cohort_Or_Scope_Difference | 请作者解释源表样本是否含排除者、重复记录或不同分析集。 |
| PMC13168238:C:02 | Cat_B_Arithmetic_Or_Data_Inconsistency | 核实印刷率或直接分数；旧记录中提出的替代分子不是原文计数，不得使用。 |
| PMC13650144:C:01 | Cat_C_Definition_Or_Unit_Wording | 请作者统一观察窗的时间原点，保留两段原文。 |
| PMC13680382:C:01 | Cat_B_Arithmetic_Or_Data_Inconsistency | 先确认所有阶段及空白格含义，再核对印刷率；不得从比例推回胚胎数。 |
| PMC13737210:C:01 | Cat_A_Cohort_Or_Scope_Difference | 确认 QC、整合、细胞类型过滤及数据集范围；这些单位是细胞，不能转换为胚胎。 |
| PMC9388523:C:01 | Cat_C_Definition_Or_Unit_Wording | 对照受试者键、测序样本及补充表定义核实分组，不静默交换组标签。 |
| PMC9627811:C:01 | Cat_B_Arithmetic_Or_Data_Inconsistency | 核查是否笔误、舍入或分析范围改变，禁止由印刷率反推计数。 |
| PMC9636173:C:01 | Cat_B_Arithmetic_Or_Data_Inconsistency | 请作者说明总计范围及是否遗漏重复行；前向求和不是新增观测总数。 |
| PMC9636173:C:02 | Cat_B_Arithmetic_Or_Data_Inconsistency | 核实阶段总计范围及数据共享；Rep11 仅 C:G 与 Rep3 相同，B 不同，不能称整行重复。 |
| PMC9643329:C:01 | Cat_D_Needs_Author_Clarification | 核实 NO/N/A 含义与可见核规则，先确认胚胎键，不能把空白测量填为零。 |
| PMC9755531:C:01 | Cat_C_Definition_Or_Unit_Wording | 逐面板确认起始卵泡、MII 卵母细胞、2PN 与移植合子的分析单位。 |
| PMC9755531:C:02 | Cat_C_Definition_Or_Unit_Wording | 核对统计比较实际使用的对照样本，不擅自选择一侧标签。 |
| PMC9831660:C:01 | Cat_C_Definition_Or_Unit_Wording | 请作者澄清受体、移植次与卵母细胞之间的映射。 |

## 离线重建

```bash
python scripts/build_adjudication_workbench.py --root .
```

该命令仅读取正式审计和原始源件，重建新的工作台文件。需要网络的补抓不在该脚本内；源件不存在或哈希不符、短引不能由两读取器回放、旧 44 份审计变化时立即报错，不能生成通过回执。
