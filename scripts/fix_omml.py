"""Normalize native Word OMML for reliable LibreOffice rendering.

No equation is rasterized. The patch reorders OMML property children and expresses
script/double-struck Latin letters with their equivalent Unicode math glyphs,
which LibreOffice imports more reliably than m:scr style metadata alone.
"""
from pathlib import Path
import argparse, zipfile, json, hashlib, re, unicodedata
from lxml import etree as E
M='http://schemas.openxmlformats.org/officeDocument/2006/math'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS={'m':M,'w':W}

def q(pref,name):return '{'+(M if pref=='m' else W)+'}'+name

def styled_character(c,style):
    if not c.isascii() or not c.isalpha():return c
    case='CAPITAL' if c.isupper() else 'SMALL'
    for name in [f'MATHEMATICAL {style} {case} {c.upper()}',f'{style} {case} {c.upper()}']:
        try:return unicodedata.lookup(name)
        except KeyError:pass
    raise ValueError(f'No Unicode equivalent for {style} {c!r}')

def fix_omml(input_path, output_path, font='Latin Modern Math'):
    input_path=Path(input_path);output_path=Path(output_path)
    if input_path.resolve()==output_path.resolve():raise ValueError('Use a new output path; input is read-only.')
    with zipfile.ZipFile(input_path) as z:files={n:z.read(n) for n in z.namelist()}
    tree=E.fromstring(files['word/document.xml'])
    before_text=''.join(tree.xpath('//m:t/text()',namespaces=NS))
    before_math=len(tree.xpath('//m:oMath',namespaces=NS))
    changes=[]
    for local,order in {'dPr':['begChr','sepChr','endChr','grow','shp','ctrlPr'],'rPr':['lit','nor','scr','sty','brk','aln']}.items():
        for node in tree.findall('.//m:'+local,NS):
            old=list(node)
            new=sorted(old,key=lambda c:order.index(E.QName(c).localname) if E.QName(c).localname in order else len(order))
            if old!=new:
                node[:]=new
                changes.append({'kind':'property_order','element':local,'before':[E.QName(c).localname for c in old],'after':[E.QName(c).localname for c in new]})
    for run in tree.findall('.//m:r',NS):
        pr=run.find('m:rPr',NS)
        scr=pr.find('m:scr',NS) if pr is not None else None
        text=run.find('m:t',NS)
        if scr is not None and text is not None:
            style=scr.get(q('m','val'))
            sty=pr.find('m:sty',NS)
            weight=sty.get(q('m','val')) if sty is not None else 'p'
            if style in ('script','double-struck') and weight not in ('b','bi'):
                old=text.text or ''; unicode_style='SCRIPT' if style=='script' else 'DOUBLE-STRUCK'
                new=''.join(styled_character(c,unicode_style) for c in old)
                text.text=new;pr.remove(scr)
                changes.append({'kind':'equivalent_math_glyph','style':style,'before':old,'after':new})
        wr=run.find('w:rPr',NS)
        if wr is None:
            wr=E.Element(q('w','rPr'));run.insert(1 if pr is not None else 0,wr)
        rf=wr.find('w:rFonts',NS)
        if rf is None:rf=E.Element(q('w','rFonts'));wr.insert(0,rf)
        for key in ['ascii','hAnsi','eastAsia','cs']:rf.set(q('w',key),font)
    after_text=''.join(tree.xpath('//m:t/text()',namespaces=NS))
    assert re.findall(r'\d+',before_text)==re.findall(r'\d+',after_text),'Numeric token changed'
    assert len(tree.xpath('//m:oMath',namespaces=NS))==before_math,'Native equation count changed'
    files['word/document.xml']=E.tostring(tree,encoding='UTF-8',xml_declaration=True,standalone=True)
    settings=E.fromstring(files['word/settings.xml'])
    mp=settings.find('m:mathPr',NS)
    if mp is None:mp=E.Element(q('m','mathPr'));settings.append(mp)
    mf=mp.find('m:mathFont',NS)
    if mf is None:mf=E.Element(q('m','mathFont'));mp.insert(0,mf)
    mf.set(q('m','val'),font)
    files['word/settings.xml']=E.tostring(settings,encoding='UTF-8',xml_declaration=True,standalone=True)
    output_path.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output_path,'w',zipfile.ZIP_DEFLATED) as z:
        for n,data in files.items():z.writestr(n,data)
    return {'input':input_path.name,'output':output_path.name,'input_sha256':hashlib.sha256(input_path.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(output_path.read_bytes()).hexdigest(),'math_font':font,'native_equation_count':before_math,'numeric_tokens_unchanged':True,'equations_rasterized':False,'changes':changes}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--font',default='Latin Modern Math');p.add_argument('--record',type=Path)
    a=p.parse_args();record=fix_omml(a.input,a.output,a.font)
    if a.record:a.record.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(record,ensure_ascii=False,indent=2))
