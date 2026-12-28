"""Machine-readable exports and self-contained offline review dashboard."""
import csv
import json
from pathlib import Path
from importlib.resources import files

def write_json(path,obj):
    Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")

def issue_collection(report):
    return {"type":"FeatureCollection","features":[
        {"type":"Feature","id":i["issue_id"],"geometry":None if i["coordinates"] is None else {"type":"Point","coordinates":i["coordinates"]},
         "properties":{k:v for k,v in i.items() if k!="coordinates"}} for i in report["issues"]]}

def routes_collection(report):
    return {"type":"FeatureCollection","features":[
        {"type":"Feature","id":r["id"],"geometry":{"type":"LineString","coordinates":r["coordinates"]} if len(r["coordinates"])>=2 else None,
         "properties":{k:v for k,v in r.items() if k!="coordinates"}} for r in report["route_tests"]]}

def export_bundle(report,directory):
    p=Path(directory);p.mkdir(parents=True,exist_ok=True)
    write_json(p/"report.json",{k:v for k,v in report.items() if k!="network"})
    write_json(p/"network.geojson",report["network"])
    write_json(p/"issues.geojson",issue_collection(report))
    write_json(p/"routes.geojson",routes_collection(report))
    with (p/"issues.csv").open("w",encoding="utf-8-sig",newline="") as f:
        cols=["issue_id","feature_id","severity","code","detail","related_feature_id","longitude","latitude"]
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader()
        for i in report["issues"]:
            point=i["coordinates"]
            row={k:i.get(k) for k in cols}
            row.update(longitude=point[0] if point else "",latitude=point[1] if point else "")
            # Protect spreadsheet consumers against formula execution from untrusted tags.
            for k,v in row.items():
                if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")): row[k]="'"+v
            w.writerow(row)
    template=files("route_lab").joinpath("dashboard.html").read_text(encoding="utf-8")
    # Prevent data strings from breaking out of the script element.
    payload=json.dumps(report,ensure_ascii=True,allow_nan=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    (p/"dashboard.html").write_text(template.replace("/* REPORT_DATA */",payload),encoding="utf-8")
