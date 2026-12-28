"""Reproducible repeated audit-only benchmark on deterministic fictional road strips."""
from __future__ import annotations
import argparse
import csv
import json
import platform
import statistics
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from route_lab.audit import audit
from benchmarks.benchmark import data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sizes",nargs="+",type=int,default=[100,1000,5000,10000,50000])
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--out-dir",type=Path,default=Path("results/benchmark"))
    args=p.parse_args()
    if args.repeats<1 or any(n<1 for n in args.sizes): p.error("Positive sizes and repeat count required")
    args.out_dir.mkdir(parents=True,exist_ok=True)
    audit(data(100)) # small warmup outside measured runs
    rows=[]
    for n in args.sizes:
        dataset=data(n);times=[]
        for _ in range(args.repeats):
            start=time.perf_counter();result=audit(dataset);times.append(time.perf_counter()-start)
        med=statistics.median(times)
        row={"input_features":n,"repeats":args.repeats,"times_s":[round(x,6) for x in times],
             "median_s":round(med,6),"min_s":round(min(times),6),"max_s":round(max(times),6),
             "features_per_second":round(n/med),"valid_parts":result["valid_lines"],"errors":result["error_count"],"warnings":result["warning_count"]}
        rows.append(row);print(json.dumps(row),flush=True)
    result={"dataset":"synthetic regular strips; not Hanoi OSM or surveyed roads","scope":"Audit only; excludes dataset creation, file I/O, report exports and dashboard rendering",
            "environment":{"python":platform.python_version(),"platform":platform.system(),"architecture":platform.machine()},
            "repeats":args.repeats,"results":rows}
    (args.out_dir/"benchmark.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    cols=["input_features","repeats","median_s","min_s","max_s","features_per_second","valid_parts","errors","warnings"]
    with (args.out_dir/"benchmark.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=cols,extrasaction="ignore");writer.writeheader();writer.writerows(rows)
if __name__=="__main__":main()
