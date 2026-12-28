"""Repeatable real-snapshot evaluation: scope, mode, fixed-time, A* vs Dijkstra."""
from collections import Counter
import argparse,csv,json,random,statistics,sys,time,hashlib
from pathlib import Path
from .geometry import polygon_rings,in_boundary,distance_m
from .advanced import NavigationGraph
from .profiles import MODES,parse_time
from .audit import audit
from .io import read_json
from .export import write_json

def csv_write(p,rows):
    if not rows:return
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def scope_inputs(data,scope):return read_json(data/(scope+'_roads.geojson')),read_json(data/(scope+'_routing.json'))

def paired_cases(data,graphs,seed=20261228):
    named=read_json(data.parent/'hai-ba-trung/route_cases.json')
    result=[{'id':x['id'],'start':str(x['start_osm_node']),'end':str(x['end_osm_node']),
             'type':'named','start_label':x['start_label'],'end_label':x['end_label']} for x in named]
    pol=polygon_rings(read_json(data/'boundary.geojson'))
    # Fixed 35 random pairs among eligible motorcar nodes inside the OSM polygon; no conditioning on actual reachability.
    g=graphs['ward','motorcar','midday']
    nodes=sorted(n for n,q in g.nodes.items() if in_boundary(q,pol))
    rnd=random.Random(seed);seen={(x['start'],x['end']) for x in result}
    while len(result)<40:
        a,b=rnd.sample(nodes,2)
        if (a,b) in seen or distance_m(g.nodes[a],g.nodes[b])<250:continue
        seen.add((a,b));result.append({'id':f'R-{len(result)-4:02}','start':a,'end':b,'type':'seeded',
                       'start_label':'OSM node '+a,'end_label':'OSM node '+b})
    return result

def graph_payload(g):
    return {'nodes':g.nodes,'edges':[[e.u,e.v,e.way,round(e.length,8)] for e in g.edges],
            'prefixes':[','.join(map(str,p)) for p in sorted(g.rules.prefixes)],
            'no':[','.join(map(str,p)) for p in sorted(g.rules.no)],
            'only':{','.join(map(str,p)):[sorted(x) for x in rr.values()] for p,rr in g.rules.only.items()},
            'summary':g.summary()}

def classify_issues(doc,route_data,boundary,out):
    # Audit the expanded context (no artificial ward boundary warning), then spatially classify candidates.
    r=audit(doc,boundary=None);pol=polygon_rings(boundary)
    fs={x['id']:x for x in doc['features']};nodes=route_data.get('node_tags',{})
    # Remove legacy graph warnings from the QA queue; advanced multimodal graph reports are explicit, separate.
    drop={'disconnected_component','unsupported_turn_restrictions','empty_motorcar_graph','conditional_tags_unsupported'}
    records=[];inward=Counter();bypriority=Counter();review_fs=set()
    high={'junction_without_shared_node','overlapping_segments','near_miss_endpoint','self_intersection','self_overlap','duplicate_geometry','duplicate_vertex'}
    for x in r['issues']:
        if x['code'] in drop:continue
        c=x['coordinates'];inside=bool(c and in_boundary(c,pol));f=fs.get(x['feature_id'])
        if x['severity']=='error':priority='rule_error';detail='Rule-classified structural error'
        elif not inside:priority='context_only';detail='Outside target ward; keep for context, not ward candidate total'
        elif x['code']=='unmatched_endpoint':
            n=None
            if f:
                ids=f['properties']['osm_node_ids'];pts=f['geometry']['coordinates']
                if c is not None:n=min(zip(ids,pts),key=lambda z:distance_m(c,z[1]))[0]
            t=nodes.get(n,{})
            if t.get('noexit')=='yes' or t.get('highway') in ('turning_circle','turning_loop') or t.get('barrier'):
                priority='tagged_endpoint';detail='Endpoint carries noexit/turning/blocking tag; inspect only if necessary'
            else:priority='low_priority_endpoint';detail='Unmatched endpoint may be a valid cul-de-sac or path endpoint'
        elif x['code'] in high:priority='topology_review';detail='Manual geometry/topology review; not a verified error'
        else:priority='attribute_or_geometry_review';detail='Rule triggered; manual inspection required'
        y={**x,'scope':'ward' if inside else 'context','priority':priority,'triage_note':detail};records.append(y)
        if inside:
            inward[x['code']]+=1;bypriority[priority]+=1
            if priority in ('topology_review','rule_error'):review_fs.add(x['feature_id'])
    write_json(out/'issues.geojson',{'type':'FeatureCollection','features':[{'type':'Feature','id':x['issue_id'],'geometry':{'type':'Point','coordinates':x['coordinates']} if x['coordinates'] else None,'properties':{k:v for k,v in x.items() if k!='coordinates'}} for x in records]})
    csv_write(out/'issues.csv',[{**{k:v for k,v in x.items() if k!='coordinates'},'lon':x['coordinates'][0] if x['coordinates'] else None,'lat':x['coordinates'][1] if x['coordinates'] else None} for x in records])
    return {'audited_context_ways':r['input_features'],'valid_context_lines':r['valid_lines'],'context_rule_errors':r['error_count'],
            'ward_candidate_records':sum(inward.values()),'ward_counts_by_code':dict(inward),'ward_priority_counts':dict(bypriority),
            'ward_topology_review_unique_ways':len(review_fs),'total_triage_records':len(records),
            'excluded_legacy_codes':sorted(drop)}

