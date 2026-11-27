#!/usr/bin/env python3
"""Nominal inter-rater agreement for independently completed GENESIS coding forms.

No source audit or AI result is imported. Blank responses are excluded pairwise;
not_applicable is an observed category. Category sets are fixed before reading
responses. Intervals resample whole papers, preserving all items within a paper.
"""
from __future__ import annotations
import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path
import random

CHECKLIST_NAMES = [
 'source_and_version','analysis_unit_and_linkage','cohort_and_candidate_flow',
 'group_and_phenotype_rule','endpoint_and_observation_window','two_stage_margins',
 'linked_and_unlinked_outcomes','capacities_and_group_totals','batch_and_clustering',
 'source_reconciliation','outcome_by_phenotype_missingness','reproducible_audit_specification']
CHECKLIST_CATEGORIES = ('reported','partly_reported','unreported','not_applicable')
APPLICABILITY_CATEGORIES = ('applicable','not_applicable','undetermined')
SUBMODE_CATEGORIES = ('ready','applicable_missing_inputs','not_applicable')
ELIGIBILITY_CATEGORIES = ('eligible','ineligible','undetermined')


def item_definitions():
    records=[{'item_id':f'checklist_{i:02d}','item_name':name,'coding_domain':'checklist',
              'categories':CHECKLIST_CATEGORIES} for i,name in enumerate(CHECKLIST_NAMES,1)]
    records.extend({'item_id':'operator_'+op+'_applicability','item_name':'operator_'+op+'_applicability',
                    'coding_domain':'operator_applicability','categories':APPLICABILITY_CATEGORIES}
                   for op in ('A','B','C','D'))
    records.extend([
        {'item_id':'operator_C_source_reconciliation','item_name':'operator_C_source_reconciliation',
         'coding_domain':'operator_C_submode','categories':SUBMODE_CATEGORIES},
        {'item_id':'operator_C_batch_decomposition','item_name':'operator_C_batch_decomposition',
         'coding_domain':'operator_C_submode','categories':SUBMODE_CATEGORIES},
        {'item_id':'D1_positive_claim_eligibility','item_name':'D1_positive_claim_eligibility',
         'coding_domain':'D1_eligibility','categories':ELIGIBILITY_CATEGORIES}])
    return records


ITEMS={r['item_id']:r for r in item_definitions()}


def nominal_statistics(a, b, categories):
    """Compute exact point estimates; undefined kappa is None, never zero."""
    if len(a)!=len(b):raise ValueError('Paired vectors differ in length')
    cats=tuple(categories)
    if len(cats)<2 or len(set(cats))!=len(cats):raise ValueError('At least two unique fixed categories required')
    if any(x not in cats for x in list(a)+list(b)):raise ValueError('Unrecognized category')
    n=len(a)
    if n==0:
        return {'n_pairs':0,'n_agree':0,'agreement':None,'cohen_kappa':None,'gwet_ac1':None,
                'exact':{'agreement':None,'cohen_kappa':None,'gwet_ac1':None},
                'undefined_reason':'no_complete_pairs','K_fixed':len(cats)}
    agree=sum(x==y for x,y in zip(a,b));po=Fraction(agree,n)
    pa=[Fraction(a.count(c),n) for c in cats];pb=[Fraction(b.count(c),n) for c in cats]
    pe_kappa=sum(x*y for x,y in zip(pa,pb))
    pbar=[(x+y)/2 for x,y in zip(pa,pb)]
    pe_ac1=sum(p*(1-p) for p in pbar)/ (len(cats)-1)
    kappa=(po-pe_kappa)/(1-pe_kappa) if pe_kappa!=1 else None
    ac1=(po-pe_ac1)/(1-pe_ac1) if pe_ac1!=1 else None
    values={'agreement':po,'cohen_kappa':kappa,'gwet_ac1':ac1}
    return {'n_pairs':n,'n_agree':agree,**{k:float(v) if v is not None else None for k,v in values.items()},
            'exact':{k:f'{v.numerator}/{v.denominator}' if v is not None else None for k,v in values.items()},
            'expected_agreement_cohen':float(pe_kappa),'chance_term_gwet_ac1':float(pe_ac1),
            'K_fixed':len(cats),'undefined_reason':'constant_identical_marginals_for_cohen_kappa' if kappa is None else None}


