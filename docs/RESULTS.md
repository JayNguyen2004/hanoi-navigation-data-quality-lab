# Execution evidence and interpretation

**Run date:** 28 December 2026 (ICT). Core runs use Python 3.12.16 on Linux x86_64; native GIS review images use QGIS 3.40.6-Bratislava. This page describes the **fictional generated verification fixtures**. The separate [real OSM Hai Ba Trung study](HAI_BA_TRUNG_CASE_STUDY.md) uses an actual OSM snapshot. The project is a rule-based geometry/topology audit with an experimental graph routing algorithm, not a trained AI/ML model.

## 1. Experimental design

| Input | Purpose | Output |
| --- | --- | --- |
| [Connected fixture](../examples/synthetic_clean.geojson) | Explicitly connected roads, one-way and private access cases | [Report](../results/clean/report.json) · [QGIS project](../results/clean/review.qgz) |
| [Deliberate defect fixture](../examples/synthetic_issues.geojson) | Known geometry, topology, boundary and attribute candidates | [Report](../results/defects/report.json) · [QGIS project](../results/defects/review.qgz) |
| [Fictional urban network](../examples/urban_fixture.geojson) | Deterministic warped grid with mixed road classes and oneway rules, disconnected subgraphs, injected defects and six routing cases | [Report](../results/urban/report.json) · [QGIS project](../results/urban/review.qgz) |
| [Benchmark](../results/benchmark/benchmark.json) | Five dataset sizes, three timed audit-only repetitions each | [Raw timings](../results/benchmark/benchmark.csv) |

The audit outputs source fingerprints, derived graph statistics, issue-level locations and route outcomes. The error/warning counts are individual QA records, not confirmed road defects or independent observations.

## 2. Observed quality and graph metrics

| Metric | Connected | Defect | Urban |
| --- | ---: | ---: | ---: |
| Input road features | 5 | 15 | 511 |
| Valid road parts | 5 | 13 | 509 |
| Total valid length (m) | 637.54 | 1,785.54 | 45,098.25 |
| Audit errors | 0 | 2 | 2 |
| Candidate warnings | 2 | 31 | 32 |
| Graph nodes | 5 | 21 | 786 |
| Directed edges | 5 | 25 | 1,446 |
| Weak components | 1 | 8 | 9 |
| Largest weak-component share | 100% | 23.81% | 97.33% |
| Audit CLI exit code | 0 | 1 (expected) | 1 (expected) |
| Declared route checks | 4/4 PASS | Not supplied | 6/6 PASS |

The invalid coordinate and zero-length features are excluded from valid parts. Warnings require interpretation. In the urban fixture the main weak component contains 765 of 786 motorcar graph nodes, with smaller components reflecting deliberate disconnected/grade-separated test geometry and other candidates. A high weak-component share does not guarantee legal or directed reachability.

![Captured native QGIS review window for the 511-feature urban fixture](media/urban-qgis-review.png)

**Image provenance:** The PNG is a genuine offscreen capture of the running optional native review window. It uses QGIS's renderer on the actual exported road, issue, route and boundary layers. There is no basemap and no field-survey or actual-road claim. Source: [script](../tools/qgis_review.py), [capture log](../results/logs/qgis-urban.txt), [GeoJSON network](../results/urban/network.geojson), [QGIS project](../results/urban/review.qgz).

## 3. Detailed issue records

| Code | Severity in urban case | Defect count | Urban count | Interpretation |
| --- | --- | ---: | ---: | --- |
| invalid_coordinates | Error | 1 | 1 | Reject coordinates out of valid bounds |
| zero_length | Error | 1 | 1 | Exclude zero-length road part |
| unmatched_endpoint | Warning | 13 | 13 | Nearby connections not found; may be valid |
| disconnected_component | Warning | 7 | 8 | Component outside largest weak component |
| duplicate_vertex | Warning | 2 | 2 | Consecutive vertices overlap |
| overlapping_segments | Warning | 2 | 2 | Collinear segment overlap |
| duplicate_geometry | Warning | 1 | 1 | Repeated coordinate sequence |
| junction_without_shared_node | Warning | 2 | 1 | Intersection without explicit shared node |
| near_miss_endpoint | Warning | 1 | 1 | Near road contact that may warrant review |
| outside_boundary | Warning | 1 | 1 | Vertex outside supplied polygon |
| review_maxspeed | Warning | 1 | 1 | Speed attribute needs review |
| self_intersection | Warning | 1 | 1 | Road part crosses itself |
| long_vertex_gap | Warning | 0 | 1 | Long distance between adjacent vertices |
| **Total** | — | **33** | **34** | — |

All 12 originally expected issue categories occur in both defect and urban fixtures. The urban fixture additionally triggers long-vertex-gap review. The measured quantities are issue records, not a precision/recall study.

