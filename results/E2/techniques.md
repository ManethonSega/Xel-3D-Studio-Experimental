# E2 · Optimisation experiments

Times include the checks in each experiment. A negative saving means a slowdown. The paired trials alternate order. Each number is the median of three measured runs after one warm-up. Test 01 measures the overhead of the profiler itself. Test 13 compares five routes in a separate table. Test 15 combines compatible changes in an end-to-end job.

## Smaller workload

| Experiment | Win base ms | Win trial ms | Win saved | Linux base ms | Linux trial ms | Linux saved |
|---|---|---|---|---|---|---|
| 01 CAD profiling overhead and stage breakdown (2 links) | 54.50 | 62.62 | -14.9% | 70.93 | 83.87 | -18.3% |
| 02 Dimension-keyed geometry cache (9 requests) | 141.41 | 91.95 | 35.0% | 201.37 | 131.20 | 34.8% |
| 03 Dependent plate and pin rebuild (12 parts) | 61.09 | 30.70 | 49.7% | 85.20 | 50.63 | 40.6% |
| 04 Parallel CAD creation (6 links) | 100.43 | 79.74 | 20.6% | 131.72 | 110.74 | 15.9% |
| 05 Single Boolean cut with multiple tools (4 bores) | 17.03 | 10.31 | 39.4% | 28.38 | 18.88 | 33.5% |
| 06 One fillet operation for all vertical edges (6 edges) | 49.24 | 27.74 | 43.7% | 60.77 | 40.26 | 33.8% |
| 07 Reuse a sketch during thickness edits (5 depths) | 52.47 | 19.90 | 62.1% | 71.42 | 32.12 | 55.0% |
| 08 Shared STEP representations and reimport (6 parts) | 55.97 | 26.37 | 52.9% | 94.68 | 51.31 | 45.8% |
| 09 Share a checked mesh index between STL and 3MF (2 pairs) | 21.43 | 17.37 | 18.9% | 24.93 | 19.76 | 20.7% |
| 10 Adaptive preview with independent full-resolution export (15 mm radius) | 58.84 | 36.21 | 38.5% | 67.41 | 39.56 | 41.3% |
| 11 Located assembly instances (15 parts) | 130.40 | 36.42 | 72.1% | 169.71 | 73.93 | 56.4% |
| 12 Stream placed STL instances instead of retaining the batch (30 meshes) | 2164.39 | 2134.37 | 1.4% | 2240.24 | 2243.94 | -0.2% |
| 14 Parallel STEP validation (6 files) | 60.11 | 50.33 | 16.3% | 89.46 | 75.45 | 15.7% |


## Larger workload

| Experiment | Win base ms | Win trial ms | Win saved | Linux base ms | Linux trial ms | Linux saved |
|---|---|---|---|---|---|---|
| 01 CAD profiling overhead and stage breakdown (6 links) | 151.04 | 180.16 | -19.3% | 205.96 | 236.65 | -14.9% |
| 02 Dimension-keyed geometry cache (24 requests) | 376.47 | 136.75 | 63.7% | 518.65 | 204.59 | 60.6% |
| 03 Dependent plate and pin rebuild (150 parts) | 768.33 | 313.01 | 59.3% | 1073.58 | 554.49 | 48.4% |
| 04 Parallel CAD creation (24 links) | 391.22 | 308.83 | 21.1% | 535.02 | 450.25 | 15.8% |
| 05 Single Boolean cut with multiple tools (16 bores) | 77.22 | 27.74 | 64.1% | 140.47 | 58.39 | 58.4% |
| 06 One fillet operation for all vertical edges (16 edges) | 161.99 | 61.29 | 62.2% | 203.87 | 92.68 | 54.5% |
| 07 Reuse a sketch during thickness edits (18 depths) | 188.91 | 72.60 | 61.6% | 258.58 | 122.70 | 52.5% |
| 08 Shared STEP representations and reimport (24 parts) | 230.13 | 74.96 | 67.4% | 369.15 | 165.55 | 55.2% |
| 09 Share a checked mesh index between STL and 3MF (10 pairs) | 100.76 | 82.09 | 18.5% | 123.25 | 96.58 | 21.6% |
| 10 Adaptive preview with independent full-resolution export (40 mm radius) | 59.20 | 36.38 | 38.5% | 67.49 | 39.79 | 41.0% |
| 11 Located assembly instances (150 parts) | 1230.54 | 325.20 | 73.6% | 1695.69 | 681.96 | 59.8% |
| 12 Stream placed STL instances instead of retaining the batch (150 meshes) | 2327.04 | 2296.14 | 1.3% | 2391.46 | 2334.85 | 2.4% |
| 14 Parallel STEP validation (24 files) | 240.80 | 203.12 | 15.7% | 354.75 | 297.33 | 16.2% |

