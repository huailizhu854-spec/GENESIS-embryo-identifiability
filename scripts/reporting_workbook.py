"""Write a deterministic macro-free OOXML workbook using the project's authored styles."""
import textwrap
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from lxml import etree as ET

from reporting_template_fields import COUNT, DICTIONARY, SCHEMAS

MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG = 'http://schemas.openxmlformats.org/package/2006/relationships'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'
CORE = 'http://schemas.openxmlformats.org/package/2006/metadata/core-properties'
DC = 'http://purl.org/dc/elements/1.1/'

def col(index):
    letters = ''
    while index:
        index, rem = divmod(index-1, 26)
        letters = chr(65+rem) + letters
    return letters

def sub(parent, tag, **attrs):
    return ET.SubElement(parent, '{'+ET.QName(parent).namespace+'}'+tag, **attrs)

def root(ns, name):
    return ET.Element('{'+ns+'}'+name, nsmap={None:ns})

def xml(e):
    return ET.tostring(e, encoding='UTF-8', xml_declaration=True, standalone=True)

def sheet_part(rows, widths, styles, kind, fields=()):
    sheet = root(MAIN,'worksheet')
    view = sub(sub(sheet,'sheetViews'),'sheetView',workbookViewId='0',showGridLines='1' if kind=='input' else '0')
    if kind!='overview':
        sub(view,'pane',ySplit='1',topLeftCell='A2',activePane='bottomLeft',state='frozen')
    sub(sheet,'sheetFormatPr',defaultRowHeight='17')
    cols = sub(sheet,'cols')
    for i, width in enumerate(widths,1):
        props = dict(min=str(i),max=str(i),width=str(width),customWidth='1')
        if kind=='input':
            props['style']=styles['input']
        sub(cols,'col',**props)
    data = sub(sheet,'sheetData')
    for i, values in enumerate(rows,1):
        if kind=='overview':
            height = 39 if i==1 else 53
        elif i==1:
            height=32
        else:
            lines=max(len(textwrap.wrap(str(v),width=max(6,int(w*.86)))) for v,w in zip(values,widths))
            height=max(37,16*lines+9)
        row=sub(data,'row',r=str(i),ht=str(height),customHeight='1')
        for j, value in enumerate(values,1):
            if kind=='overview':
                style='title' if i==1 else ('label' if j==1 else 'body')
            else:
                style='header' if i==1 else 'body'
            cell=sub(row,'c',r=col(j)+str(i),s=styles[style],t='inlineStr')
            sub(sub(cell,'is'),'t').text=str(value)
    if kind=='overview':
        sub(sub(sheet,'mergeCells',count='1'),'mergeCell',ref='A1:B1')
    elif kind=='dictionary':
        sub(sheet,'autoFilter',ref=f'A1:{col(len(widths))}{len(rows)}')
    validations=[]
    for idx, f in enumerate(fields,1):
        letter=col(idx); ref=letter+'2'
        allowed=f.kind.split(' | ')
        if f.kind==COUNT:
            formula=f'OR({ref}="",EXACT({ref},"null"),EXACT({ref},"NA"),IFERROR(AND(ISNUMBER({ref}),{ref}>=0,INT({ref})={ref}),FALSE))'
            validations.append((letter,'custom',formula,'Enter an integer, null or NA.'))
        elif len(allowed)>1 and 'text' not in allowed and 'JSON object' not in allowed:
            validations.append((letter,'list','"'+','.join(allowed)+'"','Choose a listed value.'))
    if validations:
        dv=sub(sheet,'dataValidations',count=str(len(validations)))
        for letter,typ,formula,message in validations:
            val=sub(dv,'dataValidation',type=typ,sqref=f'{letter}2:{letter}1048576',
                    allowBlank='1',showErrorMessage='1',errorStyle='stop',errorTitle='Invalid value',error=message)
            sub(val,'formula1').text=formula
    return xml(sheet)

def write_workbook(path, dictionary, overview):
    layout=ET.parse(str(Path(__file__).with_name('reporting_workbook_styles.xml'))).getroot()
    styles=dict(layout.attrib)
    specs=[('Overview_And_Rules',overview,[31,101],'overview',()),
           ('Field_Dictionary',[DICTIONARY,*dictionary],[39,40,17,50,47,54,58,55],'dictionary',())]
    for _,(name,fields) in SCHEMAS.items():
        headers=[f.name for f in fields]
        specs.append((name,[headers],[min(54,max(18,len(v)+5)) for v in headers],'input',fields))
    book=ET.Element('{'+MAIN+'}workbook',nsmap={None:MAIN,'r':REL})
    sheets=sub(book,'sheets')
    bookrels=root(PKG,'Relationships')
    rels=root(PKG,'Relationships')
    sub(rels,'Relationship',Id='rId1',Type=REL+'/officeDocument',Target='xl/workbook.xml')
    sub(rels,'Relationship',Id='rId2',Type=PKG+'/metadata/core-properties',Target='docProps/core.xml')
    types=root(CT,'Types')
    sub(types,'Default',Extension='rels',ContentType='application/vnd.openxmlformats-package.relationships+xml')
    sub(types,'Default',Extension='xml',ContentType='application/xml')
    mime='application/vnd.openxmlformats-officedocument.spreadsheetml.'
    for n,t in [('/xl/workbook.xml',mime+'sheet.main+xml'),('/xl/styles.xml',mime+'styles+xml'),
                ('/docProps/core.xml','application/vnd.openxmlformats-package.core-properties+xml')]:
        sub(types,'Override',PartName=n,ContentType=t)
    parts={'xl/styles.xml':xml(layout[0])}
    for i,(name,rows,widths,kind,fields) in enumerate(specs,1):
        relid=f'rId{i}'; filename=f'worksheets/sheet{i}.xml'
        sub(sheets,'sheet',name=name,sheetId=str(i),**{'{'+REL+'}id':relid})
        sub(bookrels,'Relationship',Id=relid,Type=REL+'/worksheet',Target=filename)
        sub(types,'Override',PartName='/xl/'+filename,ContentType=mime+'worksheet+xml')
        parts['xl/'+filename]=sheet_part(rows,widths,styles,kind,fields)
    sub(bookrels,'Relationship',Id='rStyles',Type=REL+'/styles',Target='styles.xml')
    core=ET.Element('{'+CORE+'}coreProperties',nsmap={'cp':CORE,'dc':DC})
    ET.SubElement(core,'{'+DC+'}title').text='GENESIS cohort reporting templates'
    ET.SubElement(core,'{'+DC+'}creator').text='GENESIS'
    parts.update({'[Content_Types].xml':xml(types),'_rels/.rels':xml(rels),'xl/workbook.xml':xml(book),
                  'xl/_rels/workbook.xml.rels':xml(bookrels),'docProps/core.xml':xml(core)})
    with ZipFile(path,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name in sorted(parts):
            info=ZipInfo(name,(1980,1,1,0,0,0)); info.compress_type=ZIP_DEFLATED
            info.create_system=0; info.external_attr=0x20
            z.writestr(info,parts[name],compresslevel=9)
