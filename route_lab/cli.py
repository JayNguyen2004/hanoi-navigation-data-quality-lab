"""CLI: local road audit, reproducible reports, and optional route regression cases."""
import argparse
import hashlib
import json
from pathlib import Path
from .audit import audit,HANOI_BBOX
from .io import read_json,read_network
from .export import export_bundle,write_json

def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
    return {"filename":Path(path).name,"sha256":h.hexdigest()}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path,help="GeoJSON road lines or local .osm XML")
    p.add_argument("--boundary",type=Path,help="Polygon/MultiPolygon WGS84 GeoJSON (vertex containment check)")
    p.add_argument("--routes",type=Path,help="JSON array of route regression cases")
    p.add_argument("--output",type=Path,help="Write full JSON report (legacy option)")
    p.add_argument("--out-dir",type=Path,help="Write JSON, GeoJSON, CSV, offline dashboard")
    p.add_argument("--source",default="unspecified",help="Data provenance label, e.g. local OSM export")
    p.add_argument("--license-info",default="unspecified",help="Data license / attribution note")
    p.add_argument("--max-gap-m",type=float,default=500)
    p.add_argument("--endpoint-tolerance-m",type=float,default=2)
    p.add_argument("--route-snap-m",type=float,default=30)
    group=p.add_mutually_exclusive_group()
    group.add_argument("--bbox",type=float,nargs=4,metavar=("WEST","SOUTH","EAST","NORTH"),default=HANOI_BBOX)
    group.add_argument("--no-bbox",action="store_true")
    args=p.parse_args(argv)
    try:
        doc=read_network(args.input)
        boundary=read_json(args.boundary) if args.boundary else None
        routes=read_json(args.routes) if args.routes else []
        r=audit(doc,max_gap_m=args.max_gap_m,endpoint_tolerance_m=args.endpoint_tolerance_m,
                bbox=None if args.no_bbox else args.bbox,boundary=boundary,route_cases=routes,route_snap_m=args.route_snap_m)
        r["provenance"]={"source":args.source,"license_info":args.license_info,"input":digest(args.input),
                         "boundary":digest(args.boundary) if args.boundary else None,"route_cases":digest(args.routes) if args.routes else None}
        if args.out_dir: export_bundle(r,args.out_dir)
        if args.output:
            args.output.parent.mkdir(parents=True,exist_ok=True);write_json(args.output,r)
        if not args.out_dir and not args.output: print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))
        else: print(f"Road parts: {r['valid_lines']} | Errors: {r['error_count']} | Warnings: {r['warning_count']} | Components: {r['graph']['weak_components']}")
    except (OSError,ValueError,TypeError,KeyError,OverflowError) as err:
        p.error(str(err))
    except Exception as err:
        import xml.etree.ElementTree as ET
        if isinstance(err,ET.ParseError): p.error(f"Invalid OSM XML: {err}")
        raise
    return 1 if r["error_count"] else 0

if __name__=="__main__":
    raise SystemExit(main())
