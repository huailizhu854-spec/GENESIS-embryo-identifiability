# GENESIS 独立人类编码包

本目录提供两名编码员使用的相同原文材料定位与空白表。尚未接收任何真实人类编码；不包含已完成一致性、终审签字或已裁定错误率。

## 操作次序

1. 协调员分别将 `coder_A_blank_template.csv`、`coder_B_blank_template.csv` 分配给两名真实人类编码员，并记录其身份。两人分别工作，不共享判断、标注或草稿。
2. 每人仅使用 `blind_sample_manifest.csv` 所列 DOI、正文 XML 与原始 XLSX；路径以发布包根目录为基准。必要时可依据正文 XML 内的官方附件链接核对对应 PDF 附表。不要浏览审计 JSON、结果报告、裁定工作台或已完成论文中的该文评价。
3. 按 `CODING_GUIDE_ZH.md` 编码全部条目，保留原表行号、工作表/单元格或正文 XPath，短引不超过25词。每人独立填写 `coder_id` 与 `signed_date`；不存在的整数记缺失，不由百分比反推。
4. 保存填好的新文件；原空白模板保留。两份编码先锁定再比较。存在差异时，先保留两人的原始代码，再另行协调；不得用协调后的表计算“独立编码一致性”。
5. 以两份锁定 CSV 运行下列命令。空表只输出缺失状态与 null 系数，不能解释为一致率为0或100%。

```bash
python scripts/compute_inter_rater_agreement.py --coder-a human_blind_coding/coder_A_completed.csv --coder-b human_blind_coding/coder_B_completed.csv --manifest human_blind_coding/blind_sample_manifest.csv --output human_agreement_results.json --seed 20261126 --bootstrap-reps 4000 --confidence 0.95
```

本次为预定外部语料中的12篇分层样本，目的是检查编码一致性。统计对该样本逐项给出未加权结果，不用于估计全部胚胎研究的报告错误流行率。样本较小；某些分层仅有1篇。区间为按论文整簇抽样的描述性 percentile bootstrap，不是该不等概率分层抽样设计的总体置信区间。

每项缺失的成对编码独立从该项分母排除。`not_applicable` 是真实类别，不等于空白。Cohen's κ 在双方完全恒定且一致时不可识别，报告null；Gwet's AC1在数学上仍可定义时保留其值。没有重抽样变异或有效重抽样不足时区间为null并说明原因，不能将退化区间当作精确证据。

协调员保存独立性与签收记录；脚本无法验证两人是否真正独立。
