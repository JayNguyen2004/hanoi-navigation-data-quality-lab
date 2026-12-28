# v3.0.0 — 28 December 2026

- Expanded real OSM research to Hai Ba Trung (ward and 450 m context), Bach Mai and Cau Giay.
- Added edge-state turn-aware routing, three profiles, limited conditional rules, A* / Dijkstra, arbitrary endpoint CLI and rule diagnostics.
- Executed 630 paired algorithm comparisons, 160 ablation searches and 83 automated tests.
- Added candidate QA triage, experimental index, snapshot change detection and online acquisition helper.
- Added self-contained routing dashboard and JS mock checks, portable QGIS review, actual native GIS screenshots and generated benchmark charts. Browser rendering remains unverified.
- Added reproducibility checks, source manifests, GitHub-ready README and CI steps. Hosted CI has not been executed.

# Real OSM ward case study (28 December 2026)

- Added saved Hai Ba Trung ward OSM XML, provenance, source query and projected scope preparation.
- Executed audit on 1,387 full ways; published machine-readable reports, five exploratory queries, real QGIS captures and component diagnostics.
- Added real-data attribution to optional GIS viewer and offline dashboard; kept synthetic regression evidence independent.

# Changelog

## 2.0.0
- Modular geometry, topology, attribute and directed graph screening.
- LineString/MultiLineString and offline OSM XML support; explicit node IDs when available.
- Optional polygon vertex containment and configurable envelope/thresholds.
- Spatial issue report, CSV, GeoJSON, route regressions, offline dashboard and input hashes.
- Fix zero-length lines incorrectly counted as valid; report empty networks, handle output directories.
- Expanded unit/integration tests, multi-version CI matrix and synthetic benchmark.
- New synthetic clean/defect fixtures with documented limitations. Legacy audit module CLI retained.

## 2.0.0 — execution and visual evidence update
- Added deterministic 511-feature fictional urban fixture, six declared route cases, and verified execution exports.
- Added optional native QGIS results viewer, actual captures rendered from exported data, and relative-path QGIS review projects.
- Expanded README execution gallery, results documentation, raw issue/route tables, and reproducibility evidence.
- Core audit implementation is unchanged; no real Hanoi data or live browser dashboard test is claimed.
