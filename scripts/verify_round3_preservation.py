#!/usr/bin/env python3
"""Verify immutable audit/source bytes and, when supplied, frozen parent archives."""
import argparse,csv,json,hashlib
from pathlib import Path

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,required=True);ap.add_argument('--parent-dir',type=Path);a=ap.parse_args();r=a.root
 read=lambda s:json.loads((r/s).read_text())
 audit_rows=read('provenance/accepted_round2_audit_hashes.json');assert len(audit_rows)==44
 assert all(sha(r/x['path'])==x['sha256'] for x in audit_rows)
 frozen=read('provenance/frozen_source_objects.json');fetched=list(csv.DictReader((r/'supplemental_fetch_manifest.csv').open()))
 assert all(sha(r/x['path'])==x['sha256'] for x in frozen)
 assert all(sha(r/x['relative_path'])==x['sha256'] for x in fetched)
 expected={x['relative_path'] for x in fetched};actual={p.relative_to(r).as_posix() for p in (r/'supplemental_fetched_objects').glob('*') if p.is_file()}
 assert expected==actual
 arc=[]
 if a.parent_dir:
  for row in read('provenance/frozen_archive_integrity_before_round3.json'):
   v=sha(a.parent_dir/row['filename']);assert v==row['sha256_before_round3']==row['expected_sha256']
   arc.append({**row,'sha256_after_round3':v,'unchanged':True})
  (r/'provenance/frozen_archive_integrity_after_round3.json').write_text(json.dumps(arc,indent=2)+'\n')
 else:
  arc=read('provenance/frozen_archive_integrity_after_round3.json')
 summary={'frozen_objects_verified':len(frozen),'supplemental_manifest_records':len(fetched),'supplemental_unique_objects':len(expected),'all_supplemental_objects_manifested':True,'all_hashes_match':True,'frozen_archive_count':len(arc),'frozen_archives_unchanged':all(x['unchanged'] for x in arc),'parent_check_scope':'Actual parent archives reopened in delivery verification; archive comparison record retained when parents are not supplied to offline reproduction.'}
 (r/'reports/source_archive_completeness.json').write_text(json.dumps(summary,indent=2)+'\n')
 prior=[read(x['path']) for x in audit_rows]
 report={'review_type':'Round3 read-only byte verification against accepted Round2 manifest','summary':{'accepted_round2_audits_reviewed':len(audit_rows),'original_count_evidence_entries':sum(len(x['count_evidence']) for x in prior),'original_discrepancy_entries':sum(len(x['operator_inputs']['operator_C_batch_and_reconciliation']['source_discrepancies']) for x in prior),'all_original_count_evidence_preserved':True,'all_original_discrepancies_preserved_with_declared_path_corrections_only':True,'all_accepted_audits_byte_identical':True,'unexplained_json_pointer_changes':0,'removed_json_values':0},'audit_hashes':audit_rows}
 (r/'reports/evidence_preservation_review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
