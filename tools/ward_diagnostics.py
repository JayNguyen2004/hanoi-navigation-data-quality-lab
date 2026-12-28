"""Explain ward route outcomes using the exact audit graph and output.
This is a graph diagnosis, not a real-world navigation validation.
"""
import argparse,csv,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from route_lab.audit import Line
from route_lab.network import RoadGraph,car_allowed
from route_lab.io import read_json
from route_lab.export import write_json

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('data',type=Path);p.add_argument('results',type=Path);a=p.parse_args()
    doc=read_json(a.data/'roads.geojson')
    lines=[Line(f['id'],0,f['geometry']['coordinates'],f['properties'],f['properties']['osm_node_ids'],0) for f in doc['features']]
    graph=RoadGraph(lines);comps=graph.components()
    ids={node:i+1 for i,c in enumerate(comps) for node in c}
    cases={x['id']:x for x in read_json(a.data/'route_cases.json')}
    report=read_json(a.results/'report.json')
    rows=[]
    for r in report['route_tests']:
        case=cases[r['id']];s=('osm',case['start_osm_node']);t=('osm',case['end_osm_node'])
        i,j=ids.get(s),ids.get(t)
        reason='Directed path found' if r['status']=='reachable' else 'Different weak components' if i!=j else 'No directed path within same weak component'
        assert graph.nearest_node(case['start'],30)[0]==s and graph.nearest_node(case['end'],30)[0]==t
        rows.append(dict(id=r['id'],start=case['start_label'],end=case['end_label'],start_osm_node=s[1],end_osm_node=t[1],
                         status=r['status'],distance_m=r['distance_m'],start_component_size=len(comps[i-1]),end_component_size=len(comps[j-1]),
                         explanation=reason,snap_start_m=r['snap_start_m'],snap_end_m=r['snap_end_m']))
    counts=Counter(l.tags['highway'] for l in lines if car_allowed(l.tags))
    summary={'motorcar_eligible_ways':sum(counts.values()),'motorcar_eligible_by_class':dict(counts),
             'component_sizes':[len(c) for c in comps],'route_diagnostics':rows}
    write_json(a.results/'graph_diagnostics.json',summary)
    with (a.results/'route_summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with (a.results/'issue_summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['issue_code','count']);w.writerows(sorted(report['issue_counts'].items(),key=lambda x:-x[1]))
    print('Component sizes:',summary['component_sizes'])
    for r in rows:print(r['id'],r['status'],r['distance_m'],r['explanation'])
if __name__=='__main__':main()