![Captured QGIS review window for the deliberate defect case](media/defect-qgis-review.png)

Invalid-coordinate errors without a safe location are reported in the table, not plotted at a fabricated point. Other issue points can overlap. The defect test has no route cases, so no route pass rate is reported.

[Urban issue CSV](../results/urban/issues.csv) · [Grouped issue CSV](../results/urban/issue_summary.csv) · [Issue GeoJSON](../results/urban/issues.geojson) · [Defect issue GeoJSON](../results/defects/issues.geojson)

## 4. Directed routing regression

| Urban case | Expected | Observed | Distance | Result |
| --- | --- | --- | ---: | --- |
| Cross-grid perimeter | Reachable | Reachable | 2,563.08 m | PASS |
| Central trunk to northeast | Reachable | Reachable | 2,014.49 m | PASS |
| Isolated one-way forward | Reachable | Reachable | 172.30 m | PASS |
| Isolated one-way reverse | Unreachable | Unreachable | — | PASS |
| Main network to isolated loop | Unreachable | Unreachable | — | PASS |
| Private spur endpoint | Unsnapped | Unsnapped | — | PASS |

![Actual native QGIS window capture, one selected route from the central trunk to the northeast](media/urban-route-qgis.png)

The selected 2,014.49 m route is drawn in green from the generated route GeoJSON; issue markers are hidden by the live filter to reveal the path. Reachable route lengths refer to the experimental directed motorcar graph using Haversine weights, not real driving distance or legal navigation. The other four connected-fixture regression tests also pass; 10/10 declared cases pass across both fixtures.

[Route summary CSV](../results/urban/route_summary.csv) · [Route geometries](../results/urban/routes.geojson) · [Connected fixture with 318.77 m selected route](media/clean-qgis-review.png) · [QGIS route capture log](../results/logs/qgis-route.txt)

## 5. Audit scaling experiment

![Audit-only median and observed range on synthetic regular strips](media/performance-benchmark.png)

| Input road features | Repeats | Median (s) | Range (s) | Features/s at median |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 3 | 0.004420 | 0.004029–0.004637 | 22,624 |
| 1,000 | 3 | 0.052637 | 0.048757–0.059471 | 18,998 |
| 5,000 | 3 | 0.284309 | 0.283034–0.299312 | 17,587 |
| 10,000 | 3 | 0.614320 | 0.585910–0.617052 | 16,278 |
| 50,000 | 3 | 3.380281 | 3.265139–3.513640 | 14,792 |

Benchmark uses regular synthetic strips and measures audit computation only, excluding preparation, disk I/O, report generation and visualization. The 50,000-feature test is independent of the fictional urban network above. Results vary with hardware, geometry and data distribution. Do not extrapolate to a citywide OSM dataset.

[Individual timing runs (JSON)](../results/benchmark/benchmark.json) · [CSV](../results/benchmark/benchmark.csv) · [Benchmark code](../benchmarks/repeated_benchmark.py)

## 6. Reproduce the urban run and GIS captures

From the repository root:

```bash
python tools/generate_urban_fixture.py
python -m route_lab examples/urban_fixture.geojson --boundary examples/urban_boundary.geojson --routes examples/urban_route_cases.json --out-dir results/urban --source synthetic_urban_test_only --license-info "Fictional generated urban road network, not OpenStreetMap"
```

The intentionally defective audit should exit with status 1 after exporting its reports. Continue after that expected status. For a native viewer, use the Python environment provided by QGIS:

```bash
QT_QPA_PLATFORM=offscreen /usr/bin/python3 tools/qgis_review.py results/urban --boundary examples/urban_boundary.geojson --capture docs/media/urban-qgis-review.png --project results/urban/review.qgz
QT_QPA_PLATFORM=offscreen /usr/bin/python3 tools/qgis_review.py results/urban --boundary examples/urban_boundary.geojson --route "central trunk to northeast" --severity hide --capture docs/media/urban-route-qgis.png
```

The path to QGIS Python differs across platforms. Omit `--capture` and use a normal graphical Qt environment to open the interactive viewer; no core dependency changes are needed. The saved QGZ projects use repository-relative source files; keep them beside their generated outputs. The actual browser HTML dashboard remains available, but its browser rendering has not been validated because opening local files in the available browser was blocked. PNG images shown here are native QGIS review captures, **not browser-dashboard screenshots**.

## 7. Testing and traceability

- [37-test execution log](../results/logs/unit-tests.txt)
- [Urban CLI log](../results/logs/urban-run.txt)
- [Evidence verification](../results/validation-summary.json) and [verification log](../results/logs/evidence-validation.txt)
- [Run logs and reproduction commands](../results/README.md)

No online CI run, field accuracy estimate, or real Hanoi routing performance is claimed. The native QGIS render/QA export was exercised locally; a QGIS project load was also verified.
