# E3 timings

The first table in each section uses a single brief and seed 3101, with one warm-up and three measured trials. New delivery is search, independent finalist checks and creation, export and reimport of five STEP results on two warm workers. Each edit changes one design. Repeats and edits reuse the existing shortlist without rerunning the optimiser. The full-catalogue audit and common slicing pass are outside these times.

The other tables compare the numerical evaluations with whole searches over three different seeds. Language changes affect the numerical kernels. Generation, feasibility checks, ranking and CAD use common code. All elapsed times are milliseconds. Small differences between three samples on shared runners are inconclusive.

## Windows

### Time for the same five verified STEP results per brief

| Method | Linkage | Arm | Vessel | All three | Range of totals |
|---|---|---|---|---|---|
| Xel control | 855.12 | 520.12 | 227.48 | 1592.21 | 1590.88 to 1615.47 |
| Python | 1348.74 | 173.71 | 182.05 | 1706.44 | 1702.24 to 1710.97 |
| NumPy | 316.36 | 167.90 | 127.58 | 609.58 | 609.44 to 831.14 |
| Go | 288.74 | 171.93 | 128.42 | 596.82 | 584.60 to 597.24 |
| Rust | 268.14 | 168.25 | 127.19 | 563.89 | 557.81 to 569.69 |
| Blood | 265.40 | 169.66 | 128.32 | 563.38 | 558.59 to 572.15 |

All three is the median of each round’s summed times. No requests ran concurrently with one another. The first five-file request used already-started workers.

### Reissue and edit on warm workers

| Method | Linkage repeat | Linkage edit | Arm repeat | Arm edit | Vessel repeat | Vessel edit |
|---|---|---|---|---|---|---|
| Xel control | 130.83 | 144.09 | 57.24 | 63.36 | 58.59 | 61.87 |
| Python | 131.35 | 146.06 | 56.24 | 62.80 | 57.42 | 61.46 |
| NumPy | 130.51 | 145.24 | 55.48 | 61.58 | 57.27 | 71.01 |
| Go | 128.69 | 144.23 | 58.11 | 62.27 | 57.31 | 61.84 |
| Rust | 130.42 | 145.49 | 56.27 | 62.64 | 56.45 | 62.03 |
| Blood | 130.15 | 144.15 | 56.93 | 62.45 | 56.71 | 62.87 |

### Adaptive search in isolation

| Method | Linkage numerical | Linkage search | Arm numerical | Arm search | Vessel numerical | Vessel search |
|---|---|---|---|---|---|---|
| Xel control | 1019.89 | 1047.33 | 683.15 | 793.66 | 151.21 | 189.44 |
| Python | 1367.52 | 1396.78 | 7.67 | 101.90 | 50.15 | 84.12 |
| NumPy | 60.78 | 90.17 | 2.13 | 102.26 | 4.75 | 38.97 |
| Go | 39.80 | 68.77 | 2.27 | 96.35 | 3.52 | 40.21 |
| Rust | 17.02 | 46.30 | 1.94 | 91.66 | 3.23 | 37.48 |
| Blood | 12.48 | 42.56 | 1.82 | 91.36 | 2.97 | 37.78 |

### Equal number of candidates, different search strategies

| Method | Linkage random | Linkage adaptive | Arm random | Arm adaptive | Vessel random | Vessel adaptive |
|---|---|---|---|---|---|---|
| Xel control | 1036.03 | 1047.33 | 733.34 | 793.66 | 166.37 | 189.44 |
| Python | 1378.84 | 1396.78 | 48.62 | 101.90 | 75.02 | 84.12 |
| NumPy | 72.72 | 90.17 | 42.64 | 102.26 | 29.34 | 38.97 |
| Go | 49.41 | 68.77 | 45.87 | 96.35 | 29.62 | 40.21 |
| Rust | 26.02 | 46.30 | 42.99 | 91.66 | 27.16 | 37.48 |
| Blood | 21.38 | 42.56 | 43.92 | 91.36 | 27.33 | 37.78 |

Faster evaluation can leave ranking as the main expense. A method that keeps more feasible solutions may spend more time comparing them. Equal evaluation budgets do not imply equal time budgets.

