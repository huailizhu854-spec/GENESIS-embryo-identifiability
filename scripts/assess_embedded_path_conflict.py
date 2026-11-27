#!/usr/bin/env python3
"""Read-only classification of strict path-scan hits in original workbooks.

Path values and source-author usernames are never written to the report. This
script does not alter source files, waive a gate or change the scanner.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
import zipfile
import re


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, required=True)
    ap.add_argument('--scan', type=Path, required=True)
    args = ap.parse_args()
    root = args.root.resolve()
    scan = json.loads(args.scan.read_text())
    manifests = {}
    frozen = json.loads((root / 'provenance/frozen_source_objects.json').read_text())
    for i, row in enumerate(frozen):
        manifests[row['path']] = {'sha256': row['sha256'], 'bytes': int(row['bytes']),
                                 'origin': 'frozen_source',
                                 'evidence': f'provenance/frozen_source_objects.json#/{i}'}
    with (root / 'supplemental_fetch_manifest.csv').open(newline='') as f:
        for line, row in enumerate(csv.DictReader(f), 2):
            manifests[row['relative_path']] = {'sha256': row['sha256'], 'bytes': int(row['bytes']),
                                             'origin': 'supplemental_source',
                                             'evidence': f'supplemental_fetch_manifest.csv; physical line {line}'}
    source_hashes = {}
    components = []
    unmatched = []
    # Same prohibited root tokens as the strict scan; values stay in memory.
    pattern = re.compile(r'/(?:' + '|'.join(('workspace', 'mnt', 'home', 'Users', 'root')) +
                         r')(?:/|\b)|(?<![A-Za-z_])(?:upload|output)/')
    for hit in scan['hits']:
        file, separator, member = hit['file'].partition('::')
        if file not in manifests or not separator or not file.endswith('.xlsx'):
            unmatched.append({'file': file, 'component': member or None,
                              'classification': 'not_verified_as_manifested_workbook_source'})
            continue
        expected = manifests[file]
        path = root / file
        if file not in source_hashes:
            source_hashes[file] = sha(path)
        intact = source_hashes[file] == expected['sha256'] and path.stat().st_size == expected['bytes']
        if not intact:
            raise ValueError('Original object fails immutable hash/size: ' + file)
        with zipfile.ZipFile(path) as archive:
            xml = archive.read(member)
        tree = ET.fromstring(xml)
        attrs = []
        for element in tree.iter():
            tag = element.tag.rsplit('}', 1)[-1]
            for key, value in element.attrib.items():
                if pattern.search(value):
                    attrs.append({'element_local_name': tag,
                                  'attribute_local_name': key.rsplit('}', 1)[-1],
                                  'value': '[REDACTED_ORIGINAL_SOURCE_PATH]'})
            if element.text and pattern.search(element.text):
                attrs.append({'element_local_name': tag, 'attribute_local_name': '#text',
                              'value': '[REDACTED_ORIGINAL_SOURCE_PATH]'})
        if not attrs:
            raise ValueError('Strict scanner hit not located in XML content: ' + file + '::' + member)
        components.append({'source_path': file, 'origin': expected['origin'], 'xml_member': member,
                           'xml_line': hit['line'], 'embedded_attribute_kinds': attrs,
                           'embedded_occurrences': len(attrs), 'source_sha256': source_hashes[file],
                           'manifest_sha256': expected['sha256'], 'manifest_location': expected['evidence'],
                           'source_bytes': expected['bytes'], 'original_preserved': True})
    files = sorted(set(x['source_path'] for x in components))
    unique_by_origin = Counter(manifests[x]['origin'] for x in files)
    component_counts = Counter(x['origin'] for x in components)
    counts = {'strict_scan_hit_records': scan['local_path_residue_count'],
              'manifested_source_xml_components': len(components), 'unique_source_workbooks': len(files),
              'unique_workbooks_by_origin': dict(unique_by_origin), 'xml_components_by_origin': dict(component_counts),
              'embedded_attribute_occurrences': sum(x['embedded_occurrences'] for x in components),
              'project_generated_hits_in_this_scan': len(unmatched),
              'verified_original_workbooks': len(source_hashes), 'original_sha256_mismatches': 0}
    report = {'status': 'blocked_requirement_conflict', 'strict_zero_path_gate_passed': False,
              'scan_scope': 'The supplied strict full-release scan; not a claim about unscanned future output.',
              'scan_input_sha256': sha(args.scan),
              'scan_evidence_file': 'reports/third_party_embedded_path_scan_input.json',
              'counts': counts, 'source_components': components, 'non_source_hits': unmatched,
              'source_path_values_disclosed': False, 'original_bytes_modified': False,
              'scanner_modified': False, 'gate_waived': False,
              'interpretation': 'All classified hits are embedded metadata already present in checksum-matching third-party workbook originals. Immutable originals and a path-free complete source-containing archive cannot both satisfy the current gate.',
              'requires_explicit_user_decision': [
                  {'option': 'source_free_delivery', 'effect': 'Deliver code, audits, manuscript, manifests and official recovery scripts without publisher originals. Exact source recovery remains a prerequisite before local offline replay; the full-source delivery requirement changes.'},
                  {'option': 'preserve_originals_with_declared_metadata_exception', 'effect': 'Keep checksum-matching originals and document third-party embedded metadata separately. This requires an explicit change to the literal whole-package zero-path requirement; no exception has been applied.'}],
              'redacted_derivative_limit': 'Separate redacted derivatives would have new hashes and cannot replace the accepted original evidence. Including the original alongside a derivative still fails a literal zero-path full-archive gate.'}
    (root / 'reports/third_party_embedded_path_conflict.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    shutil.copy2(args.scan, root / report['scan_evidence_file'])
    lines = ['# 原始附表嵌入路径与交付规则冲突', '',
             '严格路径门保持失败。未改动原件、未收窄扫描器，也未对原始附件设置例外。', '',
             f"本次扫描的 {counts['strict_scan_hit_records']} 条命中，对应 {len(files)} 份原始 XLSX 内的 {len(components)} 个 XML 组件；涉及冻结原件 {unique_by_origin['frozen_source']} 份、独立补抓原件 {unique_by_origin['supplemental_source']} 份。每份均与其权威清单 SHA-256 及字节数完全一致。", '',
             f"XML 属性实际命中 {counts['embedded_attribute_occurrences']} 处。预扫描命中中的项目生成文件为 {len(unmatched)} 处；这只陈述该次扫描的范围，不能代替最终交付扫描。路径值及源作者账户名全部省略。", '',
             '## 需要用户裁定的交付选项', '',
             '1. 交付不含出版物原件的论文、代码、审计与哈希清单包，由官方恢复脚本在使用者本地获取精确原件后离线复验。此方案需要明确调整“完整原件随包交付”的要求。',
             '2. 完整保留原件，公开区分项目生成路径与第三方原件内固有元数据，明确允许后者。此方案需要用户明确调整“全包零路径”的字面门限；本报告没有自行实施该例外。', '',
             '另增脱敏衍生文件不能替代原件的既有 SHA-256 证据；若原件仍与衍生件同包，完整包仍会被当前严格门拦截。', '',
             '## 逐组件证据定位', '',
             '| 相对源文件 | 来源 | XML 成员（行 2） | 元素/属性类型 | 原件 SHA-256 | 原件保留 |',
             '|---|---|---|---|---|---|']
    for x in components:
        kinds = ', '.join(sorted(set(y['element_local_name'] + '@' + y['attribute_local_name'] for y in x['embedded_attribute_kinds'])))
        lines.append(f"| `{x['source_path']}` | {x['origin']} | `{x['xml_member']}` | `{kinds}` | `{x['source_sha256']}` | 是；清单哈希匹配 |")
    lines += ['', '每条权威清单位置与字节数见配套 JSON。输入扫描的逐条定位已以原字节副本保存；其中不含原始路径值。']
    (root / 'reports/THIRD_PARTY_EMBEDDED_PATH_CONFLICT_ZH.md').write_text('\n'.join(lines) + '\n')
    print(json.dumps({'status': report['status'], 'counts': counts}, indent=2))


if __name__ == '__main__':
    main()
