"""Prepare a ward and a projected buffer using an immutable public OSM XML snapshot.
Requires QGIS Python. Stores complete ways and original node IDs, never creates OSM edits.
"""
import argparse, hashlib, json, sys, collections
from pathlib import Path
import xml.etree.ElementTree as ET
from qgis.core import QgsApplication,QgsGeometry,QgsPointXY,QgsCoordinateReferenceSystem,QgsCoordinateTransform,QgsProject
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from route_lab.export import write_json

def tags(e): return {t.attrib['k']:t.attrib['v'] for t in e.findall('tag')}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--relation',default='19331654');p.add_argument('--buffer-m',type=float,default=450)
    p.add_argument('--query-bbox',type=float,nargs=4,default=[105.8362,21.0028,105.8711,21.0251],metavar=('W','S','E','N'))
    a=p.parse_args()
    if a.buffer_m<0: p.error('nonnegative buffer required')
    app=QgsApplication([],False);app.initQgis()
    root=ET.parse(a.source).getroot()
    if root.tag!='osm' or root.find('remark') is not None: raise ValueError('Incomplete OSM output')
    nodes={n.get('id'):([float(n.get('lon')),float(n.get('lat'))],tags(n)) for n in root.findall('node')}
    ways={w.get('id'):w for w in root.findall('way')};rels={r.get('id'):r for r in root.findall('relation')}
    ward=rels[a.relation]
    def refs(w): return [m.get('ref') for m in w.findall('nd')]
    def line(w): return QgsGeometry.fromPolylineXY([QgsPointXY(*nodes[n][0]) for n in refs(w)])
    outer=[];inner=[]
    for m in ward.findall('member'):
        if m.get('type')=='way' and m.get('role') in ('outer','inner'):
            (outer if m.get('role')=='outer' else inner).append(line(ways[m.get('ref')]))
    def poly(ls): return QgsGeometry.unaryUnion(QgsGeometry.polygonize(ls).asGeometryCollection())
    boundary=poly(outer)
    if inner:boundary=boundary.difference(poly(inner))
    assert not boundary.isEmpty() and boundary.isGeosValid()
    wgs=QgsCoordinateReferenceSystem('EPSG:4326');utm=QgsCoordinateReferenceSystem('EPSG:32648')
    trans=QgsCoordinateTransform(wgs,utm,QgsProject.instance());back=QgsCoordinateTransform(utm,wgs,QgsProject.instance())
    def transf(g,tr): g=QgsGeometry(g);g.transform(tr);return g
    bp=transf(boundary,trans);buffer=bp.buffer(a.buffer_m,24) if a.buffer_m else QgsGeometry(bp)
    bbox=a.query_bbox;ex=transf(buffer,back).boundingBox()
    if a.buffer_m: assert bbox[0]<ex.xMinimum() and bbox[1]<ex.yMinimum() and bbox[2]>ex.xMaximum() and bbox[3]>ex.yMaximum(),'Projected buffer extends beyond query bbox'
    def fc(g,props):return {'type':'FeatureCollection','features':[{'type':'Feature','properties':props,'geometry':json.loads(g.asJson(10))}]}
    a.out.mkdir(parents=True,exist_ok=True)
    write_json(a.out/'boundary.geojson',fc(boundary,{'osm_relation':a.relation,**tags(ward)}))
    write_json(a.out/'buffer.geojson',fc(transf(buffer,back),{'distance_m':a.buffer_m,'osm_relation':a.relation}))
    dataset=[];excluded=collections.Counter();missing=[]
    for wid,w in ways.items():
        t=tags(w)
        if 'highway' not in t:continue
        if t.get('area')=='yes' or t['highway'] in ('services','rest_area','turning_circle','turning_loop'):
            excluded['nonlinear_or_area']+=1;continue
        ns=refs(w)
        if any(x not in nodes for x in ns): missing.append(wid);continue
        if len(ns)<2:excluded['degenerate']+=1;continue
        g=transf(line(w),trans)
        if not g.intersects(buffer):excluded['outside_buffer']+=1;continue
        bl=g.intersection(buffer).length()
        if bl<=.01:excluded['zero_buffer_length']+=1;continue
        inside=g.intersection(bp).length() if g.intersects(bp) else 0
        dataset.append({'type':'Feature','id':'way/'+wid,'properties':{**t,'osm_node_ids':ns,
            '_inside_ward_m':round(inside,3),'_inside_buffer_m':round(bl,3),'_full_length_m':round(g.length(),3)},
            'geometry':{'type':'LineString','coordinates':[nodes[n][0] for n in ns]}})
    # Retain restrictions even if a referenced member is out of scope; compiler reports unresolved or scope-excluded.
    restrictions=[{'id':r.get('id'),'tags':tags(r),'members':[dict(m.attrib) for m in r.findall('member')]}
                 for r in rels.values() if tags(r).get('type','').startswith('restriction')]
    meta={'osm_base':root.find('meta').get('osm_base'),'source_sha256':hashlib.sha256(a.source.read_bytes()).hexdigest(),
          'counts':{k:len(v) for k,v in [('nodes',nodes),('ways',ways),('relations',rels)]},
          'ward_area_km2':round(bp.area()/1e6,6),'buffer_area_km2':round(buffer.area()/1e6,6),'buffer_m':a.buffer_m,
          'query_bbox_wsen':bbox if a.buffer_m else None,'excluded_ways':dict(excluded),'missing_node_ways':missing,
          'relation_id':a.relation,'restriction_count_raw':len(restrictions)}
    assert not missing
    for scope,fs in [('ward',[f for f in dataset if f['properties']['_inside_ward_m']>.01])]+([('buffer',dataset)] if a.buffer_m else []):
        sids={f['id'].split('/')[1] for f in fs}
        rs=[r for r in restrictions if any(m['type']=='way' and m['ref'] in sids for m in r['members'])]
        used={n for f in fs for n in f['properties']['osm_node_ids']}
        mt={**meta,'scope':scope,'selected_ways':len(fs),'ward_length_km':round(sum(f['properties']['_inside_ward_m'] for f in fs)/1000,5),
            'scope_length_km':round(sum(f['properties']['_inside_ward_m' if scope=='ward' else '_inside_buffer_m'] for f in fs)/1000,5),
            'whole_length_km':round(sum(f['properties']['_full_length_m'] for f in fs)/1000,5),
            'turn_restriction_relations':len(rs),'raw_way_ids':sorted(sids)}
        # Boundary tagging can be recomputed from the XML, and actual QA geometry remains untouched.
        write_json(a.out/(scope+'_roads.geojson'),{'type':'FeatureCollection','features':fs,'source_metadata':mt})
        write_json(a.out/(scope+'_routing.json'),{'restrictions':rs,'node_tags':{n:nodes[n][1] for n in sorted(used) if nodes[n][1]},'metadata':mt})
        print(scope,'ways',len(fs),'restrictions',len(rs),'inside ward km',mt['ward_length_km'],'scope km',mt['scope_length_km'])
    write_json(a.out/'source_metadata.json',meta)
    print('source:',meta)
if __name__=='__main__': main()
