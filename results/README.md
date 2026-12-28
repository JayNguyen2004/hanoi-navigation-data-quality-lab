# v3 recorded local execution (28 December 2026)

- [Main experiments](v3/summary.json): 480 paired algorithm comparisons.
- [Cross-ward experiments](v3/multiward/summary.json): 150 additional paired comparisons.
- [Automated tests](v3/unit-tests.log): 83 passed.
- [Verification](v3/verification.log): integrity and result consistency checks.
- [Offline dashboard](v3/dashboard.html) · [JS mock test](v3/dashboard-mock-test.log) · [browser test limitation](v3/dashboard-test.log).
- [Native QGIS project](v3/review.qgz) · [QGIS reopen validation](v3/qgis-reopen.log) · [native QGIS capture](../docs/media/v3-native-review.png) · [benchmark figure](../docs/media/v3-routing-benchmark.png).
- Full methods, interpretation and limits: [v3 README](../README.md).

---

# Recorded local execution evidence

**Date:** 28 December 2026 (ICT). **Environment:** Python 3.12.16, Linux x86_64; optional native GIS viewer uses QGIS 3.40.6-Bratislava. Synthetic fixture and benchmark evidence is separate from the real OSM Hai Ba Trung ward experiment.

| Verification | Observed result |
| --- | ---: |
| Unit and integration tests | 37/37 passed |
| Connected + urban route regression cases | 10/10 passed (4 + 6) |
| Larger urban case | 511 input, 509 valid road parts, 45.10 km |
| Urban audit issue records | 2 errors + 32 candidate warnings |
| Synthetic scale benchmark | 50,000 features, median 3.380281 s (3 repetitions) |
| Native QGIS review | 4 real offscreen window captures; 3 saved QGZ projects verified to open with valid layers |
| HTML dashboard smoke test | Passed on mock DOM/canvas; live browser render not verified |

See the [detailed evidence gallery](../docs/RESULTS.md), [verification summary](validation-summary.json) and [evidence checker log](logs/evidence-validation.txt).

## Real OSM ward results

[Case study](../docs/HAI_BA_TRUNG_CASE_STUDY.md) · [Input source](../data/hai-ba-trung/README.md) · [Report](hai-ba-trung/report.json) · [Issue CSV](hai-ba-trung/issues.csv) · [Route summary](hai-ba-trung/route_summary.csv) · [QGZ](hai-ba-trung/review.qgz) · [HTML](hai-ba-trung/dashboard.html). Data © OpenStreetMap contributors, ODbL 1.0.

## Synthetic dataset reports

| Fixture | Reports and spatial exports | Visual review |
| --- | --- | --- |
| Connected | [Report](clean/report.json) · [network](clean/network.geojson) · [issues](clean/issues.geojson) · [routes](clean/routes.geojson) | [QGZ](clean/review.qgz) · [HTML](clean/dashboard.html) · [capture](../docs/media/clean-qgis-review.png) |
| Defect | [Report](defects/report.json) · [CSV](defects/issues.csv) · [network](defects/network.geojson) · [issues](defects/issues.geojson) | [QGZ](defects/review.qgz) · [HTML](defects/dashboard.html) · [capture](../docs/media/defect-qgis-review.png) |
| Urban | [Report](urban/report.json) · [issue CSV](urban/issues.csv) · [grouped issues](urban/issue_summary.csv) · [network](urban/network.geojson) · [issues](urban/issues.geojson) · [route summary](urban/route_summary.csv) · [routes](urban/routes.geojson) | [QGZ](urban/review.qgz) · [HTML](urban/dashboard.html) · [overview capture](../docs/media/urban-qgis-review.png) · [selected route capture](../docs/media/urban-route-qgis.png) |

Open QGZ projects in QGIS with the folder structure preserved. Download HTML files and open locally; GitHub may display the source instead of rendering them.

## Reproducibility

```bash
python -m unittest discover -s tests -v
python -m route_lab examples/synthetic_clean.geojson --routes examples/route_cases.json --out-dir results/clean --source synthetic_test_only --license-info "Fictional geometry, not OSM"
python -m route_lab examples/synthetic_issues.geojson --boundary examples/synthetic_boundary.geojson --out-dir results/defects --source synthetic_test_only --license-info "Fictional geometry, not OSM"
python tools/generate_urban_fixture.py
python -m route_lab examples/urban_fixture.geojson --boundary examples/urban_boundary.geojson --routes examples/urban_route_cases.json --out-dir results/urban --source synthetic_urban_test_only --license-info "Fictional generated urban road network, not OpenStreetMap"
node tests/dashboard_smoke.cjs results/defects/dashboard.html
python benchmarks/repeated_benchmark.py --sizes 100 1000 5000 10000 50000 --repeats 3 --out-dir results/benchmark
python tools/verify_evidence.py
```

Defect and urban audits intentionally exit 1 after writing output because they contain invalid geometry. The clean command exits 0. The verifier checks source hashes, counts and expected cases. Capture a fresh unittest log before running the verifier on a new execution. Benchmark values vary across runs. Node.js is optional. QGIS Python and matplotlib are only optional for visual review and chart regeneration. [Native QGIS capture commands](../docs/RESULTS.md#6-reproduce-the-urban-run-and-gis-captures).

## Raw logs and performance

- [Unit test log](logs/unit-tests.txt) · [clean audit log](logs/clean-run.txt) · [defect audit log](logs/defects-run.txt) · [urban audit log](logs/urban-run.txt)
- [QGIS urban log](logs/qgis-urban.txt) · [route capture log](logs/qgis-route.txt) · [defect capture log](logs/qgis-defects.txt) · [clean capture log](logs/qgis-clean.txt)
- [Dashboard mock-DOM smoke test](logs/dashboard-smoke.txt)
- [Benchmark JSON containing individual runs](benchmark/benchmark.json) · [benchmark CSV](benchmark/benchmark.csv) · [benchmark log](logs/benchmark-run.txt)

The browser environment denied local HTML navigation, so the documented images are actual native QGIS output captures, not screenshots of the HTML dashboard. No production-route outcomes, official tolerance validation or hosted GitHub Actions execution is claimed.
