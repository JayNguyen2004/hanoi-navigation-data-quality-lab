# Hanoi Navigation Data Quality Lab

**Turn-aware routing · OSM road-network QA · Reproducible geospatial engineering**

An experimental navigation-data engineering project for Hanoi. It preserves OSM topology, prepares road networks using actual GIS boundaries, audits candidate defects, builds profile-specific directed graphs, applies supported turn restrictions, compares A* and Dijkstra, and produces GIS-ready evidence and an offline routing dashboard.

[![Live Demo](https://img.shields.io/badge/Live-Demo-087f71)](https://jaynguyen2004.github.io/hanoi-navigation-data-quality-lab/)

![Version](https://img.shields.io/badge/version-3.0.0-087f71) ![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab) ![Tests](https://img.shields.io/badge/local_tests-83%2F83_passed-087f71) ![QGIS](https://img.shields.io/badge/QGIS-3.40.6-589632)

[Results](#results) · [Data](#datasets-and-provenance) · [Quick start](#quick-start) · [Architecture](#architecture) · [Limitations](#limitations) · [Evidence files](results/README.md)

![Actual native QGIS review captured from the real processed OSM data and computed routes](docs/media/v3-native-review.png)

*Actual execution captured using QGIS 3.40.6: 450 m context, selected motorcar route, topology review candidates, and ward-only versus buffered result table. This is not a designed mockup. Data © OpenStreetMap contributors.*

## Results

| Verified local experiment | Result |
|---|---:|
| Real post-2025 administrative wards | 3 |
| Unit and integration tests | 83 / 83 passed |
| Paired A* / Dijkstra comparisons | 630 / 630 agreement |
| Total algorithm searches in paired experiments | 1,260 |
| Supported experimental routing profiles | Motorcar, motorcycle, foot |
| Hai Ba Trung ward / 450 m context road ways | 1,387 / 3,530 |
| Hai Ba Trung named motorcar pairs at noon, ward / buffer | 4 / 5 → 5 / 5 |
| Hai Ba Trung all 40 endpoint pairs, ward / buffer | 33 / 40 → 35 / 40 |

Agreement refers to status and path length (within 2 mm in the principal experiment); different equal-cost paths can exist. These are checks of the implemented graph, **not measured real-world accuracy**.

### 1. Boundary effects and routing performance

![Actual observed reachability and expanded-state counts from the experiment](docs/media/v3-routing-benchmark.png)

Hai Ba Trung: 40 fixed endpoint pairs (5 named + 35 seeded, not selected for reachability), 2 graph scopes, 3 modes and two local time scenarios (08:00 and 12:00 ICT), yielding **480 paired comparisons**. The sampling frame is eligible motorcar nodes inside the ward polygon and seeded endpoints are at least 250 m apart.

| Mode (12:00 ICT) | Ward reachable | Buffered reachable | A* states vs Dijkstra, buffered reachable cases | Fewer states |
|---|---:|---:|---:|---:|
| Motorcar | 33/40 | 35/40 | 14,008 vs 65,188 | 78.5% |
| Motorcycle | 37/40 | 37/40 | 19,715 vs 103,993 | 81.0% |
| Walking | 39/40 | 39/40 | 39,334 vs 211,741 | 81.4% |

One named route (SW-SE-05) from Nguyễn Đình Chiểu / Vân Hồ 3 to Lò Đúc / Nguyễn Cao was unreachable in the ward-only model but returned **2,209.226 m** using the 450 m context. The controlled scope comparison uses the same snapshot, implementation, profile, time and endpoints. Complete selected OSM ways are retained, so neither scope imposes a hard travel fence.

### 2. Turn restrictions and fixed-time access

The context contains 120 relevant restriction relations. At 08:00, the motorcar compiler reports 36 enforced, 44 without eligible transitions, 31 inactive, 6 outside scope/missing members, 2 malformed and 1 not applicable. At noon, 18 are enforced. Unsupported conditions and unresolved cases are explicitly reported rather than silently counted as enforced.

In an additional controlled ablation (40 pairs × 2 vehicle modes, rules on/off; 160 searches), enabling turn rules changed the modeled distance/status of 3 motorcar pairs and 0 motorcycle pairs. Example motorcar pair R-07: 1,161.380 m without rules versus 1,602.644 m with rules. Both are experimental modeled distances.

![Actual motorcycle profile in the native QGIS review](docs/media/v3-motorcycle-review.png)

### 3. Quality audit and triage

The expanded 3,530-way context was audited. All 3,530 lines were accepted by the geometry parser and no rule-classified errors were recorded. Spatial filtering within the ward gives 284 candidate records: 8 geometry/topology review candidates (6 near misses, 1 junction without a shared node, 1 self-intersection), 252 low-priority endpoints and 24 tagged endpoints. These are review flags, not verified map defects. The previous release's warning counts are not directly comparable due to scope and classification changes.

[Issue CSV](results/v3/issues.csv) · [GeoJSON](results/v3/issues.geojson) · [Restriction diagnostics](results/v3/restrictions.csv) · [Graph summaries](results/v3/graph_summaries.json) · [Ablation CSV](results/v3/restriction_ablation.csv)

### 4. Transfer experiment across three wards

![Real OSM road data of three post-2025 wards](docs/media/v3-three-wards.png)

| OSM research polygon | Area (km²) | Highway ways | In-polygon summed length (km) | Motorcar | Motorcycle | Foot |
|---|---:|---:|---:|---:|---:|---:|
| Hai Ba Trung | 2.611 | 1,387 | 113.36 | 33/40 | 37/40 | 39/40 |
| Bach Mai | 2.906 | 1,494 | 129.25 | 18/25 | 20/25 | 22/25 |
| Cau Giay | 3.931 | 2,838 | 178.04 | 21/25 | 22/25 | 24/25 |

All are ward-only, noon scenarios. Bach Mai and Cau Giay have 25 independently seeded pairs each (same endpoints across modes within a ward), yielding 150 additional paired comparisons, all agreeing. Different endpoint samples mean this is not a performance ranking among wards.

### 5. Snapshot comparison

The change detector compares original OSM way IDs, ordered node sequences, geometries and tags. Across the included older and newer Hai Ba Trung ward selections, 1,387 common ways were unchanged in these fields. Because snapshots are only about 14 minutes apart and arose from different queries, this is a workflow demonstration, not evidence that road conditions did not change. [Comparison JSON](results/v3/snapshot_comparison.json).

## Quick start

Python 3.10+; the core requires only Python's standard library. Run commands from the repository root. Optional GIS preprocessing and imagery capture need QGIS with PyQGIS; chart rendering uses NumPy and Matplotlib.

```bash
python -m unittest discover -s tests -v
python -m route_lab.experiments
python -m route_lab.multiward
python tools/verify_v3.py
node tests/dashboard_v3_smoke.cjs
```

Run a single shortest-distance route:

```bash
python -m route_lab.nav_cli --scope buffer --mode motorcar \
  --algorithm astar --time 2026-12-28T12:00:00+07:00 \
  --start-node 8167688782 --end-node 103007947
```

Coordinates are also supported using `--start LON LAT --end LON LAT` (nearest eligible node within a configurable distance). For area-only datasets choose `--data data/multiward/bach-mai --scope ward`.

**Review interactively:** download and open [dashboard.html](results/v3/dashboard.html) locally; the file embeds the actual buffered noon graphs, modes, route computation, named cases, map point selection, and QA filters. No tile server or web requests required. Node.js mock DOM/canvas validation passed 30/30 Python–JS route checks plus map handler checks; actual browser rendering has not been validated because a runnable Chromium binary was unavailable.

**GIS review:** open [review.qgz](results/v3/review.qgz) in QGIS, preserving folder structure. The native interactive reviewer can also be launched using `/usr/bin/python3 tools/qgis_v3.py` in a Linux QGIS environment. All v3 graphics can be reproduced with the following optional commands:

```bash
QT_QPA_PLATFORM=offscreen /usr/bin/python3 tools/qgis_v3.py \
  --capture docs/media/v3-native-review.png --project results/v3/review.qgz
QT_QPA_PLATFORM=offscreen /usr/bin/python3 tools/qgis_v3.py \
  --mode motorcycle --capture docs/media/v3-motorcycle-review.png
python tools/render_v3.py
```

## Architecture

```mermaid
flowchart TD
    A[Immutable OSM XML snapshots] --> B[PyQGIS boundary and projected buffer]
    B --> C[Full ways and original node IDs]
    C --> D[Geometry and topology QA]
    C --> E[Mode and fixed-time access screening]
    E --> F[Directed graph and turn-rule automaton]
    F --> G[A-star and Dijkstra]
    G --> H[Paired regression and ablation]
    D --> I[GIS-ready issues and triage]
    H --> J[GeoJSON, CSV and JSON]
    I --> J
    J --> K[Offline dashboard and QGIS review]
```

| Module | Responsibility |
|---|---|
| `tools/prepare_v3.py` | GIS polygonization, projected length, buffer selection, source metadata |
| `route_lab/advanced.py` | Directed edge-state graph, turn-rule compilation, A* and Dijkstra |
| `route_lab/profiles.py` | Mode-specific access, direction, barriers, limited time conditions |
| `route_lab/experiments.py` | Repeatable scope/profile/time experiments, triage, ablation, HTML export |
| `route_lab/multiward.py` | Additional ward-only experiments |
| `route_lab/change_detection.py` | OSM-ID-based snapshot comparison |
| `route_lab/nav_cli.py` | Single arbitrary route |
| `tools/qgis_v3.py` | Native GIS review and capture |
| `tests/` and `.github/workflows/qa.yml` | Regression tests and CI configuration |

The primary shortest-distance search uses original OSM shared-node topology, mode eligibility, direction, supported `no_*` and `only_*` rules with via-node or ordered via-way members, and a distance heuristic. Unsupported or ambiguous cases remain explicit warnings.

## Datasets and provenance

Data were collected from Overpass on 28 December 2026 and committed as immutable XML with SHA-256 manifests. Boundaries correspond to the names after [Resolution 1656/NQ-UBTVQH15](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1656-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-thanh-pho-ha-noi-nam-2025-119250616192433872.htm); OSM geometries are **not** official or surveyed boundaries.

- [Hai Ba Trung](data/hai-ba-trung-buffer/README.md) · [OSM relation 19331654](https://www.openstreetmap.org/relation/19331654) · 05:47:51 UTC · ward + 450 m context.
- [Bach Mai & Cau Giay](data/multiward/README.md) · [relation 19331657](https://www.openstreetmap.org/relation/19331657) / [relation 19335053](https://www.openstreetmap.org/relation/19335053) · 05:56:58 UTC · area-only extracts.
- [Prior ward snapshot](data/hai-ba-trung/README.md) and [synthetic regression fixtures](examples/). Synthetic data are not OpenStreetMap and must not be uploaded.

Recreate processed extracts from the committed XML:

```bash
QT_QPA_PLATFORM=offscreen /usr/bin/python3 tools/prepare_v3.py \
 data/hai-ba-trung-buffer/source.osm data/hai-ba-trung-buffer \
 --relation 19331654 --buffer-m 450
QT_QPA_PLATFORM=offscreen /usr/bin/python3 tools/prepare_v3.py \
 data/multiward/source.osm data/multiward/bach-mai --relation 19331657 --buffer-m 0
QT_QPA_PLATFORM=offscreen /usr/bin/python3 tools/prepare_v3.py \
 data/multiward/source.osm data/multiward/cau-giay --relation 19335053 --buffer-m 0
python -m route_lab.change_detection data/hai-ba-trung/roads.geojson \
 data/hai-ba-trung-buffer/ward_roads.geojson --out results/v3/snapshot_comparison.json
```

The optional HTTPS acquisition helper fetches fresh Overpass snapshots without overwriting original files. Historical results reproduce from the included bytes, not from a fresh mutable map query.

## Evidence

[Core summary](results/v3/summary.json) · [480 route comparison rows](results/v3/route_results.csv) · [Multiward results](results/v3/multiward/summary.json) · [Additional route comparisons](results/v3/multiward/route_results.csv) · [Named route geometries](results/v3/named_routes.geojson) · [83-test log](results/v3/unit-tests.log) · [Verification log](results/v3/verification.log) · [Dashboard mock test](results/v3/dashboard-mock-test.log)

The earlier synthetic fixtures and original ward analysis are preserved in the [legacy README](docs/LEGACY_V2_README.md), [prior case study](docs/HAI_BA_TRUNG_CASE_STUDY.md) and [previous evidence](docs/RESULTS.md).

## Limitations

- No field survey, reference-route dataset or legal road-access verification. OSM completeness and the official boundary have not been independently established.
- This is a rule-based graph model, not machine learning or a production turn-by-turn navigation service. Distance, not traffic travel time, is optimized. The condition timestamp is fixed throughout each route; holiday calendars, arrival-time propagation, full conditional syntax and all implied access rules are not implemented.
- Some restriction relations have no eligible transition, unresolved members or unsupported syntax; do not use outputs as legal driving directions. Routing failure may reflect extract scope, conservative eligibility or missing data rather than actual road access.
- QA flags are candidate review tasks; the optional weighted index in the summary is uncalibrated and is not an accuracy score.
- The 450 m buffer is available for Hai Ba Trung only; two other wards are area-only. Local tests were executed; GitHub Actions is configured but has not run on hosted GitHub.
- The native QGIS captures are genuine. Browser rendering and automated online acquisition were not executed in this environment; mock JS checks were executed against actual generated graph data.
- No OSM edits were created or uploaded. Do not treat candidate flags as verified edits.

## License and attribution

Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). This applies to the included OSM sources and adapted database exports. Software ownership/permissions and licensing must be confirmed before public redistribution; see [LICENSE_NOTE.md](LICENSE_NOTE.md). No new code license was assumed.



