#!/usr/bin/env python3
"""Verify the author's bounded final-merge audit edits and immutable inputs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

SCHEMA_SHA = '19134a04c7f20f371a280ddf32b82a321701a0775ecc6860d0449d3bac313280'
POLICY_SHA = '92cd41c834c9cf2e4d387075573e16e0ae95a8935dc86f3b73cf6e19c45c093a'
C_KEY = 'operator_C_batch_and_reconciliation'
ALLOWED = {'PMC13009206', 'PMC13065755', 'PMC12828018'}


def sha(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def differences(old, new, pointer=''):
    if type(old) is not type(new):
        return [pointer]
    if isinstance(old, dict):
        out = []
        for key in sorted(old.keys() | new.keys()):
            child = pointer + '/' + key.replace('~', '~0').replace('/', '~1')
            out += [child] if key not in old or key not in new else differences(old[key], new[key], child)
        return out
    if isinstance(old, list):
        out = []
        for index in range(max(len(old), len(new))):
            child = pointer + '/' + str(index)
            out += [child] if index >= len(old) or index >= len(new) else differences(old[index], new[index], child)
        return out
    return [] if old == new else [pointer]


def verify(root):
    root = Path(root)
    with (root/'provenance/merge_accepted_gpt_manifest.csv').open(newline='') as handle:
        baseline = {x['path']: x for x in csv.DictReader(handle)}
    assert sha(root/'audit_tools/audit_schema.json') == SCHEMA_SHA
    assert sha(root/'provenance/author_approved_source_path_exception.json') == POLICY_SHA
    changed = []
    unchanged = []
    for path in sorted((root/'audits').glob('*.audit.json')):
        pid = path.stem.removesuffix('.audit')
        relative = path.relative_to(root).as_posix()
        if pid not in ALLOWED:
            assert sha(path) == baseline[relative]['sha256'], relative
            unchanged.append(pid)
            continue
        prior = root/'provenance/pre_merge_accepted_gpt'/relative
        assert sha(prior) == baseline[relative]['sha256'], relative
        old, new = json.loads(prior.read_text()), json.loads(path.read_text())
        pointers = differences(old, new)
        prefix = '/operator_inputs/'+C_KEY+'/source_discrepancies'
        if pid == 'PMC12828018':
            assert pointers == [prefix+'/0/note'], pointers
            assert new['operator_inputs'][C_KEY]['source_discrepancies'][0]['note'].startswith(
                old['operator_inputs'][C_KEY]['source_discrepancies'][0]['note'])
        else:
            assert pointers == [prefix+'/1'], pointers
            before = old['operator_inputs'][C_KEY]['source_discrepancies']
            after = new['operator_inputs'][C_KEY]['source_discrepancies']
            assert len(before) == 1 and len(after) == 2 and after[0] == before[0]
        assert old['count_evidence'] == new['count_evidence']
        changed.append({'pmcid':pid, 'changed_json_pointers':pointers,
                        'before_sha256':sha(prior), 'after_sha256':sha(path),
                        'all_integer_mappings_and_operator_inputs_unchanged':True})
    assert len(unchanged) == 50 and len(changed) == 3
    source_names = [x for x in baseline if x.startswith(('downloads_full/objects/',
                    'downloads_run/objects/', 'supplemental_fetched_objects/'))]
    assert len(source_names) == 197
    for name in source_names:
        assert sha(root/name) == baseline[name]['sha256'], name
        assert (root/name).stat().st_size == int(baseline[name]['size_bytes']), name
    accepted_round2 = json.loads((root/'provenance/accepted_round2_audit_hashes.json').read_text())
    assert len(accepted_round2) == 44
    assert all(sha(root/x['path']) == x['sha256'] for x in accepted_round2)
    return {'status':'passed','scope':'Only the three author-specified discrepancy changes',
            'schema_sha256':SCHEMA_SHA,'source_path_exception_sha256':POLICY_SHA,
            'unchanged_audit_count':len(unchanged),'unchanged_audit_pmcids':unchanged,
            'accepted_round2_audits_unchanged':44,'changed_audits':changed,
            'original_source_objects_unchanged':len(source_names),
            'integer_mappings_added_or_changed':0,
            'operator_numerical_inputs_added_or_changed':0,
            'human_adjudication_or_coding_performed':False}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args()
    report=verify(args.root)
    (args.root/'reports/merge_preservation_verification.json').write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))
