#!/usr/bin/env python3
"""Independent source replay: lxml, openpyxl and PyMuPDF; no primary reader imports."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import socket
from collections import Counter

import fitz
import jsonschema
from lxml import etree
from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries

SCHEMA_SHA = '19134a04c7f20f371a280ddf32b82a321701a0775ecc6860d0449d3bac313280'
ROUND3 = {'PMC13627692', 'PMC13009206', 'PMC13153255', 'PMC13065755', 'PMC13737210',
          'PMC11213519', 'PMC12828018', 'PMC12687725', 'PMC11906357'}
WORDS = dict(zip('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(), range(21)))


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def resolve(document, pointer):
    current = document
    for part in pointer.strip('/').split('/'):
        token = part.replace('~1', '/').replace('~0', '~')
        current = current[int(token)] if isinstance(current, list) else current[token]
    return current


def traverse(value, path=''):
    if isinstance(value, dict):
        yield path, value
        for key, child in value.items():
            yield from traverse(child, path + '/' + key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from traverse(child, path + '/' + str(index))


class SecondReader:
    def __init__(self, root):
        self.root, self.workbooks, self.formulas, self.xmls, self.pdfs = root, {}, {}, {}, {}

    def workbook(self, relative, formula=False):
        cache = self.formulas if formula else self.workbooks
        if relative not in cache:
            cache[relative] = load_workbook(self.root / relative, data_only=not formula, read_only=False)
        return cache[relative]

    def variants(self, source, formula=False):
        relative, kind = source['source_path'], source['format']
        if kind == 'jats_xml':
            if relative not in self.xmls:
                self.xmls[relative] = etree.parse(str(self.root / relative))
            nodes = self.xmls[relative].xpath(source['xpath'])
            if len(nodes) != 1:
                raise ValueError('Nonunique XPath: ' + source['xpath'])
            return [' '.join(''.join(nodes[0].itertext()).split())]
        if kind == 'xlsx':
            sheet = self.workbook(relative, formula)[source['sheet']]
            left, top, right, bottom = range_boundaries(source.get('cell_range') or source['cell'])
            text = '\n'.join('\t'.join(str(cell.value) for cell in row if cell.value is not None and str(cell.value) != '')
                             for row in sheet.iter_rows(min_row=top, max_row=bottom, min_col=left, max_col=right))
            return [text, ' '.join(text.split())]
        if kind == 'pdf':
            if relative not in self.pdfs:
                self.pdfs[relative] = fitz.open(self.root / relative)
            page = self.pdfs[relative][source['page'] - 1]
            texts = [page.get_text('text'), page.get_text('text', sort=True)]
            return texts + [' '.join(text.split()) for text in texts]
        if kind == 'csv':
            # Separate dataframe parser from the primary csv.reader implementation.
            import pandas as pd
            frame = pd.read_csv(self.root / relative, header=None, dtype=str, keep_default_na=False)
            rows = frame.iloc[source['row_start'] - 1:source['row_end']].values.tolist()
            return ['\n'.join('\t'.join(cell for cell in row if cell) for row in rows)]
        raise ValueError('Unsupported source format: ' + kind)

    def integer(self, mapping):
        if mapping.get('derived_from_pct') is True:
            raise ValueError('Percentage-derived count is prohibited')
        if mapping['mode'] == 'cell_integer':
            cell = self.workbook(mapping['source_path'])[mapping['sheet']][mapping['cell']]
            value = cell.value
            if type(value) is not int or value < 0 or '%' in cell.number_format:
                raise ValueError('Source cell is not a direct nonnegative integer')
            formula = self.workbook(mapping['source_path'], True)[mapping['sheet']][mapping['cell']].value
            if isinstance(formula, str) and formula.startswith('='):
                match = re.fullmatch(r'=SUM\(([A-Z]+[1-9]\d*:[A-Z]+[1-9]\d*)\)', formula, re.I)
                if not match:
                    raise ValueError('Not an allowed published SUM')
                left, top, right, bottom = range_boundaries(match.group(1))
                total = 0
                for row in self.workbook(mapping['source_path'], True)[mapping['sheet']].iter_rows(min_row=top, max_row=bottom, min_col=left, max_col=right):
                    for term in row:
                        if term.value is None:
                            continue  # Excel ignores blanks; this does not create observed zeroes.
                        if type(term.value) is not int or term.value < 0 or '%' in term.number_format:
                            raise ValueError('Published SUM contains a nondirect count term')
                        total += term.value
                if total != value:
                    raise ValueError('Published SUM disagrees with cached integer')
            return value
        found = set()
        for text in self.variants(mapping):
            matches = list(re.finditer(mapping['pattern'], text, re.M))
            if len(matches) != 1:
                continue
            match = matches[0]
            group = int(mapping['group'])
            token = match.group(group)
            start, end = match.span(group)
            before, after = text[:start], text[end:]
            if re.match(r'(?:\.0+)?\s*(?:%|percent\b|per\s+cent\b)', after, re.I):
                raise ValueError('Regex captures a percentage')
            nonintegral_decimal = bool(re.match(r'\.\d', after)) and not bool(re.match(r'\.0+(?:\D|$)', after))
            if re.search(r'(?:[\d.]|\d,)\Z', before) or re.match(r'(?:\d|,\d)', after) or nonintegral_decimal:
                raise ValueError('Regex captures an interior number or decimal')
            if token.lower() in WORDS:
                if re.search(r'[A-Za-z]\Z', before) or re.match(r'[A-Za-z]', after):
                    raise ValueError('Partial cardinal word')
                value = WORDS[token.lower()]
            else:
                if not re.fullmatch(r'(?:0|[1-9]\d*|[1-9]\d{0,2}(?:,\d{3})+)', token):
                    raise ValueError('Not a complete integer literal')
                value = int(token.replace(',', ''))
            found.add(value)
        if len(found) != 1:
            raise ValueError('Independent text reader did not recover one unambiguous integer: ' + str(sorted(found)))
        return found.pop()

    def anchor(self, node):
        evidence = node['source_evidence']
        evidence = evidence if isinstance(evidence, list) else [evidence]
        for source in evidence:
            anchor = node['verbatim_anchor']
            variants = self.variants(source)
            if source['format'] == 'xlsx':
                variants += self.variants(source, formula=True)
                # Frozen v2 used a visible pipe as a cell separator.
                anchor = anchor.replace(' | ', ' ')
            def normalize(text):
                text = ' '.join(text.split())
                if source['format'] == 'pdf':
                    # PDF readers differ in whitespace immediately inside parentheses.
                    text = re.sub(r'(?<=\()\s+|\s+(?=\))', '', text)
                return text
            if any(normalize(anchor) in normalize(text) for text in variants):
                return True
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, required=True)
    ap.add_argument('--scope', choices=['baseline', 'round3', 'all'], default='all')
    ap.add_argument('--report', type=Path)
    args = ap.parse_args()
    root = args.root.resolve()
    def blocked(*args, **kwargs):
        raise RuntimeError('Network disabled during independent offline replay')
    socket.socket.connect = blocked
    socket.socket.connect_ex = blocked
    socket.create_connection = blocked
    import requests
    requests.sessions.Session.request = blocked
    try:
        socket.create_connection(('example.invalid', 443))
    except RuntimeError:
        network_block = True
    assert network_block
    schema_file = root / 'audit_tools/audit_schema.json'
    if digest(schema_file) != SCHEMA_SHA:
        raise ValueError('Frozen Schema SHA-256 mismatch')
    validator = jsonschema.Draft202012Validator(json.loads(schema_file.read_text()))
    paths = sorted((root / 'audits').glob('*.audit.json'))
    if args.scope == 'round3':
        paths = [p for p in paths if p.name.split('.')[0] in ROUND3]
    elif args.scope == 'baseline':
        paths = [p for p in paths if p.name.split('.')[0] not in ROUND3]
    expected = {'round3': 9, 'baseline': 44, 'all': 53}[args.scope]
    if len(paths) != expected:
        raise ValueError(f'Expected {expected} audits, found {len(paths)}')
    frozen = {row['path']: row['sha256'] for row in json.loads((root / 'provenance/frozen_source_objects.json').read_text())}
    with (root / 'supplemental_fetch_manifest.csv').open() as stream:
        fetched = {row['relative_path']: row['sha256'] for row in csv.DictReader(stream)}
    reader, records = SecondReader(root), []
    for path in paths:
        before = digest(path)
        audit = json.loads(path.read_text())
        errors = [{'check': 'schema', 'pointer': '/'.join(map(str, error.path)), 'message': error.message}
                  for error in validator.iter_errors(audit)]
        passed, quotes, sources = 0, 0, 0
        for source in audit['metadata']['source_files']:
            relative = source['path']
            try:
                actual = digest(root / relative)
                if actual != source['sha256'] or actual != ({**frozen, **fetched}).get(relative):
                    raise ValueError('Object hash or provenance mismatch')
                sources += 1
            except Exception as error:
                errors.append({'check': 'source', 'location': relative, 'message': str(error)})
        for mapping in audit['count_evidence']:
            try:
                actual = reader.integer(mapping)
                target = resolve(audit, mapping['field'])
                if type(target) is not int or target != actual:
                    raise ValueError(f'Declared {target!r}; independent reader recovered {actual!r}')
                passed += 1
            except Exception as error:
                errors.append({'check': 'integer', 'location': mapping['field'], 'source': mapping, 'message': str(error)})
        for pointer, node in traverse(audit):
            if 'verbatim_anchor' in node and 'source_evidence' in node:
                try:
                    if not reader.anchor(node):
                        raise ValueError('Quotation not found by independent reader')
                    quotes += 1
                except Exception as error:
                    errors.append({'check': 'quotation', 'location': pointer, 'message': str(error)})
        if digest(path) != before:
            raise ValueError('Read-only verification altered an audit')
        record = {'pmcid': audit['metadata']['pmcid'], 'audit_sha256': before,
                  'integer_evidence_entries': len(audit['count_evidence']), 'integer_replays_passed': passed,
                  'source_file_checks_passed': sources, 'quotes_replayed': quotes,
                  'passed': not errors, 'errors': errors}
        records.append(record)
        print(json.dumps({k: v for k, v in record.items() if k != 'errors'}), flush=True)
    report = {'scope': {'name': args.scope, 'audit_count': len(records), 'exact_expected_set': len(records) == expected},
              'network_block_selftest_passed': network_block,
              'reader_implementations': {'XML': 'lxml', 'XLSX': 'openpyxl', 'PDF': 'PyMuPDF', 'CSV': 'pandas'},
              'normalization': ['Whitespace runs normalized for quotation checks.', 'Frozen spreadsheet pipe cell separators normalized; formula-token view retained.', 'PDF whitespace immediately inside parentheses normalized; no characters or numbers corrected.', 'Printed integer-valued decimal suffix .0 accepted; percentages and nonzero decimal truncation rejected.'],
              'independence_limit': 'Independent parsing implementation, not independent human extraction or adjudication.',
              'schema_sha256': SCHEMA_SHA, 'passed': all(row['passed'] for row in records),
              'summary': {'papers_passed': sum(row['passed'] for row in records),
                          'integer_evidence_entries': sum(row['integer_evidence_entries'] for row in records),
                          'integer_replays_passed': sum(row['integer_replays_passed'] for row in records),
                          'quotes_replayed': sum(row['quotes_replayed'] for row in records),
                          'source_file_references_checked': sum(row['source_file_checks_passed'] for row in records),
                          'hard_defect_count': sum(len(row['errors']) for row in records)}, 'papers': records}
    destination = args.report or root / 'reports' / ('independent_source_replay_' + args.scope + '.json')
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report['summary'], indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