[Search data](53214054485-1/compare-windows-2025/compare.json) · [Timing data](53214834626-1/delivery-windows-2025/delivery.json) · [Pool startup and 15 warm-up builds](53214834626-1/delivery-windows-2025/startup.json) · [Rejected stale models](53214834626-1/delivery-windows-2025/rejected.json)

## Linux

### Time for the same five verified STEP results per brief

| Method | Linkage | Arm | Vessel | All three | Range of totals |
|---|---|---|---|---|---|
| Xel control | 646.07 | 391.37 | 153.18 | 1190.90 | 1190.75 to 1194.43 |
| Python | 1215.08 | 112.05 | 108.53 | 1434.66 | 1432.18 to 1440.31 |
| NumPy | 225.32 | 108.30 | 77.60 | 410.74 | 409.21 to 412.48 |
| Go | 187.86 | 107.37 | 77.18 | 372.41 | 371.67 to 372.65 |
| Rust | 178.84 | 107.29 | 76.39 | 362.38 | 362.19 to 366.39 |
| Blood | 176.84 | 108.18 | 76.62 | 360.89 | 360.33 to 362.95 |

All three is the median of each round’s summed times. No requests ran concurrently with one another. The first five-file request used already-started workers.

### Reissue and edit on warm workers

| Method | Linkage repeat | Linkage edit | Arm repeat | Arm edit | Vessel repeat | Vessel edit |
|---|---|---|---|---|---|---|
| Xel control | 97.05 | 96.64 | 31.96 | 31.61 | 31.78 | 31.60 |
| Python | 96.83 | 96.53 | 31.88 | 31.68 | 31.71 | 31.94 |
| NumPy | 96.91 | 96.70 | 31.60 | 31.55 | 31.90 | 31.57 |
| Go | 96.66 | 96.67 | 31.68 | 31.37 | 31.61 | 31.70 |
| Rust | 96.36 | 96.74 | 31.71 | 31.57 | 31.61 | 31.73 |
| Blood | 96.82 | 96.35 | 31.39 | 31.41 | 31.67 | 31.59 |

### Adaptive search in isolation

| Method | Linkage numerical | Linkage search | Arm numerical | Arm search | Vessel numerical | Vessel search |
|---|---|---|---|---|---|---|
| Xel control | 981.73 | 1003.38 | 655.25 | 717.63 | 134.95 | 160.73 |
| Python | 1625.07 | 1648.33 | 7.85 | 68.42 | 53.18 | 78.01 |
| NumPy | 74.97 | 97.89 | 1.84 | 61.67 | 4.44 | 29.76 |
| Go | 35.61 | 57.88 | 2.10 | 64.53 | 3.11 | 29.28 |
| Rust | 13.46 | 35.44 | 1.84 | 62.39 | 2.70 | 27.81 |
| Blood | 8.96 | 31.05 | 2.00 | 62.73 | 2.53 | 27.80 |

### Equal number of candidates, different search strategies

| Method | Linkage random | Linkage adaptive | Arm random | Arm adaptive | Vessel random | Vessel adaptive |
|---|---|---|---|---|---|---|
| Xel control | 983.14 | 1003.38 | 686.35 | 717.63 | 153.60 | 160.73 |
| Python | 1631.28 | 1648.33 | 37.86 | 68.42 | 71.61 | 78.01 |
| NumPy | 84.45 | 97.89 | 31.94 | 61.67 | 23.25 | 29.76 |
| Go | 43.89 | 57.88 | 33.13 | 64.53 | 22.82 | 29.28 |
| Rust | 22.71 | 35.44 | 32.23 | 62.39 | 21.67 | 27.81 |
| Blood | 17.54 | 31.05 | 31.67 | 62.73 | 21.43 | 27.80 |

Faster evaluation can leave ranking as the main expense. A method that keeps more feasible solutions may spend more time comparing them. Equal evaluation budgets do not imply equal time budgets.

[Search data](53214054485-1/compare-ubuntu-24.04/compare.json) · [Timing data](53214834626-1/delivery-ubuntu-24.04/delivery.json) · [Pool startup and 15 warm-up builds](53214834626-1/delivery-ubuntu-24.04/startup.json) · [Rejected stale models](53214834626-1/delivery-ubuntu-24.04/rejected.json)
