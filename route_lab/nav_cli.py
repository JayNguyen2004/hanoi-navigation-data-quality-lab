"""Compute a distance-minimizing research route from a prepared OSM snapshot."""
import argparse,json
from pathlib import Path
from .advanced import NavigationGraph
from .profiles import parse_time,MODES
from .experiments import scope_inputs
from .export import write_json

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,default=Path('data/hai-ba-trung-buffer'))
    p.add_argument('--scope',choices=['ward','buffer'],default='buffer');p.add_argument('--mode',choices=MODES,default='motorcar')
    p.add_argument('--algorithm',choices=['astar','dijkstra'],default='astar');p.add_argument('--time',default='2026-12-28T12:00:00+07:00')
    s=p.add_mutually_exclusive_group(required=True);s.add_argument('--start-node');s.add_argument('--start',type=float,nargs=2,metavar=('LON','LAT'))
    e=p.add_mutually_exclusive_group(required=True);e.add_argument('--end-node');e.add_argument('--end',type=float,nargs=2,metavar=('LON','LAT'))
    p.add_argument('--snap-m',type=float,default=30);p.add_argument('--output',type=Path)
    a=p.parse_args(argv)
    if not 0<a.snap_m<=1000:p.error('snap distance must be 0–1000 m (exclusive zero)')
    try:
        d,rd=scope_inputs(a.data,a.scope);g=NavigationGraph(d,rd,a.mode,parse_time(a.time))
        st,sd=(a.start_node,0.0 if a.start_node in g.nodes else None) if a.start_node else g.nearest(a.start,a.snap_m)
        en,ed=(a.end_node,0.0 if a.end_node in g.nodes else None) if a.end_node else g.nearest(a.end,a.snap_m)
        r=g.route(st,en,a.algorithm);r.update(start_node=st,end_node=en,snap_start_m=sd,snap_end_m=ed,graph=g.summary(),algorithm=a.algorithm,
            limitation='Fixed-time experimental graph, unresolved restrictions remain; not validated legal navigation.')
        if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);write_json(a.output,r)
        else:print(json.dumps(r,ensure_ascii=False,indent=2))
        return 0 if r['status']=='reachable' else 1
    except (OSError,ValueError,KeyError) as err:p.error(str(err))
if __name__=='__main__':raise SystemExit(main())
