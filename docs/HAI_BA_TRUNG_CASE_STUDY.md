# Real-world case study | Hai Ba Trung ward, Hanoi

## Source and study boundary

Post-2025 Hai Ba Trung ward, using OSM relation 19331654. Snapshot **28 December 2026, 05:33:31 UTC**. Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The administrative name follows Resolution 1656/NQ-UBTVQH15; the OSM polygon is a research boundary, not a surveyed or legal boundary. See the [source manifest](../data/hai-ba-trung/README.md), [raw XML](../data/hai-ba-trung/source.osm), [query](../data/hai-ba-trung/query.overpassql) and [scope metrics](../data/hai-ba-trung/scope.json).

## Actual GIS review

![Live QGIS 3.40.6 viewer, displaying the computed OSM ward audit](media/hai-ba-trung-qa.png)

Native QGIS rendering of the actual exported GeoJSON, not a mock screenshot. The map shows selected whole OSM highway ways, OSM ward polygon, QA candidate points and reachable experimental routes. The image is framed to the ward polygon; some retained way segments and markers are beyond its edges. The full exports retain those segments.

## Scope and measured results

| Metric | Result |
|---|---:|
| Raw XML nodes / ways / relations | 5,907 / 1,512 / 73 |
| Raw highway-tagged ways | 1,412 |
| Removed explicit highway areas | 13 |
| Removed no-positive-length-in-polygon ways | 12 |
| Selected road/path ways / valid road parts | 1,387 / 1,387 |
| OSM polygon area (EPSG:32648) | 2.61055 km² |
| In-polygon summed highway line length (EPSG:32648) | 113.36427 km |
| Full selected way length (EPSG:32648) | 128.06746 km |
| Full selected way length (audit Haversine sum) | 128.34213 km |
| Rule-classified errors | 0 |
| Candidate warnings | 564 |
| Motorcar-eligible ways under current profile | 486 |
| Directed graph nodes / edges | 1,738 / 2,973 |
| Weak components | 31 |
| Largest weak component | 1,503 nodes (86.48%) |
| Exploratory routes reachable | 2 / 5 |
| Relevant turn-restriction relations NOT enforced | 47 |

One observed local audit command took 0.927 s wall-clock including parsing and exports; this single run is not a repeatable speed benchmark. The sum of valid geometry lengths includes footways and paths, parallel carriageways and whole-way portions beyond the boundary. The in-polygon metric is separately measured by projected geometry intersection.

![Issue records and component sizes computed directly from exports](media/hai-ba-trung-diagnostics.png)

| Warning type | Count | Interpretation |
|---|---:|---|
| Unmatched endpoint | 386 | May be a legitimate dead end, a path endpoint, restriction, or extract edge |
| Outside boundary | 125 | Expected when whole ways extend past the study polygon; not necessarily wrong OSM data |
| Disconnected component | 30 | One record per weak component outside the largest |
| Unsupported conditional tags | 8 | Not resolved by the static car profile |
| Long vertex gap | 6 | Segment exceeds 500 m review threshold |
| Near-miss endpoint | 6 | Within 2 m of another same-level segment; candidate only |
| Junction without shared node | 1 | Inspect tags, elevation and topology before editing |
| Self-intersection | 1 | Non-simple geometry candidate |
| Unsupported turn restrictions | 1 | Dataset-level warning covering 47 relations, not 47 separate warnings |

These are **rule-triggered records, not confirmed mapping defects or an accuracy percentage**. 563 have coordinates and one is dataset-level. 511 of 564 warnings are unmatched endpoints or polygon edge records.

## Exploratory directed shortest-path queries

All endpoint coordinates correspond to explicit OSM road nodes; no snap displacement was recorded. Queries were selected at named intersections across the ward before running the audit. They are exploratory and do not carry preassigned expected outcomes.

