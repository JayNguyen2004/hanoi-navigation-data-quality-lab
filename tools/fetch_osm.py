"""Optional online acquisition command (not used for committed browser-exported snapshots).
Public Overpass query only; never edits OSM. Atomic save after validating XML and root.
"""
import argparse,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode,urlparse

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('query',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--endpoint',default='https://overpass-api.de/api/interpreter')
    p.add_argument('--user-agent',default='HanoiNavigationDataQualityLab/3.0 (research)')
    p.add_argument('--max-mb',type=int,default=80);p.add_argument('--timeout',type=int,default=180)
    a=p.parse_args()
    if a.output.exists():p.error('Refusing to overwrite immutable snapshot')
    if a.max_mb<1 or a.timeout<1 or urlparse(a.endpoint).scheme!='https':p.error('Use HTTPS, positive timeout and size budget')
    q=a.query.read_text(encoding='utf-8')
    req=Request(a.endpoint,data=urlencode({'data':q}).encode(),headers={'User-Agent':a.user_agent,'Content-Type':'application/x-www-form-urlencoded'})
    with urlopen(req,timeout=a.timeout) as response:
        result=response.read(a.max_mb*1024*1024+1)
    if len(result)>a.max_mb*1024*1024:raise ValueError('Response exceeded size budget')
    if b'<!DOCTYPE' in result.upper() or b'<!ENTITY' in result.upper():raise ValueError('Unsafe XML declarations')
    root=ET.fromstring(result)
    if root.tag!='osm' or root.find('remark') is not None or not root.findall('way'):raise ValueError('No complete OSM way response')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('xb') as f:f.write(result)
    print(a.output,len(result),hashlib.sha256(result).hexdigest())
if __name__=='__main__':main()
