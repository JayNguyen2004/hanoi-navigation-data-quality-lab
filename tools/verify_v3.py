"""Check the immutable v3 snapshots, derived selections and recorded experiment results."""
import csv
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / 'results/v3'
D = ROOT / 'data'

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def rows(p):
    with p.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def source(p, expected):
    raw = p.read_bytes()
    root = ET.fromstring(raw)
    assert root.tag == 'osm' and root.find('remark') is None
    nodes = {e.get('id'): (float(e.get('lon')), float(e.get('lat'))) for e in root.findall('node')}
    ways = {e.get('id'): [n.get('ref') for n in e.findall('nd')] for e in root.findall('way')}
    counts = {'nodes': len(nodes), 'ways': len(ways), 'relations': len(root.findall('relation'))}
    assert hashlib.sha256(raw).hexdigest() == expected
    assert all(n in nodes for seq in ways.values() for n in seq)
    print(p.relative_to(ROOT), counts, 'SHA-256 verified')
    return nodes, ways

def selection(folder, scope, n, db):
    doc = read(folder / (scope + '_roads.geojson'))
    routing = read(folder / (scope + '_routing.json'))
    features = doc['features']
    nodes, ways = db
    assert len(features) == n == routing['metadata']['selected_ways']
    assert len({f['id'] for f in features}) == n
    for f in features:
        seq = f['properties']['osm_node_ids']
        assert seq == ways[f['id'].split('/')[1]]
        assert [tuple(c) for c in f['geometry']['coordinates']] == [nodes[v] for v in seq]
    print(folder.relative_to(ROOT), scope, n, 'original OSM way/node sequences verified')
    return routing

def main():
    a = source(D/'hai-ba-trung-buffer/source.osm', '43c72ae4244019f8ea9367938d8397cb0624e2d957d676b0e68acd05183936b5')
    b = source(D/'multiward/source.osm', 'b67af77e3008e88ca79f2ac0eb4498da42890eb103b6ddf75610ed1f25410188')
    selection(D/'hai-ba-trung-buffer', 'ward', 1387, a)
    rt = selection(D/'hai-ba-trung-buffer', 'buffer', 3530, a)
    assert len(rt['restrictions']) == 120
    selection(D/'multiward/bach-mai', 'ward', 1494, b)
    selection(D/'multiward/cau-giay', 'ward', 2838, b)
    main = rows(R/'route_results.csv'); other = rows(R/'multiward/route_results.csv')
    summary = read(R/'summary.json')
    assert len(main) == summary['algorithm_pairs'] == summary['algorithm_agreement'] == 480
    assert len(other) == 150 and all(r['agreement'] == 'True' for r in main + other)
    grp = Counter((r['scope'],r['mode'],r['slot']) for r in main)
    assert len(grp) == 12 and set(grp.values()) == {40}
    for s in summary['scenarios']:
        sub = [r for r in main if (r['scope'],r['mode'],r['slot']) == (s['scope'],s['mode'],s['slot'])]
        reach = [r for r in sub if r['status']=='reachable']
        assert len(reach) == s['reachable']
        for alg in ('astar','dijkstra'):
            assert sum(int(r[alg+'_expanded']) for r in reach) == s[alg+'_expansions_reachable']
    counts = Counter((r['ward'],r['mode']) for r in other)
    assert len(counts) == 6 and set(counts.values()) == {25}
    for s in read(R/'multiward/summary.json'):
        assert sum(r['status']=='reachable' for r in other if (r['ward'],r['mode']) == (s['ward'],s['mode'])) == s['reachable']
    qa = summary['qa']
    assert qa['ward_candidate_records'] == sum(qa['ward_priority_counts'].values()) == 284
    assert qa['ward_priority_counts']['topology_review'] == 8
    restrict = [r for r in rows(R/'restrictions.csv') if r['scope']=='buffer' and r['mode']=='motorcar' and r['slot']=='morning']
    assert len(restrict) == 120 and sum(r['status']=='enforced' for r in restrict)==36
    ab = rows(R/'restriction_ablation.csv')
    assert len(ab) == 80 and sum(r['changed']=='True' for r in ab)==3
    comparison = read(R/'snapshot_comparison.json')
    assert comparison['common_ids']==comparison['unchanged_common']==1387
    assert (R/'dashboard.html').stat().st_size > 1000000
    assert all((ROOT/'docs/media'/p).stat().st_size>10000 for p in ('v3-native-review.png','v3-motorcycle-review.png','v3-three-wards.png','v3-routing-benchmark.png'))
    print('630/630 recorded algorithm comparisons; scenario, QA, restriction, ablation and snapshot counts consistent')
    print('PASS: immutable input and recorded artifact integrity')
if __name__=='__main__':
    main()
