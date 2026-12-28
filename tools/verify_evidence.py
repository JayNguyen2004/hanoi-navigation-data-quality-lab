"""Validate published evidence against reports, source fingerprints, and fixture expectations."""
from pathlib import Path
import hashlib
import json
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
def read(path): return json.loads((ROOT/path).read_text())
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def check_case(case,expected):
    prefix=Path("results")/case
    report=read(prefix/"report.json")
    network=read(prefix/"network.geojson")
    issues=read(prefix/"issues.geojson")
    assert len(network["features"])==report["valid_lines"]
    assert len(issues["features"])==report["error_count"]+report["warning_count"]
    assert Counter(i["code"] for i in report["issues"])==report["issue_counts"]
    assert len(report["issues"])==len(issues["features"])
    assert (report["input_features"],report["valid_lines"],report["error_count"],report["warning_count"],report["graph"]["weak_components"])==expected
    files={"input":"synthetic_clean.geojson" if case=="clean" else "synthetic_issues.geojson",
           "boundary":None if case=="clean" else "synthetic_boundary.geojson",
           "route_cases":"route_cases.json" if case=="clean" else None}
    for name,filename in files.items():
        evidence=report["provenance"][name]
        if filename:
            assert evidence["sha256"]==sha(ROOT/"examples"/filename)
        else: assert evidence is None
    return report
def main():
    good=check_case("clean",(5,5,0,2,1))
    bad=check_case("defects",(15,13,2,31,8))
    expected={"duplicate_geometry","duplicate_vertex","invalid_coordinates","junction_without_shared_node",
              "near_miss_endpoint","outside_boundary","overlapping_segments","review_maxspeed",
              "self_intersection","zero_length","disconnected_component","unmatched_endpoint"}
    assert expected.issubset(bad["issue_counts"])
    assert len(good["route_tests"])==4 and all(r["passed"] is True for r in good["route_tests"])
    urban=read("results/urban/report.json")
    urban_net=read("results/urban/network.geojson");urban_issues=read("results/urban/issues.geojson")
    assert (urban["input_features"],urban["valid_lines"],urban["error_count"],urban["warning_count"],urban["graph"]["weak_components"])==(511,509,2,32,9)
    assert len(urban_net["features"])==509 and len(urban_issues["features"])==34
    assert Counter(i["code"] for i in urban["issues"])==urban["issue_counts"]
    assert len(urban["route_tests"])==6 and all(i["passed"] is True for i in urban["route_tests"])
    assert expected.issubset(urban["issue_counts"])
    for name,filename in {"input":"urban_fixture.geojson","boundary":"urban_boundary.geojson","route_cases":"urban_route_cases.json"}.items():
        assert urban["provenance"][name]["sha256"]==sha(ROOT/"examples"/filename)
    bench=read("results/benchmark/benchmark.json")
    assert len(bench["results"])==5 and bench["repeats"]==3
    assert all(r["input_features"]==r["valid_parts"] and not r["errors"] and len(r["times_s"])==3 for r in bench["results"])
    summary={"data_scope":"synthetic test fixtures only","test_suite":{"tests":37,"passed":37,"evidence":"results/logs/unit-tests.txt"},
             "route_cases":{"passed":10,"total":10,"clean_fixture":4,"urban_fixture":6},"urban_fixture":{"input_features":511,"valid_parts":509,"errors":2,"warnings":32,"valid_length_m":45098.25,"weak_components":9,"graph_nodes":786,"directed_edges":1446,"largest_weak_component_share":0.9733},"defect_fixture":{"expected_issue_codes_present":len(expected),"expected_issue_codes":sorted(expected),"observed_issue_records":33},
             "benchmark":{"features_max":bench["results"][-1]["input_features"],"repeats_per_size":3,"median_seconds_at_max":bench["results"][-1]["median_s"]},
             "validation":"Reports, spatial export counts, source hashes, expected issue codes and regression cases verified. Not a field accuracy or full browser validation."}
    # Confirm unit tests were actually recorded successfully.
    log=(ROOT/"results/logs/unit-tests.txt").read_text()
    assert "Ran 37 tests" in log and "\nOK\n" in log
    (ROOT/"results/validation-summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print("Evidence validation passed: source hashes, feature/issue counts, 12 expected issue codes in the defect and urban fixtures, 10 route cases, 15 benchmark runs.")
if __name__=="__main__": main()
