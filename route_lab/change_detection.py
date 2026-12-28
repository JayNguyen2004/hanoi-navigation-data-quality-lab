"""Compare preserved OSM way IDs, geometry/node sequences and tags between snapshots.
Selection changes are candidates, not deletion/construction evidence; use matching scope/query.
"""
import argparse
from pathlib import Path
from .io import read_json
from .export import write_json
def comparable(f):
    t=f.get('properties',{});return {'coordinates':f['geometry']['coordinates'],'node_ids':t.get('osm_node_ids'),
        'tags':{k:v for k,v in t.items() if k!='osm_node_ids' and not k.startswith('_')}}
def compare(before,after):
    a={str(f['id']):comparable(f) for f in before['features']};b={str(f['id']):comparable(f) for f in after['features']}
    common=sorted(a.keys()&b.keys());changes=[]
    for i in common:
        fields=[k for k in ('coordinates','node_ids','tags') if a[i][k]!=b[i][k]]
        if fields:changes.append({'id':i,'changed_fields':fields})
    return {'before_ways':len(a),'after_ways':len(b),'common_ids':len(common),
        'added_to_selection':sorted(b.keys()-a.keys()),'missing_from_selection':sorted(a.keys()-b.keys()),
        'common_way_changes':changes,'unchanged_common':len(common)-len(changes),
        'limitation':'Selection deltas are not proof of map edits or real road change. Compare equivalent queries, boundaries, timestamps; common ID changes can reflect mapping edits rather than ground change.'}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('before',type=Path);p.add_argument('after',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args(argv)
    r=compare(read_json(a.before),read_json(a.after));a.out.parent.mkdir(parents=True,exist_ok=True);write_json(a.out,r);print('Common:',r['common_ids'],'changed:',len(r['common_way_changes']),'added selection:',len(r['added_to_selection']),'missing:',len(r['missing_from_selection']))
if __name__=='__main__':main()
