#!/usr/bin/env python3
"""Verify the narrowly authorized final-merge source claims, without changing audits.

Direct source integers, forward sums, and conditional arithmetic are reported
separately. This is a source verification record, not human adjudication.
"""
from __future__ import annotations
import argparse
from fractions import Fraction
import hashlib
import json
from math import comb
from pathlib import Path
import re

import fitz
from lxml import etree
from openpyxl import load_workbook
from pypdf import PdfReader
from scipy.stats import fisher_exact

SOURCES = {
 'tyr_xml': 'downloads_full/objects/38a10a5a9fe4ba15b92b61aa234adde9940b6b06d66d4899267c5719d8587464.xml',
 'tyr_pdf': 'supplemental_fetched_objects/5613ffa349f385022502c2d0ff24754db0fe87d5fd9d39b35b4defa1a2128f38.pdf',
 'score_xml': 'downloads_full/objects/920dff401746d8b55234ac4e35c70ecf61e2a338066abcd1367935e164580a49.xml',
 'score_xlsx': 'downloads_full/objects/7e91ca19b44374261487ca54f1517dc2eca352d763f71aa8ee30f9bb8bdcabe4.xlsx',
 'score_pdf': 'supplemental_fetched_objects/381f01b152377a1bd0e22ec9b6d09c64dc1b302eeb7fc2a8dc43a014b3998795.pdf',
 'oocyte_xlsx': 'downloads_full/objects/ef8eb77931163b524c75a2ce28c778adc872c560848c6e95711c77bd455b7555.xlsx',
 'oocyte_xml': 'downloads_full/objects/b0c3dd6decef1d5f810edff278587642f861f935fd0115638743b8be7a269116.xml',
 'ivf_xml': 'downloads_full/objects/7d82da4aeb52a8bd3edd13f0c454e01445fa8c85293fdb967cc1d076cf0756ac.xml',
}


def normalize(text):
    return ' '.join(text.split())


def exact_fisher_two_sided(table):
    a, b = table[0]; c, d = table[1]
    n1, n2, successes = a+b, c+d, a+c
    denom = comb(n1+n2, successes)
    observed = Fraction(comb(n1, a)*comb(n2, c), denom)
    value = sum((Fraction(comb(n1, x)*comb(n2, successes-x), denom)
                 for x in range(max(0, successes-n2), min(n1, successes)+1)
                 if Fraction(comb(n1, x)*comb(n2, successes-x), denom) <= observed), Fraction())
    assert abs(float(value)-float(fisher_exact(table, alternative='two-sided').pvalue)) < 1e-12
    return value