def load_coder_csv(path):
    """Require the unabridged form; unfilled rows stay rows with empty status."""
    with Path(path).open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.DictReader(stream)
        required={'pmcid','doi','item_id','item_name','coding_domain','status'}
        if not required<=set(reader.fieldnames or []):raise ValueError('Missing form columns')
        result={};by_paper={};dois={}
        for row in reader:
            pid=row['pmcid'].strip();item=row['item_id'].strip();status=row['status'].strip()
            if not pid or item not in ITEMS:raise ValueError('Unknown paper/item identifier')
            key=(pid,item)
            if key in result:raise ValueError('Duplicate paper-item row: '+str(key))
            spec=ITEMS[item]
            if row['item_name']!=spec['item_name'] or row['coding_domain']!=spec['coding_domain']:
                raise ValueError('Form definition changed: '+item)
            if status and status not in spec['categories']:
                raise ValueError('Unrecognized status for '+item+': '+status)
            doi=row['doi'].strip()
            if pid in dois and dois[pid]!=doi:raise ValueError('Inconsistent DOI within paper')
            dois[pid]=doi;result[key]=status;by_paper.setdefault(pid,set()).add(item)
    if not result:raise ValueError('Empty file: expected blank rows rather than no form')
    for pid,items in by_paper.items():
        if items!=set(ITEMS):raise ValueError('Unabridged fixed item set required for '+pid)
    return result,dois


def quantile(values,p):
    """Linear sample quantile (type 7); deterministic, without a statistics library."""
    xs=sorted(values)
    if not xs:return None
    at=(len(xs)-1)*p;lo=int(at);hi=min(lo+1,len(xs)-1)
    return xs[lo]+(xs[hi]-xs[lo])*(at-lo)


