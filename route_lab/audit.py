"""Reproducible geometry, topology and navigation-readiness checks."""
from __future__ import annotations
from dataclasses import dataclass
from collections import defaultdict
import math
import re
from .geometry import (Point, coordinate, distance_m, LocalProjection, Grid, nearest,
                       intersection, polygon_rings, in_boundary)
from .network import RoadGraph, level, node_key

HANOI_BBOX=(105.1,20.5,106.1,21.5)
KNOWN_HIGHWAY=set("motorway motorway_link trunk trunk_link primary primary_link secondary secondary_link tertiary tertiary_link unclassified residential living_street service track road pedestrian footway cycleway steps path bridleway construction proposed corridor platform raceway busway escape rest_area services turning_circle turning_loop".split())

@dataclass
class Line:
    fid: str
    part: int
    points: list[Point]
    tags: dict
    node_ids: list | None
    length: float

def audit(document: dict, *, max_gap_m=500., endpoint_tolerance_m=2., bbox=HANOI_BBOX,
          boundary=None, route_cases=None, route_snap_m=30.) -> dict:
    if not isinstance(document,dict) or document.get("type")!="FeatureCollection" or not isinstance(document.get("features"),list):
        raise ValueError("Expected a GeoJSON FeatureCollection")
    for x in (max_gap_m,endpoint_tolerance_m,route_snap_m):
        if not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) or x<=0:
            raise ValueError("Thresholds must be positive and finite")
    if bbox is not None:
        if len(bbox)!=4: raise ValueError("Expected bbox west south east north")
        coordinate(bbox[:2]);coordinate(bbox[2:])
        if bbox[0]>=bbox[2] or bbox[1]>=bbox[3]: raise ValueError("Invalid bbox ordering")
    polys=polygon_rings(boundary) if boundary is not None else None
    lines=[]; issues=[]; ids=set(); seen_geom={}; node_positions={}; issue_keys=set()
    def issue(fid,code,detail,point=None,severity="warning",related=None):
        key=(fid,code,related,None if point is None else tuple(round(v,7) for v in point))
        if key in issue_keys: return
        issue_keys.add(key)
        issues.append({"issue_id":f"QA-{len(issues)+1:06d}","feature_id":str(fid),"code":code,"severity":severity,"detail":detail,
                       "related_feature_id":related,"coordinates":point})
    metadata=document.get("source_metadata",{})
    if not isinstance(metadata,dict): metadata={}
    for omission in metadata.get("omitted_ways",[]):
        issue(omission["feature_id"],"missing_osm_nodes",f"Way omitted: {omission['missing_nodes']} missing nodes",severity="error")
    if metadata.get("turn_restriction_relations",0):
        issue("dataset","unsupported_turn_restrictions",f"{metadata['turn_restriction_relations']} restriction relations not enforced")
    if not document["features"]:
        issue("dataset","empty_network","No input road features",severity="error")
    for i,f in enumerate(document["features"]):
        if not isinstance(f,dict) or f.get("type")!="Feature":
            issue(i,"invalid_feature","Expected GeoJSON Feature",severity="error");continue
        raw_id=f.get("id",i)
        fid=str(raw_id) if isinstance(raw_id,(str,int,float)) and not isinstance(raw_id,bool) else str(i)
        if fid in ids:
            issue(fid,"duplicate_id","Feature ID repeated; later feature excluded",severity="error");continue
        ids.add(fid)
        tags=f.get("properties") or {}
        if not isinstance(tags,dict):
            issue(fid,"invalid_properties","Properties must be an object",severity="error");continue
        g=f.get("geometry")
        if not isinstance(g,dict) or g.get("type") not in ("LineString","MultiLineString"):
            issue(fid,"unsupported_geometry","Expected LineString or MultiLineString",severity="error");continue
        raw=g.get("coordinates")
        parts=[raw] if g["type"]=="LineString" else raw
        if not isinstance(parts,list) or not parts:
            issue(fid,"invalid_coordinates","Missing geometry parts",severity="error");continue
        for part,vertices in enumerate(parts):
            try:
                if not isinstance(vertices,list) or len(vertices)<2: raise ValueError("LineString needs >=2 positions")
                pts=[coordinate(p) for p in vertices]
            except (ValueError,TypeError,OverflowError) as err:
                issue(fid,"invalid_coordinates",f"Part {part}: {err}",severity="error");continue
            length=0.
            for j,(a,b) in enumerate(zip(pts,pts[1:])):
                d=distance_m(a,b);length+=d
                if d<.01: issue(fid,"duplicate_vertex",f"Part {part}, consecutive vertices {j}/{j+1} overlap",a)
                elif d>max_gap_m: issue(fid,"long_vertex_gap",f"Part {part}, segment {j}: {d:.1f} m",a)
            if length<.01:
                issue(fid,"zero_length","Zero-length part excluded",pts[0],"error");continue
            node_ids=tags.get("osm_node_ids")
            if node_ids is not None:
                if g["type"]=="MultiLineString" or not isinstance(node_ids,list) or len(node_ids)!=len(pts) or any(not isinstance(n,(str,int)) or isinstance(n,bool) for n in node_ids):
                    issue(fid,"invalid_node_ids","OSM node IDs must align with LineString vertices",pts[0],"error");continue
                proposed={}
                conflict=False
                for n,p in zip(node_ids,pts):
                    n=str(n)
                    if (n in node_positions and node_positions[n]!=p) or (n in proposed and proposed[n]!=p): conflict=True;break
                    proposed[n]=p
                if conflict: issue(fid,"inconsistent_node_coordinates","Same OSM node ID has different coordinates",pts[0],"error");continue
                node_positions.update(proposed)
            if bbox:
                outside=next((p for p in pts if not (bbox[0]<=p[0]<=bbox[2] and bbox[1]<=p[1]<=bbox[3])),None)
                if outside is not None: issue(fid,"outside_study_envelope","Vertex outside configured research bbox",outside)
            if polys:
                outside=next((p for p in pts if not in_boundary(p,polys)),None)
                if outside is not None: issue(fid,"outside_boundary","Vertex outside supplied polygon boundary (not clipping)",outside)
            geometry=tuple((round(p[0],7),round(p[1],7)) for p in pts)
            key=min(geometry,geometry[::-1])
            if key in seen_geom: issue(fid,"duplicate_geometry","Identical vertex sequence, including reverse order",pts[0],related=seen_geom[key])
            else: seen_geom[key]=fid
            line=Line(fid,part,pts,tags,node_ids,length)
            lines.append(line)
            attribute_checks(line,issue)
    if not lines and document["features"]: issue("dataset","no_valid_lines","No valid road parts",severity="error")
    if lines:
        origin=lines[0].points[0]; proj=LocalProjection(origin)
        topology(lines,proj,endpoint_tolerance_m,issue)
    graph=RoadGraph(lines)
    components=graph.components()
    for c in components[1:]:
        representative=c[0]; fid=sorted(graph.owners[representative])[0]
        issue(fid,"disconnected_component",f"Weak motorcar component with {len(c)} nodes, outside largest component",
              graph.nodes[representative])
    if lines and not graph.nodes: issue("dataset","empty_motorcar_graph","No traversable motorcar edges")
    cases=graph.run_cases(route_cases if route_cases is not None else [],route_snap_m)
    for r in cases:
        if r["passed"] is False:
            issue("route/"+r["id"],"route_expectation_failed",f"Expected {r['expected']}; observed {r['status']}",r["start"],"error")
    network={"type":"FeatureCollection","features":[{"type":"Feature","id":f"{l.fid}:{l.part}","properties":{**l.tags,"source_id":l.fid,"part":l.part,"length_m":round(l.length,2)},
             "geometry":{"type":"LineString","coordinates":l.points}} for l in lines]}
    info=[{"feature_id":l.fid,"part":l.part,"vertices":len(l.points),"length_m":round(l.length,2)} for l in lines]
    counts={}
    for it in issues: counts[it["code"]]=counts.get(it["code"],0)+1
    return {"schema_version":"2.0","input_features":len(document["features"]),"valid_lines":len(lines),
            "total_length_m":round(sum(l.length for l in lines),2),"error_count":sum(i["severity"]=="error" for i in issues),
            "warning_count":sum(i["severity"]=="warning" for i in issues),"issue_counts":dict(sorted(counts.items())),
            "thresholds":{"max_gap_m":max_gap_m,"endpoint_tolerance_m":endpoint_tolerance_m,"bbox":bbox,"polygon_boundary":polys is not None,"route_snap_m":route_snap_m},
            "graph":{"profile":"experimental motorcar","nodes":len(graph.nodes),"directed_edges":graph.edge_count,
                     "weak_components":len(components),"largest_component_nodes":len(components[0]) if components else 0,
                     "largest_component_share":round(len(components[0])/len(graph.nodes),4) if components else 0},
            "route_tests":cases,"source_metadata":metadata,"lines":info,"issues":issues,"network":network,
            "limitation":"Research screening only; no live road verification or upload eligibility. Routing uses explicit shared nodes, limited static access/oneway tags, no turn restrictions or conditional routing."}

