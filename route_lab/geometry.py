"""Geometry primitives for local road-network research in WGS84."""
from __future__ import annotations
import math
from collections import defaultdict
from typing import Any

Point = tuple[float, float]
EARTH_RADIUS_M = 6371008.8

def coordinate(value: Any) -> Point:
    if not isinstance(value, (list, tuple)) or len(value) < 2:
        raise ValueError("Expected [longitude, latitude]")
    x, y = value[:2]
    if any(isinstance(v, bool) or not isinstance(v, (int,float)) or not math.isfinite(v) for v in (x,y)):
        raise ValueError("Coordinates must be finite numbers")
    if not (-180 <= x <= 180 and -90 <= y <= 90):
        raise ValueError("Coordinate outside WGS84 bounds")
    return float(x), float(y)

def distance_m(a: Point, b: Point) -> float:
    x1,y1,x2,y2 = map(math.radians, (*a,*b))
    h = math.sin((y2-y1)/2)**2 + math.cos(y1)*math.cos(y2)*math.sin((x2-x1)/2)**2
    return 2*EARTH_RADIUS_M*math.asin(min(1,math.sqrt(h)))

class LocalProjection:
    """Equirectangular local metric approximation, not an official projected CRS."""
    def __init__(self, origin: Point):
        self.origin=origin
        self.xscale=math.pi/180*EARTH_RADIUS_M*max(.01,math.cos(math.radians(origin[1])))
        self.yscale=math.pi/180*EARTH_RADIUS_M
    def xy(self,p: Point) -> Point:
        return ((p[0]-self.origin[0])*self.xscale,(p[1]-self.origin[1])*self.yscale)
    def lonlat(self,p: Point) -> Point:
        return (p[0]/self.xscale+self.origin[0],p[1]/self.yscale+self.origin[1])

def nearest(p: Point,a: Point,b: Point) -> tuple[float,float,Point]:
    vx,vy=b[0]-a[0],b[1]-a[1]
    den=vx*vx+vy*vy
    t=max(0,min(1,((p[0]-a[0])*vx+(p[1]-a[1])*vy)/den)) if den else 0
    q=(a[0]+t*vx,a[1]+t*vy)
    return math.dist(p,q),t,q

def cross(a: Point,b: Point) -> float:
    return a[0]*b[1]-a[1]*b[0]

def sub(a: Point,b: Point) -> Point:
    return a[0]-b[0],a[1]-b[1]

def intersection(a: Point,b: Point,c: Point,d: Point):
    """Return ('point'|'overlap', point, t, u) or None, in metric coordinates."""
    r,s=sub(b,a),sub(d,c)
    if math.dist(a,b)<1e-8 or math.dist(c,d)<1e-8:
        return None
    den=cross(r,s)
    q=sub(c,a)
    if abs(den) <= 1e-9*max(1,math.hypot(*r)*math.hypot(*s)):
        if abs(cross(q,r)) > 1e-7*max(1, math.hypot(*r)):
            return None
        rr=r[0]**2+r[1]**2
        tc=(q[0]*r[0]+q[1]*r[1])/rr
        e=sub(d,a); td=(e[0]*r[0]+e[1]*r[1])/rr
        lo,hi=max(0,min(tc,td)),min(1,max(tc,td))
        if hi<lo-1e-9: return None
        t=(lo+hi)/2
        p=(a[0]+r[0]*t,a[1]+r[1]*t)
        _,u,_=nearest(p,c,d)
        return ("overlap" if hi-lo>1e-8 else "point",p,t,u)
    t,u=cross(q,s)/den,cross(q,r)/den
    if -1e-9<=t<=1+1e-9 and -1e-9<=u<=1+1e-9:
        return "point",(a[0]+r[0]*t,a[1]+r[1]*t),t,u
    return None

class Grid:
    """Uniform spatial index. Very large boxes fall back to all-item scan."""
    def __init__(self, cell_m=100., limit=4096):
        self.cell=cell_m; self.limit=limit
        self.cells=defaultdict(list); self.large=[]; self.all=[]
    def keys(self,a,b,pad=0):
        x0=math.floor((min(a[0],b[0])-pad)/self.cell)
        x1=math.floor((max(a[0],b[0])+pad)/self.cell)
        y0=math.floor((min(a[1],b[1])-pad)/self.cell)
        y1=math.floor((max(a[1],b[1])+pad)/self.cell)
        if (x1-x0+1)*(y1-y0+1)>self.limit: return None
        return ((x,y) for x in range(x0,x1+1) for y in range(y0,y1+1))
    def insert(self,i,a,b):
        self.all.append(i)
        keys=self.keys(a,b)
        if keys is None: self.large.append(i)
        else:
            for k in keys: self.cells[k].append(i)
    def query(self,a,b,pad=0):
        keys=self.keys(a,b,pad)
        if keys is None: return set(self.all)
        out=set(self.large)
        for k in keys: out.update(self.cells.get(k,()))
        return out

def polygon_rings(doc):
    """Read polygon/multipolygon or polygon FeatureCollection; validate ring structure."""
    if not isinstance(doc,dict): raise ValueError("Boundary must be a GeoJSON object")
    t=doc.get("type")
    if t=="FeatureCollection":
        fs=doc.get("features")
        if not isinstance(fs,list) or not fs: raise ValueError("Empty boundary")
        return [p for f in fs for p in polygon_rings(f)]
    if t=="Feature": return polygon_rings(doc.get("geometry"))
    if t not in ("Polygon","MultiPolygon"): raise ValueError("Boundary must contain Polygon/MultiPolygon")
    raw=doc.get("coordinates"); polys=[raw] if t=="Polygon" else raw
    if not isinstance(polys,list) or not polys: raise ValueError("Empty boundary polygons")
    out=[]
    for poly in polys:
        if not isinstance(poly,list) or not poly: raise ValueError("Missing polygon rings")
        rings=[]
        for ring in poly:
            if not isinstance(ring,list) or len(ring)<4: raise ValueError("Ring needs >=4 positions")
            pts=[coordinate(p) for p in ring]
            if pts[0]!=pts[-1] or len(set(pts))<3: raise ValueError("Invalid unclosed/degenerate ring")
            rings.append(pts)
        out.append(rings)
    return out

def ring_location(p,ring):
    """Boundary=0, interior=1, exterior=-1."""
    x,y=p; inside=False
    for a,b in zip(ring,ring[1:]):
        if nearest(p,a,b)[0]<1e-10: return 0
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]: inside=not inside
    return 1 if inside else -1

def in_boundary(p,polys):
    return any(ring_location(p,rings[0])>=0 and not any(ring_location(p,h)==1 for h in rings[1:]) for rings in polys)
