"""Render the researcher quick-start and S2 through the manuscript document builder."""
import argparse
from pathlib import Path
import shutil
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

from build_document import build, build_canonical_pdf

DOCUMENTS = ('templates/QUICKSTART_FOR_EMBRYO_RESEARCHERS','S2_Text_QuickStart_and_Reporting_Templates')

def format_guide(path):
    doc=Document(path)
    for p in doc.paragraphs:
        if p.text in ('Template schema reference','A training cohort with conflicting counts'):
            p.paragraph_format.page_break_before=True
            p.paragraph_format.space_before=Pt(0)
        if p.style.name=='Title':
            p.paragraph_format.space_after=Pt(9)
    for table in doc.tables:
        widths=(1.55,1.26,2.68,1.41) if len(table.columns)==4 else (2.2,2.35,2.35)
        for j,width in enumerate(widths):
            table.columns[j].width=Inches(width)
        for i,row in enumerate(table.rows):
            for j,cell in enumerate(row.cells):
                cell.width=Inches(widths[j])
                for p in cell.paragraphs:
                    p.alignment=WD_ALIGN_PARAGRAPH.LEFT if len(widths)==4 or j==0 else WD_ALIGN_PARAGRAPH.CENTER
                    for run in p.runs:
                        run.font.size=Pt(9.4 if len(widths)==4 else 10)
    doc.core_properties.subject='Cohort reporting templates and source reconciliation'
    doc.save(path)
    with ZipFile(path) as z:
        entries={n:z.read(n) for n in z.namelist()}
    with ZipFile(path,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(entries.items()):
            info=ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=ZIP_DEFLATED
            z.writestr(info,data,compresslevel=9)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output-dir',type=Path)
    args=parser.parse_args(); root=args.root.resolve(); dest=(args.output_dir or root).resolve()
    for rel in DOCUMENTS:
        source=root/(rel+'.md')
        with tempfile.TemporaryDirectory(prefix='genesis_reporting_doc_') as temp:
            stage=Path(temp);shutil.copyfile(source,stage/source.name)
            doc=build(stage,manuscript_stem=source.stem,docx_only=True,math_font='Cambria Math')
            format_guide(doc)
            pdf=build_canonical_pdf(stage,doc,render_profile=root/'Manuscript/round7_math_render_profile.xcu')
            import pymupdf
            with pymupdf.open(pdf) as book:
                text=[p.get_text() for p in book]
                if rel.startswith('templates/') and len(text)!=1:
                    raise ValueError(f'The stand-alone quick-start spans {len(text)} pages.')
                if not rel.startswith('templates/') and (len(text)!=3 or 'Template schema reference' not in text[1]
                        or 'A training cohort with conflicting counts' not in text[2]):
                    raise ValueError(f'S2 section pagination mismatch ({len(text)} pages).')
            for file in (doc,pdf):
                target=(dest/rel).with_suffix(file.suffix)
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,target)
            print(f'{source.stem}: {len(text)} pages')

if __name__=='__main__':
    main()
