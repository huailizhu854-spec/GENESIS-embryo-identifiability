#!/usr/bin/env python3
"""Build a source-only 12-paper independent human coding package.

Selection is deterministic from the 51 external audits, stratified by frozen
Tier x sampling species x evidence channel. AI classifications are never copied
into coder-facing files. The private design log is outside the blind folder.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import random

from compute_inter_rater_agreement import item_definitions, compute_agreement, load_coder_csv

SEED=20261126
SAMPLE_SIZE=12
MANIFEST_FIELDS=('pmcid','doi','journal','source_xml_paths','source_xlsx_paths')
FORM_FIELDS=('pmcid','doi','item_id','item_name','coding_domain','status',
             'source_location','verbatim_anchor','note','coder_id','signed_date')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def constrained_hamilton(counts,total):
    """Hamilton quotas with a one-paper minimum per nonempty stratum and capacity."""
    counts={k:v for k,v in counts.items() if v>0}
    if len(counts)>total or sum(counts.values())<total:
        raise ValueError('Sample size cannot satisfy stratum minima/capacities')
    pop=sum(counts.values());q={k:Fraction(total*v,pop) for k,v in counts.items()}
    alloc={k:min(v,max(1,q[k].numerator//q[k].denominator)) for k,v in counts.items()}
    while sum(alloc.values())<total:
        eligible=[k for k in counts if alloc[k]<counts[k]]
        key=sorted(eligible,key=lambda k:(-(q[k]-alloc[k]),k))[0]
        alloc[key]+=1
    while sum(alloc.values())>total:
        eligible=[k for k in counts if alloc[k]>1]
        key=sorted(eligible,key=lambda k:(-(alloc[k]-q[k]),k))[0]
        alloc[key]-=1
    return alloc,q


def choose_sample(rows,*,seed=SEED,total=SAMPLE_SIZE):
    strata=defaultdict(list)
    for row in rows:
        key=(row['journal_tier'],row['sampling_species'],row['evidence_channel'])
        strata[key].append(row['pmcid'])
    counts={k:len(v) for k,v in strata.items()};alloc,quota=constrained_hamilton(counts,total)
    rng=random.Random(seed);selected=[];details=[]
    for key in sorted(strata):
        population=sorted(strata[key])
        chosen=sorted(rng.sample(population,alloc[key]));selected.extend(chosen)
        details.append({'journal_tier':key[0],'sampling_species':key[1],'evidence_channel':key[2],
            'population_n':len(population),'ideal_quota_rational':str(quota[key]),'allocated_n':alloc[key],
            'conditional_inclusion_probability_rational':str(Fraction(alloc[key],len(population))),
            'population_pmcids':population,'selected_pmcids':chosen})
    return sorted(selected),details


def write_csv(path,fields,rows):
    with path.open('w',encoding='utf-8',newline='')as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)


README='''# GENESIS 独立人类编码包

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
'''

GUIDE='''# Independent Coding Guide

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
'''


def build(root):
    with (root/'Data/M1_candidate_registry_53.csv').open(encoding='utf-8-sig',newline='')as f:
        registry=list(csv.DictReader(f))
    if len(registry)!=53 or {r['formal_audit_status']for r in registry}!={'completed'}:
        raise ValueError('Completed53-paper registry required')
    audits={r['pmcid']:json.loads((root/'audits'/(r['pmcid']+'.audit.json')).read_text())for r in registry}
    external=[r for r in registry if audits[r['pmcid']]['metadata']['in_original_methodology_paper'] is False]
    if len(external)!=51:raise ValueError('Exactly51 external papers required')
    selected,strata=choose_sample(external)
    selected2,strata2=choose_sample(external)
    assert selected==selected2 and strata==strata2
    dest=root/'human_blind_coding';dest.mkdir(exist_ok=True)
    manifest=[]
    for pid in selected:
        md=audits[pid]['metadata'];sources=md['source_files']
        xml=sorted({x['path']for x in sources if x['path'].endswith('.xml')})
        xlsx=sorted({x['path']for x in sources if x['path'].endswith('.xlsx')})
        if not xml:raise ValueError('No source XML for selected paper: '+pid)
        if not all((root/p).is_file() for p in xml+xlsx):raise ValueError('Missing blind-source object: '+pid)
        manifest.append({'pmcid':pid,'doi':md.get('doi',audits[pid]['paper_id']),'journal':md['journal'],
                         'source_xml_paths':json.dumps(xml,separators=(',',':')),
                         'source_xlsx_paths':json.dumps(xlsx,separators=(',',':'))})
    write_csv(dest/'blind_sample_manifest.csv',MANIFEST_FIELDS,manifest)
    forms=[]
    for row in manifest:
        for item in item_definitions():
            forms.append({'pmcid':row['pmcid'],'doi':row['doi'],'item_id':item['item_id'],
                'item_name':item['item_name'],'coding_domain':item['coding_domain'],
                **{k:''for k in ('status','source_location','verbatim_anchor','note','coder_id','signed_date')}})
    for coder in ['A','B']:write_csv(dest/f'coder_{coder}_blank_template.csv',FORM_FIELDS,forms)
    (dest/'README_ZH.md').write_text(README,encoding='utf-8')
    (dest/'CODING_GUIDE_ZH.md').write_text(GUIDE,encoding='utf-8')
    design={'scope':'Nonblind coordinator provenance; do not give this file to coders before independent forms are locked.',
        'seed':SEED,'population_external_n':len(external),'sample_n':len(selected),
        'fraction_rational':str(Fraction(len(selected),len(external))),
        'stratification_fields':['journal_tier','sampling_species','evidence_channel'],
        'allocation_algorithm':'Constrained Hamilton: quota n*N_h/N; start max(1,floor(quota)) capped at N_h; fill largest quota-minus-allocation deficits or remove largest allocation-minus-quota excess above1; ties lexicographic stratum order.',
        'selection_algorithm':'Python random.Random(seed); sorted stratum tuples; random.sample from sorted PMCID lists within strata; no status/outcome/discrepancy-informed selection.',
        'population_includes_applicability_negative_cases':True,
        'population_scope_note':'All51 external formal audits, including any paper whose operators are inapplicable; this reliability sample is not narrowed to the50 effective-applicability subset.',
        'strata':strata,'selected_pmcids':selected,
        'input_registry_sha256':sha(root/'Data/M1_candidate_registry_53.csv'),
        'selected_audit_metadata_sources':[{'pmcid':p,'path':'audits/'+p+'.audit.json','sha256':sha(root/'audits'/(p+'.audit.json'))}for p in selected],
        'human_independent_coding_completed':False,'human_adjudication_completed':False}
    (root/'provenance/human_blind_sample_design.json').write_text(json.dumps(design,ensure_ascii=False,indent=2)+'\n')
    ca,da=load_coder_csv(dest/'coder_A_blank_template.csv');cb,db=load_coder_csv(dest/'coder_B_blank_template.csv')
    blank=compute_agreement(ca,cb,seed=SEED,bootstrap_reps=4000)
    (root/'reports/blank_inter_rater_check.json').write_text(json.dumps(blank,ensure_ascii=False,indent=2)+'\n')
    checks={
      'exact_external_population_51':len(external)==51,
      'exact_sample_12_unique':len(selected)==len(set(selected))==12,
      'every_nonempty_stratum_represented':all(x['allocated_n']>=1 for x in strata),
      'deterministic_selection_repeated_equal':selected==selected2 and strata==strata2,
      'manifest_only_allowed_fields':all(set(x)==set(MANIFEST_FIELDS)for x in manifest),
      'no_internal_AI_codes_or_outcomes_in_manifest':not any(token in (dest/'blind_sample_manifest.csv').read_text() for token in
          ['primary_claim_direction','source_discrepancies','count_evidence','operator_inputs','eligible_for_positive_claim_collapse','reconciliation_records','audit_batch']),
      'all_blank_form_statuses':all(v==''for v in ca.values())and all(v==''for v in cb.values()),
      'all_evidence_notes_reviewer_and_signoff_fields_blank':all(all(row[k]==''for k in ['source_location','verbatim_anchor','note','coder_id','signed_date'])for row in forms),
      'templates_same_unfilled_content':sha(dest/'coder_A_blank_template.csv')==sha(dest/'coder_B_blank_template.csv'),
      'templates_228_rows_each':len(forms)==12*19,
      'real_blank_data_have_no_coefficients':all(all(x['point_estimates'][m]is None for m in ['agreement','cohen_kappa','gwet_ac1'])for x in blank['items']),
      'actual_human_codes_not_received':blank['analysis_status']=='awaiting_human_coding_no_complete_pairs',
      'no_audit_or_analysis_outputs_in_blind_folder':{p.name for p in dest.iterdir() if p.is_file()}==
          {'blind_sample_manifest.csv','coder_A_blank_template.csv','coder_B_blank_template.csv','README_ZH.md','CODING_GUIDE_ZH.md'}}
    report={'passed':all(checks.values()),'checks':checks,'sample_n':len(selected),'external_population_n':len(external),
        'checklist_items':12,'operator_applicability_items':4,'D1_eligibility_items':1,'additional_C_submode_items':2,
        'template_rows_per_coder':len(forms),'human_coding_completed':False,
        'no_actual_kappa_or_AC1_reported':True,
        'scope':'Only input/package structure and blank-data behavior validated; genuine human independence and completed-code reliability remain pending.',
        'files':[{'path':p.relative_to(root).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}for p in sorted(dest.iterdir()) if p.is_file()]}
    (root/'reports/blind_coding_package_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    if not report['passed']:raise ValueError('Blind coding package check failed')
    return report


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=ap.parse_args();report=build(args.root.resolve())
    print(json.dumps({'passed':report['passed'],'sample_n':report['sample_n'],'template_rows_per_coder':report['template_rows_per_coder']}))


if __name__=='__main__':main()
