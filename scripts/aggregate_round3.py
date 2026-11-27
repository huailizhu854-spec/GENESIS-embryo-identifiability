#!/usr/bin/env python3
"""Build Round 3 corpus tables from frozen candidates and all 53 formal audits.

No audit or source files are modified. Counts describe audit records and mappings,
not independent biological observations. Run --help without filesystem effects.
"""
from __future__ import annotations
import argparse,copy,csv,hashlib,json,re,shutil
from collections import Counter
from fractions import Fraction
from pathlib import Path
from openpyxl import load_workbook

OPS={'A':'operator_A_unpaired_margins','B':'operator_B_unlinked_failures',
     'C':'operator_C_batch_and_reconciliation','D':'operator_D_selection_and_missing_phenotype'}
READY_SOURCE={'ready','performed_with_discrepancies','performed_with_unresolved_discrepancies',
              'internal_reporting_review_performed','ready_internal_text_table_only','performed_within_cached_jats'}
SCHEMA_SHA='19134a04c7f20f371a280ddf32b82a321701a0775ecc6860d0449d3bac313280'

def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def pointer(x,p):
    for t in p.strip('/').split('/'):
        t=t.replace('~1','/').replace('~0','~')
        x=x[int(t)] if isinstance(x,list) else x[t]
    return x