| Case | From → to (intersection) | Outcome | Distance |
|---|---|---|---:|
| WE-01 | Nguyễn Thượng Hiền / Trần Bình Trọng → Nguyễn Huy Tự / Trần Khánh Dư | Unreachable | — |
| EW-02 | Reverse of WE-01 | Unreachable | — |
| NS-03 | Bà Triệu / Trần Nhân Tông → Bà Triệu / Lê Đại Hành | Reachable | 705.23 m |
| SN-04 | Reverse of NS-03 | Reachable | 840.10 m |
| SW-SE-05 | Nguyễn Đình Chiểu / Vân Hồ 3 → Lò Đúc / Nguyễn Cao | Unreachable | — |

![QGIS capture of the selected reverse route SN-04, with issues hidden](media/hai-ba-trung-route.png)

The pair NS-03/SN-04 produces asymmetric paths: reverse is 134.87 m (19.12%) longer. The forward route traverses Bà Triệu ways tagged oneway=yes; the reverse follows other mapped links including Bùi Thị Xuân. The model's 47 turn restriction relations are detected but not enforced; these computed paths do not constitute navigational instructions or proof of legal travel.

Graph diagnosis: WE-01/EW-02 endpoints lie in different weak components (135 versus 1,503 nodes), so no directed path exists in this extract. SW-SE-05 endpoints are in the largest weak component but no directed route is found. Causes may include the cut network, static access exclusions, one-way topology or missing links, not necessarily errors in the real road network. Full paths, snap and component details are in [route summary](../results/hai-ba-trung/route_summary.csv) and [graph diagnostics](../results/hai-ba-trung/graph_diagnostics.json).

## Reproduce the experiment

From repository root; standard-library core, optional QGIS Python for boundary preparation/rendering.

    QT_QPA_PLATFORM=offscreen /usr/bin/python3 tools/prepare_ward.py data/hai-ba-trung/source.osm data/hai-ba-trung --relation 19331654
    python -m route_lab data/hai-ba-trung/roads.geojson --boundary data/hai-ba-trung/boundary.geojson --routes data/hai-ba-trung/route_cases.json --out-dir results/hai-ba-trung --source 'Hai Ba Trung ward, OSM relation 19331654; snapshot 2026-12-28T05:33:31Z' --license-info '© OpenStreetMap contributors, ODbL 1.0 — https://www.openstreetmap.org/copyright'
    python tools/ward_diagnostics.py data/hai-ba-trung results/hai-ba-trung
    python -m unittest discover -s tests -v
    node tests/dashboard_smoke.cjs results/hai-ba-trung/dashboard.html
    QT_QPA_PLATFORM=offscreen /usr/bin/python3 tools/qgis_review.py results/hai-ba-trung --boundary data/hai-ba-trung/boundary.geojson --capture docs/media/hai-ba-trung-qa.png --project results/hai-ba-trung/review.qgz
    QT_QPA_PLATFORM=offscreen /usr/bin/python3 tools/qgis_review.py results/hai-ba-trung --boundary data/hai-ba-trung/boundary.geojson --capture docs/media/hai-ba-trung-route.png --route SN-04 --severity hide
    python tools/render_ward_evidence.py results/hai-ba-trung docs/media/hai-ba-trung-diagnostics.png
    python tools/verify_ward.py

QGIS Python path is Linux-specific. Chart generation requires matplotlib. The core audit does not need QGIS or matplotlib. The HTML smoke test checks the script with mock DOM/canvas, not an interactive browser rendering.

- [Native QGIS project](../results/hai-ba-trung/review.qgz) (keep repository paths intact)
- [Audit JSON](../results/hai-ba-trung/report.json) · [Issue CSV](../results/hai-ba-trung/issues.csv) · [Network GeoJSON](../results/hai-ba-trung/network.geojson) · [Issue GeoJSON](../results/hai-ba-trung/issues.geojson) · [Routes GeoJSON](../results/hai-ba-trung/routes.geojson) · [Offline HTML dashboard](../results/hai-ba-trung/dashboard.html)
- [Source preparation log](../results/logs/ward-preparation.txt) · [Run log](../results/logs/ward-audit.txt) · [Native QGIS capture log](../results/logs/ward-qgis-review.txt) · [37 unit tests](../results/logs/ward-unit-tests.txt)
