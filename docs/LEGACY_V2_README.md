# Hanoi Route QA

**Offline road-network quality assessment and experimental navigation-readiness testing.**

A Python geospatial engineering portfolio project that ingests WGS84 road data, screens geometry and topology, reviews OSM-like attributes, constructs a directed motorcar QA graph and exports spatial issue reports, route regression results and review views. The core auditor uses Python's standard library. Optional QGIS tooling renders the actual outputs for GIS inspection.

> **Data scope:** the repository contains one real OSM case study for Hai Ba Trung ward and separate fictional regression/benchmark fixtures. No field survey or official boundary validation is claimed. This is a rule-based audit and graph algorithm, not a trained ML model or a production navigation engine.

[Quick start](#quick-start) · [Live evaluation output](#execution-gallery) · [Results](#verified-execution-results) · [Methodology](../docs/methodology.md) · [Raw evidence](../results/README.md)

## Real OSM case study · Hai Ba Trung ward

**Snapshot:** 28 December 2026 (05:33 UTC) · New administrative ward following Resolution 1656/NQ-UBTVQH15 (2025) · OSM relation [19331654](https://www.openstreetmap.org/relation/19331654).

![Actual QGIS-powered audit of the OSM road network in Hai Ba Trung ward](../docs/media/hai-ba-trung-qa.png)

| Metric | Observed result |
| --- | ---: |
| Study polygon area | 2.61055 km² |
| Selected highway ways / valid parts | 1,387 / 1,387 |
| Summed in-polygon highway length | 113.36 km |
| Rule-classified errors / candidate warnings | 0 / 564 |
| Experimental motorcar graph | 1,738 nodes / 2,973 directed edges |
| Weak components / largest share | 31 / 86.48% |
| Exploratory route pairs reachable | 2 / 5 |

![Actual selected reverse-direction QGIS route; warnings hidden](../docs/media/hai-ba-trung-route.png)

**Directed routing insight:** The Bà Triệu corridor pair returned 705.23 m one direction and 840.10 m in reverse. Three of five queries had no route in the restricted, whole-way ward extract; two endpoints were in different weak components and another pair had no directed path within the same weak component. These are model outcomes, not evidence of actual travel impossibility.

![Real-run review warning and weak component distribution](../docs/media/hai-ba-trung-diagnostics.png)

386 endpoint and 125 polygon-edge records are review candidates, not verified errors; 47 relevant turn restrictions are identified but not applied. The dataset includes paths and pedestrian ways, and retains complete OSM ways crossing the polygon. See the [full case study, source manifest and reproduction commands](../docs/HAI_BA_TRUNG_CASE_STUDY.md).

[QGIS project](../results/hai-ba-trung/review.qgz) · [Detailed audit](../results/hai-ba-trung/report.json) · [Issue CSV](../results/hai-ba-trung/issues.csv) · [Route diagnostics](../results/hai-ba-trung/route_summary.csv) · [Offline dashboard](../results/hai-ba-trung/dashboard.html) · [Input provenance](../data/hai-ba-trung/README.md)

Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). OSM boundary is not a statutory or survey boundary. The following synthetic fixtures remain separate controlled verification cases.

## Execution gallery

![Actual QGIS-powered native review window captured after auditing the 511-feature fictional urban network](../docs/media/urban-qgis-review.png)

**Captured execution on 28 Dec 2026:** 511 input features → 509 valid road parts (45.10 km); 2 audit errors, 32 candidate warnings, 9 weak graph components; 6/6 declared urban route tests passed. The running optional native viewer rendered the exported GeoJSON using **QGIS 3.40.6**, including the real computed issue points and route geometry. It is not a mockup or a browser dashboard screenshot.

[Open the QGIS project (QGZ)](../results/urban/review.qgz) · [Download issue CSV](../results/urban/issues.csv) · [Open detailed report](../results/urban/report.json) · [Capture log](../results/logs/qgis-urban.txt)

### Selected route regression

![Actual QGIS viewer capture of the selected 2,014.49-metre route with issue points hidden](../docs/media/urban-route-qgis.png)

The central-trunk-to-northeast route is highlighted in green using the generated directed route export. The issue-point filter is disabled for this view; the table retains all audit results. The reported distance is graph path length, not real-world driving distance or ETA.

[All urban route cases](../results/urban/route_summary.csv) · [Route GeoJSON](../results/urban/routes.geojson) · [Small connected-fixture capture](../docs/media/clean-qgis-review.png)

### Defect inspection

![Actual QGIS native GIS review capture of the deliberate-defect fixture](../docs/media/defect-qgis-review.png)

The defect fixture yields 33 issue records, including invalid geometry, duplicate/overlap candidates, at-grade junction without a shared node, near-miss and disconnected components. A non-spatial coordinate error is present in the table but has no map location. Review warnings are not automatically confirmed errors.

[Defect project](../results/defects/review.qgz) · [Defect issue points](../results/defects/issues.geojson) · [Detailed issue analysis](../docs/RESULTS.md#3-detailed-issue-records)

## Quick start

Python 3.10+; no runtime package installation is required for the core auditor.

```bash
python -m unittest discover -s tests -v
python -m route_lab examples/synthetic_clean.geojson --routes examples/route_cases.json --out-dir outputs/demo
```

Expected output (from the connected fixture):

```text
Road parts: 5 | Errors: 0 | Warnings: 2 | Components: 1
```

Open the generated `outputs/demo/dashboard.html` locally for the offline HTML review interface, or use QGIS to load the GeoJSON outputs.

### Reproduce the larger urban case

```bash
python tools/generate_urban_fixture.py
python -m route_lab examples/urban_fixture.geojson --boundary examples/urban_boundary.geojson --routes examples/urban_route_cases.json --out-dir results/urban --source synthetic_urban_test_only --license-info "Fictional generated urban road network, not OpenStreetMap"
```

Observed output:

```text
Road parts: 509 | Errors: 2 | Warnings: 32 | Components: 9
```

Exit code **1 is intentional** for the injected defects; reports are still written. Code 0 indicates a run without errors, code 2 denotes malformed input/options or an I/O failure.

Download/open the committed [QGIS review project](../results/urban/review.qgz) with its relative data files intact. Alternatively, run the optional native viewer with the Python environment provided by QGIS:

```bash
/usr/bin/python3 tools/qgis_review.py results/urban --boundary examples/urban_boundary.geojson
```

The command path is Linux-specific; use the QGIS Python environment appropriate for your system. For headless PNG capture and exact reproduction commands, see [execution documentation](../docs/RESULTS.md#6-reproduce-the-urban-run-and-gis-captures).

## What it checks

| Stage | Capabilities |
| --- | --- |
| Input and provenance | WGS84 LineString / MultiLineString GeoJSON, local OSM XML ways/nodes, input hashes |
| Geometry | Invalid coordinates/geometry, duplicate IDs/vertices, zero length, repeated/reversed geometry, long gaps |
| Topology | Indexed segment intersections, self-intersections, overlaps, unnoded at-grade/contact candidates, near-miss endpoints |
| Boundary and attributes | Configurable envelope; polygon vertex containment; review highway, oneway, access, layer, maxspeed, conditional tags |
| Graph | Explicit OSM node IDs when available, directed motorcar edges, static access rules, weak components |
| Route regression | Nearest eligible graph vertex, distance-weighted Dijkstra, expected reachable/unreachable/unsnapped outcomes |
| Outputs | JSON, CSV, GeoJSON, offline HTML dashboard, optional QGIS project/view captures, source provenance |

## Verified execution results

**37/37 unit/integration tests passed**, **10/10 declared route regression cases passed** across two fixtures, and **50,000 synthetic features** were audited in a median of **3.38 seconds**, from three measured repetitions. Published raw logs and reports were checked against the supplied source hashes and fixture expectations.

### Quality and graph overview

| Metric | Connected fixture | Deliberate defects | Larger urban fixture |
| --- | ---: | ---: | ---: |
| Input features | 5 | 15 | 511 |
| Valid road parts | 5 | 13 | 509 |
| Valid road length (m) | 637.54 | 1,785.54 | 45,098.25 |
| Audit errors | 0 | 2 | 2 |
| Candidate warnings | 2 | 31 | 32 |
| Graph nodes | 5 | 21 | 786 |
| Directed graph edges | 5 | 25 | 1,446 |
| Weak components | 1 | 8 | 9 |
| Largest weak-component share | 100% | 23.81% | 97.33% |
| Route tests passed | 4/4 | — | 6/6 |

The larger case is deterministic fictional urban geometry with controlled isolated subgraphs, road classes, one-way rules and injected defects. It is an end-to-end demonstration beyond the small fixtures, not a new performance or accuracy assessment on real OSM data.

All 12 originally expected issue categories were detected in both defect fixtures. The urban run additionally triggered long-vertex-gap review. See the [full issue table](../docs/RESULTS.md#3-detailed-issue-records).

![Defect fixture issue counts by category from report data](../docs/media/issue-breakdown.png)

### Directed route validation (urban fixture)

| Expected case | Observed | Distance | Result |
| --- | --- | ---: | --- |
| Cross-grid perimeter | Reachable | 2,563.08 m | PASS |
| Central trunk to northeast | Reachable | 2,014.49 m | PASS |
| Isolated one-way forward | Reachable | 172.30 m | PASS |
| Isolated one-way reverse | Unreachable | — | PASS |
| Main network to isolated loop | Unreachable | — | PASS |
| Private spur endpoint | Unsnapped | — | PASS |

Nearest-node snapping, access and directed edges are checked by the toy graph only. These regressions are not validation of real legal travel routes.

### Repeated benchmark

![Synthetic scaling experiment: median of three audit-only runs per size, observed min/max range](../docs/media/performance-benchmark.png)

| Road features | Median (s) | Range (s) | Features/s |
| ---: | ---: | ---: | ---: |
| 100 | 0.004 | 0.004–0.005 | 22,624 |
| 1,000 | 0.053 | 0.049–0.059 | 18,998 |
| 5,000 | 0.284 | 0.283–0.299 | 17,587 |
| 10,000 | 0.614 | 0.586–0.617 | 16,278 |
| 50,000 | 3.380 | 3.265–3.514 | 14,792 |

Python 3.12.16; simple deterministic synthetic strips, 3 runs per size. Timing excludes data creation, file I/O, export and rendering. This benchmark is independent of the urban fixture and not a real Hanoi routing speed claim.

```bash
python benchmarks/repeated_benchmark.py --sizes 100 1000 5000 10000 50000 --repeats 3 --out-dir results/benchmark
```

[Full results and interpretation](../docs/RESULTS.md) · [Machine-readable verification](../results/validation-summary.json) · [Raw benchmark timings](../results/benchmark/benchmark.json)

## Workflow and architecture

```mermaid
flowchart LR
    A["Local GeoJSON / OSM XML"] --> B["Normalize and check provenance"]
    P["Optional polygon boundary"] --> C["Geometry and boundary QA"]
    B --> C
    C --> D["Indexed topology<br/>and attribute review"]
    C --> E["Directed QA graph"]
    E --> F["Weak components and Dijkstra"]
    D --> G["Issue report"]
    F --> G
    G --> H["JSON / CSV / GeoJSON"]
    H --> I["Offline HTML review"]
    H --> J["Native QGIS review / QGZ"]
```

```text
route_lab/          core audit, graph, input, export, CLI, HTML template
data/               OSM snapshot, provenance, ward polygon and scoped lines
examples/           fictional inputs and simple regression cases
tests/              unit and integration tests; mock-DOM JavaScript smoke test
benchmarks/         synthetic workload and repeated-timing harness
results/            executed reports, CSV, GeoJSON, route cases, logs, QGZ projects
tools/              urban generator, evidence verifier, optional QGIS review and charts
docs/               methodology, data onboarding, results, genuine execution captures
.github/workflows/  automated CI definition (not a verified GitHub run)
```

## Use with actual local OSM data

Prepare a road network and, optionally, an authorized administrative boundary in WGS84 decimal degrees. Do not upload the fictional fixtures to OSM.

```bash
python -m route_lab data/raw/roads.geojson --boundary data/raw/boundary.geojson --out-dir outputs/hanoi --source "Describe your source and extraction date" --license-info "Record attribution and applicable license"
```

For local OSM XML, supply a `.osm` export containing referenced nodes. GeoJSON must be a FeatureCollection with road lines and flat attributes such as `highway`, `oneway`, `access`, `vehicle`, `motor_vehicle`, `motorcar`, `layer`, `bridge`, `tunnel` and `maxspeed`. Projected data must be reprojected before ingestion. No `.pbf` reader or external download is provided.

Default thresholds are research parameters, not official tolerances: 2 m endpoint proximity, 500 m vertex gap, 30 m route snap distance. Use `--bbox WEST SOUTH EAST NORTH` or `--no-bbox` as appropriate. The polygon is checked for vertex containment; it does not clip or repair geometry.

In QGIS, load `network.geojson`, `issues.geojson`, `routes.geojson`, optionally the boundary. Filter by `severity`, `code`, source IDs and route case. Review candidates manually; some unmatched endpoints, access islands or extract boundary effects are valid.

[Data onboarding guide (Vietnamese)](../docs/data-onboarding-vi.md) · [Methodology](../docs/methodology.md)

## Limitations and provenance

- Real ward quantities are derived from the saved OSM snapshot; regression/benchmark quantities use fictional fixtures. No claim of surveyed accuracy, OSM update eligibility, complete real Hanoi coverage or legal travel performance is made.
- Spherical Haversine length and a city-scale local equirectangular topology approximation are not legal survey-grade measurements.
- Graph joins are based on explicit shared OSM node IDs or rounded GeoJSON coordinates and approximate levels. It does not auto-snap, split, clip or fix geometry; crossings and near contacts require manual review.
- Static motorcar access/oneway rules are limited; turn restrictions, traffic, regional defaults and conditional access are not fully modeled. Route results are exploratory QA and must not be used as real navigation instructions.
- Weak components do not guarantee directed reachability. Warnings are candidate observations, not independently labeled accuracy outcomes.
- Dashboard JS smoke test passed with mock DOM/canvas. The local browser file was blocked, so browser rendering was not validated; gallery images are actual native QGIS review window captures, not HTML-dashboard screenshots.
- Local Python tests and QGIS project loads were verified. The provided GitHub Actions workflow was not run on the hosted GitHub service.

## Documentation and project references

- [Execution evidence and reproduction](../results/README.md) · [Detailed results and visual gallery](../docs/RESULTS.md)
- [GitHub repository description and topics](../GITHUB_DESCRIPTION.md)
- [Software/data license note](../LICENSE_NOTE.md)

Documentation organization was informed by the clearly runnable examples in [OSMnx Examples Gallery](https://github.com/gboeing/osmnx-examples), the routing capability and demo descriptions in [OSRM](https://github.com/Project-OSRM/osrm-backend), and the standalone example/demo guidance in [kepler.gl](https://github.com/keplergl/kepler.gl/tree/master/examples). This repository contains its own implementation and executed output; no screenshots or code from those repositories were adopted into this project.

Built with AI assistance. Do not represent the generated examples as surveyed or actual Hanoi roads.
