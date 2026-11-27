#!/usr/bin/env python3
"""Validate Part B before any complete-corpus delivery work."""
import argparse,json,re
from pathlib import Path
from round3_contract import verify_schema_lock,validate_new_audit_identity_and_c,ROUND3_EXPECTED,sha256

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);a=ap.parse_args();r=a.root.resolve()
 read=lambda name:json.loads((r/name).read_text())
 verify_schema_lock(r);assert read('reports/part_a_gate.json')['status']=='passed'
 old=read('provenance/accepted_round2_audit_hashes.json');assert len(old)==44
 assert all(sha256(r/x['path'])==x['sha256'] for x in old)
 primary=read('reports/offline_replay_all.json');secondary=read('reports/independent_source_replay_all.json')
 assert primary['all_passed'] and primary['audit_count']==53 and primary['total_failed']==0
 assert secondary['passed'] and secondary['scope']['audit_count']==53
 assert all(sha256(r/f"audits/{x['pmcid']}.audit.json")==x['audit_sha256'] for x in secondary['papers'])
 solver=read('reports/all_audits_solver_results.json');assert len(solver)==53
 new=[]
 for pid in ROUND3_EXPECTED:
  d=read(f'audits/{pid}.audit.json');validate_new_audit_identity_and_c(d)
  assert len(d['checklist_audit'])==12 and len(d['count_evidence'])>0
  o=d['operator_inputs'];s=solver[pid]['operators'];z={}
  for k,v in [('A','operator_A_unpaired_margins'),('B','operator_B_unlinked_failures')]:
   if o[v]['execution_status']=='ready':
    so=s[k].get('pooled',s[k]);assert so.get('feasible');z[k]=True
  if o['operator_C_batch_and_reconciliation']['submode_status']['batch_decomposition']=='ready':assert s['C']['executed'] and s['C']['kitagawa']['feasible'];z['C_batch']=True
  dd=o['operator_D_selection_and_missing_phenotype']
  if dd['execution_status']=='ready':
   assert 'D1' in s['D'] or 'D2' in s['D'];assert solver[pid]['gamma_sensitivity'];z['D']=True
  new.append({'pmcid':pid,'integer_mappings':len(d['count_evidence']),'ready_numerical_modes_verified':z})
 text=(r/'reports/offline_pytest_round3_part_b.log').read_text();assert re.search(r'112 passed',text) and not re.search(r'\d+ failed',text)
 gate={'stage':'Round 3 Part B','status':'passed','schema_unchanged':True,'old_44_audits_byte_identical':True,'new_audits':new,'audit_count':53,'primary_replay':{'checks':primary['total_checks'],'failed':0},'independent_replay':secondary['summary'],'offline_tests_passed':112,'next_authorized_stage':'Part C','human_review_status':'Not performed; machine source replay is not independent human coding.'}
 (r/'reports/part_b_gate.json').write_text(json.dumps(gate,indent=2)+'\n');print(json.dumps(gate,indent=2))
if __name__=='__main__':main()
