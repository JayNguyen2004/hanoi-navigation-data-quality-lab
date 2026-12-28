"""Directed graph based on explicit shared nodes; never auto-snap QA candidates."""
import heapq
import math
from collections import defaultdict, deque
from .geometry import distance_m, coordinate

NO_CAR={"footway","cycleway","pedestrian","steps","path","bridleway","construction","proposed","corridor","platform","raceway"}
RESTRICTED={"no","private","agricultural","forestry","delivery","destination","customers","permit"}
YES={"yes","true","1"}
NO={"no","false","0"}

def level(tags):
    raw=tags.get("layer")
    if raw is not None:
        try: return int(raw)
        except (ValueError,TypeError): pass
    if str(tags.get("bridge","no")).lower() not in ("no","false","0",""): return 1
    if str(tags.get("tunnel","no")).lower() not in ("no","false","0",""): return -1
    return 0

def direction(tags):
    raw=str(tags.get("oneway","")).lower()
    if raw in YES: return 1
    if raw=="-1": return -1
    if raw in NO: return 0
    if tags.get("junction")=="roundabout" or tags.get("highway")=="motorway": return 1
    return 0

def car_allowed(tags):
    if not isinstance(tags.get("highway"),str) or not tags["highway"] or tags["highway"] in NO_CAR: return False
    if "oneway" in tags and str(tags["oneway"]).lower() not in YES|NO|{"-1"}: return False
    if any(k.endswith(":conditional") for k in tags): return False
    access=next((str(tags[k]).lower() for k in ("motorcar","motor_vehicle","vehicle","access") if k in tags),"yes")
    return access not in RESTRICTED

def node_key(line,j):
    p=line.points[j]; ids=line.node_ids
    if ids is not None: return ("osm",str(ids[j]))
    return ("xy",round(p[0],7),round(p[1],7),level(line.tags))

class RoadGraph:
    def __init__(self,lines):
        self.nodes={}; self.edges=defaultdict(list); self.weak=defaultdict(set); self.owners=defaultdict(set)
        self.edge_count=0
        for line in lines:
            if not car_allowed(line.tags): continue
            mode=direction(line.tags)
            for j,(a,b) in enumerate(zip(line.points,line.points[1:])):
                if distance_m(a,b)<.01: continue
                u,v=node_key(line,j),node_key(line,j+1)
                if u==v: continue
                self.nodes[u]=a; self.nodes[v]=b
                self.owners[u].add(line.fid); self.owners[v].add(line.fid)
                self.weak[u].add(v); self.weak[v].add(u)
                length=distance_m(a,b)
                if mode>=0: self.edges[u].append((v,length,line.fid)); self.edge_count+=1
                if mode<=0: self.edges[v].append((u,length,line.fid)); self.edge_count+=1
    def components(self):
        seen=set(); result=[]
        for first in self.nodes:
            if first in seen: continue
            queue=deque([first]); seen.add(first); component=[]
            while queue:
                cur=queue.popleft(); component.append(cur)
                for v in sorted(self.weak[cur]):
                    if v not in seen: seen.add(v); queue.append(v)
            result.append(component)
        return sorted(result,key=len,reverse=True)
    def nearest_node(self,p,snap):
        if not self.nodes: return None,None
        node,d=min(((n,distance_m(p,q)) for n,q in self.nodes.items()),key=lambda item:(item[1],str(item[0])))
        return (node,d) if d<=snap else (None,d)
    def route(self,start,end,snap=30):
        a,da=self.nearest_node(start,snap); b,db=self.nearest_node(end,snap)
        if a is None or b is None: return {"status":"unsnapped","distance_m":None,"coordinates":[],"snap_start_m":da,"snap_end_m":db}
        best={a:0.}; prev={}; queue=[(0.,a)]
        while queue:
            cost,u=heapq.heappop(queue)
            if cost>best[u]: continue
            if u==b: break
            for v,w,fid in self.edges[u]:
                new=cost+w
                if new<best.get(v,math.inf):
                    best[v]=new;prev[v]=(u,fid);heapq.heappush(queue,(new,v))
        if b not in best: return {"status":"unreachable","distance_m":None,"coordinates":[],"snap_start_m":da,"snap_end_m":db}
        chain=[b]; fids=[]
        while chain[-1]!=a:
            u,fid=prev[chain[-1]]; fids.append(fid);chain.append(u)
        chain.reverse();fids.reverse()
        return {"status":"reachable","distance_m":round(best[b],2),"coordinates":[self.nodes[n] for n in chain],
                "feature_ids":fids,"snap_start_m":da,"snap_end_m":db}
    def run_cases(self,cases,snap):
        if not isinstance(cases,list): raise ValueError("Route cases must be a JSON array")
        results=[]
        for i,case in enumerate(cases):
            if not isinstance(case,dict) or "start" not in case or "end" not in case: raise ValueError("Route case requires start and end")
            start,end=coordinate(case["start"]),coordinate(case["end"])
            expect=case.get("expect")
            if expect not in (None,"reachable","unreachable","unsnapped"): raise ValueError("Invalid expected route status")
            r=self.route(start,end,snap)
            results.append({"id":str(case.get("id",i)),"start":start,"end":end,"expected":expect,
                            "passed":None if expect is None else expect==r["status"],**r})
        return results