def summarize(rows):
    scenarios=[]
    for scope in ('ward','buffer'):
        for mode in MODES:
            for slot in ('morning','midday'):
                xs=[r for r in rows if r['scope']==scope and r['mode']==mode and r['slot']==slot]
                reached=[r for r in xs if r['status']=='reachable']
                scenarios.append({'scope':scope,'mode':mode,'slot':slot,'cases':len(xs),'reachable':len(reached),
                    'unreachable':sum(r['status']=='unreachable' for r in xs),'unsnapped':sum(r['status']=='unsnapped' for r in xs),
                    'algorithm_agreement':sum(r['agreement'] for r in xs),
                    'astar_median_ms_reachable':round(statistics.median(r['astar_ms'] for r in reached),4) if reached else None,
                    'dijkstra_median_ms_reachable':round(statistics.median(r['dijkstra_ms'] for r in reached),4) if reached else None,
                    'astar_expansions_reachable':sum(r['astar_expanded'] for r in reached),
                    'dijkstra_expansions_reachable':sum(r['dijkstra_expanded'] for r in reached)})
    return scenarios

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,default=Path('data/hai-ba-trung-buffer'));p.add_argument('--out',type=Path,default=Path('results/v3'))
    p.add_argument('--morning',default='2026-12-28T08:00:00+07:00');p.add_argument('--midday',default='2026-12-28T12:00:00+07:00')
    a=p.parse_args(argv);a.out.mkdir(parents=True,exist_ok=True);start_t=time.perf_counter()
    docs={s:scope_inputs(a.data,s) for s in ('ward','buffer')}
    graphs={};gs=[];rr=[];slots={'morning':parse_time(a.morning),'midday':parse_time(a.midday)}
    for scope,(doc,dt) in docs.items():
        for mode in MODES:
            for slot,when in slots.items():
                g=NavigationGraph(doc,dt,mode,when);graphs[scope,mode,slot]=g
                gs.append({'scope':scope,'slot':slot,**g.summary()})
                rr.extend({'scope':scope,'mode':mode,'slot':slot,**r} for r in g.restriction_report)
    cases=paired_cases(a.data,graphs);write_json(a.out/'route_cases.json',{'seed':20261228,'cases':cases})
    routes=[];logs=[]
    for (scope,mode,slot),g in graphs.items():
        for i,c in enumerate(cases):
            # Alternate evaluation order to reduce systematic timing-order bias.
            methods=('astar','dijkstra') if i%2==0 else ('dijkstra','astar')
            obs={m:g.route(c['start'],c['end'],m) for m in methods};aa=obs['astar'];dd=obs['dijkstra']
            agree=aa['status']==dd['status'] and (aa['distance_m']==dd['distance_m'] or (aa['distance_m'] is not None and dd['distance_m'] is not None and abs(aa['distance_m']-dd['distance_m'])<=.002))
            if not agree:raise AssertionError(f'Algorithm discrepancy: {scope} {mode} {slot} {c["id"]}')
            logs.append({'scope':scope,'mode':mode,'slot':slot,'case':c['id'],'case_type':c['type'],'from_node':c['start'],'to_node':c['end'],
                         'status':aa['status'],'distance_m':aa['distance_m'],'reason':aa['reason'],'agreement':agree,
                         'astar_ms':aa['search_ms'],'dijkstra_ms':dd['search_ms'],'astar_expanded':aa['expanded_states'],'dijkstra_expanded':dd['expanded_states']})
            if c['type']=='named' and aa['status']=='reachable':
                routes.append({'type':'Feature','id':scope+'-'+mode+'-'+slot+'-'+c['id'],'geometry':{'type':'LineString','coordinates':aa['coordinates']},
                               'properties':{'scope':scope,'mode':mode,'slot':slot,'case':c['id'],'distance_m':aa['distance_m'],'way_ids':aa['way_ids'],'node_ids':aa['node_ids']}})
        print('Completed',scope,mode,slot,flush=True)
    # Restriction ablation: only change compiled turn rules, hold same time/profile/scope/endpoints.
    ablation=[]
    for mode in ('motorcar','motorcycle'):
        doc,dt=docs['buffer'];base=NavigationGraph(doc,dt,mode,slots['morning'],restrictions=False)
        ref=graphs['buffer',mode,'morning']
        for c in cases:
            a0=base.route(c['start'],c['end']);a1=ref.route(c['start'],c['end'])
            ablation.append({'mode':mode,'case':c['id'],'without_status':a0['status'],'with_status':a1['status'],
                             'without_m':a0['distance_m'],'with_m':a1['distance_m'],
                             'changed':a0['status']!=a1['status'] or a0['distance_m']!=a1['distance_m']})
    write_json(a.out/'graph_summaries.json',gs);csv_write(a.out/'route_results.csv',logs);csv_write(a.out/'restrictions.csv',rr);csv_write(a.out/'restriction_ablation.csv',ablation)
    write_json(a.out/'named_routes.geojson',{'type':'FeatureCollection','features':routes})
    qa=classify_issues(*docs['buffer'],read_json(a.data/'boundary.geojson'),a.out)
    summaries=summarize(logs)
    # Experimental index. Components are explicitly proxy indicators, not calibrated OSM accuracy.
    ward_doc=docs['ward'][0];ward_g=graphs['ward','motorcar','midday'];relevant=[f for f in ward_doc['features'] if f['properties']['highway'] in ('primary','secondary','tertiary','residential')]
    metrics={'geometry_validity':qa['valid_context_lines']/max(1,qa['audited_context_ways']),
             'topology_unflagged_proxy':1-min(1,qa['ward_topology_review_unique_ways']/max(1,len(ward_doc['features']))),
             'named_major_residential_coverage':sum(bool(f['properties'].get('name')) for f in relevant)/max(1,len(relevant)),
             'motorcar_largest_component_share':ward_g.summary()['largest_component_share'],
             'buffer_motorcar_reachability':next(x['reachable']/x['cases'] for x in summaries if x['scope']=='buffer' and x['mode']=='motorcar' and x['slot']=='midday')}
    weights=dict(zip(metrics,[.20,.25,.20,.15,.20]));index=round(100*sum(metrics[k]*weights[k] for k in metrics),2)
    summary={'data':read_json(a.data/'source_metadata.json'),'case_count':len(cases),'algorithm_pairs':len(logs),'algorithm_agreement':sum(x['agreement'] for x in logs),
             'query_count':2*len(logs),'scenarios':summaries,'qa':qa,
             'ablation':{mode:{'cases':sum(x['mode']==mode for x in ablation),'changed':sum(x['mode']==mode and x['changed'] for x in ablation)} for mode in ('motorcar','motorcycle')},
             'experimental_index':{'score_0_100':index,'metrics':metrics,'weights':weights,'warning':'Uncalibrated research index, not OSM accuracy or coverage certification. Mixed-context proxies.'},
             'elapsed_seconds':round(time.perf_counter()-start_t,3)}
    write_json(a.out/'summary.json',summary)
    # Offline map includes actual exported road geometries and serialized compiled graph for all modes at midday only.
    payload={'summary':summary,'boundary':read_json(a.data/'boundary.geojson'),'buffer':read_json(a.data/'buffer.geojson'),
             'roads':[{'id':f['id'],'highway':f['properties']['highway'],'name':f['properties'].get('name',''),'points':f['geometry']['coordinates'],'ward':f['properties']['_inside_ward_m']>.01} for f in docs['buffer'][0]['features']],
             'issues':read_json(a.out/'issues.geojson')['features'],'cases':cases,'named_results':[x for x in logs if x['case_type']=='named'],
             'graphs':{m:graph_payload(graphs['buffer',m,'midday']) for m in MODES}}
    # Render offline dashboard from template, no external map service or dependency.
    template=Path(__file__).with_name('dashboard_v3.html')
    if template.exists():
        safe=json.dumps(payload,separators=(',',':'),ensure_ascii=True,allow_nan=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
        (a.out/'dashboard.html').write_text(template.read_text().replace('/* PAYLOAD */',safe),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
