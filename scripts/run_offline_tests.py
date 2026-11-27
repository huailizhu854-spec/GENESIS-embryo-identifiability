#!/usr/bin/env python3
"""Run the complete configured numerical/source test suite without network access."""
import argparse,os,socket,sys
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    a=ap.parse_args();root=a.root.resolve();os.chdir(root)
    os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD']='1'
    os.environ['GENESIS_SHIBASAKI_XLSX']='downloads_run/objects/1296fb22c76e7d12e9e6dde24140e456b63e9d0ac6e118837b10ef2c1ce734d3.xlsx'
    os.environ['GENESIS_MASHIKO_XLSX']='supplemental_fetched_objects/a4d084621bff02ead412918d27f56b88b2bfd3ebaa2eb7c0eeb38a13e09d74ec.xlsx'
    os.environ['GENESIS_CURRIE_XLSX']='downloads_full/objects/2f4d9fc82da94a5b37b950d30f6f748bded67f80b1377f552f525a184cc6f827.xlsx'
    sys.path.insert(0,str(root/'embryo_piaudit/src'))
    def blocked(*a,**kw):raise RuntimeError('Network disabled for offline tests')
    socket.socket.connect=blocked;socket.socket.connect_ex=blocked;socket.create_connection=blocked
    import requests
    requests.sessions.Session.request=blocked
    import pytest
    print('Offline test process: socket and HTTP connections disabled; three raw XLSX paths configured.')
    return pytest.main(['embryo_piaudit/tests','audit_tools','-ra','-q','-o','addopts=','-p','no:cacheprovider'])

if __name__=='__main__':raise SystemExit(main())