def compute_agreement(codes_a, codes_b, *, seed=20261126, bootstrap_reps=4000, confidence=0.95):
    if set(codes_a)!=set(codes_b):raise ValueError('Coder paper/item keys differ; do not silently join subsets')
    if bootstrap_reps<1:raise ValueError('bootstrap_reps must be positive')
    if not 0<confidence<1:raise ValueError('confidence must lie between zero and one')
    papers=sorted({p for p,i in codes_a})
    if not papers:raise ValueError('No form rows supplied')
    for pid in papers:
        if {i for p,i in codes_a if p==pid}!=set(ITEMS):raise ValueError('Fixed item set is incomplete')
    for key in codes_a:
        if codes_a[key] and codes_a[key] not in ITEMS[key[1]]['categories']:raise ValueError('Invalid coder A value')
        if codes_b[key] and codes_b[key] not in ITEMS[key[1]]['categories']:raise ValueError('Invalid coder B value')
    rng=random.Random(seed)
    # A paper draw is reused across every item, preserving within-paper dependence.
    draws=[[rng.choice(papers) for _ in papers] for _ in range(bootstrap_reps)]
    alpha=(1-confidence)/2;records=[]
    for item,spec in ITEMS.items():
        paired=[p for p in papers if codes_a[(p,item)] and codes_b[(p,item)]]
        a=[codes_a[(p,item)] for p in paired];b=[codes_b[(p,item)] for p in paired]
        point=nominal_statistics(a,b,spec['categories'])
        boots={name:[] for name in ('agreement','cohen_kappa','gwet_ac1')}
        if len(paired)>=2:
            for draw in draws:
                usable=[p for p in draw if codes_a[(p,item)] and codes_b[(p,item)]]
                st=nominal_statistics([codes_a[(p,item)] for p in usable],
                                      [codes_b[(p,item)] for p in usable],spec['categories'])
                for name in boots:
                    if st[name] is not None:boots[name].append(st[name])
        intervals={}
        for name,values in boots.items():
            if point[name] is None:
                ci=None;state='point_estimate_undefined'
            elif len(paired)<2:
                ci=None;state='fewer_than_two_complete_paper_clusters'
            elif not values:
                ci=None;state='no_valid_bootstrap_estimates'
            elif min(values)==max(values):
                ci=None;state='degenerate_bootstrap_no_sampling_variation'
            elif len(values)<bootstrap_reps/2:
                ci=None;state='fewer_than_half_bootstrap_estimates_defined'
            else:
                ci=[quantile(values,alpha),quantile(values,1-alpha)];state='percentile_interval'
            intervals[name]={'level':confidence,'interval':ci,'status':state,
                'valid_resamples':len(values),'invalid_resamples':bootstrap_reps-len(values) if len(paired)>=2 else None,
                'bootstrap_estimates_conditioned_on_being_defined':len(values)!=bootstrap_reps and len(paired)>=2}
        records.append({'item_id':item,'item_name':spec['item_name'],'coding_domain':spec['coding_domain'],
            'fixed_categories':list(spec['categories']),'n_paper_clusters':len(papers),
            'n_complete_paper_pairs':len(paired),'n_pairs_excluded_missing':len(papers)-len(paired),
            'n_blank_coder_A':sum(not codes_a[(p,item)] for p in papers),
            'n_blank_coder_B':sum(not codes_b[(p,item)] for p in papers),
            'point_estimates':point,'confidence_intervals':intervals})
    any_complete=any(r['n_complete_paper_pairs'] for r in records)
    return {'analysis_status':'computed_from_complete_pairs' if any_complete else 'awaiting_human_coding_no_complete_pairs',
        'n_papers':len(papers),'n_items':len(ITEMS),'paper_cluster_seed':seed,
        'bootstrap_reps':bootstrap_reps,'confidence_level':confidence,
        'method':{'agreement':'Observed nominal exact agreement among paired nonblank responses.',
                  'cohen_kappa':'(Po - sum_k p_Ak p_Bk) / (1 - sum_k p_Ak p_Bk).',
                  'gwet_ac1':'(Po - Pe_AC1) / (1 - Pe_AC1), Pe_AC1 = sum_k pbar_k(1-pbar_k)/(K-1), pbar=(p_A+p_B)/2.',
                  'categories':'Fixed full nominal category set, including not_applicable; unused categories remain in K.',
                  'missingness':'Empty status is a missing code, not not_applicable; omit only incomplete pairs within an item.',
                  'intervals':'Two-sided percentile paper-cluster bootstrap, type-7 quantiles. Whole-paper draws shared across items. Undefined resamples are disclosed; no CI when fewer than half are defined or the bootstrap has no variation.',
                  'sampling_scope':'Unweighted descriptive agreement within the stratified double-coded sample; not a weighted population estimate across all51 external papers.'},
        'limitations':['Only12 papers are planned. Sparse categories, singleton sampling strata and undefined bootstrap kappas limit precision.',
                       'The unstratified paper-cluster bootstrap describes the reviewed sample; it is not a finite-population design-based confidence interval for the disproportionate stratified sampling scheme.',
                       'Nominal codes have no assumed ordering. No cross-item pooled kappa is calculated.',
                       'AI coding, operator solver outputs and source-discrepancy adjudication are not inputs. Human independent completion is an external procedural requirement.'],
        'items':records}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--coder-a',type=Path,required=True)
    ap.add_argument('--coder-b',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--manifest',type=Path,help='Optional blind manifest to enforce the exact sampled paper/DOI set')
    ap.add_argument('--seed',type=int,default=20261126)
    ap.add_argument('--bootstrap-reps',type=int,default=4000)
    ap.add_argument('--confidence',type=float,default=0.95)
    args=ap.parse_args();a,doi_a=load_coder_csv(args.coder_a);b,doi_b=load_coder_csv(args.coder_b)
    if doi_a!=doi_b:raise ValueError('Coder paper/DOI mapping differs')
    if args.manifest:
        with args.manifest.open(encoding='utf-8-sig',newline='')as f:
            expected={r['pmcid']:r['doi'] for r in csv.DictReader(f)}
        if expected!=doi_a:raise ValueError('Coder paper/DOI set differs from the blind sampling manifest')
    report=compute_agreement(a,b,seed=args.seed,bootstrap_reps=args.bootstrap_reps,confidence=args.confidence)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    csvpath=args.output.with_suffix('.csv')
    rows=[]
    for item in report['items']:
        row={'confidence_level':report['confidence_level'], **{k:item[k] for k in ('item_id','item_name','coding_domain','n_paper_clusters','n_complete_paper_pairs','n_pairs_excluded_missing')}}
        for metric in ('agreement','cohen_kappa','gwet_ac1'):
            row[metric]=item['point_estimates'][metric]
            iv=item['confidence_intervals'][metric]
            row[metric+'_ci_lower']=iv['interval'][0] if iv['interval'] else None
            row[metric+'_ci_upper']=iv['interval'][1] if iv['interval'] else None
            row[metric+'_interval_status']=iv['status']
            row[metric+'_bootstrap_valid']=iv['valid_resamples']
        rows.append(row)
    with csvpath.open('w',encoding='utf-8',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps({'analysis_status':report['analysis_status'],'papers':report['n_papers'],'items':report['n_items'],
                      'human_independence_verified_by_script':False}))


if __name__=='__main__':main()
