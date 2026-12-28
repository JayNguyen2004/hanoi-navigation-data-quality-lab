"""Read local GeoJSON and OpenStreetMap XML exports; no downloads or writes to OSM."""
import json
import xml.etree.ElementTree as ET
from pathlib import Path

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def read_network(path):
    path=Path(path)
    if path.suffix.lower() not in (".osm",".xml"):
        return read_json(path)
    # Local, trusted export only; do not accept DTD/entity declarations.
    with path.open("rb") as f:
        header=f.read(8192).upper()
        if b"<!DOCTYPE" in header or b"<!ENTITY" in header:
            raise ValueError("DTD and entity declarations are not supported")
    root=ET.parse(path).getroot()
    if root.tag!="osm": raise ValueError("Expected OSM XML root")
    nodes={}
    for n in root.findall("node"):
        nodes[n.attrib["id"]]=[float(n.attrib["lon"]),float(n.attrib["lat"])]
    features=[]; omissions=[]; restrictions=0
    for w in root.findall("way"):
        tags={t.attrib["k"]:t.attrib["v"] for t in w.findall("tag")}
        if "highway" not in tags: continue
        refs=[n.attrib["ref"] for n in w.findall("nd")]
        fid="way/"+w.attrib["id"]
        missing=[n for n in refs if n not in nodes]
        if missing:
            omissions.append({"feature_id":fid,"missing_nodes":len(missing)})
            continue
        features.append({"type":"Feature","id":fid,"properties":{**tags,"osm_node_ids":refs},
                         "geometry":{"type":"LineString","coordinates":[nodes[n] for n in refs]}})
    for rel in root.findall("relation"):
        tags={t.attrib["k"]:t.attrib["v"] for t in rel.findall("tag")}
        if tags.get("type")=="restriction" or any(k.startswith("restriction:") for k in tags): restrictions+=1
    return {"type":"FeatureCollection","features":features,"source_metadata":{"format":"OSM XML",
            "omitted_ways":omissions,"turn_restriction_relations":restrictions}}
