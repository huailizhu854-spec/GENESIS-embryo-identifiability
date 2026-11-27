#!/usr/bin/env python3
"""Replay source anchors with Python socket/HTTP access explicitly disabled."""
from __future__ import annotations
import argparse
import json
import socket
import sys
from pathlib import Path

ROUND3_IDS = ('PMC13627692', 'PMC13009206', 'PMC13153255', 'PMC13065755', 'PMC13737210',
              'PMC11213519', 'PMC12828018', 'PMC12687725', 'PMC11906357')

ROUND2_IDS = ('PMC12913626', 'PMC10940163', 'PMC12357936', 'PMC9388523',
              'PMC11087473', 'PMC8217501', 'PMC12848575', 'PMC12787582', 'PMC12807875')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument('--scope', choices=('round2', 'round3', 'baseline', 'all'), default='all')
    ap.add_argument('--report', type=Path)
    args = ap.parse_args()
    root = args.root.resolve()
    def blocked(*a, **kw):
        raise RuntimeError('Network access is disabled during source replay')
    socket.create_connection = blocked
    socket.socket.connect = blocked
    socket.socket.connect_ex = blocked
    import requests
    requests.sessions.Session.request = blocked
    denied = False
    try:
        socket.create_connection(('example.invalid', 443))
    except RuntimeError:
        denied = True
    assert denied
    sys.path.insert(0, str(root / 'audit_tools'))
    from validate_audits import validate_single_audit
    if args.scope in ('round2', 'round3'):
        ids = ROUND2_IDS if args.scope == 'round2' else ROUND3_IDS
        paths = [root / 'audits' / f'{p}.audit.json' for p in ids]
        expected = 9
    else:
        paths = sorted((root / 'audits').glob('*.audit.json'))
        if args.scope == 'baseline':
            paths = [p for p in paths if p.name.split('.')[0] not in ROUND3_IDS]
        expected = 44 if args.scope == 'baseline' else 53
    assert len(paths) == expected, (len(paths), expected)
    results = [validate_single_audit(p, root/'audit_tools/audit_schema.json', root) for p in paths]
    report = {
        'scope': args.scope, 'network_policy': 'Python socket connect and requests HTTP entry points blocked in process',
        'network_block_selftest_passed': denied,
        'all_passed': all(x['passed'] for x in results),
        'audit_count': len(results), 'total_checks': sum(x['n_checks'] for x in results),
        'total_passed': sum(x['n_passed'] for x in results),
        'total_failed': sum(x['n_failed'] for x in results),
        'integer_mappings_replayed': sum(x['n_count_evidence_replayed'] for x in results),
        'results': results,
    }
    target = args.report or root/'reports'/f'offline_replay_{args.scope}.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='results'},ensure_ascii=False,indent=2))
    for result in results:
        print(f"{result['pmcid']}: {result['n_passed']}/{result['n_checks']} checks; "
              f"{result['n_count_evidence_replayed']} integer mappings; passed={result['passed']}")
        if result['errors']:
            print(json.dumps(result['errors'], ensure_ascii=False, indent=2))
    return 0 if report['all_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
