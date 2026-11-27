"""Account for the fixed screening cohort by PMCID without changing any admission decisions."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

POOL = 'provenance/selection_history/full_probe_records.csv'
REGISTRY = 'Data/M1_candidate_registry_53.json'
BODY = 'Data/M2_body_table_screening_33.json'
ATTACHMENTS = 'Data/M3_attachment_review_5.csv'
REASONS = {
    'no_discoverable_numeric_attachment': 'no_attachment',
    'numeric_attachment_not_verified': 'unverified_attachment',
    'no_endpoint_header_or_caption_link': 'no_endpoint_link',
    'fulltext_scope_rule_not_met': 'fulltext_scope',
    'no_matching_cloud_version': 'no_version',
}

def read_rows(path):
    if path.suffix == '.json':
        return json.loads(path.read_text(encoding='utf-8'))
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))

def index(rows, field):
    result = {row[field]: row for row in rows}
    if len(result) != len(rows) or not all(result):
        raise ValueError('Missing or duplicated paper identifier in the screening ledger')
    return result

def build_screening_flow(root: Path):
    initial = index(read_rows(root / POOL), 'pmcid')
    registry = index(read_rows(root / REGISTRY), 'pmcid')
    body = index(read_rows(root / BODY), 'pmcid')
    attachment = index(read_rows(root / ATTACHMENTS), 'PMCID')
    spreadsheet = {p for p,r in registry.items() if r['evidence_channel']=='supplement_xlsx_csv'}
    body_admitted = {p for p,r in registry.items() if r['evidence_channel']=='body_jats_table_wrap'}
    initial_pass = {p for p,r in initial.items() if r['technical_pass']=='True' and r['selected']=='True'}
    assert spreadsheet == initial_pass
    assert set(registry) == spreadsheet | body_admitted
    assert body_admitted == {p for p,r in body.items() if r['status']=='yes'}
    assert set(registry) | set(body) | set(attachment) <= set(initial)
    assert not (spreadsheet & body.keys() or spreadsheet & attachment.keys() or body.keys() & attachment.keys())
    assert all(r['attempted']=='True' for r in initial.values())
    assert all(r['eligible_integer_endpoint_table'] in ('no','no_in_cached_xlsx') for r in attachment.values())
    statuses = Counter(r['status'] for r in body.values())
    assert set(statuses) == {'yes','no','undetermined'}
    rows = []
    outside = set(initial) - spreadsheet - set(body) - set(attachment)
    reasons = Counter(initial[p]['failure_detail'] for p in outside)
    assert not (set(reasons) - REASONS.keys())
    for pmcid, item in sorted(initial.items(), key=lambda kv:int(kv[1]['shortlist_rank'])):
        if pmcid in spreadsheet:
            disposition = 'admitted_spreadsheet'
        elif pmcid in body:
            disposition = 'body_table_' + body[pmcid]['status']
        elif pmcid in attachment:
            disposition = 'attachment_recheck_no_admission'
        else:
            disposition = 'initial_screen_only'
        rows.append({'shortlist_rank':item['shortlist_rank'], 'pmcid':pmcid, 'doi':item['doi'],
                     'original_screen_status':item['ledger_status'], 'original_reason':item['failure_detail'],
                     'documented_route':disposition, 'in_candidate_registry':pmcid in registry})
    counts = {'pool':len(initial),'admitted':len(registry),'spreadsheet':len(spreadsheet),
              'initial_not_admitted':len(initial)-len(spreadsheet),'body_screened':len(body),
              'body_yes':statuses['yes'],'body_no':statuses['no'],'body_unresolved':statuses['undetermined'],
              'attachment_recheck':len(attachment),'no_secondary_review':len(outside),
              **{name:reasons[key] for key,name in REASONS.items()}}
    assert counts['pool']==counts['admitted']+statuses['no']+statuses['undetermined']+len(attachment)+sum(reasons.values())
    assert counts['initial_not_admitted']==len(body)+len(attachment)+len(outside)
    files = [POOL,REGISTRY,BODY,ATTACHMENTS]
    result = {'unit':'one distinct paper per PMCID','counts':counts,
              'scope':'initial_screen_only means no documented M2/M3 secondary review; original screen codes do not adjudicate scientific eligibility.',
              'source_sha256':{n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in files}}
    report=root/'reports/screening_flow_round6.json'
    report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    with (root/'reports/screening_disposition_round6.csv').open('w',encoding='utf-8',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    return counts
