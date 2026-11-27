#!/usr/bin/env python3
"""Evaluate the frozen external-corpus expansion condition without modifying audits.

Applicability with missing inputs is not nonapplicability. C uses its submodes,
never the inherited top-level tag. A second, explicitly stricter execution
count is descriptive and does not silently replace the frozen trigger.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path

OPS={'A':'operator_A_unpaired_margins','B':'operator_B_unlinked_failures',
     'C':'operator_C_batch_and_reconciliation','D':'operator_D_selection_and_missing_phenotype'}
PERFORMED_SOURCE={'ready','performed_with_discrepancies','performed_with_unresolved_discrepancies',
 'internal_reporting_review_performed','ready_internal_text_table_only','performed_within_cached_jats'}


def evaluate(root):
    paths=sorted((root/'audits').glob('*.audit.json'))
    if len(paths)!=53:raise ValueError('Exact 53-audit corpus required')
    out=[]
    for path in paths:
        doc=json.loads(path.read_text());meta=doc['metadata'];ops=doc['operator_inputs'];c=ops[OPS['C']]
        cs=c.get('submode_status',{})
        source=cs.get('source_reconciliation',c.get('source_reconciliation_status'))
        source_pointer=('/operator_inputs/'+OPS['C']+('/submode_status/source_reconciliation' if 'source_reconciliation'in cs else '/source_reconciliation_status'))
        if source is None:raise ValueError('Explicit source-reconciliation status absent: '+meta['pmcid'])
        if 'batch_decomposition'in cs:
            batch=cs['batch_decomposition'];batch_pointer='/operator_inputs/'+OPS['C']+'/submode_status/batch_decomposition'
        elif 'period_grade_kitagawa'in cs:
            batch=cs['period_grade_kitagawa'];batch_pointer='/operator_inputs/'+OPS['C']+'/submode_status/period_grade_kitagawa'
        elif 'within_center_and_composition_decomposition'in cs:
            batch=cs['within_center_and_composition_decomposition'];batch_pointer='/operator_inputs/'+OPS['C']+'/submode_status/within_center_and_composition_decomposition'
        else:
            # Original pilot C explicitly lists missing batch inputs in its reason
            # and missing_inputs; this exact legacy record has no submode key.
            if meta['pmcid']!='PMC11881891' or not c.get('missing_inputs'):
                raise ValueError('Unmapped C batch state: '+meta['pmcid'])
            batch='applicable_missing_inputs';batch_pointer='/operator_inputs/'+OPS['C']+'/missing_inputs'
        c_app=(source!='not_applicable' or batch!='not_applicable')
        applicability={k:(v.get('applicable') is True and v['execution_status']!='not_applicable')
                       for k,v in ops.items() if k!=OPS['C']}
        applicability[OPS['C']]=c_app
        all_inapplicable=not any(applicability.values())
        external=meta['in_original_methodology_paper'] is False
        species_target=meta['species'] in ['mouse','human']
        # A local endpoint discrepancy/quality hold does not invalidate a whole
        # paper's source-reconciliation applicability. Explicit all-inapplicable
        # target-unit cases are excluded here, not erased from the audit registry.
        effective=external and species_target and not all_inapplicable
        ready_numeric=any(ops[OPS[k]]['execution_status']=='ready' for k in ['A','B','D']) or batch=='ready'
        has_executed=source in PERFORMED_SOURCE or ready_numeric
        row={'pmcid':meta['pmcid'],'audit_path':path.relative_to(root).as_posix(),
             'audit_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'external':external,
             'sampling_species':meta.get('frozen_sampling_species',meta['species']),
             'verified_audit_species':meta['species'],'target_species':species_target,
             'C_top_level_archival_status':c['execution_status'],'C_source_reconciliation':source,
             'C_source_status_pointer':source_pointer,'C_batch_decomposition':batch,'C_batch_status_pointer':batch_pointer,
             'C_applicable_by_submodes':c_app,'all_four_operators_inapplicable':all_inapplicable,
             'effective_external_under_frozen_applicability_trigger':effective,
             'has_numerical_execution_or_performed_source_reconciliation':has_executed,
             'effective_but_inputs_insufficient_for_any_execution':effective and not has_executed,
             'decision_reason':('original_methodology_example' if not external else 'non_target_species' if not species_target else
                                'all_four_operator_designs_not_applicable_in_target_endpoint_scope' if all_inapplicable else
                                'at_least_one_operator_applicable_including_applicable_missing_inputs'),
             'C_scope_reason':c['reason']}
        for label in ['A','B','D']:
            op=ops[OPS[label]]
            row[label+'_execution_status']=op['execution_status'];row[label+'_applicable']=applicability[OPS[label]]
            row[label+'_evidence_pointer']='/operator_inputs/'+OPS[label]
        out.append(row)
    external=[r for r in out if r['external']]
    effective=[r for r in external if r['effective_external_under_frozen_applicability_trigger']]
    report={'scope':'All53 formal audits; original examples excluded only from external denominators.',
        'frozen_trigger_location':'GENESIS_v3_Frozen_Files_2026-11-25.zip :: v3_Route_Proposal.md, Section5, trigger bullet',
        'frozen_trigger_verbatim':'若因物种不符、口径缺陷或四算子均不适用导致最终有效外部审计数跌破 50 篇，再启动二期补齐。',
        'operational_definition':'External target-species audit with at least one applicable operator; applicable_missing_inputs remains applicable. C applicability is determined by explicit source_reconciliation and batch submodes; performed source reconciliation counts. Strict C top-level placeholders do not override two not_applicable submodes. Local unresolved discrepancies do not invalidate whole-paper reconciliation scope.',
        'definition_limit':'The proposal does not define a minimum numerical-execution count. The alternative execution-supported count is reported separately, not substituted as a new trigger or an expansion authorization. No paper-wide scope exclusion beyond explicit target-scope nonapplicability is manufactured.',
        'counts':{'formal_audits':len(out),'external_formal_audits':len(external),
          'original_framework_examples':len(out)-len(external),
          'external_non_target_species':sum(not x['target_species'] for x in external),
          'external_all_four_not_applicable':sum(x['all_four_operators_inapplicable'] for x in external),
          'effective_external_applicability_scope':len(effective),
          'external_with_numerical_execution_or_performed_C_source_reconciliation':sum(x['has_numerical_execution_or_performed_source_reconciliation'] for x in external),
          'effective_external_with_only_missing_input_statuses':sum(x['effective_but_inputs_insufficient_for_any_execution'] for x in effective)},
        'excluded_external_ids':[x['pmcid'] for x in external if not x['effective_external_under_frozen_applicability_trigger']],
        'effective_but_no_execution_ids':[x['pmcid'] for x in effective if x['effective_but_inputs_insufficient_for_any_execution']],
        'expansion_trigger_threshold_strict_less_than':50,
        'expansion_triggered_under_frozen_applicability_wording':len(effective)<50,
        'expansion_performed':False,'audits_rewritten':False,
        'audit_rows':out}
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args();root=args.root.resolve();r=evaluate(root)
    (root/'reports/round3_effective_external_review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    rows=r['audit_rows']
    with (root/'reports/round3_effective_external_review.csv').open('w',newline='',encoding='utf-8')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps({'counts':r['counts'],'triggered':r['expansion_triggered_under_frozen_applicability_wording'],
                      'excluded':r['excluded_external_ids'],'applicable_but_unexecuted':r['effective_but_no_execution_ids']}))


if __name__=='__main__':main()
