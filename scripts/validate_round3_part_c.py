#!/usr/bin/env python3
"""Gate complete-corpus aggregation, human-review preparation and public staging."""
import argparse,csv,json,hashlib
from pathlib import Path

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);a=ap.parse_args();r=a.root.resolve()
 read=lambda f:json.loads((r/f).read_text())
 assert read('reports/part_b_gate.json')['status']=='passed'
 s=read('reports/corpus_summary_round3.json');c=s['corpus'];assert (c['candidate_n'],c['formal_completed_n'],c['pending_n'],c['external_completed_n'])==(53,53,0,51)
 registry=list(csv.DictReader((r/'Data/M1_candidate_registry_53.csv').open()));assert len(registry)==53 and all(x['formal_audit_status']=='completed' for x in registry)
 checklist=read('Data/M6_checklist_all_formal_audits.json');assert len(checklist)==636
 assert len({(x['pmcid'],x['item_id']) for x in checklist})==636
 sols=read('reports/all_audits_solver_results.json');assert set(sols)=={x['pmcid'] for x in registry}
 for k in ('A','B','C_batch','D1','D2'):
  assert len(s['operators']['numerically_executed_pmcids'][k])==s['operators']['numerically_executed_counts'][k]
 d1=read('Data/M6_D1_benchmarks_all.json');assert len(d1)==s['operators']['D1_executed_benchmark_n']
 for row in d1:assert 'D1' in sols[row['pmcid']]['gamma_sensitivity']
 eff=read('reports/round3_effective_external_review.json');assert eff['expansion_triggered_under_frozen_applicability_wording']==(eff['counts']['effective_external_applicability_scope']<50)
 assert not eff['expansion_performed']
 blind=read('reports/blind_coding_package_validation.json');assert blind['passed'] and not blind['human_coding_completed']
 for entry in blind['files']:
  assert hashlib.sha256((r/entry['path']).read_bytes()).hexdigest()==entry['sha256']
 adj=read('reports/adjudication_workbench_validation.json');assert adj['status']=='passed' and adj['both_sides_replayed_records']==len(read('Data/M6_unresolved_registered_records.json'))
 wb=list(csv.DictReader((r/'adjudication/adjudication_workbench.csv').open()))
 assert len(wb)==s['unresolved_records']['registered_record_n']
 assert all(not x[k] for x in wb for k in ('human_final_verdict','human_reviewer_id','signed_date'))
 assert s['unresolved_records']['registered_record_n']==33
 assert s['unresolved_records']['papers_with_registered_records_n']==24
 assert s['unresolved_records']['by_discrepancy_type']=={'internal_reporting':26,'source_vs_text':7}
 assert (s['operators']['C_batch_executed_n'],s['operators']['C_batch_confirmed_complete_table_n'],s['operators']['C_batch_conditional_quality_hold_n'])==(2,1,1)
 assert s['operators']['D1_quality_hold_pmcids']==['PMC12828018']
 public=read('reports/part_c_public_staging.json');assert public['passed']
 stage=r/'public_repo_staging'
 if not stage.is_dir():assert (r/'public_repo_marker.json').is_file();stage=r
 for name in ('README.md','LICENSE','CITATION.cff','pyproject.toml','requirements.lock','Dockerfile','THIRD_PARTY_DATA_POLICY.md','scripts/reproduce_all.py'):assert (stage/name).is_file()
 rep={'stage':'Round 3 Part C','status':'passed','formal_completed_n':53,'external_formal_n':51,'checklist_items':636,'C_summary_uses_submode_crosswalk':True,'D1_executions_with_gamma_records':len(d1),'effective_external_scope':eff['counts'],'expansion_triggered':eff['expansion_triggered_under_frozen_applicability_wording'],'unresolved_workbench_records':len(wb),'human_adjudication_completed':False,'blind_sample_n':blind['sample_n'],'human_coding_completed':False,'public_repository_ready_to_push':True,'public_repository_published':False,'next_authorized_stage':'Part D'}
 (r/'reports/part_c_gate.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
if __name__=='__main__':main()