def attribute_checks(l,issue):
    tags=l.tags;p=l.points[0];fid=l.fid
    highway=tags.get("highway")
    if not isinstance(highway,str) or not highway:
        issue(fid,"missing_highway","No highway classification",p)
    elif highway not in KNOWN_HIGHWAY: issue(fid,"unrecognized_highway",f"Review highway={highway}",p)
    if "oneway" in tags and str(tags["oneway"]).lower() not in ("yes","no","true","false","1","0","-1"):
        issue(fid,"unsupported_oneway",f"Review oneway={tags['oneway']}; route model cannot resolve it",p)
    if "layer" in tags:
        try: int(tags["layer"])
        except (TypeError,ValueError): issue(fid,"invalid_layer","Layer is not an integer",p)
    if "maxspeed" in tags:
        speed=str(tags["maxspeed"]).strip()
        if not (re.fullmatch(r"(?:[1-9]\d*(?:\.\d+)?)(?:\s*(?:km/h|mph|knots))?",speed) or speed in ("none","walk","signals","variable","national","urban","rural") or ":" in speed):
            issue(fid,"review_maxspeed",f"Review maxspeed={speed}; not parsed by this profile",p)
    if any(k.endswith(":conditional") for k in tags):
        issue(fid,"conditional_tags_unsupported","Conditional tags not applied by routing model",p)
    if str(tags.get("access","")) not in ("","yes","no","private","permissive","destination","customers","delivery","agricultural","forestry","permit","discouraged","designated","official"):
        issue(fid,"review_access","Unrecognized access value",p)

