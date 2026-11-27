"""Render the single self-contained PLOS supporting text from the verified paper records."""
import re
from pathlib import Path

MATH_SOURCES = (
    ('M01','10.1007/bf03009203'),
    ('M04','10.1111/j.1468-0262.2004.00555.x'),
    ('M34','10.1080/01621459.1955.10501299'),
)


def write_single_text(root: Path, values: dict, catalogue: str, methods: dict, format_entry):
    proof = values['supplementary_proofs']
    headings = re.findall(r'^#### S([1-8])\. ', proof, flags=re.M)
    if headings != list('12345678'):
        raise ValueError('Expected eight consecutive mathematical specification sections')
    proof = re.sub(r'^#### (S[1-8]\. )', r'### \1', proof, flags=re.M)
    entries = []
    for n, (key, doi) in enumerate(MATH_SOURCES, 1):
        record = methods[key]
        if record['doi'].lower() != doi:
            raise ValueError('Mathematical reference DOI mismatch: ' + key)
        pattern = r'\[([^\]]+)\]\(https://doi\.org/' + re.escape(doi) + r'\)'
        proof, count = re.subn(pattern,lambda m: f'{m[1]} [{n}]',proof, flags=re.I)
        if count != 1:
            raise ValueError('Expected one mathematical citation for ' + key)
        entries.append(f'[{n}] {format_entry(record)}')
    labels = re.findall(r'^\[S(\d+)\] ', catalogue, flags=re.M)
    if list(map(int,labels)) != list(range(1, int(values['n_audits']) + 1)):
        raise ValueError('The supplementary study catalogue is incomplete')
    insert = {**values, 'supplementary_proofs':proof,
              'study_catalogue':re.sub(r'^# ', '## ', catalogue, count=1).strip(),
              'math_references':'\n\n'.join(entries)}
    layout = (root/'Manuscript/supplementary_text_template.md').read_text(encoding='utf-8')
    rendered = re.sub(r'<<([A-Za-z0-9_]+)>>', lambda m:str(insert[m[1]]), layout)
    if '<<' in rendered:
        raise ValueError('Unresolved supplementary field')
    output = root/'S1_Text.md'
    output.write_text(rendered,encoding='utf-8',newline='\n')
    return output


def unchanged_supplementary_entries(root: Path, empirical: dict):
    """Carry forward only S24's printed entry if its frozen XML cannot be recovered."""
    import hashlib
    pmcid = 'PMC13680382'
    doi = '10.1038/s42003-026-10665-3'
    record = empirical[pmcid]
    if (root/record['source_path']).is_file():
        return {}
    original = (root/'round5_basis/References/Supplementary_References.md').read_bytes()
    if hashlib.sha256(original).hexdigest() != 'ffac38f0e92f3eccd3b317dc1c851044df49e2c7293ded2e20f635d0668fb646':
        raise ValueError('Fifth-round supplementary catalogue digest mismatch')
    if hashlib.sha256((root/'References/empirical_verified.json').read_bytes()).hexdigest() != 'ad519c8e7eb2290c1f70d9c0cead19070372fe817786aa94bfe194056ce449b3':
        raise ValueError('Frozen empirical reference registry digest mismatch')
    if record['doi'] != doi or record['source_sha256'] != 'a782477f4d855a5da6c06e50bbb420afa59f9e5b7103a671b49ee322dbb751e5':
        raise ValueError('Frozen S24 identity mismatch')
    entry, = [line[6:] for line in original.decode('utf-8').splitlines()
              if line.startswith('[S24] ') and line.endswith('https://doi.org/' + doi)]
    return {(pmcid, 24):entry}
