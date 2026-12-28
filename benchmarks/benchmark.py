"""Synthetic throughput benchmark. Not a performance claim for real OSM data."""
import argparse
import json
import platform
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from route_lab.audit import audit

def data(n):
    fs=[]
    for i in range(n):
        x=105.5+(i%500)*.0001;y=20.8+(i//500)*.0004
        fs.append({"type":"Feature","id":str(i),"properties":{"highway":"residential"},
            "geometry":{"type":"LineString","coordinates":[[x,y],[x+.0001,y]]}})
    return {"type":"FeatureCollection","features":fs}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--sizes",nargs="+",type=int,default=[100,1000,5000])
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    rows=[]
    for n in a.sizes:
        if n<=0:p.error("Sizes must be positive")
        d=data(n);start=time.perf_counter();r=audit(d);seconds=time.perf_counter()-start
        rows.append({"features":n,"audit_seconds":round(seconds,4),"valid_lines":r["valid_lines"],"errors":r["error_count"],"warnings":r["warning_count"]})
    result={"python":platform.python_version(),"scope":"Synthetic regular road strips. Includes topology/graph QA, excludes export and input loading.","results":rows}
    body=json.dumps(result,indent=2)+"\n";print(body,end="")
    if a.output:a.output.write_text(body,encoding="utf-8")
if __name__=="__main__":main()
