#!/usr/bin/env python3
"""Build one canonical editable manuscript and PDF in the release directory.

Packaging copies this PDF; it never invokes a second PDF renderer.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,os,shutil,subprocess,tempfile,zipfile
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from fix_omml import fix_omml


def prop(parent,name,val=None):
    e=parent.find(qn(name))
    if e is None:e=OxmlElement(name);parent.append(e)
    if val is not None:e.set(qn('w:val'),str(val))
    return e



def file_sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def build_canonical_pdf(root, docx_path, *, replace_existing=False, render_profile=None):
    """Render once, install the sole canonical PDF, or reuse its verified bytes.

    A changed Word source requires an explicit revision flag. A corrupt existing
    canonical PDF is never silently reused. No standalone PDF is rendered here.
    """
    root=Path(root).resolve();docx_path=Path(docx_path).resolve()
    if docx_path.parent != root:
        raise ValueError('The canonical Word source must be in the release root')
    target=docx_path.with_suffix('.pdf')
    report=root/'reports/canonical_pdf_build.json'
    source_hash=file_sha256(docx_path)
    profile_hash=file_sha256(render_profile) if render_profile else None
    if target.exists() and not replace_existing:
        if not report.exists():
            raise FileExistsError('Canonical PDF exists without its build record; explicit revision required')
        prior=json.loads(report.read_text(encoding='utf-8'))
        if prior.get('render_profile_sha256') != profile_hash:
            raise FileExistsError('Canonical PDF uses a different render profile; explicit revision required')
        if prior.get('docx_sha256') != source_hash:
            raise FileExistsError('Canonical PDF belongs to an earlier Word source; explicit revision required')
        if prior.get('pdf_sha256') != file_sha256(target):
            raise ValueError('Canonical PDF does not match its recorded digest')
        return target
    executable=os.environ.get('GENESIS_SOFFICE') or shutil.which('libreoffice') or shutil.which('soffice')
    if not executable:
        raise RuntimeError('LibreOffice is required for the canonical PDF build; set GENESIS_SOFFICE if needed')
    with tempfile.TemporaryDirectory(prefix='genesis_pdf_', ignore_cleanup_errors=(os.name == 'nt')) as temporary:
        temporary=Path(temporary);profile=temporary/'profile';rendered=temporary/'rendered'
        rendered.mkdir()
        if render_profile:
            (profile/'user').mkdir(parents=True)
            shutil.copyfile(render_profile,profile/'user/registrymodifications.xcu')
        env=os.environ.copy();env['SOURCE_DATE_EPOCH']='0'
        result=subprocess.run([str(executable), '-env:UserInstallation='+profile.as_uri(),
            '--headless','--convert-to','pdf:writer_pdf_Export','--outdir',str(rendered),str(docx_path)],
            env=env, capture_output=True, text=True)
        generated=rendered/target.name
        if result.returncode != 0 or not generated.is_file() or not generated.read_bytes().startswith(b'%PDF-'):
            raise RuntimeError('Canonical PDF rendering failed; no release PDF was installed')
        from pypdf import PdfReader
        reader=PdfReader(generated)
        if not reader.pages:
            raise RuntimeError('Canonical PDF is empty')
        # This is the sole renderer output installed in the release tree.
        # All delivery copies subsequently use shutil.copy2, not re-export.
        pending=root/(target.name+'.part')
        shutil.copy2(generated,pending)
        os.replace(pending,target)
        record={'docx':docx_path.name, 'docx_sha256':source_hash,
                'canonical_pdf':target.name, 'pdf_sha256':file_sha256(target),
                'pdf_bytes':target.stat().st_size, 'pages':len(reader.pages),
                'renderer':'LibreOffice writer_pdf_Export',
                'render_profile_sha256':profile_hash,
                'build_policy':'single canonical PDF; standalone delivery is a byte copy',
                'source_date_epoch':'0'}
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return target


def build(root, *, manuscript_stem='GENESIS_Manuscript_Round3', docx_only=False, replace_canonical=False, math_font='Latin Modern Math'):
    root=Path(root).resolve();source=root/(manuscript_stem+'.md')
    output=root/(manuscript_stem+'.docx')
    (root/'reports').mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='genesis_document_') as td:
        td=Path(td);raw=td/'pandoc.docx';styled=td/'styled.docx';fixed=td/'fixed.docx'
        subprocess.run([os.environ.get('GENESIS_PANDOC') or 'pandoc',str(source),'-f',
            'markdown+tex_math_dollars+tex_math_single_backslash+pipe_tables+link_attributes-implicit_figures',
            '-t','docx','--resource-path',str(root),'-o',str(raw)],check=True)
        doc=Document(raw);sec=doc.sections[0]
        sec.page_width=Inches(8.5);sec.page_height=Inches(11)
        for attr in ('top_margin','bottom_margin','left_margin','right_margin'):setattr(sec,attr,Inches(.8))
        sec.header_distance=Inches(.32);sec.footer_distance=Inches(.32)
        for style in doc.styles:
            if style.type in (1,2):style.font.color.rgb=RGBColor(0,0,0)
        normal=doc.styles['Normal'];normal.font.name='Liberation Serif';normal.font.size=Pt(11.5)
        normal.paragraph_format.line_spacing=1.10;normal.paragraph_format.space_after=Pt(7)
        normal.paragraph_format.widow_control=True
        for name in ('Body Text','First Paragraph'):
            if name in doc.styles:
                st=doc.styles[name];st.base_style=normal;st.font.name='Liberation Serif';st.font.size=Pt(11.5)
                st.paragraph_format.line_spacing=1.10;st.paragraph_format.space_after=Pt(7)
        for ident,size,before,after in [('Heading1',19,0,12),('Heading2',15,15,7),('Heading3',12.5,11,5),('Heading4',11.5,9,4)]:
            st=next(x for x in doc.styles if x.style_id==ident)
            st.font.name='Liberation Sans';st.font.size=Pt(size);st.font.bold=True
            st.paragraph_format.space_before=Pt(before);st.paragraph_format.space_after=Pt(after)
            st.paragraph_format.keep_with_next=True;st.paragraph_format.keep_together=True
        title=doc.styles['Title'];title.font.name='Liberation Serif';title.font.size=Pt(20);title.font.bold=True
        title.paragraph_format.space_after=Pt(12)
        doc.paragraphs[0].style=title
        for name in ['Hyperlink','FollowedHyperlink']:
            if name in doc.styles:doc.styles[name].font.color.rgb=RGBColor(0,0,0);doc.styles[name].font.underline=False
        head=sec.header.paragraphs[0];head.text='GENESIS  |  Partial identification in embryo research'
        head.paragraph_format.space_after=Pt(0)
        for run in head.runs:run.font.name='Liberation Sans';run.font.size=Pt(8);run.font.color.rgb=RGBColor(0,0,0)
        foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.RIGHT
        foot.add_run('Page ')
        field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');foot._p.append(field)
        foot.add_run(' of ')
        field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'NUMPAGES');foot._p.append(field)
        for run in foot.runs:run.font.name='Liberation Sans';run.font.size=Pt(8)
        in_refs=False
        for i,para in enumerate(doc.paragraphs):
            text=para.text.strip();para.paragraph_format.widow_control=True
            if text in ('Tables','Figures','References','Supplementary materials'):
                para.paragraph_format.page_break_before=True
            if text=='References':in_refs=True
            elif text=='Supplementary materials':in_refs=False
            if in_refs and text!='References' and text:
                para.paragraph_format.line_spacing=1.0;para.paragraph_format.space_after=Pt(4)
                para.paragraph_format.keep_together=True
                for run in para.runs:run.font.size=Pt(10)
            if para._p.xpath('.//w:drawing'):
                para.alignment=WD_ALIGN_PARAGRAPH.CENTER
                para.paragraph_format.page_break_before=(i>0 and doc.paragraphs[i-1].text.strip()!='Figures')
                para.paragraph_format.keep_with_next=True;para.paragraph_format.space_after=Pt(4)
            if text.startswith('Figure '):
                para.paragraph_format.line_spacing=1.02;para.paragraph_format.keep_together=True
                for run in para.runs:run.font.size=Pt(9.5)
            if text.startswith('Table '):
                para.paragraph_format.keep_with_next=True
                if text.startswith('Table 2.'):para.paragraph_format.page_break_before=True
                for run in para.runs:run.font.size=Pt(10)
            if para._p.xpath('./m:oMathPara'):
                para.paragraph_format.keep_together=True;para.paragraph_format.space_before=Pt(5);para.paragraph_format.space_after=Pt(7)
                if i>0:doc.paragraphs[i-1].paragraph_format.keep_with_next=True
        widths_by_cols={6:[.4,3.65,.7,.7,.7,.75],4:[3.6,1.1,1.1,1.1],3:[.45,2.75,3.7]}
        for table in doc.tables:
            widths=widths_by_cols.get(len(table.columns), [6.9/len(table.columns)]*len(table.columns))
            table.alignment=WD_TABLE_ALIGNMENT.CENTER;table.autofit=False
            borders=prop(table._tbl.tblPr,'w:tblBorders')
            for edge in ['top','bottom','left','right','insideH','insideV']:
                el=prop(borders,'w:'+edge);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9')
            margins=prop(table._tbl.tblPr,'w:tblCellMar')
            for edge,v in [('top',65),('bottom',65),('left',75),('right',75)]:
                el=prop(margins,'w:'+edge);el.set(qn('w:w'),str(v));el.set(qn('w:type'),'dxa')
            for j,col in enumerate(table.columns):col.width=Inches(widths[j])
            for i,row in enumerate(table.rows):
                trpr=row._tr.get_or_add_trPr();prop(trpr,'w:cantSplit')
                if i==0:prop(trpr,'w:tblHeader')
                for j,cell in enumerate(row.cells):
                    cell.width=Inches(widths[j]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    if i==0:
                        shade=prop(cell._tc.get_or_add_tcPr(),'w:shd');shade.set(qn('w:fill'),'E8EDF1')
                    for para in cell.paragraphs:
                        para.paragraph_format.space_after=Pt(0);para.paragraph_format.space_before=Pt(0)
                        para.paragraph_format.line_spacing=1.03;para.paragraph_format.keep_with_next=False
                        if (len(table.columns)==6 and j!=1) or (len(table.columns)==4 and j>0) or (len(table.columns)==3 and j==0):
                            para.alignment=WD_ALIGN_PARAGRAPH.CENTER
                        for run in para.runs:
                            run.font.name='Liberation Sans' if i==0 else 'Liberation Serif'
                            run.font.size=Pt(9.4 if len(table.columns)==6 else 10)
                            if i==0:run.font.bold=True
        cp=doc.core_properties
        cp.title=doc.paragraphs[0].text;cp.author='Huaili Zhu';cp.subject='Methodology and descriptive meta-research'
        cp.keywords='GENESIS; partial identification; embryo development; embryo transfer; reproducibility'
        cp.comments='Manuscript generated from verified evidence and solver records.'
        cp.created=datetime.datetime(1970,1,1);cp.modified=datetime.datetime(1970,1,1)
        doc.save(styled)
        math_record=fix_omml(styled,fixed,font=math_font)
        # Stable archive timestamps; no rendering intermediates are distributed.
        with zipfile.ZipFile(fixed) as z:files={n:z.read(n) for n in z.namelist()}
        with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for name,data in sorted(files.items()):
                info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(info,data)
        math_record['input']='formatted intermediate DOCX'
        math_record['output']=output.name
        math_record['output_sha256']=hashlib.sha256(output.read_bytes()).hexdigest()
        math_record['tables']=len(doc.tables)
        math_record['equation_representation']='native editable Word OMML'
        (root/'reports/word_math_verification.json').write_text(json.dumps(math_record,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({'document':output.name,'tables':len(doc.tables),'native_equation_count':math_record['native_equation_count'],'numeric_math_tokens_unchanged':math_record['numeric_tokens_unchanged']}))
    if not docx_only:
        build_canonical_pdf(root, output, replace_existing=replace_canonical)
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--manuscript-stem', default='GENESIS_Manuscript_Round3')
    parser.add_argument('--docx-only', action='store_true', help='Build editable Word source without rendering a PDF')
    parser.add_argument('--replace-canonical', action='store_true', help='Explicitly replace an unfrozen canonical PDF after a manuscript revision')
    args=parser.parse_args()
    build(args.root, manuscript_stem=args.manuscript_stem, docx_only=args.docx_only, replace_canonical=args.replace_canonical)
