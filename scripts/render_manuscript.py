#!/usr/bin/env python3
"""Render the manuscript and its numerical provenance directly from verified JSON."""
from __future__ import annotations
import argparse,csv,hashlib,json,re
from fractions import Fraction
from pathlib import Path
from reference_style import format_reference, render_supplementary_catalogue, render_verified_inventory


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    ap.add_argument('--edition', default='Round3', choices=('Round2', 'Round3', 'Round4', 'Round6', 'Round7'))
    ap.add_argument('--summary-report', help='Explicit summary source; useful for a historical technical fixture')
    a=ap.parse_args();root=a.root.resolve()
    summary_source=a.summary_report or f"reports/corpus_summary_{'round3' if a.edition in ('Round4', 'Round6', 'Round7') else a.edition.lower()}.json"
    def read(p):return json.loads((root/p).read_text())
    editorial_root = root
    if a.edition == 'Round6' and (root/'round6_basis/Manuscript/manuscript_template.md').is_file():
        editorial_root = root/'round6_basis'
    elif a.edition not in ('Round6', 'Round7') and (root/'round5_basis/Manuscript/manuscript_template.md').is_file():
        editorial_root = root/'round5_basis'
    corrections = (root if a.edition in ('Round6', 'Round7') else editorial_root)/'References/display_corrections.json'
    summary=read(summary_source)
    solver=read('reports/all_audits_solver_results.json')
    history=read('reports/historical_5_cases_recalculation.json')
    bench=read('reports/operator_c_benchmark.json')
    replay=read('reports/offline_replay_all.json')
    assert replay['all_passed'] and replay['audit_count']==summary['corpus']['formal_completed_n']
    values={};ledger=[]
    NO_COMMA_KEYS={'blind_seed'}
    def put(name,value,source,location):
        if isinstance(value,int) and not isinstance(value,bool) and abs(value)>=1000 and name not in NO_COMMA_KEYS:
            value=format(value,',')
        values[name]=value
        ledger.append({'template_key':name,'rendered_value':value,'source_file':source,'source_location':location,
                       'source_sha256':hashlib.sha256((root/source).read_bytes()).hexdigest()})
    def s(name,section,key):
        put(name,summary[section][key],summary_source,f'/{section}/{key}')
    def p(name,value,location):
        put(name,value,'reports/all_audits_solver_results.json',location)
    def h(name,value,location):
        put(name,value,'reports/historical_5_cases_recalculation.json',location)
    def texfrac(value):
        q=Fraction(value)
        if q.denominator==1:return str(q.numerator)
        return ('-' if q<0 else '')+r'\frac{'+str(abs(q.numerator))+'}{'+str(q.denominator)+'}'
    for name,key in [('n_audits','formal_completed_n'),('n_candidates','candidate_n'),('n_external','external_completed_n'),('n_original','original_methodology_overlap_n'),('n_pending','pending_n')]:
        s(name,'corpus',key)
    for name,key in [('c_reconciliation','C_source_comparable_available_or_performed_n'),('c_batch_ready','C_batch_executed_n'),
                     ('d1_eligible','D1_eligible_positive_primary_claim_n'),('d1_ready','D1_executed_benchmark_n'),
                     ('d1_pairs','D1_two_integer_pairs_available_n'),('d1_pairs_withheld','D1_integer_pairs_withheld_for_incomplete_benchmark_n'),
                     ('d1_positive_descriptive','D1_strictly_positive_descriptive_contrast_n')]:
        s(name,'operators',key)
    for label,key in [('a_ready','A'),('b_ready','B'),('d2_ready','D2')]:
        put(label,summary['operators']['numerically_executed_counts'][key],summary_source,'/operators/numerically_executed_counts/'+key)
    for name,path in {
        'supp_candidates':['candidate_channels','supplement_xlsx_csv'],'body_candidates':['candidate_channels','body_jats_table_wrap'],
        'completed_body':['completed_channels','body_jats_table_wrap'],'completed_supp':['completed_channels','supplement_xlsx_csv'],
        'audited_human':['completed_species','human'],'audited_mouse':['completed_species','mouse'],
        'tier1_audited':['completed_tiers','Tier 1'],'tier2_audited':['completed_tiers','Tier 2'],
    }.items():
        put(name,summary['corpus'][path[0]][path[1]],summary_source,'/corpus/'+'/'.join(path))
    phase=next(x for x in summary['phase_details'] if x['phase']=='round2_supplement_9')
    for name,val,key in [('round2_n',phase['n_completed'],'n_completed'),('round2_human',phase['species']['human'],'species/human'),
                         ('round2_mouse',phase['species']['mouse'],'species/mouse'),('round2_mappings',phase['source_linked_integer_mappings'],'source_linked_integer_mappings')]:
        put(name,val,summary_source,'/phase_details/2/'+key)
    if a.edition in ('Round3','Round4','Round6','Round7'):
        s('c_batch_confirmed','operators','C_batch_confirmed_complete_table_n')
        s('c_batch_conditional','operators','C_batch_conditional_quality_hold_n')
        merge_source='reports/merge_source_claim_verification.json'
        merge_verified=read(merge_source)
        if merge_verified.get('status') not in ('passed','verified'):
            raise ValueError('Merged source claims have not passed verification')
        for section in ('direct_values','arithmetic_values'):
            for key,value in merge_verified[section].items():
                put('merge_'+key,value,merge_source,'/'+section+'/'+key)
        split_source='audits/PMC13065755.audit.json'
        split=read(split_source)['operator_inputs']['operator_C_batch_and_reconciliation']['source_discrepancies'][0]
        for key,side,field in (
            ('training_methods_pregnant','value_a','clinical_pregnancy'),
            ('training_methods_nonpregnant','value_a','nonpregnancy'),
            ('training_source_pregnant','value_b','clinical_pregnancy'),
            ('training_source_nonpregnant','value_b','nonpregnancy'),
        ):
            put('merge_'+key,split[side][field],split_source,
                '/operator_inputs/operator_C_batch_and_reconciliation/source_discrepancies/0/'+side+'/'+field)
        phase3=next(x for x in summary['phase_details'] if x['phase']=='round3_supplement_9')
        for name,val,loc in [('round3_n',phase3['n_completed'],'n_completed'),('round3_human',phase3['species']['human'],'species/human'),('round3_mouse',phase3['species']['mouse'],'species/mouse')]:
            put(name,val,summary_source,'/phase_details/3/'+loc)
        for name,key in [('n_effective','effective_external_applicability_scope'),('n_execution_supported','external_with_numerical_execution_or_performed_C_source_reconciliation')]:
            put(name,summary['effective_external_scope']['counts'][key],summary_source,'/effective_external_scope/counts/'+key)
        put('expansion_threshold',summary['effective_external_scope']['expansion_trigger_threshold_strict_less_than'],summary_source,'/effective_external_scope/expansion_trigger_threshold_strict_less_than')
        s('d1_protocol_eligible','operators','D1_protocol_positive_claim_n')
        available=summary['B_D2_contract_availability']
        for name,key in [('b_external_missing','applicable_missing_inputs'),('b_external_na','not_applicable')]:
            put(name,available['B_status_counts'][key],summary_source,'/B_D2_contract_availability/B_status_counts/'+key)
        for name,key in [('d2_S_fields','S_pos'),('d2_F_fields','F_neg'),('d2_a_fields','a_known_pheno_pos_in_S'),('d2_u_fields','u_unknown_in_S')]:
            put(name,available['D2_direct_field_availability'][key],summary_source,'/B_D2_contract_availability/D2_direct_field_availability/'+key)
        ar=solver['PMC13153255']['operators']['A']['contrast_hull']
        for end in ('lower','upper'):p('polycomb_A_'+end,ar[end]['pp_rounded'],'/PMC13153255/operators/A/contrast_hull/'+end+'/pp_rounded')
        cs=solver['PMC13065755']['operators']['C']['kitagawa']['linked_only']
        for name,key in [('metabolic_C_delta','Delta_C'),('metabolic_C_W','W_C'),('metabolic_C_Q','Q_C')]:p(name,cs[key]['pp_rounded'],'/PMC13065755/operators/C/kitagawa/linked_only/'+key+'/pp_rounded')
        conditional=solver['PMC12828018']['operators']['D']['D1']
        for suffix,val,ptr in [('y1',conditional['group1']['y_success'],'group1/y_success'),('n1',conditional['group1']['n_total'],'group1/n_total'),('y0',conditional['group0']['y_success'],'group0/y_success'),('n0',conditional['group0']['n_total'],'group0/n_total'),('kid',conditional['kappa_id'],'kappa_id'),('klink',conditional['kappa_link'],'kappa_link')]:p('conditional_'+suffix,val,'/PMC12828018/operators/D/D1/'+ptr)
        evidence=read('reports/round3_c_findings.json')['papers']['PMC13737210']
        put('yolk_formulations',len(evidence['direct_stage_margin_inventory_not_admitted_to_A']),'reports/round3_c_findings.json','/papers/PMC13737210/direct_stage_margin_inventory_not_admitted_to_A length')
        independent=read('reports/independent_source_replay_all.json')
        put('independent_quotes',independent['summary']['quotes_replayed'],'reports/independent_source_replay_all.json','/summary/quotes_replayed')
        bvalidation=read('reports/blind_coding_package_validation.json')
        put('blind_n',bvalidation['sample_n'],'reports/blind_coding_package_validation.json','/sample_n')
        design=read('provenance/human_blind_sample_design.json')
        put('blind_seed',design['seed'],'provenance/human_blind_sample_design.json','/seed')
        agreement=read('reports/blank_inter_rater_cli_check.json')
        put('agreement_reps',agreement['bootstrap_reps'],'reports/blank_inter_rater_cli_check.json','/bootstrap_reps')
        put('agreement_ci',int(agreement['confidence_level']*100),'reports/blank_inter_rater_cli_check.json','100*confidence_level')
    s('checklist_rows','checklist','item_status_rows')
    for name,item,status in [('checklist_group_reported',4,'reported'),('checklist_endpoint_reported',5,'reported'),
                             ('checklist_flow_partial',3,'partly_reported'),('checklist_batch_partial',9,'partly_reported')]:
        v=next(x for x in summary['checklist']['status_counts'] if x['item_id']==item and x['status']==status)
        put(name,v['n_audits'],summary_source,f'/checklist/status_counts[item_id={item},status={status}]')
    s('integer_mappings','source_linked_integer_evidence','mapping_count')
    s('formula_mappings','source_linked_integer_evidence','published_formula_aggregate_mapping_count')
    iv=read('reports/integer_value_provenance.json')
    put('literal_mappings',iv['mapping_count_by_value_origin']['source_literal_integer_token_or_cell'],'reports/integer_value_provenance.json','/mapping_count_by_value_origin/source_literal_integer_token_or_cell')
    for name,key in [('registered_records','registered_record_n'),('record_papers','papers_with_registered_records_n'),
                     ('cohort_coverage_records','PMC12807875_unconfirmed_cohort_coverage_records'),('v3_body_internal','baseline_v3_body_internal_reporting_records_preserved'),
                     ('shiba_discrepancies','Shibasaki_PMC11718296_registered_record_n')]:
        s(name,'unresolved_records',key)
    for name,key in [('internal_records','internal_reporting'),('source_vs_text_records','source_vs_text')]:
        put(name,summary['unresolved_records']['by_discrepancy_type'][key],summary_source,'/unresolved_records/by_discrepancy_type/'+key)
    for short,pm in [('d1_small','PMC9527461'),('d1_large','PMC12769442')]:
        d=solver[pm]['operators']['D']['D1'];base='/'+pm+'/operators/D/D1/'
        for suffix,val,ptr in [('y1',d['group1']['y_success'],'group1/y_success'),('n1',d['group1']['n_total'],'group1/n_total'),
                               ('y0',d['group0']['y_success'],'group0/y_success'),('n0',d['group0']['n_total'],'group0/n_total'),
                               ('kid',d['kappa_id'],'kappa_id'),('klink',d['kappa_link'],'kappa_link')]:
            p(short+'_'+suffix,val,base+ptr)
        g=solver[pm]['gamma_sensitivity']['D1']['points'][0]
        p(short+'_gamma_min_tex',texfrac(g['minimum_feasible_gamma_rational']),'/'+pm+'/gamma_sensitivity/D1/points/0/minimum_feasible_gamma_rational')
    d=solver['PMC12769442']['operators']['D']['D1']
    p('d1_large_patterns',format(d['enumerated_mask_patterns'],','),'/PMC12769442/operators/D/D1/enumerated_mask_patterns')
    share=Fraction(d['kappa_id']*100,d['group1']['f_failure']+d['group0']['f_failure'])
    p('d1_large_mask_share',f'{float(share):.2f}','/PMC12769442/operators/D/D1 : 100*kappa_id/(f1+f0)')
    low=d['kappa_id_witness']['auditor_min_contrast']
    p('d1_large_low_prop_tex',texfrac(low['proportion_rational']),'/PMC12769442/operators/D/D1/kappa_id_witness/auditor_min_contrast/proportion_rational')
    p('d1_large_low_pp_precise',f"{low['pp_float']:.7f}",'/PMC12769442/operators/D/D1/kappa_id_witness/auditor_min_contrast/pp_float')
    for short,obj,src,path in [('shiba_A',history['case_1_shibasaki_operator_A']['pooled']['contrast_hull'],'history','/case_1_shibasaki_operator_A/pooled/contrast_hull'),
                              ('external_A',solver['PMC9636173']['operators']['A']['pooled']['contrast_hull'],'solver','/PMC9636173/operators/A/pooled/contrast_hull')]:
        for end in ('lower','upper'):
            (h if src=='history' else p)(short+'_'+end,obj[end]['pp_rounded'],path+'/'+end+'/pp_rounded')
    mash=history['cases_2_3_mashiko_operators_B_C'];mbase='/cases_2_3_mashiko_operators_B_C/'
    h('mash_transfers',mash['source_provenance']['external_inputs']['total_transfers'],mbase+'source_provenance/external_inputs/total_transfers')
    h('mash_unlinked',mash['operator_B']['H_unlinked_known_failures'],mbase+'operator_B/H_unlinked_known_failures')
    h('mash_allocations',mash['operator_B']['n_feasible_allocations'],mbase+'operator_B/n_feasible_allocations')
    for end in ('lower','upper'):h('mash_B_'+end,mash['operator_B']['contrast_hull'][end]['pp_rounded'],mbase+'operator_B/contrast_hull/'+end)
    h('mash_recovery_width',mash['operator_B_subtotal_recovery']['max_residual_width']['pp_rounded'],mbase+'operator_B_subtotal_recovery/max_residual_width')
    h('mash_recovery_gain',mash['operator_B_subtotal_recovery']['guaranteed_min_width_reduction_G']['pp_rounded'],mbase+'operator_B_subtotal_recovery/guaranteed_min_width_reduction_G')
    cu=mash['operator_C_kitagawa_union_3_scenarios']
    h('mash_scenarios',cu['n_scenarios'],mbase+'operator_C_kitagawa_union_3_scenarios/n_scenarios')
    h('mash_configurations',format(cu['total_allocations_across_scenarios'],','),mbase+'operator_C_kitagawa_union_3_scenarios/total_allocations_across_scenarios')
    for end in ('lower','upper'):h('mash_C_W_'+end,cu['within_stratum_W_hull'][end]['pp_rounded'],mbase+'operator_C_kitagawa_union_3_scenarios/within_stratum_W_hull/'+end)
    c=solver['PMC13168238']['operators']['C']['kitagawa']['linked_only']
    for name,key in [('external_C_delta','Delta_C'),('external_C_W','W_C'),('external_C_Q','Q_C')]:
        p(name,c[key]['pp_rounded'],'/PMC13168238/operators/C/kitagawa/linked_only/'+key)
    cur=history['case_5_currie_operator_D2']['published_broad_variant']['contrast_hull']
    for end in ('lower','upper'):h('currie_'+end,cur[end]['pp_rounded'],'/case_5_currie_operator_D2/published_broad_variant/contrast_hull/'+end)
    new=solver['PMC8217501']['operators']['D']['D1']
    for name,val,ptr in [('new_d1_y1',new['group1']['y_success'],'group1/y_success'),('new_d1_n1',new['group1']['n_total'],'group1/n_total'),
                         ('new_d1_y0',new['group0']['y_success'],'group0/y_success'),('new_d1_n0',new['group0']['n_total'],'group0/n_total'),
                         ('new_d1_contrast',new['full_contrast']['pp_rounded'],'full_contrast/pp_rounded')]:
        p(name,val,'/PMC8217501/operators/D/D1/'+ptr)
    esc=read('audits/PMC12787582.audit.json')['operator_inputs']['operator_D_selection_and_missing_phenotype']['D1_arms'][0]
    for name,key in [('esc_lines','y_success'),('esc_embryos','n_total')]:
        put(name,esc[key],'audits/PMC12787582.audit.json','/operator_inputs/operator_D_selection_and_missing_phenotype/D1_arms/0/'+key)
    put('replay_checks',format(replay['total_checks'],','),'reports/offline_replay_all.json','/total_checks')
    testlog=(root/'reports/pytest_final.log').read_text();test_n=int(re.search(r'(\d+) passed',testlog).group(1))
    assert 'failed' not in testlog.lower()
    put('pytest_passed',test_n,'reports/pytest_final.log','final pytest summary')
    big=bench['fixed_subtotal_comparison'];small=bench['full_union_comparison']
    for name,key in [('bench_N','N_completed'),('bench_K','K_strata'),('bench_H','H'),('bench_U','U1')]:
        put(name,big[key],'reports/operator_c_benchmark.json','/fixed_subtotal_comparison/'+key)
    for kind in ('dense','sparse'):
        for suffix,key,fmt in [('solve_ms','median_two_solve_ms',lambda v:f'{v:,.3f}'),('assembly_ms','median_assembly_ms',lambda v:f'{v:,.3f}'),('bytes','matrix_storage_bytes',lambda v:format(v,','))]:
            put(kind+'_'+suffix,fmt(big['summary'][kind][key]),'reports/operator_c_benchmark.json','/fixed_subtotal_comparison/summary/'+kind+'/'+key)
    put('small_H',small['H'],'reports/operator_c_benchmark.json','/full_union_comparison/H')
    m2=read('Data/M2_body_table_screening_33.json')
    with (root/'Data/M3_attachment_review_5.csv').open(encoding='utf-8-sig') as f:m3=list(csv.DictReader(f))
    with (root/'provenance/selection_history/full_probe_records.csv').open(encoding='utf-8-sig') as f:pool=list(csv.DictReader(f))
    put('pool_n',len(pool),'provenance/selection_history/full_probe_records.csv','number of data records')
    put('body_screen_n',len(m2),'Data/M2_body_table_screening_33.json','number of paper records')
    th=[x for x in m2 if x['journal_tier']=='Tier 1' and x['sampling_species']=='human']
    put('tier1_human_body_screened',len(th),'Data/M2_body_table_screening_33.json','count(Tier 1 and human)')
    put('tier1_human_body_admitted',sum(x['status']=='yes' for x in th),'Data/M2_body_table_screening_33.json','count(Tier 1 and human and yes)')
    context=sum(x['frozen_failure_detail']=='fulltext_scope_rule_not_met' for x in m2)
    put('body_prior_context_failures',context,'Data/M2_body_table_screening_33.json','count(frozen_failure_detail=fulltext_scope_rule_not_met)')
    put('body_prior_attachment_failures',len(m2)-context,'Data/M2_body_table_screening_33.json','body records excluding prior context failures')
    zip_cases=[x for x in m3 if x['original_failure_detail']=='numeric_attachment_not_verified']
    header_cases=[x for x in m3 if x['original_failure_detail']=='no_endpoint_header_or_caption_link']
    assert len(zip_cases)+len(header_cases)==len(m3)
    put('zip_review_n',len(zip_cases),'Data/M3_attachment_review_5.csv','count(original_failure_detail == numeric_attachment_not_verified)')
    put('header_review_n',len(header_cases),'Data/M3_attachment_review_5.csv','count(original_failure_detail == no_endpoint_header_or_caption_link)')
    put('static_review_total',len(m2)+len(m3),'Data/M2_body_table_screening_33.json','non-overlapping records plus Data/M3_attachment_review_5.csv')
    if a.edition in ('Round6', 'Round7'):
        from round6_screening import build_screening_flow
        flow = build_screening_flow(root)
        for key in ('initial_not_admitted', 'body_no', 'body_unresolved', 'attachment_recheck',
                    'no_secondary_review', 'no_attachment', 'unverified_attachment',
                    'no_endpoint_link', 'fulltext_scope', 'no_version'):
            put('r6_' + key, flow[key], 'reports/screening_flow_round6.json', '/counts/' + key)
    table_n = '*n*' if a.edition in ('Round6','Round7') else 'n'
    # Tables are rendered from the same canonical JSON; no numerical copy editing.
    descriptions=[
        ('Source and version','Identify the full text, source tables, versions and provenance.'),
        ('Analysis unit and linkage','Distinguish embryos, transfers, recipients and patients; state crosswalks.'),
        ('Cohort and candidate flow','Report entry, selection, exclusion, transfer and observation counts.'),
        ('Group and phenotype rule','Define exposure, phenotype, grading and comparison orientation.'),
        ('Endpoint and observation window','Specify outcome, timing, censoring and observed versus imputed status.'),
        ('Two-stage margins','Supply same-cohort assessment margins and any known nesting or pairing.'),
        ('Linked and unlinked outcomes','Separate known failures without linkage from unknown outcomes.'),
        ('Capacities and group totals','Report admissible candidate capacities and verified group subtotals.'),
        ('Batch and clustering','Identify experiment, imaging batch, donor, recipient or repeated measures.'),
        ('Source reconciliation','Supply comparable source counts and explain scope differences.'),
        ('Phenotype by outcome missingness','Report measured and unmeasured phenotype states in each outcome group.'),
        ('Reproducible audit specification','State estimands, constraints, extraction rules and reproducible inputs.'),
    ]
    rows=[f"**Table 1. Minimum Auditable Reporting Checklist and descriptive coding counts ({table_n} = {values['n_audits']}).** Counts refer to the completed audit scope. R, reported; P, partly reported; U, unreported; NA, not applicable. Each row has the same completed-audit denominator.",'',
          '| Item | Required information | R | P | U | NA |','|---|---|---:|---:|---:|---:|']
    for i,(title,desc) in enumerate(descriptions,1):
        counts={x['status']:x['n_audits'] for x in summary['checklist']['status_counts'] if x['item_id']==i}
        rows.append(f"| {i} | **{title}.** {desc} | "+' | '.join(str(counts.get(k,0)) for k in ['reported','partly_reported','unreported','not_applicable'])+' |')
    values['table1']='\n'.join(rows)
    rows=[f"**Table 2. Evidence-availability candidates and audit completion by sampling stratum ({table_n} = {values['n_audits']}).** Species, tier and channel rows are separate partitions and must not be added across partitions. Pending candidates are not exclusions.",'',
          '| Stratum | Evidence available | Completed audits | Pending |','|---|---:|---:|---:|']
    rows.append(f"| All papers | {values['n_candidates']} | {values['n_audits']} | {values['n_pending']} |")
    for candidate,complete in [('candidate_species','completed_species'),('candidate_tiers','completed_tiers'),('candidate_channels','completed_channels')]:
        for key,n in summary['corpus'][candidate].items():
            done=summary['corpus'][complete].get(key,0)
            label={'human':'Human sampling label','mouse':'Mouse sampling label','body_jats_table_wrap':'Body JATS tables','supplement_xlsx_csv':'Supplementary spreadsheets'}.get(key,key)
            rows.append(f'| {label} | {n} | {done} | {n-done} |')
    values['table2']='\n'.join(rows)
    captions=json.loads((editorial_root/'Figures/figure_captions.json').read_text(encoding='utf-8'))
    figures=[]
    for i in range(1,6):
        key=f'Fig{i}';caption=captions[key]['caption_text']
        caption=re.sub(r'^\*\*Figure (\d+) \| ',r'**Figure \1. ',caption)
        if key=='Fig3':
            caption=caption.replace('In PMC13153255, Fig. 4r reports','In PMC13153255, source Fig. 4r reports')
            caption=caption.replace('Methods reports 34/27 training outcomes whereas Source Data reports 33/28','source Methods reports 34/27 training outcomes whereas its Source Data reports 33/28')
        if key == 'Fig5':
            caption = caption.replace('These are the unchanged measurements from the original Round 2 benchmark run, redrawn for Round 3 without rerunning the timing experiment.', 'The figure uses the archived benchmark measurements; the timing experiment was not repeated for this manuscript revision.')
            caption = caption.replace('At H=500, only the fixed U1=U0=250 slice was timed: dense and sparse two-solve medians are 8299.633 and 8062.466 ms.', 'At $H = 500$, only the fixed $U_1 = U_0 = 250$ slice was timed: the median times for the dense and sparse two-solve calculations were 8,299.633 and 8,062.466 ms.')
        if not re.match(r'^(?:\*\*)?Figure \d+[. |]',caption):caption=f'Figure {i}. '+caption
        figures.append(f'![{key}](Figures/{key}.png){{width=6.8in}}\n\n{caption}')
    values['figures_with_captions']='\n\n'.join(figures)
    values['supplement_map']='''| ID | Record set | Scope |
|---|---|---|
| M1 | Candidate registry and selection history | Candidate identity, sampling strata, admission channel and completed status |
| M2 | Body-table screening ledger | Static decisions and source locations for every reviewed body-table object |
| M3 | Attachment investigations | ZIP members, header or caption decisions and limits of earlier inspection |
| M4 | Formal audits and admission witnesses | Completed paper-level records, cohort definitions and source locations |
| M5 | Historical inputs and exact reconstructions | Original operator demonstrations and their declared ingestion modes |
| M6 | Checklist, operator, missingness and source records | Field-level evidence, eligibility, formula provenance, effective denominators and unresolved cases |
| M7 | Numerical claim ledger and validation | Source hashes, exact outputs, code tests, figure replay, human-review preparation and release receipt |'''
    proof=(root/'Manuscript/Supplementary_Proofs.md').read_text()
    proof=re.sub(r'^# .*\n','',proof,count=1)
    proof=re.sub(r'^## ',r'#### ',proof,flags=re.M)
    values['supplementary_proofs']=proof.strip()
    methods={x['reference_id']:x for x in read('References/methods_verified.json')}
    empirical=read('References/empirical_verified.json')
    references={**methods,**empirical}
    template=(editorial_root/'Manuscript/manuscript_template.md').read_text(encoding='utf-8')
    order=[]
    def cite(match):
        nums=[]
        for key in match.group(1).split(';'):
            assert key in references,key
            if key not in order:order.append(key)
            nums.append(str(order.index(key)+1))
        return '['+', '.join(nums)+']'
    # Number only main text; supplementary proof links have their own DOI citations.
    before,after=template.split('## References',1)
    before=re.sub(r'\[@([A-Za-z0-9_;]+)\]',cite,before)
    values['main_references']='\n\n'.join(f"{i}. {format_reference(references[k],root,corrections)}" for i,k in enumerate(order,1))
    template=before+'## References'+after
    token_re=re.compile(r'<<([a-zA-Z0-9_]+)(?:\|([^<>|]+)\|([^<>|]+))?>>')
    missing={m.group(1) for m in token_re.finditer(template)}-set(values)
    assert not missing,sorted(missing)
    def render_token(m):
        val=values[m.group(1)]
        if m.group(2) is None:return str(val)
        n=int(str(val).replace(',',''))
        return f"{val} {m.group(2) if abs(n)==1 else m.group(3)}"
    rendered=token_re.sub(render_token,template)
    assert '<<' not in rendered and '[@' not in rendered
    assert not re.search(r'\b1\s+(?:direct success totals|failure totals|measured-positive success counts|unmeasured-success counts)\b',rendered)
    main=rendered.split('## References')[0]
    cited=set(int(x) for group in re.findall(r'\[(\d+(?:,\s*\d+)*)\]',main) for x in re.findall(r'\d+',group))
    assert cited==set(range(1,len(order)+1))
    method_main=[k for k in order if k in methods]
    assert len(method_main)>=25
    manuscript=root/f'GENESIS_Manuscript_{a.edition}.md';manuscript.write_text(rendered,encoding='utf-8',newline='\n')
    (root/'Manuscript/manuscript_values.json').write_text(json.dumps(values,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    (root/'Data/M7_manuscript_numeric_provenance.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    with (root/'Data/M7_manuscript_numeric_provenance.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['template_key','rendered_value','source_file','source_location','source_sha256']);w.writeheader();w.writerows(ledger)
    (root/'References/main_reference_map.json').write_text(json.dumps([{'number':i,'key':k,'doi':references[k]['doi']} for i,k in enumerate(order,1)],indent=2)+'\n',encoding='utf-8',newline='\n')
    # Separate study catalogue: it supplies identifiers for supplementary tables,
    # and does not create unused numbers in the main bibliography.
    candidates=read('Data/M1_candidate_registry_53.json')
    retained_entries = {}
    if a.edition == 'Round6':
        from round6_supplements import unchanged_supplementary_entries
        retained_entries = unchanged_supplementary_entries(root, empirical)
    catalog,supplement_map=render_supplementary_catalogue(candidates,empirical,root,corrections,retained_entries)
    if a.edition == 'Round7':
        from round6_supplements import write_single_text
        supplement = write_single_text(root, values, catalog, methods, lambda record:format_reference(record,root,corrections))
    (root/'References/Supplementary_References.md').write_text(catalog,encoding='utf-8',newline='\n')
    (root/'References/supplementary_reference_map.json').write_text(json.dumps(supplement_map,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    (root/'References/VERIFIED_REFERENCES.md').write_text(render_verified_inventory(list(methods.values()),root,corrections),encoding='utf-8',newline='\n')
    sections={}
    for title in (['Abstract','Author Summary'] if a.edition in ('Round6','Round7') else ['Abstract']) + ['Introduction','Results','Discussion','Methods']:
        match=re.search(r'^## '+title+r'\n(.*?)(?=^## |\Z)',rendered,re.S|re.M)
        sections[title]=len(re.findall(r"\b[\w'-]+\b",match.group(1).split('**Keywords:**')[0]))
    validation={'all_main_references_cited':True,'main_reference_count':len(order),'verified_methods_references_cited':len(method_main),
        'reference_style':'Nature: surname and initials; at most five authors, otherwise first author et al.; verified full journal names; DOI URLs',
        'supplementary_reference_count':len(supplement_map),'supplementary_author_metadata_missing':[x['pmcid'] for x in supplement_map if not x['structured_author_metadata_available']],
        'supplementary_catalogue_separate':True,'numeric_template_values':len(ledger),'missing_template_values':[],
        'section_word_counts_regex':sections,'manuscript_sha256':hashlib.sha256(manuscript.read_bytes()).hexdigest()}
    if a.edition == 'Round6':
        validation['unchanged_supplementary_entries_from_round5'] = [
            {'pmcid':pm, 'supplementary_reference':f'S{n}', 'reason':'exact version of source XML unavailable'}
            for (pm,n) in retained_entries]
    if a.edition == 'Round7':
        validation['supplementary_file'] = supplement.name
        validation['supplementary_sha256'] = hashlib.sha256(supplement.read_bytes()).hexdigest()
        validation['section_word_counts_whitespace'] = {
            title:len(re.search(r'^## '+title+r'\n(.*?)(?=^## |\Z)',rendered,re.S|re.M)[1].split('**Keywords:**')[0].split())
            for title in ['Abstract','Author Summary']}
    (root/'reports/manuscript_render_validation.json').write_text(json.dumps(validation,indent=2)+'\n',encoding='utf-8',newline='\n')
    if a.edition in ('Round6','Round7'):
        (root/f'manuscript_render_validation_{a.edition.lower()}.json').write_bytes((root/'reports/manuscript_render_validation.json').read_bytes())
    print(json.dumps(validation,indent=2))

if __name__=='__main__':main()