def verify(root):
    root = Path(root)
    hashes = {}
    for key, rel in SOURCES.items():
        raw = (root/rel).read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        if sha != Path(rel).stem:
            raise ValueError('Original source byte identity failed: '+rel)
        hashes[key] = {'path': rel, 'bytes': len(raw), 'sha256': sha}
    direct, evidence, arithmetic = {}, {}, {}
    trees = {key: etree.parse(str(root/rel)) for key, rel in SOURCES.items() if key.endswith('_xml')}

    def xml(key, xpath):
        nodes = trees[key].xpath(xpath)
        assert len(nodes) == 1
        return normalize(''.join(nodes[0].itertext()))

    def direct_xml(name, value, key, xpath, anchor):
        assert normalize(anchor) in xml(key, xpath)
        direct[name] = value
        evidence[name] = {'source_path': SOURCES[key], 'format': 'jats_xml', 'xpath': xpath,
                          'verbatim_anchor': anchor, 'basis': 'direct_printed_source_literal'}

    # The table has no printed Tyr subtotal. Sum only the directly printed
    # electroporated/blastocyst columns, read independently by two PDF engines.
    pdf_path = root/SOURCES['tyr_pdf']
    layout = PdfReader(pdf_path).pages[14].extract_text(extraction_mode='layout')
    pattern = re.compile(r'^\s*(?:(?:Tyr|Fgf10)\s+)?(?:(?:gRNA\d+|Exon3)\s+)?(\d+)\s+(\d+)\s+(\d+\.\d+)\s*(?:\d+)?\s*$')
    primary_rows = []
    for line in layout.splitlines():
        match = pattern.fullmatch(line)
        if match:
            primary_rows.append((int(match[1]), int(match[2])))
    with fitz.open(pdf_path) as doc:
        words = doc[14].get_text('words')
    nwords = sorted((w for w in words if 235 < w[0] < 250 and 135 < w[1] < 475 and w[4].isdigit()), key=lambda w:w[1])
    bwords = sorted((w for w in words if 320 < w[0] < 335 and 135 < w[1] < 475 and w[4].isdigit()), key=lambda w:w[1])
    secondary_rows = [(int(n[4]), int(b[4])) for n,b in zip(nwords,bwords)]
    assert len(nwords)==len(bwords)==len(primary_rows)==26
    assert primary_rows == secondary_rows
    tyr_rows, fgf_rows = primary_rows[:-2], primary_rows[-2:]
    arithmetic.update(tyr_blastocysts_sum=sum(x[1]for x in tyr_rows), tyr_electroporated_sum=sum(x[0]for x in tyr_rows),
                      fgf10_blastocysts_sum=sum(x[1]for x in fgf_rows), fgf10_electroporated_sum=sum(x[0]for x in fgf_rows))
    assert [arithmetic[k] for k in ('tyr_blastocysts_sum','tyr_electroporated_sum','fgf10_blastocysts_sum','fgf10_electroporated_sum')] == [494,1294,36,70]
    xp='/article/body/sec[2]/sec[1]/p[2]'
    for name, value in [('tyr_text_blastocysts',530),('tyr_text_electroporated',1364)]:
        direct_xml(name,value,'tyr_xml',xp,'approximately 40% (530 out of 1364) in CRISPR-edited mouse embryos')
    assert sum(x[0]for x in primary_rows)==direct['tyr_text_electroporated']
    assert sum(x[1]for x in primary_rows)==direct['tyr_text_blastocysts']
    tyr_inventory=[{'source_path':SOURCES['tyr_pdf'],'page':15,'table':'Supplementary Table 1','data_row_index':i+1,
                    'gene':'Tyr' if i<24 else 'Fgf10','electroporated':n,'blastocyst':b,
                    'column_word_bboxes':{'electroporated':list(nwords[i][:4]),'blastocyst':list(bwords[i][:4])},
                    'independent_readers_agree':True,'basis':'direct_table_row_integers'}
                   for i,(n,b) in enumerate(primary_rows)]

    def direct_cell(name, book, sheet, cell, key):
        value=book[sheet][cell].value
        assert type(value) is int
        direct[name]=value
        evidence[name]={'source_path':SOURCES[key],'format':'xlsx','sheet':sheet,'cell_range':cell,
                        'verbatim_anchor':str(value),'basis':'direct_printed_source_integer'}
    scores=load_workbook(root/SOURCES['score_xlsx'],data_only=True)
    for name,cell in [('training_score3_pregnant','B2'),('training_score3_total','D2'),('training_score2_pregnant','B3'),('training_score2_total','D3')]:
        direct_cell(name,scores,'Figure 6d',cell,'score_xlsx')
    direct_xml('training_all_pregnant',33,'score_xml','/article/body/sec[2]/sec[5]/p[1]/fig',
               'The pregnancy and non-pregnancy groups comprised 33 and 28 embryos')
    arithmetic['training_high_score_pregnant']=direct['training_score3_pregnant']+direct['training_score2_pregnant']
    arithmetic['training_high_score_total']=direct['training_score3_total']+direct['training_score2_total']
    fractions={'score3_among_pregnancies_pct':Fraction(direct['training_score3_pregnant'],direct['training_all_pregnant']),
               'high_score_among_pregnancies_pct':Fraction(arithmetic['training_high_score_pregnant'],direct['training_all_pregnant']),
               'score3_pregnancy_pct':Fraction(direct['training_score3_pregnant'],direct['training_score3_total']),
               'high_score_pregnancy_pct':Fraction(arithmetic['training_high_score_pregnant'],arithmetic['training_high_score_total'])}
    arithmetic.update({key:f'{100*float(value):.2f}' for key,value in fractions.items()})
    assert [arithmetic[k]for k in fractions]==['66.67','93.94','91.67','81.58']
    score_text=xml('score_xml','/article/body/sec[2]/sec[6]/p[4]')
    assert '66.67, 27.27, 6.06, and 0%' in score_text and '93.94%' in score_text
    score_pdf=PdfReader(root/SOURCES['score_pdf'])
    assert '66.67 27.27 6.06 0' in normalize(score_pdf.pages[31].extract_text())
    assert '47.83 43.48 8.69 0' in normalize(score_pdf.pages[34].extract_text())

    oocytes=load_workbook(root/SOURCES['oocyte_xlsx'],data_only=True)
    for name,cell in [('oocyte_N','C8'),('oocyte_M','E8'),('oocyte_B','G8')]:
        direct_cell(name,oocytes,'Supplementary Fig. 5c',cell,'oocyte_xlsx')
    assert oocytes['Supplementary Fig. 5c']['A6'].value=='CKO' and oocytes['Supplementary Fig. 5c']['B8'].value=='Rep3'
    assert [direct[k] for k in ('oocyte_N','oocyte_M','oocyte_B')]==[32,22,23]
    figxp='/article/body/sec[2]/sec[6]/p[1]/fig/caption/p'
    for name,value in [('pooled_CTR_N',26),('pooled_mzKO_N',39)]:
        direct_xml(name,value,'oocyte_xml',figxp,'26 (CTR), 55 (matKO), 28 (patKO), and 39 (mzKO) embryos were analyzed.')
    timecourse={}
    for label in ['CTR','mzKO']:
        rows=[row for row in oocytes['Fig. 4r'] if row[0].value==label]
        assert len(rows)==5 and [row[1].value for row in rows]==['24hpi','48hpi','72hpi','96hpi','120hpi']
        timecourse[label]=[{'cell_range':f'A{row[0].row}:I{row[0].row}','values':[c.value for c in row]}for row in rows]
        assert all(sum(c.value for c in row[2:])==direct['pooled_'+label+'_N'] for row in rows)

    basexp='/article/body/sec[2]/sec[5]/p[8]/table-wrap'
    for name,value,row,col,anchor in [
        ('ivf_transferred',198,1,2,'198'),('ivf_recipients',11,1,3,'11'),('ivf_pregnant_recipients',10,1,4,'10 (90.90%)'),
        ('ivf_births',65,1,5,'65 (36.11%)'),('ivf_live_births',63,1,6,'63 (35.00%)'),
        ('cpi_transferred',108,3,2,'108'),('cpi_live_births',55,3,6,'55e (50.93%)'),
        ('nmn_transferred',90,4,2,'90'),('nmn_births',46,4,5,'46c (51.11%)')]:
        direct_xml(name,value,'ivf_xml',basexp+f'/table/tbody/tr[{row}]/td[{col}]',anchor)
    foot=xml('ivf_xml',basexp+'/table-wrap-foot/p')
    for name,value,anchor in [('cpi_live_birth_printed_p','0.0014','ep = 0.0014'),('nmn_birth_printed_p','0.0040','cp = 0.0040')]:
        direct_xml(name,value,'ivf_xml',basexp+'/table-wrap-foot/p',anchor)
    arithmetic['equal_allocation_embryos_per_recipient']=direct['ivf_transferred']//direct['ivf_recipients']
    assert direct['ivf_transferred'] % direct['ivf_recipients']==0
    arithmetic['conditional_pregnant_recipient_embryos']=direct['ivf_pregnant_recipients']*arithmetic['equal_allocation_embryos_per_recipient']
    conditional_n=arithmetic['conditional_pregnant_recipient_embryos']
    assert conditional_n==180
    percent_checks=[{'endpoint':endpoint,'source_integer_numerator':num,'source_printed_percent':pct,
                     'given_candidate_denominator':conditional_n,'forward_percent':f'{100*num/conditional_n:.2f}',
                     'matches_printed_percent':f'{100*num/conditional_n:.2f}'==pct,'candidate_denominator_is_observed':False}
                    for endpoint,num,pct in [('birth',65,'36.11'),('live_birth',63,'35.00'),('stillbirth',2,'1.11')]]
    fisher=[]
    for label,nt,yt,yc,printed in [('CPI_live_birth',108,55,63,'0.0014'),('NMN_birth',90,46,65,'0.0040')]:
        for nc in [198,conditional_n]:
            table=[[yt,nt-yt],[yc,nc-yc]]
            p=exact_fisher_two_sided(table)
            fisher.append({'comparison':label,'control_denominator':nc,'table':table,'p_rational':str(p),
                           'p_decimal':float(p),'p_rounded_4dp':f'{float(p):.4f}','printed_p':printed,
                           'matches_printed_4dp':f'{float(p):.4f}'==printed,
                           'control_denominator_basis':'direct_printed' if nc==198 else 'explicit_conditional_arithmetic_candidate'})
    assert all(x['matches_printed_4dp']==(x['control_denominator']==198) for x in fisher)

    return {'status':'passed','verification_actor':'tool_inspected','human_adjudication_completed':False,
            'scope':'Only the final-merge claims authorized by the user; no new formal audits or biological observations.',
            'direct_values':direct,'arithmetic_values':arithmetic,'direct_value_evidence':evidence,
            'source_files':hashes,'cross_gene_table_rows':tyr_inventory,
            'cross_gene_aggregation_basis':'Forward sums of directly printed row integers; the gene-specific subtotals are audit calculations, not printed subtotals.',
            'conditioning_checks':{key:{'rational':str(val),'percent':arithmetic[key]}for key,val in fractions.items()},
            'conditioning_scope_note':'The specified training examples match exactly after rounding. Table S10 prints 8.69 for 6/69, which rounds to 8.70; no claim is made that every printed percentage is exact.',
            'fisher_checks':fisher,'conditional_percentage_checks':percent_checks,
            'denominator_180_scope_note':'180 = 10 * (198/11) is an explicitly conditional equal-allocation explanation of the supplied clue. No direct statement of equal 18-embryo allocation per recipient was found in the reviewed JATS or supplementary information. 180 is not a replacement observed risk set and was not inferred by reversing a percentage.',
            'fisher_endpoint_note':'0.0014 is the CPI live-birth comparison; 0.0040 is the NMN birth comparison. They are not both live-birth tests.',
            'oocyte_scope_note':'CKO Rep3 directly prints non-nested margins 32,22,23 for oocytes. This establishes non-nesting in the published numbers, not a longitudinal embryo transition or proof of the authors intended measurement design.',
            'pooled_embryo_timecourse':timecourse,
            'loeo_scope_note':'The CTR and mzKO contrast each has one pooled five-timepoint block and no separate replicate-experiment rows. LOEO for this contrast is undefined; other genotypes do not create replicate rows for CTR or mzKO.',
            'audit_input_replacement_performed':False,'percentage_inversion_performed':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args()
    result=verify(args.root)
    dest=args.root/'reports/merge_source_claim_verification.json'
    dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':result['status'],'direct_values':len(result['direct_values']),
                      'arithmetic_values':len(result['arithmetic_values']),'human_adjudication_completed':False}))


if __name__=='__main__':main()