def write_json(p,x):
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def tabulate(root,name,rows):
    write_json(root/(name+'.json'),rows)
    keys=[]
    for r in rows:
        for k in r:
            if k not in keys:keys.append(k)
    with (root/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader()
        for r in rows:
            w.writerow({k:json.dumps(v,ensure_ascii=False,separators=(',',':')) if isinstance(v,(dict,list)) else v for k,v in r.items()})
def cross(rows,fields):
    counts=Counter(tuple(r.get(k) for k in fields) for r in rows)
    return [{**dict(zip(fields,k)),'n_papers':v} for k,v in sorted(counts.items(),key=lambda x:str(x[0]))]
def dist(rows,key):
    return dict(sorted(Counter(str(r.get(key)) for r in rows).items()))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    ap.add_argument('--baseline-data',type=Path,required=True,help='Read-only Step 4 Data directory')
    args=ap.parse_args();root=args.root.resolve();base=args.baseline_data.resolve()
    out=root/'Data';out.mkdir(exist_ok=True)
    assert sha(root/'audit_tools/audit_schema.json')==SCHEMA_SHA
    baseline=read(base/'M1_candidate_registry_53.json');by_pid={r['pmcid']:r for r in baseline}
    prior=read(base/'M4_completed_audits_26.json')
    prior_ids={r['pmcid'] for r in prior}
    r1_ids=set(read(root/'reports/round1_9audits_solver_results.json'))
    r2_ids={r['pmcid'] for r in read(root/'reports/round2_scope.json')}
    r3_ids=set(by_pid)-prior_ids-r1_ids-r2_ids
    from round3_contract import ROUND3_EXPECTED
    assert r3_ids==set(ROUND3_EXPECTED)
    phases={'v3_original_26':prior_ids,'round1_supplement_9':r1_ids,'round2_supplement_9':r2_ids,'round3_supplement_9':r3_ids}
    assert len(baseline)==53 and len(by_pid)==53
    assert [len(x) for x in phases.values()]==[26,9,9,9]
    assert not (prior_ids&r1_ids or prior_ids&r2_ids or r1_ids&r2_ids)
    current_files={p.stem.removesuffix('.audit'):p for p in (root/'audits').glob('*.audit.json')}
    completed_ids=set().union(*phases.values())
    assert set(current_files)==completed_ids and len(completed_ids)==53
    assert completed_ids<=set(by_pid)
    pending_ids=set(by_pid)-completed_ids
    assert len(pending_ids)==0
    phase_by_id={pid:phase for phase,ids in phases.items() for pid in ids}
    audits={pid:read(current_files[pid]) for pid in sorted(completed_ids)}
    solver=read(root/'reports/all_audits_solver_results.json')
    assert set(solver)==completed_ids
    base_c={r['pmcid']:r for r in read(base/'M6_operator_C_submodes_26.json')}
    prior_detail={r['pmcid']:r for r in prior}
    inputs={'schema_sha256':SCHEMA_SHA,'candidate_registry_baseline_sha256':sha(base/'M1_candidate_registry_53.json'),
            'solver_results_sha256':sha(root/'reports/all_audits_solver_results.json'),
            'audits':[{'pmcid':pid,'path':str(p.relative_to(root)),'sha256':sha(p)} for pid,p in sorted(current_files.items())]}
    unchanged_names=['M2_body_table_screening_33.csv','M2_body_table_screening_33.json','M3_attachment_review_5.csv',
       'M4_body_admission_witnesses_23.csv','M4_body_admission_witnesses_23.json','M5_historical_inputs.csv','M5_historical_inputs.json']
    copies=[]
    for name in unchanged_names:
        data=(base/name).read_bytes()
        assert not re.search(rb'/(?:workspace|mnt|home|root)/|(?:upload|output)/',data),name
        (out/name).write_bytes(data)
        copies.append({'filename':name,'baseline_sha256':sha(base/name),'delivered_sha256':sha(out/name),'unchanged':True})
    candidates=[];completed=[];checklist=[];missing=[];ce_rows=[];c_rows=[];d1_rows=[];d1_pair_rows=[];discrepancies=[];op_rows=[]
    wb_cache={}
    formula_rows=[]
    def formula_info(e):
        if e.get('format')!='xlsx':return None
        loc=e.get('cell') or e.get('cell_range')
        if not loc or ':' in loc:return None
        p=root/e['source_path']
        if p not in wb_cache:wb_cache[p]=(load_workbook(p,data_only=False,read_only=False),load_workbook(p,data_only=True,read_only=False))
        fw,vw=wb_cache[p];c=fw[e['sheet']][loc]
        if c.data_type!='f':return None
        cache=vw[e['sheet']][loc].value
        info={'source_path':e['source_path'],'sheet':e['sheet'],'cell':loc,'formula':c.value,
              'source_published_cached_value':cache,'source_value_kind':'published_formula_aggregate',
              'percentage_inversion':False,'formula_verified_as_sum_of_constants':False}
        m=re.fullmatch(r'=SUM\(([A-Z]+)(\d+):([A-Z]+)(\d+)\)',c.value,re.I)
        if m:
            terms=[]
            from openpyxl.utils import range_boundaries
            c1,r1,c2,r2=range_boundaries(c.value[5:-1])
            valid=True
            for row in fw[e['sheet']].iter_rows(min_row=r1,max_row=r2,min_col=c1,max_col=c2):
                for t in row:
                    if t.value is None:continue
                    if type(t.value) is not int or t.data_type=='f' or '%' in t.number_format:valid=False
                    terms.append({'cell':t.coordinate,'raw_value':t.value,'cell_type':t.data_type})
            info['raw_terms']=terms
            if valid:
                total=sum(t['raw_value'] for t in terms)
                info.update(exact_constant_sum=total,formula_verified_as_sum_of_constants=(total==cache))
        return info
    for original in sorted(baseline,key=lambda x:int(x['shortlist_rank'])):
        pid=original['pmcid'];r=copy.deepcopy(original)
        r['frozen_v3_status_fields']={k:copy.deepcopy(original.get(k)) for k in
          ['formal_audit_status','audit_batch','verified_audit_species','audit_year','audit_year_basis','audit_path',
           'operator_A_top_level_status','operator_B_top_level_status','operator_C_top_level_status','operator_D_top_level_status']}
        r['current_audit_phase']=phase_by_id.get(pid,'pending_round3_supplement')
        if pid in audits:
            a=audits[pid];md=a['metadata'];ops=a['operator_inputs']
            assert md['pmcid']==pid
            assert md['evidence_channel']==original['evidence_channel']
            assert bool(md['in_original_methodology_paper'])==bool(original['in_original_methodology_paper'])
            r.update(formal_audit_status='completed',audit_path=f'audits/{pid}.audit.json',
                     verified_audit_species=md['species'],audit_year=md['year'],
                     audit_year_basis=md.get('publication_year_basis') or md.get('publication_year_note') or original.get('audit_year_basis'))
            if pid not in prior_ids:r['audit_batch']=phase_by_id[pid]
            for k,key in OPS.items():r[f'operator_{k}_top_level_status']=ops[key]['execution_status']
            detail=copy.deepcopy(r)
            adm=md.get('body_table_admission',{})
            detail.update(primary_claim_direction=md['primary_claim_direction'],count_evidence_mapping_count=len(a['count_evidence']),
                audit_scope_note=md.get('audit_scope_note',md.get('audit_scope')),selection_reason=md.get('selection_reason'),
                audit_source_location=f'audits/{pid}.audit.json',
                admission_unit=adm.get('unit'),admission_endpoint=adm.get('endpoint'),admission_cohort=adm.get('cohort'),
                admission_numerator=adm.get('numerator'),admission_denominator=adm.get('denominator'),admission_source_location=adm.get('source_location'))
            if pid in prior_detail:
                for key in ('admission_unit','admission_endpoint','admission_cohort','admission_numerator','admission_denominator','admission_source_location'):
                    if detail[key] is None:detail[key]=prior_detail[pid].get(key)
            completed.append(detail)
            for idx,x in enumerate(a['checklist_audit']):
                checklist.append({'pmcid':pid,'audit_phase':phase_by_id[pid],'audit_batch':r['audit_batch'],
                    'audit_pointer':f'audits/{pid}.audit.json#/checklist_audit/{idx}',**x})
            for state,x in a.get('missingness_states',{}).items():
                missing.append({'pmcid':pid,'audit_phase':phase_by_id[pid],'missingness_state':state,
                    'audit_pointer':f'audits/{pid}.audit.json#/missingness_states/{state}',**x})
            for idx,e in enumerate(a['count_evidence']):
                v=pointer(a,e['field']);assert type(v) is int
                fi=formula_info(e)
                kind={'jats_xml':'literal_JATS_integer','pdf':'literal_PDF_integer','csv':'literal_CSV_integer'}.get(e['format'],'source_XLSX_integer_or_text_count')
                if fi:
                    kind='published_formula_aggregate'
                    formula_rows.append({'pmcid':pid,'mapping_index':idx,'field':e['field'],**fi})
                ce_rows.append({'pmcid':pid,'audit_phase':phase_by_id[pid],'mapping_index':idx,'reported_value':v,
                    'mapping_source_value_kind':kind,'independent_biological_observation':False,
                    'audit_pointer':f'audits/{pid}.audit.json#/count_evidence/{idx}',**e})
            c=ops[OPS['C']];subs=c.get('submode_status',{})
            raw_sr=subs.get('source_reconciliation')
            interpretation=raw_sr
            count_available=raw_sr in READY_SOURCE
            basis='explicit_submode_status'
            if pid in base_c:
                count_available=base_c[pid]['count_reconciliation_available_or_performed']
                basis='frozen_Step4_submode_and_scope_interpretation_retained'
                if raw_sr is None:interpretation=base_c[pid]['raw_source_reconciliation_submode']
            # Signed Step 4 scope decisions remain authoritative for the 26
            # earlier audits; "limited" does not erase an already verified
            # internal integer comparison. New records retain their own scope.
            if pid not in base_c and c.get('source_reconciliation_status')=='limited_internal_comparison_only':
                count_available=False
            csol=solver[pid]['operators']['C'];batch_executed=bool(csol.get('executed') and 'kitagawa' in csol)
            batch_status=subs.get('batch_decomposition')
            batch_variants={k:v for k,v in subs.items() if k!='source_reconciliation'}
            batch_quality_hold=batch_executed and pid=='PMC13065755'
            batch_quality_status=('conditional_training_split_pending_adjudication' if batch_quality_hold else
                                  'confirmed_complete_table' if batch_executed else 'not_numerically_executed')
            batch_quality_basis=('The directly printed Source Data support a descriptive calculation, but Methods 34/27 versus Source Data 33/28 training outcomes remain unresolved. Numerical execution is retained; confirmed-input interpretation is withheld.'
                                 if batch_quality_hold else
                                 'The complete printed table supports this numerical decomposition; this is an input-completeness classification, not a human adjudication of the paper.'
                                 if batch_executed else None)
            c_rows.append({'pmcid':pid,'audit_phase':phase_by_id[pid],'audit_batch':r['audit_batch'],
                'raw_top_level_status':c['execution_status'],'raw_source_reconciliation_submode':raw_sr,
                'raw_all_submode_status':subs,'source_reconciliation_interpretation':interpretation,
                'interpretation_basis':basis,'count_reconciliation_available_or_performed':count_available,
                'batch_decomposition_raw_status':batch_status,'other_batch_submodes':batch_variants,
                'kitagawa_executable':batch_executed,'source_discrepancies_count':len(c.get('source_discrepancies',[])),
                'batch_input_quality_status':batch_quality_status,
                'quality_hold_pending_adjudication':batch_quality_hold,
                'included_in_confirmed_complete_table_summary':batch_executed and not batch_quality_hold,
                'batch_input_quality_basis':batch_quality_basis,
                'source_location':f'audits/{pid}.audit.json#/operator_inputs/{OPS["C"]}',
                'reconciliation_scope':c.get('reconciliation_scope'),'missing_inputs':c.get('missing_inputs',[]),
                'limited_scope_note':'Reconciliation availability is distinct from an executed batch rate decomposition. Limited definition-only reviews remain separate.'})
            d=ops[OPS['D']];dsol=solver[pid]['operators']['D'];bench=dsol.get('D1')
            raw_arms=d.get('D1_arms',[])
            two_integer_pairs=(len(raw_arms)==2 and all(type(x.get('n_total')) is int and
                type(x.get('y_success')) is int and x['n_total']>0 and 0<=x['y_success']<=x['n_total'] for x in raw_arms))
            if two_integer_pairs:
                d1_pair_rows.append({'pmcid':pid,'audit_phase':phase_by_id[pid],
                    'two_direct_integer_pairs_available':True,'complete_benchmark_qualified_and_executed':bench is not None,
                    'raw_D_execution_status':d['execution_status'],'raw_arms':raw_arms,
                    'qualification_reason':d.get('reason'),'missing_inputs':d.get('missing_inputs',[]),
                    'source_pointer':f'audits/{pid}.audit.json#/operator_inputs/{OPS["D"]}'})
            if bench is not None:
                raw_elig=d.get('meta_analysis_eligibility',{}).get('eligible_for_positive_claim_collapse',False)
                selected=d.get('benchmark_claim_direction',d.get('primary_claim_direction',md['primary_claim_direction']))
                eligible=bool(raw_elig and bench['strictly_positive_full_benchmark'] and selected=='positive' and md['primary_claim_direction']=='positive')
                arms=d['D1_arms']
                d1_rows.append({'pmcid':pid,'audit_phase':phase_by_id[pid],'evidence_channel':md['evidence_channel'],
                    'in_original_methodology_paper':md['in_original_methodology_paper'],
                    'paper_primary_claim_direction':md['primary_claim_direction'],'selected_benchmark_claim_direction':selected,
                    'raw_positive_eligibility_flag':raw_elig,'strictly_positive_full_benchmark':bench['strictly_positive_full_benchmark'],
                    'eligible_for_positive_claim_summary':eligible,
                    'protocol_claim_eligible':bool(eligible or pid=='PMC12828018'),
                    'quality_hold_pending_adjudication':pid=='PMC12828018',
                    'included_in_confirmed_summary':eligible,
                    'quality_hold_basis':('Post hoc hold: positive live-birth claim and contrast meet original eligibility, but the printed denominator/percentage scope is unresolved. No source number corrected.' if pid=='PMC12828018' else None),
                    'eligibility_rule':'Explicit eligibility plus positive paper and selected-benchmark claims plus strictly positive intervention-minus-control contrast.',
                    'original_audit_arms':arms,'solver_intervention_label':bench.get('intervention_label'),'solver_control_label':bench.get('control_label'),
                    'n1':bench['group1']['n_total'],'y1':bench['group1']['y_success'],'n0':bench['group0']['n_total'],'y0':bench['group0']['y_success'],
                    'full_contrast_rational':bench['full_contrast']['proportion_rational'],
                    'kappa_id':bench['kappa_id'],'kappa_id_status':bench['kappa_id_status'],
                    'kappa_link':bench['kappa_link'],'kappa_link_status':bench['kappa_link_status'],
                    'enumerated_mask_patterns':bench['enumerated_mask_patterns'],'defined_mask_patterns':bench['defined_mask_patterns'],
                    'kappa_id_witness':bench.get('kappa_id_witness'),'kappa_link_witness':bench.get('kappa_link_witness'),
                    'unit':bench.get('unit',d.get('unit')),'endpoint':bench.get('endpoint',d.get('endpoint')),
                    'source_pointer':f'audits/{pid}.audit.json#/operator_inputs/{OPS["D"]}',
                    'solver_pointer':f'reports/all_audits_solver_results.json#/{pid}/operators/D/D1',
                    'gamma_sensitivity_pointer':f'reports/all_audits_solver_results.json#/{pid}/gamma_sensitivity/D1'})
            for ix,record in enumerate(c.get('source_discrepancies',[])):
                dr={'pmcid':pid,'audit_phase':phase_by_id[pid],'audit_batch':r['audit_batch'],'record_index':ix,
                    'source_audit_pointer':f'audits/{pid}.audit.json#/operator_inputs/{OPS["C"]}/source_discrepancies/{ix}',
                    'adjudicated':False,'eligible_for_error_prevalence':False,'record_unit':'registered_unresolved_case_not_confirmed_error',
                    **copy.deepcopy(record)}
                if record.get('cohort_denominator_equivalence_confirmed') is False:
                    dr['aggregation_class']='unresolved_cohort_coverage'
                else:dr['aggregation_class']='unresolved_'+record.get('discrepancy_type','untyped')
                discrepancies.append(dr)
            solop=solver[pid]['operators']
            executed={'A':bool(solop['A'].get('pooled',solop['A']).get('feasible')),
                'B':bool(solop['B'].get('executed')),'C_batch':batch_executed,'D1':bench is not None,'D2':'D2' in dsol}
            op_rows.append({'pmcid':pid,'audit_phase':phase_by_id[pid],'species':md['species'],'journal_tier':r['journal_tier'],
                'evidence_channel':md['evidence_channel'],'in_original_methodology_paper':md['in_original_methodology_paper'],
                'raw_status':{k:ops[key]['execution_status'] for k,key in OPS.items()},
                'numerically_executed':executed,'C_submode_status':subs,
                'source_audit':f'audits/{pid}.audit.json','source_solver':f'reports/all_audits_solver_results.json#/{pid}'})
        else:
            assert r['formal_audit_status']=='pending'
        for key in ['shortlist_rank','pmcid','doi','title','shortlist_year','journal','journal_tier','sampling_species',
                    'evidence_channel','recovery_origin','in_original_methodology_paper','historical_supplement_status',
                    'body_channel_status','historical_v2_technical_pass','candidate_source_location']:
            assert r[key]==original[key],(pid,key)
        candidates.append(r)
    for w in wb_cache.values():
        for x in w:x.close()
    assert len(checklist)==53*12 and len(missing)==53*5
    assert {x['pmcid'] for x in completed if x['in_original_methodology_paper']}=={'PMC11718296','PMC9643329'}
    assert not [x for x in discrepancies if x['pmcid']=='PMC11718296']
    pairs=[('M1_candidate_registry_53',candidates),('M4_completed_audits_53',completed),
      ('M6_checklist_all_formal_audits',checklist),('M6_missingness_states_all_formal_audits',missing),
      ('M6_direct_count_evidence',ce_rows),('M6_formula_aggregate_provenance',formula_rows),
      ('M6_operator_C_submodes_53',c_rows),('M6_D1_benchmarks_all',d1_rows),('M6_D1_integer_pair_qualification',d1_pair_rows),
      ('M6_unresolved_registered_records',discrepancies),('M6_operator_execution_53',op_rows)]
    for name,rows in pairs:tabulate(out,name,rows)
    checklist_counts=[]
    for item in sorted({x['item_id'] for x in checklist}):
        rr=[x for x in checklist if x['item_id']==item]
        for status,n in sorted(Counter(x['status'] for x in rr).items()):
            checklist_counts.append({'item_id':item,'item_name':rr[0]['item_name'],'status':status,'n_audits':n,'denominator':len(rr)})
    tabulate(out,'M6_checklist_status_counts',checklist_counts)
    completed_external=[r for r in completed if not r['in_original_methodology_paper']]
    executed={op:[r['pmcid'] for r in op_rows if r['numerically_executed'][op]] for op in ['A','B','C_batch','D1','D2']}
    phase_stats=[]
    for phase,ids in phases.items():
        rr=[r for r in completed if r['pmcid'] in ids]
        phase_stats.append({'phase':phase,'n_completed':len(rr),'species':dist(rr,'verified_audit_species'),
            'journal_tier':dist(rr,'journal_tier'),'evidence_channel':dist(rr,'evidence_channel'),
            'source_linked_integer_mappings':sum(r['count_evidence_mapping_count'] for r in rr),
            'registered_unresolved_records':sum(r['audit_phase']==phase for r in discrepancies),
            'C_source_reconciliation_available_or_performed':sum(r['audit_phase']==phase and r['count_reconciliation_available_or_performed'] for r in c_rows),
            'numerically_executed':{k:len(set(v)&ids) for k,v in executed.items()}})
    summary={'status':'generated_from_signed_candidate_registry_and_current_audit_JSON',
        'denominator_definitions':{'candidate':'Evidence-availability candidate; not a completed audit.',
           'completed':'One formal audit JSON per unique PMCID; completion does not imply that an operator is executable.','count_evidence':'Source-linked integer mappings; repeated mappings, formula totals and component counts are not independent biological observations.',
           'C':'Raw top-level and raw submode states are retained. Comparable source reconciliation is scope-qualified, distinct from numerical batch decomposition.',
           'discrepancy':'Registered unresolved case; never a confirmed error or an error-prevalence numerator.',
           'independence':'AI-assisted coding with machine/source replay; no independent human double coding and no kappa/AC1 claimed.'},
        'corpus':{'candidate_n':len(candidates),'formal_completed_n':len(completed),'pending_n':len(pending_ids),
          'original_methodology_overlap_n':sum(r['in_original_methodology_paper'] for r in completed),
          'original_methodology_overlap_pmcids':[r['pmcid'] for r in completed if r['in_original_methodology_paper']],
          'external_completed_n':len(completed_external),'candidate_species':dist(candidates,'sampling_species'),
          'completed_species':dist(completed,'verified_audit_species'),'external_completed_species':dist(completed_external,'verified_audit_species'),
          'candidate_tiers':dist(candidates,'journal_tier'),'completed_tiers':dist(completed,'journal_tier'),
          'candidate_channels':dist(candidates,'evidence_channel'),'completed_channels':dist(completed,'evidence_channel'),
          'pending_channels':dist([r for r in candidates if r['formal_audit_status']=='pending'],'evidence_channel'),
          'pending_pmcids':[r['pmcid'] for r in candidates if r['formal_audit_status']=='pending'],
          'nonoverlapping_phase_sets_verified':True,'phase_counts':{k:len(v) for k,v in phases.items()}},
        'phase_details':phase_stats,
        'joint_distributions':{'candidate':cross(candidates,['journal_tier','sampling_species','evidence_channel']),
          'completed':cross(completed,['journal_tier','verified_audit_species','evidence_channel']),
          'external_completed':cross(completed_external,['journal_tier','verified_audit_species','evidence_channel'])},
        'checklist':{'items_per_audit':12,'completed_audit_denominator':len(completed),'item_status_rows':len(checklist),'status_counts':checklist_counts},
        'source_linked_integer_evidence':{'mapping_count':len(ce_rows),'mapping_not_observation':True,
          'source_value_kind_counts':dict(Counter(x['mapping_source_value_kind'] for x in ce_rows)),
          'published_formula_aggregate_mapping_count':len(formula_rows),
          'unique_published_formula_aggregate_cells':len({(x['source_path'],x['sheet'],x['cell']) for x in formula_rows}),
          'formula_sum_constant_verifications_passed':sum(x['formula_verified_as_sum_of_constants'] for x in formula_rows),
          'by_phase':dict(Counter(x['audit_phase'] for x in ce_rows))},
        'operators':{'numerically_executed_counts':{k:len(v) for k,v in executed.items()},'numerically_executed_pmcids':executed,
          'external_numerically_executed_counts':{k:len([p for p in v if not audits[p]['metadata']['in_original_methodology_paper']]) for k,v in executed.items()},
          'raw_top_level_status_counts':{k:dict(Counter(x['raw_status'][k] for x in op_rows)) for k in OPS},
          'C_source_raw_status_counts':dict(Counter(str(x['raw_source_reconciliation_submode']) for x in c_rows)),
          'C_source_comparable_available_or_performed_n':sum(x['count_reconciliation_available_or_performed'] for x in c_rows),
          'C_source_not_available_or_limited_n':sum(not x['count_reconciliation_available_or_performed'] for x in c_rows),
          'C_batch_explicit_raw_status_counts':dict(Counter(str(x['batch_decomposition_raw_status']) for x in c_rows)),
          'C_batch_executed_n':len(executed['C_batch']),
          'C_batch_confirmed_complete_table_n':sum(x['included_in_confirmed_complete_table_summary'] for x in c_rows),
          'C_batch_conditional_quality_hold_n':sum(x['quality_hold_pending_adjudication'] for x in c_rows),
          'C_batch_quality_classification':[{'pmcid':x['pmcid'],'status':x['batch_input_quality_status'],
              'quality_hold_pending_adjudication':x['quality_hold_pending_adjudication'],
              'included_in_confirmed_complete_table_summary':x['included_in_confirmed_complete_table_summary'],
              'basis':x['batch_input_quality_basis'],'source_pointer':x['source_location']} for x in c_rows if x['kitagawa_executable']],
          'D1_two_integer_pairs_available_n':len(d1_pair_rows),
          'D1_integer_pairs_withheld_for_incomplete_benchmark_n':sum(not x['complete_benchmark_qualified_and_executed'] for x in d1_pair_rows),
          'D1_integer_pairs_withheld_pmcids':[x['pmcid'] for x in d1_pair_rows if not x['complete_benchmark_qualified_and_executed']],
          'D1_executed_benchmark_n':len(d1_rows),'D1_strictly_positive_descriptive_contrast_n':sum(x['strictly_positive_full_benchmark'] for x in d1_rows),
          'D1_protocol_positive_claim_n':sum(x['protocol_claim_eligible'] for x in d1_rows),
          'D1_quality_hold_n':sum(x['quality_hold_pending_adjudication'] for x in d1_rows),
          'D1_quality_hold_pmcids':[x['pmcid'] for x in d1_rows if x['quality_hold_pending_adjudication']],
          'D1_eligible_positive_primary_claim_n':sum(x['eligible_for_positive_claim_summary'] for x in d1_rows),
          'D1_eligible_positive_primary_claim_pmcids':[x['pmcid'] for x in d1_rows if x['eligible_for_positive_claim_summary']],
          'B_main_corpus_ready_absence':len(executed['B'])==0,
          'D2_external_ready_absence':not [p for p in executed['D2'] if not audits[p]['metadata']['in_original_methodology_paper']]},
        'unresolved_records':{'registered_record_n':len(discrepancies),'papers_with_registered_records_n':len({x['pmcid'] for x in discrepancies}),
          'by_discrepancy_type':dict(Counter(x.get('discrepancy_type','untyped') for x in discrepancies)),
          'by_phase':dict(Counter(x['audit_phase'] for x in discrepancies)),
          'by_aggregation_class':dict(Counter(x['aggregation_class'] for x in discrepancies)),
          'baseline_v3_body_internal_reporting_records_preserved':sum(x['audit_batch']=='new_body_23' and x.get('discrepancy_type')=='internal_reporting' for x in discrepancies),
          'Shibasaki_PMC11718296_registered_record_n':0,
          'PMC12807875_unconfirmed_cohort_coverage_records':sum(x['pmcid']=='PMC12807875' and x['aggregation_class']=='unresolved_cohort_coverage' for x in discrepancies),
          'eligible_for_error_prevalence_n':0,'error_prevalence':'not_estimated'},
        'source_pointers':{'M1':'Data/M1_candidate_registry_53.json','M4':'Data/M4_completed_audits_53.json','M6_checklist':'Data/M6_checklist_all_formal_audits.json',
          'M6_C':'Data/M6_operator_C_submodes_53.json','M6_D1':'Data/M6_D1_benchmarks_all.json','M6_unresolved':'Data/M6_unresolved_registered_records.json',
          'M6_counts':'Data/M6_direct_count_evidence.json','solver':'reports/all_audits_solver_results.json'},
        'unchanged_baseline_copies':copies,'input_fingerprints':inputs}
    effective=read(root/'reports/round3_effective_external_review.json')
    summary['effective_external_scope']={k:v for k,v in effective.items() if k!='audit_rows'}
    summary['B_D2_contract_availability']=read(root/'reports/B_D2_contract_availability.json')
    tabulate(out,'M6_effective_external_scope',effective['audit_rows'])
    write_json(root/'reports/corpus_summary_round3.json',summary)
    write_json(out/'M7_input_fingerprints_round3.json',inputs)
    tabulate(out,'M7_baseline_copies_unchanged',copies)
    claim_specs=[
      ('evidence_availability_candidates','/corpus/candidate_n','Evidence-availability candidates; all have formal audit records in Round 3.'),
      ('formal_audits_completed','/corpus/formal_completed_n','Unique completed audit JSONs.'),
      ('attachment_candidates_pending','/corpus/pending_n','No pending audit in the frozen candidate pool.'),
      ('external_completed_audits','/corpus/external_completed_n','Exclude both methodology-overlap examples.'),
      ('checklist_status_records','/checklist/item_status_rows','Twelve items per completed audit.'),
      ('source_linked_integer_mappings','/source_linked_integer_evidence/mapping_count','Mappings, not independent observations.'),
      ('source_reconciliation_available_or_performed','/operators/C_source_comparable_available_or_performed_n','Limited definition-only reviews excluded; distinct from batch decomposition.'),
      ('executed_batch_decomposition','/operators/C_batch_executed_n','Numerical result present in recomputed solver output.'),
      ('confirmed_complete_table_batch_decomposition','/operators/C_batch_confirmed_complete_table_n','Executed decomposition with a confirmed complete printed input table; not a claim of human adjudication.'),
      ('conditional_batch_decomposition_quality_hold','/operators/C_batch_conditional_quality_hold_n','Numerical descriptive decomposition retained with unresolved training-split reporting; excluded from confirmed-input interpretation.'),
      ('executed_D1_benchmarks','/operators/D1_executed_benchmark_n','Includes nonpositive descriptive contrasts; does not imply positive-claim collapse.'),
      ('eligible_positive_claim_D1','/operators/D1_eligible_positive_primary_claim_n','Confirmed-in-summary aligned positive claims; a protocol-eligible conditional comparison is held pending denominator adjudication.'),
      ('unresolved_registered_records','/unresolved_records/registered_record_n','No confirmed-error prevalence follows from this count.')]
    claims=[{'claim_id':name,'value':pointer(summary,p),'source':'reports/corpus_summary_round3.json#'+p,'interpretation':note} for name,p,note in claim_specs]
    tabulate(out,'M7_publication_claim_ledger_round3',claims)
    for p in [root/'reports/corpus_summary_round3.json',*out.glob('*.json'),*out.glob('*.csv')]:
        assert not re.search(r'/(?:workspace|mnt|home|root)/|(?:upload|output)/',p.read_text()),p.name
    print(json.dumps({k:summary[k] for k in ['corpus','source_linked_integer_evidence','operators','unresolved_records']},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
