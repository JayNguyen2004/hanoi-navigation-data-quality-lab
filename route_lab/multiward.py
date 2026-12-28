"""Independent area-only transfer experiments for complete OSM ward polygons."""
import argparse,random
from pathlib import Path
from .geometry import polygon_rings,in_boundary,distance_m
from .advanced import NavigationGraph
from .profiles import MODES,parse_time
from .io import read_json
from .export import write_json
from .experiments import csv_write,scope_inputs

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,default=Path('data/multiward'));p.add_argument('--out',type=Path,default=Path('results/v3/multiward'));p.add_argument('--cases',type=int,default=25);p.add_argument('--time',default='2026-12-28T12:00:00+07:00');a=p.parse_args(argv)
    a.out.mkdir(parents=True,exist_ok=True);summary=[];rows=[];allroutes=[];restriction_rows=[];when=parse_time(a.time)
    for d in sorted(a.data.iterdir()):
        if not d.is_dir() or not (d/'ward_roads.geojson').is_file():continue
        doc,dt=scope_inputs(d,'ward');pol=polygon_rings(read_json(d/'boundary.geojson'))
        gs={m:NavigationGraph(doc,dt,m,when) for m in MODES};g=gs['motorcar']
        nodes=sorted(n for n,p in g.nodes.items() if in_boundary(p,pol))
        rnd=random.Random(20261228);pairs=set()
        if a.cases<1 or len(nodes)<2:raise ValueError('insufficient case count/eligible nodes')
        # Fixed seeded sampling without selecting by reachability.
        for _ in range(a.cases*1000):
            if len(pairs)==a.cases:break
            x,y=rnd.sample(nodes,2)
            if distance_m(g.nodes[x],g.nodes[y])>=250:pairs.add((x,y))
        if len(pairs)!=a.cases:raise ValueError('insufficient distinct cases >=250 m apart')
        pairs=sorted(pairs)
        for mode,g in gs.items():
            hits=0;agree=0;unsnap=0;unreach=0;expanded=[0,0]
            for i,(x,y) in enumerate(pairs):
                a1=g.route(x,y,'astar');a2=g.route(x,y,'dijkstra')
                assert a1['status']==a2['status'] and a1['distance_m']==a2['distance_m']
                agree+=1;hits+=a1['status']=='reachable';unsnap+=a1['status']=='unsnapped';unreach+=a1['status']=='unreachable'
                expanded[0]+=a1['expanded_states'];expanded[1]+=a2['expanded_states']
                rows.append({'ward':d.name,'mode':mode,'case':i+1,'start_osm_node':x,'end_osm_node':y,'status':a1['status'],'distance_m':a1['distance_m'],
                             'astar_expanded':a1['expanded_states'],'dijkstra_expanded':a2['expanded_states'],'agreement':True})
                if a1['status']=='reachable' and i<3:
                    allroutes.append({'type':'Feature','geometry':{'type':'LineString','coordinates':a1['coordinates']},'properties':{'ward':d.name,'mode':mode,'case':i+1,'distance_m':a1['distance_m']}})
            s=g.summary()
            summary.append({'ward':d.name,'area_km2':dt['metadata']['ward_area_km2'],'ways':len(doc['features']),'length_km':dt['metadata']['ward_length_km'],
                            'osm_base':dt['metadata']['osm_base'],'mode':mode,'cases':len(pairs),'reachable':hits,'unreachable':unreach,'unsnapped':unsnap,'agreement':agree,
                            'astar_expanded':expanded[0],'dijkstra_expanded':expanded[1],**s})
            restriction_rows.extend({'ward':d.name,'mode':mode,**r} for r in g.restriction_report)
            print(d.name,mode,hits,'/',len(pairs),flush=True)
    write_json(a.out/'summary.json',summary);csv_write(a.out/'route_results.csv',rows);csv_write(a.out/'restrictions.csv',restriction_rows)
    write_json(a.out/'sample_routes.geojson',{'type':'FeatureCollection','features':allroutes})
if __name__=='__main__':main()
