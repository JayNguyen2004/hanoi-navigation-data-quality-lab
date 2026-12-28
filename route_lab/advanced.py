"""Turn-restriction-aware directed edge graph; Dijkstra and consistent A*.
Experimental fixed-time, distance cost model. No automatic data repair or legal advice.
"""
from collections import defaultdict,Counter,deque
from dataclasses import dataclass
from itertools import count
import heapq, math, time
from .geometry import distance_m,coordinate
from .profiles import MODES, allowed_way,direction_for,allowed_direction,barrier_allowed,restriction_value

@dataclass(frozen=True)
class Edge:
    id:int
    u:str
    v:str
    way:str
    length:float

class PatternRules:
    """Sparse automaton tracking only suffixes that are prefixes of restriction paths."""
    def __init__(self):
        self.prefixes=set();self.no=set();self.only=defaultdict(lambda:defaultdict(set))
    def add(self,rid,patterns,only):
        for pat in patterns:
            for i in range(1,len(pat)):
                pre=pat[:i];self.prefixes.add(pre)
                if only:self.only[pre][rid].add(pat[i])
            if not only:self.no.add(pat)
    def step(self,active,edge):
        # Each simultaneously active only-relation must be satisfied.
        for pre in active:
            if any(edge not in allowed for allowed in self.only.get(pre,{}).values()):return None
            if (*pre,edge) in self.no:return None
        nexts={(*pre,edge) for pre in active if (*pre,edge) in self.prefixes}
        if (edge,) in self.prefixes:nexts.add((edge,))
        return tuple(sorted(nexts))

