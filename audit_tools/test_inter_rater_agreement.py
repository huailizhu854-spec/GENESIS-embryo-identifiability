"""Synthetic-only verification of human agreement utilities; no real coder data."""
from __future__ import annotations
import csv
from fractions import Fraction
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from compute_inter_rater_agreement import (ITEMS,nominal_statistics,compute_agreement,
                                           load_coder_csv,quantile)
from build_blind_coding_package import (constrained_hamilton,choose_sample,FORM_FIELDS)


def forms(n=12):
    return {(f'SYN{p:03d}',item):'' for p in range(n)for item in ITEMS}


def test_hand_calculated_nominal_coefficients():
    # Synthetic two-by-two table: [[30,10],[5,55]].
    a=['yes']*40+['no']*60
    b=['yes']*30+['no']*10+['yes']*5+['no']*55
    r=nominal_statistics(a,b,['yes','no'])
    assert r['n_agree']==85 and r['n_pairs']==100
    assert r['exact']['agreement']=='17/20'
    assert r['exact']['cohen_kappa']=='32/47'
    assert r['exact']['gwet_ac1']=='61/85'


def test_fixed_nominal_K_includes_unobserved_categories():
    a=['reported']*40+['not_applicable']*60
    b=['reported']*30+['not_applicable']*10+['reported']*5+['not_applicable']*55
    r=nominal_statistics(a,b,['reported','partly_reported','unreported','not_applicable'])
    assert r['K_fixed']==4
    assert r['exact']['cohen_kappa']=='32/47'
    assert r['exact']['gwet_ac1']=='37/45'


def test_symmetry_and_nominal_relabelling():
    a=['a','a','b','c','c','a'];b=['a','b','b','a','c','c']
    r=nominal_statistics(a,b,['a','b','c'])
    s=nominal_statistics(b,a,['a','b','c'])
    translate={'a':'z','b':'x','c':'y'}
    t=nominal_statistics([translate[x]for x in a],[translate[x]for x in b],['x','y','z'])
    assert r['exact']==s['exact']==t['exact']


def test_constant_marginals_do_not_invent_kappa():
    r=nominal_statistics(['not_applicable']*12,['not_applicable']*12,
                         ['reported','partly_reported','unreported','not_applicable'])
    assert r['agreement']==1 and r['cohen_kappa']is None and r['gwet_ac1']==1
    a=forms();b=forms()
    for p,item in a:
        if item=='checklist_01':a[(p,item)]=b[(p,item)]='not_applicable'
    r=compute_agreement(a,b,bootstrap_reps=100)['items'][0]
    assert r['confidence_intervals']['cohen_kappa']['interval']is None
    assert r['confidence_intervals']['gwet_ac1']['interval']is None
    assert r['confidence_intervals']['gwet_ac1']['status']=='degenerate_bootstrap_no_sampling_variation'


def test_missing_code_is_not_not_applicable():
    a=forms(4);b=forms(4);item='checklist_01'
    a[('SYN000',item)]=b[('SYN000',item)]='not_applicable'
    a[('SYN001',item)]='reported'
    b[('SYN002',item)]='reported'
    r=compute_agreement(a,b,bootstrap_reps=100)['items'][0]
    assert r['n_complete_paper_pairs']==1
    assert r['n_pairs_excluded_missing']==3
    assert r['point_estimates']['agreement']==1
    assert r['confidence_intervals']['agreement']['interval']is None
    assert r['confidence_intervals']['agreement']['status']=='fewer_than_two_complete_paper_clusters'


def test_blank_real_template_behavior_is_all_null():
    a=forms();b=forms()
    r=compute_agreement(a,b,bootstrap_reps=10)
    assert r['analysis_status']=='awaiting_human_coding_no_complete_pairs'
    for row in r['items']:
        assert row['n_complete_paper_pairs']==0
        assert all(row['point_estimates'][k]is None for k in ['agreement','cohen_kappa','gwet_ac1'])
        assert all(v['interval']is None for v in row['confidence_intervals'].values())