def topology(lines,proj,tol,issue):
    segments=[]; grid=Grid()
    owners=defaultdict(set)
    for li,l in enumerate(lines):
        for j,p in enumerate(l.points): owners[node_key(l,j)].add(li)
        for j,(a,b) in enumerate(zip(l.points,l.points[1:])):
            if distance_m(a,b)<.01: continue
            a,b=proj.xy(a),proj.xy(b)
            index=len(segments)
            segments.append((li,j,a,b));grid.insert(index,a,b)
    for idx,(li,j,a,b) in enumerate(segments):
        l=lines[li]
        for other in sorted(grid.query(a,b)):
            if other<=idx: continue
            mi,k,c,d=segments[other];m=lines[mi]
            hit=intersection(a,b,c,d)
            if not hit: continue
            kind,p,t,u=hit; pt=proj.lonlat(p)
            if li==mi:
                adjacent=abs(j-k)==1 or (l.points[0]==l.points[-1] and {j,k}=={0,len(l.points)-2})
                if adjacent and kind=="point": continue
                issue(l.fid,"self_intersection" if kind=="point" else "self_overlap","Non-simple road geometry",pt)
                continue
            # Explicit shared OSM nodes override level heuristics; exact XY shared nodes use same level.
            jt=j if t<1e-7 else j+1 if t>1-1e-7 else None
            ku=k if u<1e-7 else k+1 if u>1-1e-7 else None
            connected=jt is not None and ku is not None and node_key(l,jt)==node_key(m,ku)
            if level(l.tags)!=level(m.tags) and not connected: continue
            if kind=="overlap": issue(l.fid,"overlapping_segments","Collinear overlapping road segments",pt,related=m.fid)
            elif not connected:
                issue(l.fid,"junction_without_shared_node","At-grade crossing or T-junction candidate without explicit shared node",pt,related=m.fid)
    for li,l in enumerate(lines):
        if l.points[0]==l.points[-1]: continue
        for j in (0,len(l.points)-1):
            p=l.points[j]; xy=proj.xy(p); key=node_key(l,j)
            if any(other!=li for other in owners[key]): continue
            best=None
            for si in sorted(grid.query(xy,xy,pad=tol)):
                mi,k,a,b=segments[si];m=lines[mi]
                if mi==li or level(l.tags)!=level(m.tags): continue
                dist,t,q=nearest(xy,a,b)
                if dist<=tol and (best is None or dist<best[0]): best=(dist,m.fid,t,proj.lonlat(q))
            if best:
                d,fid,t,_=best
                if d>1e-4: issue(l.fid,"near_miss_endpoint",f"Endpoint {d:.2f} m from another road; review undershoot/near miss",p,related=fid)
                # exact contacts are already reported by segment intersection
            else: issue(l.fid,"unmatched_endpoint","No same-level nearby road within threshold; may be a legitimate dead end",p)

def main():
    from .cli import main as run
    return run()
if __name__=="__main__":
    raise SystemExit(main())
