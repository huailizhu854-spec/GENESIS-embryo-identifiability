"""Build the manuscript and the single supporting PDF from the rendered Round 7 Markdown."""
import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path
from build_document import build, build_canonical_pdf

def hash_file(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle,'sha256').hexdigest()

def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args.add_argument('--docx-only',action='store_true')
    args.add_argument('--math-font',default='Cambria Math')
    opts=args.parse_args()
    root=opts.root.resolve()
    tmp=root/'.work/tmp'
    tmp.mkdir(parents=True,exist_ok=True)
    for key in ('TMP','TEMP','TMPDIR'):
        os.environ[key]=str(tmp)
    label='documents'
    output={}
    for stem in ('GENESIS_Manuscript_Round7','S1_Text'):
        main_paper=stem.startswith('GENESIS_')
        stage=root/'.work'/label/stem
        stage.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(root/(stem+'.md'),stage/(stem+'.md'))
        if main_paper:
            figures=stage/'Figures'
            figures.mkdir(exist_ok=True)
            for n in range(1,6):
                name=f'Fig{n}.png'
                shutil.copyfile(root/'Figures'/name,figures/name)
        word=build(stage,manuscript_stem=stem,docx_only=True,math_font=opts.math_font)
        math=json.loads((stage/'reports/word_math_verification.json').read_text(encoding='utf-8'))
        entry={'markdown_sha256':hash_file(stage/(stem+'.md')),'working_docx_sha256':hash_file(word),
               'native_equations':math['native_equation_count'],'tables':math['tables'],
               'math_numeric_tokens_unchanged':math['numeric_tokens_unchanged']}
        if main_paper:
            shutil.copyfile(word,root/word.name)
        if not opts.docx_only:
            record=stage/'reports/canonical_pdf_build.json'
            render_profile=root/'Manuscript/round7_math_render_profile.xcu'
            prior=json.loads(record.read_text(encoding='utf-8')) if record.exists() else {}
            replace=bool(prior) and (prior.get('docx_sha256')!=hash_file(word)
                                     or prior.get('render_profile_sha256')!=hash_file(render_profile))
            pdf=build_canonical_pdf(stage,word,replace_existing=replace,render_profile=render_profile)
            # Check the fonts actually used for the rendered scientific symbols.
            import pymupdf
            with pymupdf.open(pdf) as publication:
                active_fonts={span['font'] for page in publication
                              for block in page.get_text('dict')['blocks'] if block['type']==0
                              for line in block['lines'] for span in line['spans'] if span['text'].strip()}
            if not any('CambriaMath' in font for font in active_fonts) or any(
                    'wingdings' in font.lower() or 'webdings' in font.lower() for font in active_fonts):
                raise ValueError('Unverified mathematical glyph substitution in '+pdf.name)
            shutil.copyfile(pdf,root/pdf.name)
            pdf_record=json.loads(record.read_text(encoding='utf-8'))
            entry.update({'pdf_sha256':hash_file(root/pdf.name),'pages':pdf_record['pages'],'pdf_renderer':pdf_record['renderer'],
                          'math_profile_sha256':pdf_record['render_profile_sha256'],'actual_pdf_fonts':sorted(active_fonts)})
        output[stem]=entry
    dest=root/'round7_validation';dest.mkdir(exist_ok=True)
    (dest/('word_build.json' if opts.docx_only else 'document_build.json')).write_text(
        json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(output,ensure_ascii=False))
if __name__=='__main__':
    main()