def test_paper_bootstrap_is_deterministic_and_preserves_items():
    a=forms();b=forms()
    cats=['reported','partly_reported','unreported','not_applicable']
    for i in range(12):
        for item in ['checklist_01','checklist_02']:
            a[(f'SYN{i:03d}',item)]=cats[i%4]
            b[(f'SYN{i:03d}',item)]=cats[(i+(1 if i%3==0 else 0))%4]
    r=compute_agreement(a,b,seed=73,bootstrap_reps=300)
    s=compute_agreement(a,b,seed=73,bootstrap_reps=300)
    assert r==s
    first,second=r['items'][:2]
    assert first['confidence_intervals']==second['confidence_intervals']
    for metric in ['agreement','cohen_kappa','gwet_ac1']:
        iv=first['confidence_intervals'][metric]
        assert iv['interval'] is not None
        assert -1<=iv['interval'][0]<=iv['interval'][1]<=1
        assert iv['valid_resamples']+iv['invalid_resamples']==300


def test_quantile_known_linear_interpolation():
    assert quantile([0,2,4,6],0.25)==1.5
    assert quantile([6,4,2,0],0.75)==4.5
    assert quantile([],0.5)is None


def test_invalid_categories_or_unmatched_keys_are_errors():
    with pytest.raises(ValueError):nominal_statistics(['yes'],['typo'],['yes','no'])
    a=forms(2);b=forms(2);b.pop(next(iter(b)))
    with pytest.raises(ValueError):compute_agreement(a,b,bootstrap_reps=10)
    a=forms(2);b=forms(2);a[('SYN000','checklist_01')]='unknown'
    with pytest.raises(ValueError):compute_agreement(a,b,bootstrap_reps=10)


def test_form_duplicate_rows_are_rejected(tmp_path):
    records=[]
    for item,spec in ITEMS.items():
        records.append({'pmcid':'SYN001','doi':'synthetic-only','item_id':item,
                        'item_name':spec['item_name'],'coding_domain':spec['coding_domain'],'status':''})
    path=tmp_path/'synthetic.csv'
    fields=['pmcid','doi','item_id','item_name','coding_domain','status']
    with path.open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(records+[records[0]])
    with pytest.raises(ValueError,match='Duplicate'):load_coder_csv(path)


def test_stratified_allocation_minima_capacity_and_known_quotas():
    counts={'a':19,'b':14,'c':7,'d':5,'e':4,'f':1,'g':1}
    allocation,quota=constrained_hamilton(counts,12)
    assert allocation=={'a':4,'b':3,'c':1,'d':1,'e':1,'f':1,'g':1}
    assert quota['a']==Fraction(76,17)
    assert sum(allocation.values())==12
    assert all(1<=allocation[k]<=counts[k]for k in counts)
    with pytest.raises(ValueError):constrained_hamilton(counts,6)
    with pytest.raises(ValueError):constrained_hamilton(counts,52)


def test_sampling_independent_of_input_order_and_uses_no_AI_state():
    rows=[]
    for i in range(20):
        rows.append({'pmcid':f'SYN{i:03d}','journal_tier':'Tier 1' if i<10 else 'Tier 2',
                     'sampling_species':'mouse','evidence_channel':'synthetic_channel',
                     'ignored_AI_result':'do_not_read'})
    chosen,details=choose_sample(rows,seed=11,total=12)
    reversed_choice,_=choose_sample(list(reversed(rows)),seed=11,total=12)
    changed=[dict(row,ignored_AI_result='changed')for row in rows]
    changed_choice,_=choose_sample(changed,seed=11,total=12)
    assert chosen==reversed_choice==changed_choice
    assert len(chosen)==len(set(chosen))==12
    assert all(r['allocated_n']==6 for r in details)


def test_help_has_no_output_side_effects(tmp_path):
    before=set(tmp_path.iterdir());env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
    for script in ['compute_inter_rater_agreement.py','build_blind_coding_package.py']:
        run=subprocess.run([sys.executable,str(ROOT/'scripts'/script),'--help'],cwd=tmp_path,
                            capture_output=True,text=True,env=env)
        assert run.returncode==0 and 'usage:'in run.stdout
    assert set(tmp_path.iterdir())==before
