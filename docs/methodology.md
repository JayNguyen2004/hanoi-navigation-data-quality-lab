# QA methodology

## Input and provenance
- Accept WGS84 decimal-degree road LineStrings/MultiLineStrings and local OSM XML.
- Keep source and license labels alongside SHA-256 of the source, optional boundary and route cases.
- Normalize multipart objects into separate road parts. Invalid/zero-length parts, duplicate feature IDs after the first, malformed aligned node IDs and inconsistent node coordinates are excluded. Valid road parts may still carry warnings. The counts distinguish input features, road parts and issue records.
- Importing OSM XML requires referenced nodes; missing references cause the affected way to be omitted and reported as an error. Restriction relations are counted and reported, not applied.

## Geometry and topology
1. Coordinate bounds and finite numeric values. Spherical Haversine sums segment lengths, with a 0.01 m tolerance for zero-length segments. Unusually long vertex gaps are warnings.
2. A local equirectangular projection centered at the first valid point approximates metres for proximity checks. A 100 m grid indexes segment boxes; oversized bounding boxes use a fallback scan. Intersection tests differentiate overlap and point contacts.
3. Self-crossings and self-overlaps are candidate issues. Adjacent segments meeting at their shared vertex are not considered self-crossings. Duplicate vertex sequences compare seven-decimal normalized coordinates forward and reversed.
4. For different lines, explicit shared node identity distinguishes connected vertices. At-grade crossings without shared nodes, and overlaps, are candidates. Level is explicit integer layer where available, or bridge=1 / tunnel=-1 / ordinary=0. Unequal levels suppress crossing candidates unless shared nodes demonstrate connectivity.
5. Unmatched part endpoints first check node membership, then query nearby segments within a configurable tolerance. A nonzero near miss flags possible undershoot; exact contacts without a shared node are identified by intersection checks. Closed parts are skipped for endpoint review. This is not an overshoot correction algorithm.
6. Boundary checks verify vertices inside the supplied polygon union, respecting holes and accepting points on ring boundaries. They do not clip crossing segments.

## Experimental graph and route tests
Each traversable segment contributes directed edges. OSM XML node references are authoritative; GeoJSON fallback nodes use coordinates rounded to 7 decimal places and a level heuristic. Exclude zero-length segments, several non-motorcar highways, explicit restricted access, unknown oneway values and conditional tags. Static access precedence is motorcar, motor_vehicle, vehicle, access. Explicit yes/no/reverse controls edge direction; roundabout and motorway imply forward oneway when no recognized explicit override exists. Parallel edges can remain; QA does not repair data.

Weak components ignore edge direction; a component outside the largest is a review candidate, not proof of geographic isolation. Shortest path uses Dijkstra with positive Haversine costs. A query snaps independently to the nearest eligible graph vertex inside a configurable radius. Distances exclude the origin/destination snap gap; report snap distances separately. Equal-coordinate but separate OSM nodes can make nearest-node selection ambiguous. Turn restrictions are not modeled; routes across them cannot be presented as legal travel routes.

## Output semantics
- Errors: structural/input problems and failed declared regression expectations. Warnings: candidate geometry/network/attribute issues and limitations.
- A severity is not a traffic safety assessment.
- Issue points are representative coordinates of the issue (some non-spatial errors have null geometry).
- Weak components depend on scope, profile and extract boundaries. Report both size and largest share instead of assigning an arbitrary quality score.
- The audit never changes the source, automatically fixes topology or writes to OSM.
- Benchmark includes audit only; no real-world performance guarantee.
