#!/usr/bin/env python3
"""Build an unresolved-record workbench without changing any formal audit.

The category suggestions are an explicit, source-reviewed map, not verdicts.
Each displayed side has at most 25 quoted words. Source components and audit
calculations are distinguished; no percentage is inverted to create a count.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_ROOT / 'audit_tools'))
from source_evidence import source_excerpt, norm, _load_xlsx_cached, _XLSX_FORMULAS
from review_round3_sources import SecondReader

SCHEMA_SHA = '19134a04c7f20f371a280ddf32b82a321701a0775ecc6860d0449d3bac313280'
POINTER = '/operator_inputs/operator_C_batch_and_reconciliation/source_discrepancies/'
HUMAN_COLUMNS = ('human_final_verdict', 'human_reviewer_id', 'signed_date')
CATEGORIES = {
    'A': 'Cat_A_Cohort_Or_Scope_Difference',
    'B': 'Cat_B_Arithmetic_Or_Data_Inconsistency',
    'C': 'Cat_C_Definition_Or_Unit_Wording',
    'D': 'Cat_D_Needs_Author_Clarification',
}

# These recommendations describe the question to resolve, not its answer.
SUGGESTIONS = {
 ('PMC10866708', 0): ('D', '两种处理标签下两组细胞计数序列相同；尚无样本键证明是共享数据还是不同胚胎。', '请作者说明是否预设共享对照、重复展示或独立观测，并提供胚胎标识。'),
 ('PMC11176042', 0): ('C', '给药路径顺序与百分比的对应关系在正文和表头之间不同。', '对照原始受体记录确认两条给药路径各自的直接 n/N；不要仅按百分比重分配。'),
 ('PMC11700900', 0): ('C', 'Methods 将分母称胚胎数，表的语境称移植周期；目前不能确认两者是否一一对应。', '说明每周期移植枚数及活产率的分析单位。'),
 ('PMC11711444', 0): ('B', '两个 Methods 位置给出的总体样本量分别为 19,092 与 19,082。', '先核对各模型是否采用同一总体，再确定是否为数字笔误。'),
 ('PMC11711444', 1): ('A', '同类活产回归在 Results 与 Methods/图注中列出不同分析样本量。', '提供完整病例筛选规则及每个模型的分析样本数，区分队列差异与误植。'),
 ('PMC11759129', 0): ('B', '总 ongoing pregnancies 与 singleton/twin 分项需要核对；分项可加性尚待确认。', '确认 singleton 与 twin 的单位、互斥性及是否涵盖总计。'),
 ('PMC11881891', 0): ('C', '源表同时含“% of dams”表头、整数格和 N=6，不能擅自把格值解释为 6/6。', '确认 B4 是数量还是百分比，并核对其与图注 4/6 是否同一终点与队列。'),
 ('PMC11881891', 1): ('B', '同一图相关文字对窝数给出 10 与 7，仔鼠总数均为 67。', '确认纳入窝的定义及剔除范围；源表行数不能代替直接窝数。'),
 ('PMC11906357', 0): ('D', '同一行 ectopic PrE 格值大于 total PrE 格值，但无胚胎标识确认各列逐行配对。', '先确认 C45 与 E45 属于同一胚胎，再判断是否满足子集关系。'),
 ('PMC11906357', 1): ('D', '同一行 ectopic PrE 格值大于 total PrE 格值，但无胚胎标识确认各列逐行配对。', '先确认 C52 与 E52 属于同一胚胎，再判断是否满足子集关系。'),
 ('PMC12769442', 0): ('C', 'clinical pregnancy 的两个定义分别使用胎心与妊娠囊。', '核实 Table 3 实际采用的终点定义；不要据此改写 live-birth 审计输入。'),
 ('PMC12807875', 0): ('A', '图注胚胎数与源表相应组标签行覆盖范围需要对齐；表行数不是原文报告的胚胎 N。', '核对每行是否独立胚胎、是否技术重复及分析前剔除。'),
 ('PMC12807875', 1): ('A', '图注 E4.5 胚胎数与源表分期、组别行覆盖范围不直接等同。', '核实 Morula、E4.5、质控后样本及同一胚胎重复行的范围。'),
 ('PMC12828018', 0): ('B', '表中直接移植数、活产数与印刷率需按作者给出的分母定义前向核对。', '确认移植总数与活产率采用同一风险集；禁止由 35.00% 反推一个替代分母。'),
 ('PMC12848059', 0): ('A', 'ITT 表头保留随机化人数，脚注称移植前妊娠不计入部分终点分母。', '逐终点明确实际分母及移植前妊娠处理，不能自行相减“修正”。'),
 ('PMC13009206', 0): ('D', '相邻句的 partial pigmentation 分别称 one 与 three，后一句的指代范围不清。', '请作者明确 three 指 gRNA1、其他 gRNA 还是不同色素分类。'),
 ('PMC13009206', 1): ('A', 'Tyr 14-gRNA 段落引 530/1364；附表逐行整数前向求和为 Tyr 494/1294 加 Fgf10 36/70，提示跨基因范围需要标明。', '确认正文该比例是否意指整个 Supplementary Table 1；保留跨基因合并范围，不把范围差异先裁定为算术错误。'),
 ('PMC13013832', 0): ('A', '基线年龄亚组与结局行分母不同，需核对分析集与失访/排除范围。', '确认 58 与 52 是否属于同一风险集，保留直接 6/52 而不按百分比反推。'),
 ('PMC13065755', 0): ('B', 'Methods 与 Fig.5 图注的妊娠/未妊娠样本划分不同。', '以样本键和训练集定义核对分组；源表支持一侧不构成人类最终裁定。'),
 ('PMC13065755', 1): ('B', '所核 22/33 与 31/33 是妊娠者中的评分构成，却被标为评分组临床妊娠率；同表评分组分母给出 22/24 与 31/38。', '确认概率条件方向并逐一核对 S7/S10；保留训练集 34/27 与 33/28 的独立未决记录及数值 C 的质量暂缓。'),
 ('PMC13168238', 0): ('A', '源表 Overall 与随机化总体、PPS 图注分属可能不同分析范围，需逐样本对齐。', '请作者解释源表样本是否含排除者、重复记录或不同分析集。'),
 ('PMC13168238', 1): ('B', '同一单元中的印刷百分比与直接分子分母可作前向算术核对。', '核实印刷率或直接分数；旧记录中提出的替代分子不是原文计数，不得使用。'),
 ('PMC13650144', 0): ('C', 'ongoing pregnancy 的时间起点分别为孕周与囊胚移植后周数。', '请作者统一观察窗的时间原点，保留两段原文。'),
 ('PMC13680382', 0): ('B', '印刷 blastocyst 百分比与已列阶段计数需前向核对；空格仍是空格。', '先确认所有阶段及空白格含义，再核对印刷率；不得从比例推回胚胎数。'),
 ('PMC13737210', 0): ('A', 'Results 分样本保留细胞数与 Methods 的质控后细胞数范围未明确对齐。', '确认 QC、整合、细胞类型过滤及数据集范围；这些单位是细胞，不能转换为胚胎。'),
 ('PMC9388523', 0): ('C', 'Results 与 Methods 的 RIF/control 标签人数对应不同，附表两类材料分别支持不同口径。', '对照受试者键、测序样本及补充表定义核实分组，不静默交换组标签。'),
 ('PMC9627811', 0): ('B', 'Discussion 的活产百分比与表中印刷值及直接分数不同。', '核查是否笔误、舍入或分析范围改变，禁止由印刷率反推计数。'),
 ('PMC9636173', 0): ('B', 'Total 行与已列两次重复的对应阶段计数需核对，可能存在未列重复。', '请作者说明总计范围及是否遗漏重复行；前向求和不是新增观测总数。'),
 ('PMC9636173', 1): ('B', '总计公式在不同阶段采用不同重复范围，部分行数值重合。', '核实阶段总计范围及数据共享；Rep11 仅 C:G 与 Rep3 相同，B 不同，不能称整行重复。'),
 ('PMC9643329', 0): ('D', '源表分类行数、文字可见核队列及 Embryo 19 的空白核测量存在范围待核问题。', '核实 NO/N/A 含义与可见核规则，先确认胚胎键，不能把空白测量填为零。'),
 ('PMC9755531', 0): ('C', '图注以 follicles 定义 n，附表明确列 oocytes/zygotes；不同阶段单位可能解释范围。', '逐面板确认起始卵泡、MII 卵母细胞、2PN 与移植合子的分析单位。'),
 ('PMC9755531', 1): ('C', '数据页对照组标签 W/O VTF 与统计页 W/ VTF 不一致。', '核对统计比较实际使用的对照样本，不擅自选择一侧标签。'),
 ('PMC9831660', 0): ('C', '正文称 oocytes，表标题称 recipients，分母分析单位需核实。', '请作者澄清受体、移植次与卵母细胞之间的映射。'),
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def source_node(source, quote):
    return {'source_evidence': dict(source), 'verbatim_anchor': quote}


def original_node(record):
    return source_node(record['source_evidence'], record['verbatim_anchor'].replace(' | ', ' '))


def source_location(source):
    suffix = source.get('xpath')
    if source['format'] == 'xlsx':
        suffix = source['sheet'] + '!' + (source.get('cell_range') or source.get('cell', ''))
    if source['format'] == 'pdf':
        suffix = 'PDF page ' + str(source['page'])
    return source['source_path'] + ' :: ' + str(suffix)


def xlsx_node(source, sheet, cells, quote=None, root=None):
    src = {'source_path': source['source_path'], 'format': 'xlsx', 'sheet': sheet, 'cell_range': cells}
    return source_node(src, norm(source_excerpt(src, root)) if quote is None else quote)


def xml_node(source, xpath, quote):
    return source_node({'source_path': source['source_path'], 'format': 'jats_xml', 'xpath': xpath}, quote)


def scope(source, **changes):
    return dict(source, **changes)


def select_sides(pmcid, index, d, root):
    """Resolve exact source clauses/cells while leaving archived records intact."""
    key = (pmcid, index)
    a = [original_node(d)]
    b = [original_node(d['comparison_evidence'])] if d.get('comparison_evidence') else []
    scope_a, scope_b, qualifications = [], [], []
    basis_a = basis_b = 'direct_source_literal'
    calculations = []
    if key == ('PMC10866708', 0):
        src = d['source_evidence']
        a = [xlsx_node(src, 'EDF6D', 'A40:D40', root=root), xlsx_node(src, 'EDF6E', 'A48:D48', root=root)]
        b = [xlsx_node(src, 'EDF6D', 'A45:D45', root=root), xlsx_node(src, 'EDF6E', 'A54:D54', root=root)]
        scope_a = [scope(src, sheet='EDF6D', cell_range='A40:D44'), scope(src, sheet='EDF6E', cell_range='A48:D53')]
        scope_b = [scope(src, sheet='EDF6D', cell_range='A45:D49'), scope(src, sheet='EDF6E', cell_range='A54:D59')]
        qualifications.append('Archive unit blastocyst refers to the observational unit; the displayed numbers count Oct4-positive or negative cells within blastocysts.')
    elif key == ('PMC11176042', 0):
        a = [source_node(d['source_evidence'], 'using both i.p. and intraluminal routes of LIF administration'), source_node(d['source_evidence'], 'we achieved 75% and 67% implantation rescue, respectively')]
        b = [original_node(v) for v in d['value_b']]
        scope_b = [d['evidence_sides'][0]['source_evidence']]
    elif key == ('PMC11711444', 1):
        src = d['source_evidence']
        a = [source_node(src, 'Using a logistic regression model (n = 9209)')]
        b = [xml_node(src, '/article[1]/body[1]/sec[4]/sec[4]/sec[6]/p[1]', 'we used logistic regression on all data with LBR recorded and input variables (n = 9843)')]
    elif key == ('PMC11759129', 0):
        a = [original_node(d['value_a'])]
        b = [original_node(d['value_b'][s]) for s in ('singleton', 'twin')]
        basis_b = 'direct_source_components_for_audit_sum'
        calculations.append({'operation': 'addition_check', 'expression': 'singleton + twin compared with All ongoing pregnancies', 'status': 'conditional_on_mutually_exclusive_same_unit_categories', 'new_observed_count_created': False})
    elif key == ('PMC11881891', 0):
        b = [original_node(d['evidence_sides'][1]), original_node(d['evidence_sides'][2])]
        scope_b = [d['evidence_sides'][1]['source_evidence'], d['evidence_sides'][2]['source_evidence']]
        qualifications.append('B4=6 is not interpreted as a success count because the sheet header is % of dams; E4 is the separate literal N=6.')
    elif key == ('PMC11881891', 1):
        b = [original_node(d['evidence_sides'][0])]
    elif pmcid == 'PMC11906357':
        src = d['source_evidence']
        scope_a = [scope(src, cell_range='A1:F3')]
        scope_b = [d['evidence_sides'][2]['source_evidence']]
        qualifications.append('The source has no embryo identifiers establishing that columns C and E on this row are paired; subset inconsistency is not adjudicated.')
    elif key == ('PMC12807875', 0):
        src = d['evidence_sides'][0]['source_evidence']
        b = [xlsx_node(src, 'Figure 8e', 'A2', root=root)]
        scope_b = [v['source_evidence'] for v in d['evidence_sides']]
        basis_b = 'source_row_labels_for_audit_cardinality_not_reported_embryo_N'
    elif key == ('PMC12807875', 1):
        src = d['evidence_sides'][0]['source_evidence']
        b = [xlsx_node(src, 'Extended Figure 10b', 'A8:B8', root=root), xlsx_node(src, 'Extended Figure 10b', 'A30:B30', root=root)]
        scope_b = [v['source_evidence'] for v in d['evidence_sides']]
        basis_b = 'source_row_labels_for_audit_cardinality_not_reported_embryo_N'
    elif key == ('PMC12828018', 0):
        scope_a = [d['evidence_sides'][1]['source_evidence']]
        calculations.append({'operation': 'forward_ratio_check_only', 'expression': '100 * printed_live_birth_count / printed_transferred_embryos', 'status': 'conditional_on_the_published_denominator_definition', 'new_observed_count_created': False})
        calculations.append({'operation': 'two_sided_fisher_forward_check', 'expression': 'CPI live birth [[55,53],[63,135]]; NMN birth [[46,44],[65,133]]', 'status': 'Source footnote e=0.0014 and c=0.0040 match the directly printed IVF n0=198 after rounding; different endpoints remain distinct.', 'verification_record': 'reports/merge_source_claim_verification.json', 'new_observed_count_created': False})
        calculations.append({'operation': 'explicit_conditional_denominator_check', 'expression': '180 = 10 * (198/11); 65/180, 63/180, 2/180 compared forward with printed percentages', 'status': 'Conditional equal-allocation interpretation only; no direct equal-allocation statement located. Not an observed substitute risk set and not percentage inversion.', 'verification_record': 'reports/merge_source_claim_verification.json', 'new_observed_count_created': False})
        qualifications.append('CPI p=0.0014 is for live birth; NMN p=0.0040 is for birth. The 180 interpretation is conditional, not a replacement audited denominator; D1 remains on quality hold.')
    elif key == ('PMC12848059', 0):
        src = d['source_evidence']
        a.append(xml_node(src, '/article[1]/body[1]/sec[2]/sec[2]/p[1]/table-wrap[1]/table[1]/thead[1]/tr[1]/th[3]', 'Placebo group (n = 733)'))
        srcb = d['comparison_evidence']['source_evidence']
        b = [source_node(srcb, 'excluded from the denominator when calculating fresh cycle live birth and other pregnancy-related outcomes.')]
        qualifications.append('The full footnote states six pre-transfer pregnancies per arm; no alternative denominator is constructed.')
    elif key == ('PMC13013832', 0):
        a, b = [original_node(d['value_a'])], [original_node(d['value_b'])]
    elif key == ('PMC13009206', 1):
        b = [original_node(d['comparison_evidence'])]
        scope_b = [d['comparison_evidence']['source_evidence']]
        basis_b = 'direct_table_row_integers_for_forward_gene_sums_not_printed_subtotals'
        calculations.append({'operation': 'forward_gene_scope_sum', 'expression': 'Tyr 494/1294 + Fgf10 36/70 = pooled 530/1364', 'status': 'All terms are sums of directly printed table-row integers; no rate inversion or extra cohort is introduced.', 'verification_record': 'reports/merge_source_claim_verification.json', 'new_observed_count_created': False})
        qualifications.append('The gene-specific subtotals are audit sums of Table S1 rows, not separately printed aggregate counts. Cohort-scope interpretation remains pending human review.')
    elif key == ('PMC13065755', 1):
        a = [original_node(d), source_node(d['source_evidence'], '93.94%')]
        b = [original_node(d['evidence_sides'][1])]
        scope_a = [d['evidence_sides'][3]['source_evidence'], d['evidence_sides'][6]['source_evidence']]
        scope_b = [d['evidence_sides'][2]['source_evidence'], d['evidence_sides'][5]['source_evidence']]
        basis_a = 'printed_percentages_and_probability_wording'
        basis_b = 'direct_integer_fractions_for_forward_conditioning_comparison'
        calculations.append({'operation': 'conditional_probability_direction_check', 'expression': '22/33 and (22+9)/33 compared with 22/24 and (22+9)/(24+14)', 'status': 'Forward arithmetic from direct printed integers; P(score|pregnancy) differs from P(pregnancy|score).', 'verification_record': 'reports/merge_source_claim_verification.json', 'new_observed_count_created': False})
        qualifications.append('Table S10 printed 8.69% is retained; 6/69 rounds to 8.70%. The denominator-direction record is not a claim that every printed percentage matches exactly or that human adjudication is complete.')
    elif key == ('PMC13168238', 0):
        srcb = d['comparison_evidence']['source_evidence']
        b = [xml_node(srcb, '/article/body/sec[2]/sec[1]/p[1]', 'Of these women, 318 who met the inclusion criteria were provided informed consent.')]
        scope_b = [d['comparison_evidence']['source_evidence'], d['evidence_sides'][2]['source_evidence']]
        qualifications.append('The supplementary source prints 321; Results directly prints 318; the separate PPS figure directly prints 303. These are preserved as different stated scopes.')
    elif key == ('PMC13168238', 1):
        a = [source_node(d['source_evidence'], '34.3')]
        b = [source_node(d['source_evidence'], '13/35')]
        basis_a = 'printed_percentage'
        basis_b = 'direct_fraction_components_for_audit_forward_ratio'
        calculations.append({'operation': 'forward_ratio_check_only', 'expression': '100 * 13 / 35 compared with the printed 34.3', 'status': 'audit_calculation_not_an_additional_observation', 'new_observed_count_created': False})
        qualifications.append('The archived value_b mentions 12/35 as a hypothetical alternative; that numerator is not adopted as an observed count in this workbench.')
    elif key == ('PMC13650144', 0):
        b = [original_node(d['evidence_sides'][1])]
    elif key == ('PMC13680382', 0):
        src = d['source_evidence']
        a = [xlsx_node(src, 'Sup. Fig 4B', 'K16', root=root)]
        b = [xlsx_node(src, 'Sup. Fig 4B', v, root=root) for v in ('E13', 'E15', 'E16')]
        scope_a = [scope(src, cell_range='I13:L16')]
        scope_b = [scope(src, cell_range='B13:F16')]
        basis_a = 'printed_percentage'
        basis_b = 'direct_source_components_for_conditional_audit_sum_and_ratio'
        calculations.append({'operation': 'forward_ratio_check_only', 'expression': '100 * E16 / (E13 + E15 + E16)', 'status': 'conditional_on_complete_stage_categories; E14 blank is not imputed as zero', 'new_observed_count_created': False})
        qualifications.append('The archived note includes a hypothetical 28/34; it is preserved only in original_record_json, not treated as a directly reported count or used as input.')
    elif key == ('PMC9388523', 0):
        src = d['comparison_evidence']['source_evidence']
        b = [source_node(src, 'seven subjects did not report any reproductive disorders'), source_node(src, 'another six subjects reported failure of repeated embryo implantation.')]
        scope_a = [d['evidence_sides'][4]['source_evidence']]
        scope_b = [d['evidence_sides'][3]['source_evidence']]
    elif key == ('PMC9636173', 0):
        src = d['source_evidence']
        a = [xlsx_node(src, 'S Fig. 2c-e', 'A51:F51', root=root)]
        b = [xlsx_node(src, 'S Fig. 2c-e', 'A49:F49', root=root), xlsx_node(src, 'S Fig. 2c-e', 'A50:F50', root=root)]
        scope_b = [scope(src, cell_range='A48:F51')]
        basis_b = 'direct_replicate_components_for_audit_sum_not_reported_aggregate'
        calculations.append({'operation': 'addition_check', 'expression': 'B49+B50 versus B51; F49+F50 versus F51', 'status': 'conditional_on_complete_list_of_replicates', 'new_observed_count_created': False})
    elif key == ('PMC9636173', 1):
        src = d['source_evidence']
        a = [xlsx_node(src, 'Fig5.d', 'A32:G32', root=root)]
        b = [xlsx_node(src, 'Fig5.d', 'A21:G21', root=root), xlsx_node(src, 'Fig5.d', 'A31:G31', root=root)]
        scope_a = [scope(src, cell_range='B32:G32')]
        scope_b = [scope(src, cell_range='A21:G31')]
        basis_b = 'direct_replicate_components_for_audit_sum_not_reported_aggregate'
        calculations.append({'operation': 'published_formula_scope_check', 'expression': 'B32=SUM(B21:B31); C32:G32 each SUM(column21:column25)', 'status': 'literal_published_formulas_with_different_ranges; no_replacement_total_written', 'new_observed_count_created': False})
        qualifications.append('Legacy statement qualification: Rep9 and Rep10 match Rep1 and Rep2 across B:G. Rep11 matches Rep3 only in C:G; B23=46 and B31=40. Therefore whole-row duplication is not asserted for Rep11.')
    elif key == ('PMC9643329', 0):
        a = [original_node(d['comparison_evidence'])]
        b = [original_node(d['evidence_sides'][0]), original_node(d['evidence_sides'][1])]
        scope_b = [scope(d['source_evidence'], sheet='Figure 6E', cell_range='A4:D83'), scope(d['source_evidence'], sheet='Figure 6B', cell_range='B40:F41')]
        basis_b = 'source_classification_rows_for_audit_cardinality_not_reported_N'
        qualifications.append('The archived 73 is an audit tally of non-N/A rows, not a directly printed sample size. The nuclear-diameter cells for Embryo 19 remain null, not zero.')
    elif key == ('PMC9755531', 0):
        a = [original_node(d['comparison_evidence'])]
        src = d['source_evidence']
        b = [xlsx_node(src, 'Fig. 5', 'E8', root=root), xlsx_node(src, 'Fig. 5', 'E9', root=root), xlsx_node(src, 'Fig.7', 'B9', root=root)]
        scope_a = [d['evidence_sides'][2]['source_evidence'], d['evidence_sides'][3]['source_evidence']]
        scope_b = [d['evidence_sides'][0]['source_evidence'], d['evidence_sides'][1]['source_evidence']]
        qualifications.append('A smaller oocyte denominator does not itself contradict an earlier follicle denominator; unit and attrition mapping must be checked.')
    elif key == ('PMC9755531', 1):
        src = d['source_evidence']
        a = [xlsx_node(src, 'Fig.7', 'E7', root=root)]
        b = [xlsx_node(src, 'Fig.7 statistics', 'B13', root=root), xlsx_node(src, 'Fig.7 statistics', 'B15', root=root)]
    if not b:
        raise ValueError('Unresolved side must be explicitly recovered or marked unavailable: ' + str(key))
    for side in (a, b):
        if sum(len(x['verbatim_anchor'].split()) for x in side) > 25:
            raise ValueError('More than 25 quoted words on one side: ' + str(key))
        if not all(x['verbatim_anchor'] for x in side):
            raise ValueError('Blank source quote: ' + str(key))
    return {'a': a, 'b': b, 'scope_a': scope_a, 'scope_b': scope_b,
            'basis_a': basis_a, 'basis_b': basis_b, 'qualifications': qualifications,
            'calculations': calculations}


def prohibit_human_overwrite(path):
    if not path.exists():
        return
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            if any(row.get(key, '').strip() for key in HUMAN_COLUMNS):
                raise ValueError('Refusing to overwrite human adjudication fields; use a new output directory.')


def known_hashes(root):
    known = {r['path']: r['sha256'] for r in json.loads((root / 'provenance/frozen_source_objects.json').read_text())}
    with (root / 'supplemental_fetch_manifest.csv').open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            path, sha = row['relative_path'], row['sha256']
            if path in known and known[path] != sha:
                raise ValueError('Conflicting provenance hash: ' + path)
            known[path] = sha
    return known


def enrich_source(source, root, reader, hashes, cache):
    path = source['source_path']
    if path not in cache:
        actual = digest(root / path)
        if hashes.get(path) != actual:
            raise ValueError('Source hash absent or mismatched: ' + path)
        cache[path] = actual
    out = dict(source, source_location=source_location(source), sha256=cache[path])
    # Cell snapshots preserve nulls and formula strings; they are source content,
    # not inferred observational counts or extracted embryo cohort totals.
    if source['format'] == 'xlsx':
        from openpyxl.utils.cell import range_boundaries
        left, top, right, bottom = range_boundaries(source['cell_range'])
        sheet = reader.workbook(path)[source['sheet']]
        formula_sheet = reader.workbook(path, True)[source['sheet']]
        primary_cells = _load_xlsx_cached(root / path)[source['sheet']]
        primary_formulas = _XLSX_FORMULAS[(root / path).resolve()][source['sheet']]
        cells = []
        for row in sheet.iter_rows(min_row=top, max_row=bottom, min_col=left, max_col=right):
            for cell in row:
                value = cell.value
                formula = formula_sheet[cell.coordinate].value
                primary_value = primary_cells.get((cell.row, cell.column), (None, False))[0]
                if primary_value != value:
                    raise ValueError('Independent cell snapshot differs: ' + source_location(source) + ' ' + cell.coordinate)
                rec = {'cell': cell.coordinate, 'value': value}
                if isinstance(formula, str) and formula.startswith('='):
                    if primary_formulas.get((cell.row, cell.column)) != formula:
                        raise ValueError('Independent published formula differs: ' + source_location(source) + ' ' + cell.coordinate)
                    rec['published_formula'] = formula
                cells.append(rec)
        out['source_cell_snapshot'] = cells
        out['source_cell_snapshot_independent_replay'] = 'passed'
    return out


def replay_quote(node, root, reader):
    evidence, quote = node['source_evidence'], node['verbatim_anchor']
    primary = norm(quote) in norm(source_excerpt(evidence, root))
    if evidence['format'] == 'xlsx' and not primary:
        primary = norm(quote) in norm(source_excerpt(evidence, root, formula_view=True))
    secondary = reader.anchor(node)
    if not (primary and secondary):
        raise ValueError('Quote replay failed: ' + source_location(evidence) + ' ' + repr(quote))
    return {'primary_reader': primary, 'independent_second_reader': secondary}


def build(root, output_dir=None):
    root = Path(root).resolve()
    out = Path(output_dir) if output_dir else root / 'adjudication'
    prohibit_human_overwrite(out / 'adjudication_workbench.csv')
    schema = root / 'audit_tools/audit_schema.json'
    if digest(schema) != SCHEMA_SHA:
        raise ValueError('Frozen audit Schema hash mismatch')
    from verify_merge_source_claims import verify as verify_merge_claims
    merge_verification = verify_merge_claims(root)
    (root / 'reports/merge_source_claim_verification.json').write_text(json.dumps(merge_verification, ensure_ascii=False, indent=2)+'\n')
    paths = sorted((root / 'audits').glob('*.audit.json'))
    if len(paths) != 53:
        raise ValueError('The workbench requires exactly 53 formal audits')
    before = {p.relative_to(root).as_posix(): digest(p) for p in paths}
    baseline = json.loads((root / 'Data/M7_input_fingerprints_round2.json').read_text())['audits']
    old_ids = set()
    for row in baseline:
        if before[row['path']] != row['sha256']:
            raise ValueError('Accepted Round 2 audit changed: ' + row['path'])
        old_ids.add(row['pmcid'])
    if len(old_ids) != 44:
        raise ValueError('Expected 44 accepted baseline audits')
    source_hashes, source_cache = known_hashes(root), {}
    reader = SecondReader(root)
    records, quote_checks, original_record_count = [], 0, 0
    used = set()
    for path in paths:
        rel = path.relative_to(root).as_posix()
        audit = json.loads(path.read_text())
        metadata = audit['metadata']
        pmcid = metadata['pmcid']
        discrepancies = audit['operator_inputs']['operator_C_batch_and_reconciliation']['source_discrepancies']
        for index, record in enumerate(discrepancies):
            key = (pmcid, index)
            if key not in SUGGESTIONS:
                raise ValueError('New record needs source-reviewed suggestion: ' + str(key))
            used.add(key)
            category, reason, action = SUGGESTIONS[key]
            selected = select_sides(pmcid, index, record, root)
            sides = {}
            for side in ('a', 'b'):
                blocks = []
                for node in selected[side]:
                    checks = replay_quote(node, root, reader)
                    quote_checks += 1
                    blocks.append(dict(node, source_location=source_location(node['source_evidence']),
                                       source_sha256=enrich_source(node['source_evidence'], root, reader, source_hashes, source_cache)['sha256'],
                                       replay=checks))
                scopes = [enrich_source(src, root, reader, source_hashes, source_cache) for src in selected['scope_' + side]]
                sides[side] = {'quote_blocks': blocks, 'scope_evidence': scopes, 'value_basis': selected['basis_' + side]}
            original = canonical(record)
            row = {
                'record_id': pmcid + ':C:' + str(index + 1).zfill(2),
                'PMCID': pmcid, 'DOI': metadata.get('doi', ''), 'title': metadata['title'],
                'journal': metadata['journal'], 'Tier': metadata.get('journal_tier', ''),
                'sampling_species': metadata.get('frozen_sampling_species', metadata.get('species', '')),
                'evidence_channel': metadata['evidence_channel'],
                'in_original_methodology_paper': metadata['in_original_methodology_paper'],
                'record_origin': 'accepted_round2_record' if pmcid in old_ids else 'round3_record',
                'original_audit_path': rel, 'original_json_pointer': POINTER + str(index),
                'original_audit_sha256': before[rel],
                'original_record_sha256': hashlib.sha256(original.encode()).hexdigest(),
                'original_discrepancy_type': record['discrepancy_type'], 'metric': record['metric'],
                'unit': record.get('unit', 'not_explicitly_recorded'),
                'original_status': record.get('status', 'not_explicitly_recorded'),
                'original_values': {k: v for k, v in record.items() if k.startswith('value_') or k.endswith('_value')},
                'original_record': record,
                'side_a': sides['a'], 'side_b': sides['b'],
                'evidence_completeness': 'both_sides_replayed',
                'source_recovery_method': 'read_only_source_selection_and_scope_review',
                'ai_preliminary_category': CATEGORIES[category],
                'ai_preliminary_reason_zh': reason, 'human_review_action_zh': action,
                'workbench_qualifications': selected['qualifications'],
                'audit_calculations': selected['calculations'],
                'adjudication_status': 'unresolved_pending_human_review',
                'eligible_for_adjudicated_error_prevalence': False,
                'human_final_verdict': '', 'human_reviewer_id': '', 'signed_date': '',
            }
            records.append(row)
            original_record_count += 1
    if used != set(SUGGESTIONS):
        raise ValueError('Source-reviewed suggestion map contains missing records')
    if before != {p.relative_to(root).as_posix(): digest(p) for p in paths} or digest(schema) != SCHEMA_SHA:
        raise ValueError('Protected audit or Schema mutated during read-only construction')
    old_count = sum(r['record_origin'] == 'accepted_round2_record' for r in records)
    if old_count != 25 or len(records) != 33:
        raise ValueError('Accepted unresolved-record accounting is not 25 + 8 = 33')
    type_counts = dict(Counter(r['original_discrepancy_type'] for r in records))
    if type_counts != {'internal_reporting': 26, 'source_vs_text': 7} or len(set(r['PMCID'] for r in records)) != 24:
        raise ValueError('Final-merge unresolved-record type or paper accounting differs from the authorized 33/24 inventory')
    shiba = json.loads((root / 'audits/PMC11718296.audit.json').read_text())
    if shiba['operator_inputs']['operator_C_batch_and_reconciliation']['source_discrepancies']:
        raise ValueError('Adjudicated Shibasaki source discrepancy must remain absent')
    classifications = dict(sorted(Counter(r['ai_preliminary_category'] for r in records).items()))
    legacy = [dict(record_id=r['record_id'], qualification=q) for r in records for q in r['workbench_qualifications'] if q.startswith('Legacy statement qualification:')]
    report = {
        'status': 'passed', 'scope': 'unresolved record inventory and source replay; not human adjudication',
        'formal_audits_scanned': len(paths), 'total_records': len(records), 'records_old_round2': old_count,
        'records_new_round3': len(records)-old_count,
        'paper_count_with_registered_records': len(set(r['PMCID'] for r in records)),
        'by_discrepancy_type': type_counts,
        'category_counts_preliminary_not_error_rates': classifications,
        'old_25_records_preserved': True, 'old_44_audit_files_byte_identical': True,
        'all_53_audit_files_unchanged_during_build': True, 'schema_sha256': digest(schema),
        'shibasaki_discrepancy_count': 0, 'human_fields_all_blank': True,
        'completed_human_verdicts': 0, 'both_sides_replayed_records': len(records),
        'quote_blocks_primary_and_secondary_passed': quote_checks, 'quote_replay_failures': 0,
        'max_quoted_words_per_side': max(sum(len(b['verbatim_anchor'].split()) for b in r['side_'+s]['quote_blocks']) for r in records for s in ('a','b')),
        'source_files_hash_verified': len(source_cache), 'source_hash_failures': 0,
        'source_cell_snapshot_checks_both_readers': sum(len(s.get('source_cell_snapshot',[])) for r in records for side in ('a','b') for s in r['side_'+side]['scope_evidence']),
        'missing_evidence_sides': 0, 'inferred_integer_counts_created': 0,
        'calculation_component_records': [r['record_id'] for r in records if r['audit_calculations']],
        'row_cardinality_not_reported_N_records': [r['record_id'] for r in records if 'cardinality' in r['side_b']['value_basis']],
        'legacy_statement_qualification': legacy,
        'adjudicated_error_prevalence': None,
        'adjudicated_error_prevalence_note': 'Not calculated: all human final verdict fields remain blank.',
        'verified_source_hashes': dict(sorted(source_cache.items())),
        'record_mapping': [{'record_id': r['record_id'], 'original_audit_path': r['original_audit_path'], 'original_json_pointer': r['original_json_pointer'], 'original_record_sha256': r['original_record_sha256']} for r in records],
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / 'adjudication_workbench.json').write_text(json.dumps({'scope_note': report['scope'], 'records': records}, ensure_ascii=False, indent=2)+'\n')
    csv_rows = []
    for r in records:
        flat = {k:v for k,v in r.items() if k not in ('original_values','original_record','side_a','side_b','workbench_qualifications','audit_calculations')}
        flat['original_values_json'] = canonical(r['original_values'])
        flat['original_record_json'] = canonical(r['original_record'])
        for side in ('a','b'):
            s=r['side_'+side]
            flat['side_'+side+'_verbatim_anchor'] = s['quote_blocks'][0]['verbatim_anchor']
            flat['side_'+side+'_source_location'] = ' ; '.join(b['source_location'] for b in s['quote_blocks'])
            flat['side_'+side+'_value_basis'] = s['value_basis']
            flat['side_'+side+'_evidence_json'] = canonical(s)
        flat['audit_calculations_json'] = canonical(r['audit_calculations'])
        flat['workbench_qualifications_json'] = canonical(r['workbench_qualifications'])
        csv_rows.append(flat)
    with (out / 'adjudication_workbench.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(csv_rows[0]));writer.writeheader();writer.writerows(csv_rows)
    (out / 'ADJUDICATION_GUIDE_ZH.md').write_text(make_guide(report, records), encoding='utf-8')
    (root / 'reports').mkdir(exist_ok=True)
    (root / 'reports/adjudication_workbench_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    return report


def make_guide(report, records):
    category_rows = '\n'.join('| '+k+' | '+str(v)+' |' for k,v in report['category_counts_preliminary_not_error_rates'].items())
    triage_rows = '\n'.join('| '+r['record_id']+' | '+r['ai_preliminary_category']+' | '+r['human_review_action_zh'].replace('|','／')+' |' for r in records)
    return f'''# 源表与内部报告差异人工终审工作台

## 状态与适用范围

本工作台从 {report['formal_audits_scanned']} 份正式审计逐条读取 `source_discrepancies`，保留已签收第 2 轮的 {report['records_old_round2']} 条记录，并纳入第 3 轮的 {report['records_new_round3']} 条记录，共 {report['total_records']} 条，涉及 {report['paper_count_with_registered_records']} 篇论文。PMC11718296 的分歧数保持为 0。这里统计的是待复核记录，既不是独立错误事件数，也不是已裁定错误的论文数或流行率。

所有 `human_final_verdict`、`human_reviewer_id` 与 `signed_date` 均为空。四类建议由 AI 根据双边原文与分析范围提出，仅用于分流人工复核；不代表作者已确认、已联系原作者或已做独立双盲裁定。

## 文件与证据读取

`adjudication_workbench.csv` 为签字工作表，`adjudication_workbench.json` 为保留完整结构的同源副本。每条记录保存当前正式审计相对路径、JSON Pointer、审计哈希、原记录规范化哈希、字段值和完整记录；工作台构建过程中 53 份审计均未改动。本轮合并仅对 3 份第 3 轮审计作经授权的 `source_discrepancies` 增补，指针差异见 `reports/merge_audit_patch_verification.json`；已签收第 2 轮 44 份审计保持字节不变。`reports/adjudication_workbench_validation.json` 是离线验证回执。

每侧 `verbatim_anchor` 加其他 `quote_blocks` 的引用总量不超过 25 个英文空白分词。每一短引均用 ElementTree/原生 OOXML 与 lxml/openpyxl 两套独立读取器回放。源表范围通过 `scope_evidence` 记录；其 `source_cell_snapshot` 保留空格为 null、保留原公式，不把工作表行数或空值转换为观察人数。哈希以冻结源件或独立补抓清单为准。CSV 中所有路径均相对于发布包根目录。

`direct_source_literal` 指原文直接印出的数值或定义。`direct_source_components_for_audit_sum`、`audit_calculations` 等字段指前向算术检查的原始组成项，不能当作作者报告的新 N。`source_row_labels_for_audit_cardinality_not_reported_embryo_N` 和 `source_classification_rows_for_audit_cardinality_not_reported_N` 特别标记行数统计与论文直接样本量的区别。计算只用于比较已印出的组成项，不从百分比反推整数。

## 四级建议分类

| AI 初步分类 | 待复核记录数 |
|---|---:|
{category_rows}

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
{triage_rows}

## 离线重建

```bash
python scripts/build_adjudication_workbench.py --root .
```

该命令仅读取正式审计和原始源件，重建新的工作台文件。需要网络的补抓不在该脚本内；源件不存在或哈希不符、短引不能由两读取器回放、旧 44 份审计变化时立即报错，不能生成通过回执。
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, default=SCRIPT_ROOT)
    ap.add_argument('--output-dir', type=Path)
    args=ap.parse_args()
    report=build(args.root,args.output_dir)
    print(json.dumps({k:report[k] for k in ('status','total_records','records_old_round2','records_new_round3','both_sides_replayed_records','human_fields_all_blank','source_files_hash_verified')},ensure_ascii=False))


if __name__ == '__main__':
    main()
