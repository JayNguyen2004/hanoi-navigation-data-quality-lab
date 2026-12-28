"""Convert the exact OSM relation extract into a reproducible ward line-audit input.
Requires QGIS Python; the core audit itself is standard-library-only.
"""
import argparse, hashlib, json, sys
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import Counter
from qgis.core import (QgsApplication,QgsGeometry,QgsPointXY,QgsCoordinateReferenceSystem,
                       QgsCoordinateTransform,QgsProject)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from route_lab.export import write_json

def tags(e):
    return {t.attrib['k']:t.attrib['v'] for t in e.findall('tag')}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('out_dir',type=Path)
    p.add_argument('--relation',default='19331654')
    a=p.parse_args();a.out_dir.mkdir(parents=True,exist_ok=True)
    app=QgsApplication([],False);app.initQgis()
    root=ET.parse(a.source).getroot()
    if root.tag!='osm' or root.find('remark') is not None: raise ValueError('Incomplete or erroneous OSM response')
    ns={n.attrib['id']:[float(n.attrib['lon']),float(n.attrib['lat'])] for n in root.findall('node')}
    ways={w.attrib['id']:w for w in root.findall('way')}
    relations={r.attrib['id']:r for r in root.findall('relation')}
    ward=relations[a.relation]
    def coords(w): return [ns[n.attrib['ref']] for n in w.findall('nd')]
    def line(w): return QgsGeometry.fromPolylineXY([QgsPointXY(*xy) for xy in coords(w)])
    outer=[];inner=[]
    for m in ward.findall('member'):
        if m.get('type')=='way' and m.get('role') in ('outer','inner'):
            (outer if m.get('role')=='outer' else inner).append(line(ways[m.attrib['ref']]))
    def poly(lines):
        return QgsGeometry.unaryUnion(QgsGeometry.polygonize(lines).asGeometryCollection())
    boundary=poly(outer)
    if inner: boundary=boundary.difference(poly(inner))
    if boundary.isEmpty() or not boundary.isGeosValid(): raise ValueError('OSM boundary did not polygonize into valid geometry')
    crs=QgsCoordinateReferenceSystem('EPSG:4326')
    transform=QgsCoordinateTransform(crs,QgsCoordinateReferenceSystem('EPSG:32648'),QgsProject.instance())
    def projected(g):
        g=QgsGeometry(g);g.transform(transform);return g
    bproj=projected(boundary)
    bd={'type':'FeatureCollection','features':[{'type':'Feature','id':'relation/'+a.relation,'properties':tags(ward),'geometry':json.loads(boundary.asJson(10))}]}
    write_json(a.out_dir/'boundary.geojson',bd)
    features=[];excluded=Counter();classes=Counter();inside_len=0;whole_len=0;outside_vertices=0;selected_ids=set();omissions=[]
    for wid,w in ways.items():
        t=tags(w)
        if 'highway' not in t: continue
        if t.get('area')=='yes': excluded['explicit_area_yes']+=1;continue
        if t['highway'] in ('services','rest_area','turning_circle','turning_loop'): excluded['non_centerline_type']+=1;continue
        refs=[n.attrib['ref'] for n in w.findall('nd')]
        missing=[n for n in refs if n not in ns]
        if missing:
            omissions.append({'feature_id':'way/'+wid,'missing_nodes':len(missing)});continue
        if len(refs)<2: excluded['fewer_than_two_vertices']+=1;continue
        g=projected(line(w))
        inter=g.intersection(bproj)
        if inter.isEmpty() or inter.length()<=.01: excluded['no_positive_length_inside_polygon']+=1;continue
        inside_len+=inter.length();whole_len+=g.length()
        if g.difference(bproj).length()>.01: outside_vertices+=1
        selected_ids.add(wid);classes[t['highway']]+=1
        features.append({'type':'Feature','id':'way/'+wid,'properties':{**t,'osm_node_ids':refs},'geometry':{'type':'LineString','coordinates':coords(w)}})
    restriction_ids=[]
    for rid,r in relations.items():
        t=tags(r)
        if (t.get('type')=='restriction' or any(k.startswith('restriction:') for k in t)) and any(m.get('type')=='way' and m.get('ref') in selected_ids for m in r.findall('member')):
            restriction_ids.append(rid)
    meta={'format':'OSM XML → GeoJSON; full uncut ways','omitted_ways':omissions,'turn_restriction_relations':len(restriction_ids),
          'boundary_relation':a.relation,'osm_base':root.find('meta').get('osm_base'),
          'scope':'Positive projected line length in the OSM relation polygon; retain complete way and node IDs; no clipping for graph.',
          'source_sha256':hashlib.sha256(a.source.read_bytes()).hexdigest(),
          'raw_counts':{'nodes':len(ns),'ways':len(ways),'relations':len(relations),'highway_ways':sum('highway' in tags(w) for w in ways.values())},
          'exclusions':dict(excluded),'selected_way_count':len(features),'highway_classes':dict(classes),
          'projected_area_km2':round(bproj.area()/1e6,5),'projected_inside_length_km':round(inside_len/1000,5),
          'projected_whole_way_length_km':round(whole_len/1000,5),'ways_extending_outside_polygon':outside_vertices,
          'restriction_relation_ids':restriction_ids}
    write_json(a.out_dir/'roads.geojson',{'type':'FeatureCollection','source_metadata':meta,'features':features})
    write_json(a.out_dir/'scope.json',meta)
    print(json.dumps(meta,ensure_ascii=False,indent=2));print('Boundary bounds:',boundary.boundingBox().toString())
    return 0

if __name__=='__main__': raise SystemExit(main())
