# Hai Ba Trung ward — real OSM snapshot

Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), made available under the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). This attribution and license apply to the source database extract and its adapted database exports, including derived network, issue and route datasets. The software licensing decision is separate.

- **Study area:** Phường Hai Bà Trưng, Hà Nội, post-2025 administrative reorganization.
- **Administrative name source:** [Resolution 1656/NQ-UBTVQH15](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1656-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-thanh-pho-ha-noi-nam-2025-119250616192433872.htm).
- **GIS study boundary:** OSM [relation 19331654](https://www.openstreetmap.org/relation/19331654), not an official survey/legal boundary. XML tags include name Phường Hai Bà Trưng and population:date=2025-07-01.
- **Collection:** Overpass Turbo, [Overpass API](https://overpass-api.de/api/interpreter), 28 December 2026. XML metadata: osm_base=2026-12-28T05:33:31Z (12:33:31 ICT); area index=2026-12-28T05:25:21Z.
- **Raw XML:** source.osm (saved from the query's displayed XML via selection and copy), 5,907 nodes, 1,512 ways, 73 relations; contains full recursive members including ancillary boundary relations and turn restrictions.
- **Query:** [query.overpassql](query.overpassql). A fresh execution may differ as OSM evolves; use the included snapshot to reproduce this experiment.
- **Integrity:** SHA-256 of saved source bytes: 8bdc68bc20a781c3c7d682b1e930f2a47d13588659b9ed4434757c7c0105d182.
- **Processing:** polygonize outer/inner member ways via QGIS. Use EPSG:32648 for area and length intersections. Select highway lines with >0.01 m inside polygon, exclude explicit area=yes and non-centerline highway types; preserve full original way/node sequences for topology. Derived file roads.geojson retains original OSM IDs and tags. The original export contains 1,412 highway-tagged ways: 13 explicit areas and 12 with no positive in-polygon line length were excluded, yielding 1,387 lines.
- **Scope:** 2.61055 km² GIS area; 113.36427 km in-boundary line length; total projected full-way length 128.06746 km. This is sum of line features, including pedestrian ways and parallel carriageways, not road-centerline length of a municipal inventory. 126 complete ways extend outside the polygon; the uncut graph can therefore include locations beyond the boundary. 125 audit records flag a vertex outside, a different rule from projected difference length.
- **Route inputs:** five exploratory pairs between existing named intersections; exact OSM node IDs and coordinates are recorded. No expected result is asserted; no field or legal validation. No upload or modification to OSM was performed.

Generated artifacts: boundary.geojson, roads.geojson, scope.json, route_cases.json. See [case study and reproduction](../../docs/HAI_BA_TRUNG_CASE_STUDY.md).
