"""Check the saved real OSM run and its machine-readable outputs (not road accuracy)."""
from pathlib import Path
import json,hashlib,csv
from collections import Counter
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'data/hai-ba-trung';R=ROOT/'results/hai-ba-trung'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    source=ET.parse(D/'source.osm').getroot();scope=read(D/'scope.json');r=read(R/'report.json')
    assert source.tag=='osm' and source.find('remark') is None
    assert source.find('meta').get('osm_base')==scope['osm_base']
    assert scope['source_sha256']==sha(D/'source.osm')
    for element,key in [('node','nodes'),('way','ways'),('relation','relations')]:
        assert len(source.findall(element))==scope['raw_counts'][key]
    assert scope['raw_counts']['highway_ways']==scope['selected_way_count']+sum(scope['exclusions'].values())
    assert not scope['omitted_ways']
    assert len(read(D/'roads.geojson')['features'])==r['input_features']==r['valid_lines']==1387
    for key,filename in [('input','roads.geojson'),('boundary','boundary.geojson'),('route_cases','route_cases.json')]:
        assert r['provenance'][key]['sha256']==sha(D/filename)
    assert len(read(R/'network.geojson')['features'])==r['valid_lines']
    assert len(read(R/'issues.geojson')['features'])==r['warning_count']+r['error_count']==564
    assert len(list(csv.DictReader((R/'issues.csv').open(encoding='utf-8-sig'))))==564
    assert Counter(x['code'] for x in r['issues'])==r['issue_counts']
    assert r['error_count']==0 and r['graph']['weak_components']==31 and r['graph']['nodes']==1738
    assert len(r['route_tests'])==5 and all(x['passed'] is None for x in r['route_tests'])
    assert Counter(x['status'] for x in r['route_tests'])=={'reachable':2,'unreachable':3}
    diag=read(R/'graph_diagnostics.json')
    assert sum(diag['component_sizes'])==r['graph']['nodes'] and len(diag['component_sizes'])==r['graph']['weak_components']
    assert all(d['status']==t['status'] and d['distance_m']==t['distance_m'] for d,t in zip(diag['route_diagnostics'],r['route_tests']))
    assert all(x['snap_start_m']==x['snap_end_m']==0 for x in r['route_tests'])
    route=read(R/'routes.geojson')['features']
    assert len(route)==5 and sum(x['geometry'] is not None for x in route)==2
    for name in ['hai-ba-trung-qa.png','hai-ba-trung-route.png','hai-ba-trung-diagnostics.png']:
        assert (ROOT/'docs/media'/name).read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
    log=(ROOT/'results/logs/ward-unit-tests.txt').read_text()
    assert 'Ran 37 tests' in log and '\nOK\n' in log
    log=(ROOT/'results/logs/ward-dashboard-smoke.txt').read_text()
    assert 'passed (mock DOM/canvas)' in log
    print('Verified the saved OSM snapshot hash, scope counts, audit/export counts, source hashes, exploratory route outcomes, component totals, PNG signatures, unit tests and mock dashboard smoke test.')
if __name__=='__main__': main()
