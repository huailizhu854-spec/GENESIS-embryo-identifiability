#!/usr/bin/env python3
"""Describe contract availability without estimating author under-reporting prevalence."""
import argparse,json,csv
from pathlib import Path
from collections import Counter
KEYS=('S_pos','F_neg','a_known_pheno_pos_in_S','u_unknown_in_S')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);a=ap.parse_args();r=a.root
 rows=[]
 for p in sorted((r/'audits').glob('*.audit.json')):
  j=json.loads(p.read_text());m=j['metadata'];o=j['operator_inputs'];b=o['operator_B_unlinked_failures'];d=o['operator_D_selection_and_missing_phenotype'];z=d.get('D2_counts') or {}
  rows.append({'pmcid':m['pmcid'],'external':not m['in_original_methodology_paper'],'B_execution_status':b['execution_status'],'B_reason':b['reason'],'B_missing_inputs':b.get('missing_inputs',[]),'D2_status':d.get('D2_status','not_separately_coded'),'D_overall_reason':d['reason'],'D_missing_inputs':d.get('missing_inputs',[]),'D2_direct_integer_fields':{k:type(z.get(k)) is int for k in KEYS},'D2_complete_four_field_tuple':all(type(z.get(k)) is int for k in KEYS),'D2_claim_scope':'Availability in formal audit fields; not a claim that every nonexecuted design should report these quantities.','source_audit':f'audits/{m["pmcid"]}.audit.json','B_pointer':'/operator_inputs/operator_B_unlinked_failures','D_pointer':'/operator_inputs/operator_D_selection_and_missing_phenotype'})
 ext=[x for x in rows if x['external']]
 summary={'external_audit_n':len(ext),'B_status_counts':dict(Counter(x['B_execution_status'] for x in ext)),'B_potential_missing_input_ids':[x['pmcid'] for x in ext if x['B_execution_status']=='applicable_missing_inputs'],'D2_complete_tuple_n':sum(x['D2_complete_four_field_tuple'] for x in ext),'D2_direct_field_availability':{k:sum(x['D2_direct_integer_fields'][k] for x in ext) for k in KEYS},'denominator_caution':'These are contract/coding availability counts. Missing execution is not automatically deficient reporting: complete linkage, absent transfer design, destructive assays, continuous phenotypes, graphical tables and incompatible cohorts have distinct meanings. No reporting-defect prevalence is estimated.','human_confirmed':False}
 (r/'Data/M6_B_D2_contract_availability.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
 with (r/'Data/M6_B_D2_contract_availability.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in row.items()} for row in rows)
 (r/'reports/B_D2_contract_availability.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
