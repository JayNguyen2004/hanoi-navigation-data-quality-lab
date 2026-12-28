# GitHub repository settings

Suggested repository name: `hanoi-navigation-data-quality-lab`

**Description:** Reproducible OSM navigation-data QA and turn-aware multimodal routing in Hanoi | A* vs Dijkstra, boundary effects, GIS exports, offline review.

**Topics:** `openstreetmap`, `gis`, `qgis`, `geospatial`, `routing`, `astar`, `dijkstra`, `road-network`, `map-data-quality`, `python`, `geojson`, `hanoi`, `transportation`

## Portfolio project summary

Built an experimental navigation-data QA pipeline using three real post-2025 Hanoi wards. The workflow preserves original OSM topology, compares ward-only and buffered routing scopes, applies supported turn restrictions and profiles for car, motorcycle and foot, and generates GIS-ready review outputs. Executed 83 automated tests and 630 paired A*/Dijkstra comparisons locally. Across reachable buffered Hai Ba Trung motorcar cases, A* expanded 78.5% fewer states than Dijkstra at noon. Outputs include actual QGIS captures, a portable GIS project, reproducible XML snapshots and an offline interactive HTML dashboard.

The results describe a research graph, not verified legal navigation or surveyed map accuracy. Confirm ownership and choose a software license before publishing. OSM data and adapted databases remain ODbL 1.0, with attribution.