## Separate build, preview and memory measurements

The edit touches one plate and its pin. All 150 components are verified in both arms. The preview changes tessellation during interaction. Its exported mesh matches the full-resolution control byte for byte. Test 10 times mesh creation, excluding display and input latency.

| Larger workload | Win base ms | Win trial ms | Win saved | Linux base ms | Linux trial ms | Linux saved |
|---|---|---|---|---|---|---|
| 03 Rebuild only | 461.61 | 6.81 | 98.5% | 526.73 | 7.63 | 98.6% |
| 08 STEP writer | 46.26 | 4.31 | 90.7% | 51.77 | 4.43 | 91.4% |
| 08 STEP reader | 121.31 | 7.52 | 93.8% | 163.78 | 10.05 | 93.9% |
| 10 Preview mesh only | 28.01 | 5.56 | 80.2% | 31.83 | 4.35 | 86.3% |
| 12 Mesh processing only | 79.39 | 68.79 | 13.3% | 119.77 | 100.64 | 16.0% |


| 150 meshes | Win base MiB | Win trial MiB | Win saved | Linux base MiB | Linux trial MiB | Linux saved |
|---|---|---|---|---|---|---|
| 12 Peak sampled RSS | 387.00 | 343.87 | 11.1% | 567.43 | 525.04 | 7.5% |
| 12 Increase above ready state | 43.43 | 0.54 | 98.8% | 43.10 | 0.45 | 99.0% |

Memory is sampled after each binary STL is prepared in an isolated worker. The process already holds the interpreter, CAD libraries and master mesh before the incremental measurement starts. Sub-sample peaks may be missed. The total time for 12 includes worker startup.

## 13 · Alternative geometry paths

One two-bore link per run. Segment counts apply to the mesh routes. The STEP routes keep analytic circles.

| System | Mesh resolution | OCCT STEP | CadQuery STEP | build123d STEP | Manifold STL | CGAL STL |
|---|---|---|---|---|---|---|
| windows-2025 | 64 segments | 17.36 | 25.86 | 22.18 | 5.54 | 8.01 |
| windows-2025 | 128 segments | 18.08 | 26.45 | 21.82 | 10.23 | 14.16 |
| ubuntu-24.04 | 64 segments | 28.38 | 35.89 | 34.19 | 5.98 | 9.94 |
| ubuntu-24.04 | 128 segments | 28.36 | 36.81 | 34.48 | 11.18 | 18.98 |

## 15 · Combined workflow

All six implementations perform numerical screening, selection and CAD verification. The results below use the same NumPy front end for both arms. See [all six comparisons and the two serial controls](summary.md).

| Five layouts | Win base ms | Win trial ms | Win saved | Linux base ms | Linux trial ms | Linux saved |
|---|---|---|---|---|---|---|
| New | 408.68 | 263.26 | 35.6% | 541.97 | 350.07 | 35.4% |
| Repeat | 396.20 | 148.65 | 62.5% | 538.23 | 246.20 | 54.3% |
| Edit | 394.07 | 182.31 | 53.7% | 537.52 | 258.97 | 51.8% |

[windows-2025 paired data](53182053327-1/techniques-windows-2025/techniques.json) · [Profile](53182053327-1/techniques-windows-2025/profile-1.txt) · [STL](53182053327-1/techniques-windows-2025/link.stl) · [3MF](53182053327-1/techniques-windows-2025/link.3mf)

[ubuntu-24.04 paired data](53182053327-1/techniques-ubuntu-24.04/techniques.json) · [Profile](53182053327-1/techniques-ubuntu-24.04/profile-1.txt) · [STL](53182053327-1/techniques-ubuntu-24.04/link.stl) · [3MF](53182053327-1/techniques-ubuntu-24.04/link.3mf)

