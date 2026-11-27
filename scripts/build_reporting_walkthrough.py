"""Generate the S2 teaching example directly from a locked audit and its bilateral record."""
import argparse
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

from build_reporting_templates import write_csv
from reporting_template_fields import C, UNITS

CASE = 'PMC13065755'
RECORD = CASE+':C:01'
RECEIPT = 'reports/reporting_training_tube_counts.json'
QUICK = """Choose the row that matches your records before submitting a cohort report. Each blank CSV has a matching worksheet in the reporting workbook.

| Study scenario and missingness | Operator and template | Minimum integer counts to preserve | Common pitfall avoided |
|---|---|---|---|
| Two developmental assessments in the same cohort, with pairing unavailable | A · Stage margins | Per group and stratum, enrollment N, earlier count M and later count B. Give both windows and any known overlap. | Treating stage totals as an observed transition. |
| Known failures have lost their group labels | B · Unlinked failures | Linked totals and successes in each arm, eligible capacities, shared known failures H and the separate unknown-outcome count. | Pooling missing outcomes with known failures. |
| Rates differ across periods or strata, or two sources report conflicting counts | C · Strata and reconciliation | Linked total and successes in each group–stratum cell, shared H and applicable capacities. For discrepancies, keep both counts, definitions and locators. | Pooling strata or silently choosing one published value. |
| Failure labels may be lost, or phenotype assays cover only part of a cohort | D · D1 tuple or D2 phenotypes | D1 uses (n₁, y₁, n₀, y₀). D2 needs both outcome totals and phenotype-positive, negative and unmeasured counts within each. | Treating a stress test as observed label loss or unmeasured phenotypes as negative. |

**Keep one unit.** Record whether you count oocytes, zygotes, embryos, transfer attempts, treatment cycles or recipients. Use the same unit in numerators, denominators and both arms.

**Distinguish three states.** Write `null` for an unavailable count, `0` for a verified zero and `NA` for an inapplicable field. Record outcome and observation window together.

**Preserve both sources.** Attach a locator and a short anchor to each side of a conflict. Keep the original values and state which record would distinguish the alternatives."""
SCHEMA_TEXT = """Use the CSV or its matching workbook tab. The field dictionary specifies the accepted values and cross-field checks for every column. The blank sheets contain headers only.

**A · Stage margins.** Use one row per experiment, subtype and arm. State snapshot or cumulative semantics and whether nesting is verified. For an unpaired intersection, leave its value as `null`. A supplied overlap must lie between max(0, M+B−N) and min(M,B). Verified nesting makes the overlap equal to B. A shared cohort must be established before computing a contrast.

**B · Unlinked failures.** Use one row per group. Linked successes cannot exceed linked transfers. The single H is shared by both arms. Recovered subtotals constrain the same pool and the eligible group capacities. Record loss to follow-up separately.

**C · Strata and reconciliation.** Set `record_submode` on each row. For decomposition, supply a consistent pair of groups and stratum keys, their denominators, outcomes, H and any active capacity constraints. For a source comparison, enter both locators, definitions, named counts and short anchors. Use `NA` in fields specific to the other submode. The qualification column records a conditional source split.

**D · Failure labels and missing phenotypes.** The D1 dictionary tuple uses the linked group totals and successes with a fixed orientation. For D2 the positive-outcome counts obey a + u + b = S, and the negative-outcome counts obey c + d + m = F. Each side counts the phenotype-positive, unmeasured and phenotype-negative cells as defined in the dictionary. Supply the phenotype rule, outcome window and joint enrollment frame.

Open `GENESIS_Embryo_Reporting_Templates_Blank.xlsx` or the four operator CSVs under `templates/`. The field dictionary and filled example are provided as separate CSVs."""

def read(root,name):
    return json.loads((root/name).read_text(encoding='utf-8'))

def fingerprint(file):
    with file.open('rb') as handle:
        return hashlib.file_digest(handle,'sha256').hexdigest()

def tube_summary(root, source, capture):
    raw=root/source['path']
    target=root/RECEIPT
    if raw.is_file():
        from openpyxl import load_workbook
        if fingerprint(raw)!=source['sha256']:
            raise ValueError('Published training workbook fingerprint changed.')
        book=load_workbook(raw, read_only=True, data_only=True)
        try:
            rows=book['Training set'].values
            header=[' '.join(str(v).split()).casefold() for v in next(rows)]
            ti=header.index('culture medium tube number')
            oi=header.index('clinical pregnancy')
            ids=[]; outcomes=[]
            for row in rows:
                if any(v is not None for v in row):
                    ids.append(row[ti]);outcomes.append(row[oi])
            if any(x in (None,'') for x in ids) or any(type(o) is not int or o not in (0,1) for o in outcomes):
                raise ValueError('Missing sample key or nonbinary clinical outcome in the training worksheet.')
            receipt={'study_id':CASE,'published_file':source['original_filename'],'source_path':source['path'],
                     'sha256':source['sha256'],'sheet':'Training set','key_column':header[ti],
                     'outcome_column':header[oi],'records':len(ids),'unique_tube_numbers':len(set(ids)),
                     'clinical_pregnancy':outcomes.count(1),'nonpregnancy':outcomes.count(0)}
        finally:
            book.close()
        if target.exists():
            if read(root,RECEIPT)!=receipt:
                raise ValueError('Source replay differs from the archived aggregate receipt.')
        elif capture:
            target.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8',newline='\n')
        else:
            raise FileNotFoundError('Restore the archived aggregate receipt or run with --capture-source-summary.')
    else:
        if capture:
            raise FileNotFoundError('Capturing a new receipt requires the frozen original workbook.')
        receipt=read(root,RECEIPT)
    if receipt['sha256']!=source['sha256'] or receipt['source_path']!=source['path']:
        raise ValueError('Aggregate receipt belongs to a different source version.')
    return receipt

