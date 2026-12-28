# Hai Ba Trung ward + context, 28 December 2026

Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Applies to this source and its adapted database exports.

- OSM research polygon: [relation 19331654](https://www.openstreetmap.org/relation/19331654), not a legal/survey boundary.
- Actual Overpass Turbo XML exported through the displayed data panel; OSM base 2026-12-28T05:47:51Z (12:47:51 ICT).
- Query sought highway ways in bbox (south 21.0028, west 105.8362, north 21.0251, east 105.8711), their restriction relations matching type restriction or restriction:* and recursively returned members, plus the ward relation. The included query template reproduces the collection logic, rather than guaranteeing the prior response bytes.
- Immutable source.osm: 17,710 nodes, 4,568 ways, 188 relations including 162 restriction records.
- SHA-256: 43c72ae4244019f8ea9367938d8397cb0624e2d957d676b0e68acd05183936b5.
- Prepared using EPSG:32648 (projected ward area 2.610549 km², context 6.566675 km², 450 m buffer contained in the query bbox). Excluded area and non-centerline ways, retained full highway ways intersecting by positive length (>0.01 m). No missing way node references.
- Ward 1,387 ways; summed in-polygon line length 113.36426 km. Context 3,530 ways; 271.34064 km summed in-buffer highway line length. These values include paths and separate carriageways, not a municipal centerline inventory.
- The relevant context restrictions total 120; some may not compile under a given scope or profile. See actual diagnostics in results/v3.

See [reproduction and limitations](../../README.md).