class NavigationGraph:
    def __init__(self,doc,route_data,mode,when,restrictions=True):
        if mode not in MODES:raise ValueError('unknown mode')
        self.mode=mode;self.when=when;self.nodes={};self.edges=[];self.adj=defaultdict(list);self.inc=defaultdict(list)
        self.way_edges=defaultdict(list);self.way_nodes={};self.stats=Counter();self.rules=PatternRules()
        nt=route_data.get('node_tags',{})
        for f in doc['features']:
            t=f['properties'];way=str(f['id']).removeprefix('way/')
            ns=[str(x) for x in t['osm_node_ids']];ps=[coordinate(x) for x in f['geometry']['coordinates']]
            if len(ns)!=len(ps):raise ValueError('mismatched node sequences')
            self.way_nodes[way]=ns
            ok,reason=allowed_way(t,mode,when)
            if not ok:self.stats[reason]+=1;continue
            try:
                direction=direction_for(t,mode,when)
                forward=direction>=0 and allowed_direction(t,mode,when,True)
                backward=direction<=0 and allowed_direction(t,mode,when,False)
            except ValueError:self.stats['unsupported_direction']+=1;continue
            before=len(self.edges)
            for i,(u,v) in enumerate(zip(ns,ns[1:])):
                if u==v:continue
                # Conservative access policy removes edges incident on blocked barrier/access nodes.
                if not all(barrier_allowed(nt.get(n,{}),mode,when) for n in (u,v)):
                    self.stats['blocked_node_segments']+=1;continue
                a,b=ps[i],ps[i+1];d=distance_m(a,b)
                if d<.01:continue
                for n,q in ((u,a),(v,b)):
                    if n in self.nodes and self.nodes[n]!=q:raise ValueError('conflicting OSM node coordinates')
                if forward:self._edge(u,v,way,d,a,b)
                if backward:self._edge(v,u,way,d,b,a)
            self.stats['eligible_ways_with_edges' if len(self.edges)>before else 'eligible_without_edges']+=1
        self.restriction_report=[]
        if restrictions:
            for r in route_data.get('restrictions',[]): self.compile(r)
        self.component_sizes=[];self.component={}
        for n in self.nodes:
            if n in self.component:continue
            group=len(self.component_sizes);self.component[n]=group;q=deque([n]);size=0
            while q:
                u=q.popleft();size+=1
                for eid in self.adj[u]+self.inc[u]:
                    e=self.edges[eid];v=e.v if e.u==u else e.u
                    if v not in self.component:self.component[v]=group;q.append(v)
            self.component_sizes.append(size)
    def _edge(self,u,v,way,d,a,b):
        i=len(self.edges);e=Edge(i,u,v,way,d);self.edges.append(e)
        self.nodes.update({u:a,v:b});self.adj[u].append(i);self.inc[v].append(i);self.way_edges[way].append(i)
    def compile(self,r):
        rid=r['id'];tags=r['tags'];state,value=restriction_value(tags,self.mode,self.when)
        row={'id':rid,'status':state,'value':value,'pattern_count':0}
        self.restriction_report.append(row)
        if state!='active':return
        if value not in {'no_left_turn','no_right_turn','no_straight_on','no_u_turn','no_entry','no_exit','only_left_turn','only_right_turn','only_straight_on','only_u_turn'}:
            row['status']='unsupported_value';return
        members=r['members'];fr=[m['ref'] for m in members if m['role']=='from' and m['type']=='way']
        to=[m['ref'] for m in members if m['role']=='to' and m['type']=='way']
        via=[m for m in members if m['role']=='via']
        if not fr or not to or not via or (len(fr)>1 and value!='no_entry') or (len(to)>1 and value!='no_exit'):
            row['status']='malformed_members';return
        if not all(w in self.way_nodes for w in fr+to+[m['ref'] for m in via if m['type']=='way']):
            row['status']='outside_scope_or_missing_members';return
        patterns=[]
        try:
            if len(via)==1 and via[0]['type']=='node':
                n=via[0]['ref']
                if not any(n in self.way_nodes[w] for w in fr) or not any(n in self.way_nodes[w] for w in to):
                    row['status']='invalid_member_connectivity';return
                for ei in self.inc[n]:
                    e=self.edges[ei]
                    if e.way not in fr:continue
                    for oi in self.adj[n]:
                        o=self.edges[oi]
                        if o.way not in to:continue
                        if e.way==o.way and value in ('no_u_turn','only_u_turn') and e.u!=o.v:continue
                        if e.way==o.way and value in ('no_straight_on','only_straight_on') and e.u==o.v:continue
                        patterns.append((ei,oi))
                # An only-rule with no eligible outgoing member must not silently permit other exits.
                # If from is reachable but to is not, enforce dead-end at the incoming prefix.
                if value.startswith('only_') and not patterns:
                    incoming=[ei for ei in self.inc[n] if self.edges[ei].way in fr]
                    for ei in incoming:
                        self.rules.prefixes.add((ei,));self.rules.only[(ei,)][rid]=set()
                    if incoming:
                        row.update(status='enforced_only_no_exit',pattern_count=len(incoming));return
            elif all(m['type']=='way' for m in via):
                patterns=self._via_patterns(fr,[m['ref'] for m in via],to)
            else:row['status']='unsupported_via_members';return
        except OverflowError:
            row['status']='ambiguous_or_complex_via';return
        patterns=sorted(set(patterns))
        if not patterns:row['status']='no_eligible_transition';return
        self.rules.add(rid,patterns,value.startswith('only_'))
        row.update(status='enforced',pattern_count=len(patterns))
    def _via_patterns(self,fr,via,to):
        """Enumerate non-reversing directed via-way paths, respecting listed via order.
        Bounded to avoid unbounded ambiguity; unresolved restrictions are reported.
        """
        out=[];visits=0
        def go(index,node,path,visited,consumed):
            nonlocal visits
            visits+=1
            if visits>18000 or len(path)>180 or len(out)>256:raise OverflowError()
            # Advance only after at least one edge on the current via way.
            if consumed:
                if index+1==len(via):
                    for eid in self.adj[node]:
                        if self.edges[eid].way in to:out.append((*path,eid))
                else:
                    if any(self.edges[e].way==via[index+1] for e in self.adj[node]):
                        go(index+1,node,path,visited,False)
            for eid in self.adj[node]:
                e=self.edges[eid]
                if e.way!=via[index] or e.v in visited:continue
                go(index,e.v,(*path,eid),visited|{e.v},True)
        # Only from edges whose ending node has a directed edge on first via way.
        for w in fr:
            for eid in self.way_edges[w]:
                e=self.edges[eid]
                if any(self.edges[vid].way==via[0] for vid in self.adj[e.v]):
                    go(0,e.v,(eid,),{e.u,e.v},False)
        return out
    def nearest(self,p,max_m=30):
        p=coordinate(p)
        # Exact nearest-node search. Experiments use explicit node IDs so search time excluded.
        if not self.nodes:return None,None
        n,d=min(((n,distance_m(p,q)) for n,q in self.nodes.items()),key=lambda x:(x[1],x[0]))
        return (n if d<=max_m else None),d
    def route(self,start,end,algorithm='astar'):
        if algorithm not in ('astar','dijkstra'):raise ValueError('unknown algorithm')
        t=time.perf_counter_ns()
        def finish(status,d=None,ids=None,expanded=0,reason=None):
            ids=ids or [];pts=[self.nodes[start]]+[self.nodes[self.edges[i].v] for i in ids] if status=='reachable' else []
            return {'status':status,'distance_m':round(d,3) if d is not None else None,'coordinates':pts,
                    'way_ids':[self.edges[i].way for i in ids],'node_ids':[start]+[self.edges[i].v for i in ids] if status=='reachable' else [],
                    'expanded_states':expanded,'search_ms':round((time.perf_counter_ns()-t)/1e6,4),'reason':reason}
        if start not in self.nodes or end not in self.nodes:return finish('unsnapped',reason='endpoint_not_eligible')
        if self.component[start]!=self.component[end]:return finish('unreachable',reason='different_weak_components')
        initial=(start,());seq=count();dist={initial:0.};prev={};hcache={}
        def h(n):
            if algorithm=='dijkstra':return 0.
            if n not in hcache:hcache[n]=distance_m(self.nodes[n],self.nodes[end])
            return hcache[n]
        heap=[(h(start),0.,next(seq),initial)];expanded=0;target=None
        while heap:
            _,g,_,state=heapq.heappop(heap)
            if g!=dist.get(state):continue
            u,active=state;expanded+=1
            if u==end:target=state;break
            for eid in self.adj[u]:
                active2=self.rules.step(active,eid)
                if active2 is None:continue
                e=self.edges[eid];nxt=(e.v,active2);ng=g+e.length
                if ng<dist.get(nxt,math.inf):
                    dist[nxt]=ng;prev[nxt]=(state,eid);heapq.heappush(heap,(ng+h(e.v),ng,next(seq),nxt))
        if target is None:return finish('unreachable',expanded=expanded,reason='no_directed_legal_pattern_in_model')
        d=dist[target];ids=[]
        while target!=initial:target,eid=prev[target];ids.append(eid)
        ids.reverse();return finish('reachable',d,ids,expanded)
    def summary(self):
        counts=Counter(x['status'] for x in self.restriction_report)
        return {'mode':self.mode,'time':self.when.isoformat(),'nodes':len(self.nodes),'directed_edges':len(self.edges),
                'weak_components':len(self.component_sizes),'largest_component_share':round(max(self.component_sizes,default=0)/max(len(self.nodes),1),6),
                'component_sizes':sorted(self.component_sizes,reverse=True),'way_screening':dict(self.stats),
                'restriction_status':dict(counts),'restriction_patterns':sum(x['pattern_count'] for x in self.restriction_report)}
