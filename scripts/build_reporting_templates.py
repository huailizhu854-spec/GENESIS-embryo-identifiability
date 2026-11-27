"""Build or verify the header-only reporting CSVs, their field dictionary and neutral workbook."""
import argparse
import csv
from pathlib import Path
import tempfile

from reporting_template_fields import DICTIONARY, SCHEMAS, STATES, dictionary_rows
from reporting_workbook import write_workbook

OVERVIEW = [
    ('GENESIS cohort reporting templates',),
    ('Start with the evidence', 'Choose the worksheet that matches the available linkage. The four operator sheets contain headers only; the first data row is row 2.'),
    ('One unit per comparison', 'Select one unit for every numerator, denominator and arm. Record transfers per recipient or embryos per transfer separately.'),
    ('Count states', STATES + ' Use literal null or NA on a completed row. An unused template has no observations.'),
    ('A   Developmental stages', 'Use cohort size, early and late margins, observation windows, and verified pairing or nesting when available.'),
    ('B   Missing group linkage', 'Preserve linked totals and successes per group, eligible capacities and the shared known-failure count. Record unknown outcomes separately.'),
    ('C   Cohorts and sources', 'Match periods within each stratum. For conflicting counts, retain both dated locators, anchors, units and conditioning definitions.'),
    ('D   Selective measurement', 'D1 uses (n_1, y_1, n_0, y_0), defined in the dictionary. D2 uses phenotype-positive, negative and unmeasured counts in both outcome groups.'),
    ('Before release', 'Read Field_Dictionary for cross-field checks. The separate worked example and S2 Text illustrate how an unresolved split qualifies a numerical result.'),
]
NAMES = ['Template_Field_Dictionary.csv', *(n+'.csv' for n in SCHEMAS), 'GENESIS_Embryo_Reporting_Templates_Blank.xlsx']

def write_csv(path, header, rows=()):
    with path.open('w',encoding='utf-8',newline='') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)

def build(directory):
    directory.mkdir(parents=True,exist_ok=True)
    table=dictionary_rows()
    write_csv(directory/NAMES[0],DICTIONARY,table)
    for name,(_,fields) in SCHEMAS.items():
        write_csv(directory/(name+'.csv'),[f.name for f in fields])
    write_workbook(directory/NAMES[-1],table,OVERVIEW)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir',type=Path,default=Path(__file__).resolve().parents[1]/'templates')
    p.add_argument('--check',action='store_true',help='Regenerate into a temporary directory and compare all six outputs byte for byte.')
    args=p.parse_args()
    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            generated=Path(tmp);build(generated)
            for name in NAMES:
                if (generated/name).read_bytes()!=(args.output_dir/name).read_bytes():
                    raise ValueError('Reporting artifact differs: '+name)
    else:
        build(args.output_dir)
    print(f'{len(NAMES)} blank reporting artifacts verified.' if args.check else f'{len(NAMES)} blank reporting artifacts written.')

if __name__=='__main__':
    main()
