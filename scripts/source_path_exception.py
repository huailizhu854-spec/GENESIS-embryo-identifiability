"""Apply the author's exact, hash-bound publisher-metadata exception.

This does not change the raw path scanner or waive paths in generated files.
"""
from pathlib import Path
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zipfile

POLICY_PATH = 'provenance/author_approved_source_path_exception.json'
POLICY_SHA256 = '92cd41c834c9cf2e4d387075573e16e0ae95a8935dc86f3b73cf6e19c45c093a'


def digest(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def verify_author_exception(root):
    root = Path(root)
    result = {'authorization_manifest': POLICY_PATH,
              'authorization_manifest_sha256': POLICY_SHA256,
              'integrity_verified': False, 'errors': [], 'files': [],
              'allowed_component_labels': []}
    try:
        policy_file = root / POLICY_PATH
        if digest(policy_file) != POLICY_SHA256:
            raise ValueError('Author-approved registry digest differs; no exception applies')
        policy = json.loads(policy_file.read_text())
        if (policy['status'] != 'author_approved' or
                policy['scope'] != 'official_original_xlsx_internal_metadata_only' or
                policy['project_generated_files_zero_residue_required'] is not True):
            raise ValueError('Author authorization scope is not satisfied')
        frozen = json.loads((root/'provenance/frozen_source_objects.json').read_text())
        authoritative = {x['path']: (x, 'frozen_source') for x in frozen}
        with (root/'supplemental_fetch_manifest.csv').open(newline='') as handle:
            authoritative.update({x['relative_path']: (x, 'supplemental_source')
                                  for x in csv.DictReader(handle)})
        names = ('workspace', 'mnt', 'home', 'Users', 'root')
        pattern = re.compile(r'/(?:'+'|'.join(names)+r')(?:/|\b)|(?<![A-Za-z_])(?:upload|output)/')
        labels = []
        attribute_count = 0
        origins = {'frozen_source': 0, 'supplemental_source': 0}
        seen = set()
        for entry in policy['files']:
            relative = entry['path']
            path = Path(relative)
            if path.is_absolute() or '..' in path.parts or path.suffix != '.xlsx' or relative in seen:
                raise ValueError('Unsafe, duplicate or non-XLSX authorized file')
            seen.add(relative)
            actual = root/path
            if actual.is_symlink() or not actual.resolve().is_relative_to(root.resolve()):
                raise ValueError('Source is not a regular in-scope file: '+relative)
            ref, origin = authoritative[relative]
            if (entry['origin'] != origin or entry['bytes'] != int(ref['bytes']) or
                    entry['sha256'] != ref['sha256'] or actual.stat().st_size != entry['bytes'] or
                    digest(actual) != entry['sha256']):
                raise ValueError('Original bytes, digest or authoritative identity differ: '+relative)
            origins[origin] += 1
            with zipfile.ZipFile(actual) as archive:
                for component in entry['components']:
                    member = component['xml_member']
                    raw = archive.read(member)
                    if hashlib.sha256(raw).hexdigest() != component['xml_sha256']:
                        raise ValueError('Approved XML component digest differs: '+relative+'::'+member)
                    attributes = []
                    for ordinal, element in enumerate(ET.fromstring(raw).iter(), 1):
                        for key, value in element.attrib.items():
                            if pattern.search(value):
                                attributes.append({'element_ordinal': ordinal,
                                                   'element_tag': element.tag,
                                                   'attribute_name': key,
                                                   'value_sha256': hashlib.sha256(value.encode()).hexdigest()})
                    if attributes != component['attributes'] or len(attributes) != component['attribute_count']:
                        raise ValueError('Approved metadata attribute scope differs: '+relative+'::'+member)
                    attribute_count += len(attributes)
                    labels.append(relative+'::'+member)
            result['files'].append({'path': relative, 'bytes': entry['bytes'],
                                    'sha256': entry['sha256'], 'origin': origin,
                                    'bytes_and_sha256_unchanged': True})
        if (len(seen), len(labels), len(set(labels)), attribute_count,
                origins['frozen_source'], origins['supplemental_source']) != (36, 39, 39, 53, 21, 15):
            raise ValueError('The exact author-approved scope differs')
        result.update(integrity_verified=True, approved_file_count=len(seen),
                      approved_xml_component_count=len(labels), approved_attribute_count=attribute_count,
                      origin_counts=origins, allowed_component_labels=sorted(labels),
                      authorization_id=policy['authorization_id'],
                      author_decision_date=policy['author_decision_date'])
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError, zipfile.BadZipFile) as error:
        result['errors'].append(str(error))
        result['allowed_component_labels'] = []
    return result


def apply_author_exception(root, raw_scan):
    """Keep raw detections; classify only the verified authorized components."""
    verification = verify_author_exception(root)
    allowed = set(verification['allowed_component_labels']) if verification['integrity_verified'] else set()
    exempt = [x for x in raw_scan['hits'] if x['file'] in allowed]
    unexpected = [x for x in raw_scan['hits'] if x['file'] not in allowed]
    source_prefixes = ('downloads_full/', 'downloads_run/', 'supplemental_fetched_objects/')
    project = [x for x in unexpected if not x['file'].startswith(source_prefixes)]
    observed_labels = {x['file'] for x in exempt}
    passed = (verification['integrity_verified'] and observed_labels == allowed
              and not unexpected and len(exempt) == 39)
    return {**raw_scan,
            'raw_local_path_component_count': raw_scan['local_path_residue_count'],
            'author_approved_exception': verification,
            'excepted_component_count': len(exempt),
            'non_exempt_local_path_residue_count': len(unexpected),
            'project_generated_local_path_residue_count': len(project),
            'non_exempt_hits': unexpected,
            'project_generated_hits': project,
            'path_policy_passed': passed,
            'disposition': 'passed_with_author_approved_exception' if passed else 'failed',
            'scope_note': 'Only the fixed original XLSX metadata components are excepted; raw detections remain reported.'}
