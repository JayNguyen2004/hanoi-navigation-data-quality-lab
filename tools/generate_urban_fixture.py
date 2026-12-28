"""Generate a deterministic fictional urban road network with injected QA cases.

This is not OSM data or a map of actual Hanoi streets.
"""
import json
import math
import random
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
rng=random.Random(20261228)
NX,NY=18,15
origin=(105.82,21.02)
sx,sy=.00083,.00075

def xy(x,y):
    return [round(origin[0]+x*sx,8),round(origin[1]+y*sy,8)]
nodes={}
for j in range(NY):
    for i in range(NX):
        # Smoothly warped street blocks with small deterministic variation.
        x=i+.14*math.sin(j/2.7)+rng.uniform(-.065,.065)
        y=j+.12*math.sin(i/3.1)+rng.uniform(-.065,.065)
        nodes[i,j]=xy(x,y)
features=[]
def add(fid,coords,**tags):
    features.append({"type":"Feature","id":fid,"properties":{"source":"synthetic_urban_test_only","highway":"residential",**tags},
                     "geometry":{"type":"LineString","coordinates":coords}})
def bend(a,b,scale=.06):
    x=(a[0]+b[0])/2;y=(a[1]+b[1])/2
    return [round(x+rng.uniform(-scale,scale)*sx,8),round(y+rng.uniform(-scale,scale)*sy,8)]
# The primary network uses shared coordinate vertices and intentionally mixed oneway rules.
for j in range(NY):
    for i in range(NX-1):
        a,b=nodes[i,j],nodes[i+1,j]
        primary=j in (0,7,14)
        add(f"E-{i:02d}-{j:02d}",[a,bend(a,b),b],
            highway="primary" if primary else "residential",
            maxspeed="50" if primary else "30",oneway="no" if primary or j%3==0 else ("yes" if j%2==0 else "-1"))
for i in range(NX):
    for j in range(NY-1):
        # A park-like gap removes a few internal street links, not road vertices.
        if 7<=i<=9 and 4<=j<=7: continue
        a,b=nodes[i,j],nodes[i,j+1]
        primary=i in (0,6,12,17)
        add(f"N-{i:02d}-{j:02d}",[a,bend(a,b),b],
            highway="secondary" if primary else "residential",
            maxspeed="40" if primary else "30",oneway="no" if primary or i%3==0 else ("yes" if i%2==0 else "-1"))
# Controlled extra networks and specific routing cases.
a,b,c=xy(19,3),xy(20,3),xy(21,3)
add("isolated-oneway-A",[a,b],oneway="yes",highway="service")
add("isolated-oneway-B",[b,c],oneway="yes",highway="service")
corners=[xy(19,10),xy(21,10),xy(21,12),xy(19,12)]
for i in range(4):
    add(f"isolated-loop-{i}",[corners[i],corners[(i+1)%4]],highway="service")
p=nodes[0,7];private_end=xy(-1.6,7)
add("private-spur",[p,private_end],highway="service",access="private")
# Intentional spatial and attribute review candidates.
target=next(f for f in features if f["id"]=="E-04-03")["geometry"]["coordinates"]
add("injected-duplicate",list(reversed(target)))
# Exact interior T contact at a bend-free midpoint of an existing first segment.
target=next(f for f in features if f["id"]=="E-10-09")["geometry"]["coordinates"]
m=[(target[0][k]+target[1][k])/2 for k in (0,1)]
add("injected-unnoded-T",[m,[m[0],m[1]+.00018]],highway="service")
target=next(f for f in features if f["id"]=="E-13-04")["geometry"]["coordinates"]
u,v=target[:2];m=[(u[k]+v[k])/2 for k in (0,1)]
# Offset ~1.1 m north of the target segment.
add("injected-near-miss",[[m[0],m[1]+.000010],[m[0],m[1]+.00023]],highway="service")
add("injected-self-cross",[xy(18.4,5.2),xy(20.5,7.1),xy(18.4,7.1),xy(20.5,5.2)])
add("injected-zero-length",[xy(18.6,8.4),xy(18.6,8.4)])
add("injected-duplicate-vertex",[xy(19.2,14),xy(19.2,14),xy(20.4,14)],maxspeed="fast")
add("injected-invalid-crs",[[500000,2300000],[500020,2300050]])
add("injected-outside-boundary",[xy(23,5),xy(24,5)],highway="service")
# Grade-separated crossing, kept explicit rather than auto-connected.
add("grade-separated-bridge",[xy(3,6.35),xy(14,6.35)],highway="primary",layer="1",bridge="yes",oneway="no")
boundary=[xy(-2,-1),xy(22,-1),xy(22,15.5),xy(-2,15.5),xy(-2,-1)]
cases=[
 {"id":"cross-grid perimeter","start":nodes[0,0],"end":nodes[17,14],"expect":"reachable"},
 {"id":"central trunk to northeast","start":nodes[0,7],"end":nodes[17,14],"expect":"reachable"},
 {"id":"isolated one-way forward","start":a,"end":c,"expect":"reachable"},
 {"id":"isolated one-way reverse","start":c,"end":a,"expect":"unreachable"},
 {"id":"main network to isolated loop","start":nodes[17,10],"end":corners[0],"expect":"unreachable"},
 {"id":"private spur endpoint","start":p,"end":private_end,"expect":"unsnapped"}]
def save(name,obj):
    (ROOT/"examples"/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
save("urban_fixture.geojson",{"type":"FeatureCollection","name":"Fictional urban QA network — NOT actual Hanoi roads","features":features})
save("urban_boundary.geojson",{"type":"Feature","properties":{"name":"Synthetic study extent"},"geometry":{"type":"Polygon","coordinates":[boundary]}})
save("urban_route_cases.json",cases)
print(f"Generated {len(features)} fictional urban road features and {len(cases)} expected route outcomes.")
