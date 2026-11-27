"""Published aggregate caches require exact, non-percentage source lineage."""
from pathlib import Path
import sys
import zipfile
import xml.etree.ElementTree as ET
import pytest
from openpyxl import Workbook

sys.path.insert(0,str(Path(__file__).resolve().parent))
from source_evidence import replay_count, published_sum_provenance


def fixture(tmp_path, cached=9, formula='SUM(A1:A2)', percentage=False):
    p=tmp_path/'fixture.xlsx'
    w=Workbook();s=w.active;s.title='Counts';s['A1']=4;s['A2']=5;s['A3']='='+formula
    if percentage:s['A1'].number_format='0%'
    w.save(p)
    with zipfile.ZipFile(p) as z:content={n:z.read(n) for n in z.namelist()}
    ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    root=ET.fromstring(content['xl/worksheets/sheet1.xml'])
    root.find(".//m:c[@r='A3']/m:v",ns).text=str(cached)
    content['xl/worksheets/sheet1.xml']=ET.tostring(root)
    with zipfile.ZipFile(p,'w') as z:
        for n,b in content.items():z.writestr(n,b)
    return {'field':'/n','source_path':p.name,'format':'xlsx','sheet':'Counts','cell':'A3','cell_range':'A3','mode':'cell_integer','group':None}


def test_source_reported_sum_is_verified_and_labelled(tmp_path):
    m=fixture(tmp_path)
    assert replay_count(m,tmp_path)==9
    proof=published_sum_provenance(m,tmp_path)
    assert proof['value_origin']=='source_published_cached_integer_sum'
    assert proof['source_terms']==[{'cell':'A1','literal_integer':4},{'cell':'A2','literal_integer':5}]
    assert proof['not_an_independent_biological_observation'] is True


@pytest.mark.parametrize('kwargs',[{'cached':10},{'formula':'A1/A2*100'},{'percentage':True}])
def test_false_cache_arbitrary_formula_or_percentage_rejected(tmp_path,kwargs):
    with pytest.raises(ValueError):replay_count(fixture(tmp_path,**kwargs),tmp_path)