def make(root, capture=False):
    audit_path=f'audits/{CASE}.audit.json'
    audit=read(root,audit_path)
    op=audit['operator_inputs']['operator_C_batch_and_reconciliation']
    record=next(x for x in read(root,'adjudication/adjudication_workbench.json')['records'] if x['record_id']==RECORD)
    original=op['source_discrepancies'][0]
    if (fingerprint(root/audit_path)!=record['original_audit_sha256'] or record['original_record']!=original
            or record['human_final_verdict'] or record['adjudication_status']!='unresolved_pending_human_review'):
        raise ValueError('Bilateral record, audit fingerprint or evidence state has changed.')
    solver=read(root,'reports/all_audits_solver_results.json')[CASE]['operators']['C']
    H=int(re.search(r'\bH\s*=\s*(\d+)',op['reason']).group(1))
    if H!=0 or 'H=0' not in solver['completion_scope']:
        raise ValueError('This example describes the complete-table numerical submode only.')
    unit=op['unit']
    if unit not in UNITS:
        raise ValueError('The frozen operator unit is outside the reporting contract.')
    training_file=next(r for r in audit['metadata']['source_files'] if 'MOESM5_ESM.xlsx' in r['original_filename'])
    tube=tube_summary(root,training_file,capture)
    base={f.name:'NA' for f in C}
    base.update(study_id=CASE,comparison_id=RECORD,analysis_unit=unit,analysis_unit_context='human_single_blastocyst_transfer')
    cells=op['batches_and_strata']
    rows=[]; totals=[]; positive=[]; fractions=[]
    for q in (0,1):
        qq=str(q); total=0; success=0; parts=[]
        for cell in cells:
            ev=cell if q==0 else cell['additional_evidence'][0]
            n,y=cell['l'+qq],cell['y'+qq]
            if not (type(n) is int and type(y) is int and 0<=y<=n and n>0):
                raise ValueError('Invalid source cell.')
            score=cell['stratum_id'].rsplit('_',1)[1]
            row=dict(base,record_submode='stratum_decomposition',group_or_period_q=q,
                     group_label=cell[f'group_{q}_label'],stratum_k=score,stratum_label=cell['stratum_id'],
                     linked_units_ell_qk=n,successes_y_qk=y,shared_unlinked_failures_H=H,
                     qualification_status='conditional_unresolved_source_split',source_locator=ev['source_location'])
            rows.append(row);total+=n;success+=y;parts.append((n,y))
        totals.append(total);positive.append(success);fractions.append(parts)
    va=record['original_values']['value_a'];vb=record['original_values']['value_b']
    na,nb=sum(va.values()),sum(vb.values())
    if (tube['records']!=tube['unique_tube_numbers'] or nb!=tube['records'] or positive[0]!=vb['clinical_pregnancy']
            or any(tube[k]!=vb[k] for k in vb) or na!=nb or nb!=totals[0]):
        raise ValueError('The example source counts do not reconcile as documented.')
    a=record['side_a']['quote_blocks'][0];bl=record['side_b']['quote_blocks'][0]
    min_evidence=('Tube-linked retrospective hospital enrolment/screening log and original day-30 transvaginal '
                  'ultrasound clinical-pregnancy records, or formal author clarification/erratum identifying the training list.')
    side_a={**va,'total':na};side_b={**vb,'total':nb,'unique_medium_tube_numbers':tube['unique_tube_numbers']}
    rows.append(dict(base,record_submode='source_reconciliation',group_or_period_q=0,group_label=cells[0]['group_0_label'],
                     discrepancy_type=record['original_discrepancy_type'],
                     side_a_source=a['source_location'],side_a_conditioning_or_metric='Retrospective training enrollment by clinical pregnancy',
                     side_a_counts=json.dumps(side_a,separators=(',',':')),side_a_verbatim_anchor=a['verbatim_anchor'],
                     side_b_source=bl['source_location']+' | '+training_file['path']+' :: Training set columns B and M',
                     side_b_conditioning_or_metric='Training clinical pregnancy and nonpregnancy by transferred blastocyst',
                     side_b_counts=json.dumps(side_b,separators=(',',':')),side_b_verbatim_anchor=bl['verbatim_anchor'],
                     resolution_status='unresolved_by_arithmetic_alone',minimum_records_needed_for_adjudication=min_evidence,
                     source_locator='adjudication/adjudication_workbench.json :: '+RECORD))
    delta=100*(Fraction(positive[1],totals[1])-Fraction(positive[0],totals[0]))
    within=composition=Fraction(0)
    for (n0,y0),(n1,y1) in zip(*fractions):
        w0,w1=Fraction(n0,totals[0]),Fraction(n1,totals[1])
        r0,r1=Fraction(y0,n0),Fraction(y1,n1)
        within+=50*(w0+w1)*(r1-r0);composition+=50*(r0+r1)*(w1-w0)
    exact=(delta,within,composition)
    stored=solver['kitagawa']['linked_only']
    keys=('Delta_C','W_C','Q_C')
    if delta!=within+composition or any(n!=Fraction(stored[k]['pp_rational']) for k,n in zip(keys,exact)):
        raise ValueError('Exact Kitagawa identity differs from the frozen solver.')
    disp=[stored[k]['pp_rounded'] for k in keys]
    rows[-1]['minimum_records_needed_for_adjudication'] += (
        f' The table-based difference ({disp[0]} percentage points) and its within-stratum ({disp[1]}) '
        f'and composition ({disp[2]}) components remain conditional until the two training splits are reconciled.')
    schema_start='## Template schema reference'
    walk=['## A training cohort with conflicting counts','',
          f'The published study ({CASE}, DOI {audit["metadata"]["doi"]}) reports one blastocyst per transfer. The frozen audit counts embryos. The example records `analysis_unit={unit}` and `analysis_unit_context=human_single_blastocyst_transfer`. The outcome is clinical pregnancy, defined by an intrauterine gestational sac on transvaginal ultrasound 30 days after transfer.','',
          '**1. Reconstruct the reported strata.** Read the training integers from Source Data Figure 6d (also Table S7) and the validation integers from Figure 7f (also Table S10). Each entry below is clinical pregnancies / transferred blastocysts.','',
          '| Metabolic score | Training cohort | Validation cohort |','|---|---:|---:|']
    for i,cell in enumerate(cells):
        (n0,y0),(n1,y1)=fractions[0][i],fractions[1][i]
        walk.append(f"| {cell['stratum_id'].rsplit('_',1)[1]} | {y0}/{n0} | {y1}/{n1} |")
    walk+= [f'| **All scores** | **{positive[0]}/{totals[0]}** | **{positive[1]}/{totals[1]}** |','',
            f'Across both tables there are {sum(totals)} transferred blastocysts. Use H = {H} for these complete printed tables. Failure capacity is structurally inapplicable to this calculation.','',
            f'**2. Record both training splits as reported.** Methods gives {va["clinical_pregnancy"]} clinical pregnancies and {va["nonpregnancy"]} nonpregnancies (total {na}). The Figure 5 caption gives {vb["clinical_pregnancy"]} and {vb["nonpregnancy"]} (total {nb}). The published Training set worksheet contains {tube["unique_tube_numbers"]} distinct culture-medium tube numbers and reproduces the caption split. The matching totals leave the Methods discrepancy open.','',
            f'**3. Qualify the decomposition.** Conditional on the source-table split, validation minus training is {disp[0]} percentage points. The within-stratum component is {disp[1]} and the composition component is {disp[2]} percentage points. These describe the two reported cohorts. The retrospective enrollment mechanism limits generalization.','',
            f'**4. State the minimum evidence.** Obtain the tube-linked retrospective hospital enrollment log and day-30 ultrasound outcomes, or a formal author clarification or erratum linking the Methods split to the training list. Keep both values in record `{RECORD}` with status `unresolved_by_arithmetic_alone`.','',
            'The example CSV preserves the source sheet/cells and both XML locators. The public aggregate replay receipt records the frozen workbook fingerprint and counts, without individual tube identifiers.']
    quick='# Reporting embryo cohorts\n\n'+QUICK+'\n'
    s2=('# S2 Text. Reporting embryo cohorts\n\n## Researcher quick-start\n\n'+QUICK+'\n\n'
        +schema_start+'\n\n'+SCHEMA_TEXT+'\n\n'+'\n'.join(walk)+'\n')
    return rows,quick,s2

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--output-dir',type=Path,help='Publication root for generated teaching materials.')
    p.add_argument('--capture-source-summary',action='store_true',help='Create an aggregate-only receipt from the exact original, when absent.')
    args=p.parse_args(); root=args.root.resolve(); dest=(args.output_dir or root).resolve()
    rows,quick,s2=make(root,args.capture_source_summary)
    templates=dest/'templates';templates.mkdir(parents=True,exist_ok=True)
    columns=[f.name for f in C]
    write_csv(templates/'EXAMPLE_PMC13065755_C01_Filled.csv',columns,([r[n] for n in columns] for r in rows))
    (templates/'QUICKSTART_FOR_EMBRYO_RESEARCHERS.md').write_text(quick,encoding='utf-8',newline='\n')
    (dest/'S2_Text_QuickStart_and_Reporting_Templates.md').write_text(s2,encoding='utf-8',newline='\n')
    print('Verified example rows:',len(rows))

if __name__=='__main__':
    main()
