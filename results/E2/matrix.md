# E2 · Same work on six numerical implementations and five geometry routes

Each cell is the median of three measured runs in milliseconds. One initial round is retained separately. The five selected designs are identical to E1. Each cell builds and reopens 15 individual links. The placement and assembly timings are in [the combined study](summary.md).

Compare STEP paths with one another and STL paths with one another. Each implementation runs the numerical front end and passes dimensions into the same five adapters. This test makes no claim that any of these languages implements a complete CAD kernel.

## windows-2025

### From 1,000 candidates through 15 checked files

| Front end | OCCT STEP | CadQuery STEP | build123d STEP | Manifold STL | CGAL STL | E1 assembly replay¹ |
|---|---|---|---|---|---|---|
| Xel control | 572.67 | 742.83 | 679.86 | 389.06 | 471.94 | 679.15 |
| Python | 677.14 | 822.63 | 755.98 | 463.93 | 545.97 | 773.10 |
| NumPy | 338.72 | 504.02 | 437.23 | 150.70 | 224.80 | 452.98 |
| Go | 338.73 | 500.92 | 442.01 | 147.84 | 222.43 | 448.04 |
| Rust | 333.25 | 496.64 | 426.38 | 142.72 | 216.77 | 447.72 |
| Blood | 339.21 | 496.57 | 434.04 | 149.92 | 215.36 | 448.08 |

¹ The E1 replay writes five assembled layouts. Its different file count excludes it from direct comparisons with the 15-file cells.

### Geometry stages pooled across the six front ends

| Link samples | Build | Write | Reopen | Validate | Total | Max volume error (mm³) | Max chord sag (mm) |
|---|---|---|---|---|---|---|---|
| [OCCT](53181908123-1/matrix-windows-2025/occt-links.zip) | 93.32 | 43.50 | 117.95 | 69.08 | 323.60 | 8.19e-12 | 0 |
| [CadQuery](53181908123-1/matrix-windows-2025/cadquery-links.zip) | 249.88 | 48.55 | 119.65 | 69.33 | 487.19 | 8.19e-12 | 0 |
| [build123d](53181908123-1/matrix-windows-2025/build123d-links.zip) | 184.49 | 48.12 | 119.20 | 70.64 | 423.07 | 8.19e-12 | 0 |
| [Manifold](53181908123-1/matrix-windows-2025/manifold-links.zip) | 89.34 | 8.01 | 1.89 | 33.96 | 133.13 | 0.194 | 0.00133853 |
| [CGAL](53181908123-1/matrix-windows-2025/cgal-links.zip) | 163.68 | 8.25 | 1.89 | 34.44 | 207.88 | 0.194 | 0.00133853 |

### Equal resources, time and accuracy

The batch columns show numerical time in ms. The throughput test includes independent verification in sets of ten. A count of 1,000 means the catalogue ran out. The 0.01 mm test refines paths for 100 designs.

| Method | 10 | 100 | 1,000 | Checked in 50 ms | Admitted | Time to target (ms) | Error (mm) |
|---|---|---|---|---|---|---|---|
| Xel control | 2.67 | 27.18 | 250.49 | 180 | 3 | 94.37 | 0.002772 |
| Python | 3.36 | 32.55 | 324.14 | 130 | 1 | 63.86 | 0.002772 |
| NumPy | 0.27 | 0.73 | 9.95 | 1000 | 20 | 2.54 | 0.002772 |
| Go | 0.18 | 0.99 | 9.12 | 1000 | 20 | 2.60 | 0.002772 |
| Rust | 0.11 | 0.39 | 3.77 | 1000 | 20 | 1.41 | 0.002772 |
| Blood | 0.10 | 0.26 | 2.68 | 1000 | 20 | 1.19 | 0.002772 |

[Raw matrix](53181908123-1/matrix-windows-2025/matrix.json) · [Budget tests](53181908123-1/matrix-windows-2025/budgets.json) · [E1 replay](53181908123-1/matrix-windows-2025/e1-replay.json)

## ubuntu-24.04

### From 1,000 candidates through 15 checked files

| Front end | OCCT STEP | CadQuery STEP | build123d STEP | Manifold STL | CGAL STL | E1 assembly replay¹ |
|---|---|---|---|---|---|---|
| Xel control | 371.30 | 461.43 | 455.46 | 187.03 | 248.89 | 443.82 |
| Python | 510.06 | 595.06 | 596.52 | 326.93 | 389.05 | 584.38 |
| NumPy | 269.12 | 353.81 | 349.83 | 84.01 | 145.57 | 341.19 |
| Go | 261.73 | 346.81 | 344.76 | 79.24 | 140.94 | 333.86 |
| Rust | 260.48 | 345.25 | 343.47 | 76.74 | 139.29 | 333.12 |
| Blood | 260.78 | 348.24 | 340.96 | 76.22 | 137.69 | 333.24 |

¹ The E1 replay writes five assembled layouts. Its different file count excludes it from direct comparisons with the 15-file cells.

### Geometry stages pooled across the six front ends

| Link samples | Build | Write | Reopen | Validate | Total | Max volume error (mm³) | Max chord sag (mm) |
|---|---|---|---|---|---|---|---|
| [OCCT](53181908123-1/matrix-ubuntu-24.04/occt-links.zip) | 85.65 | 28.91 | 89.48 | 50.62 | 254.62 | 8.19e-12 | 0 |
| [CadQuery](53181908123-1/matrix-ubuntu-24.04/cadquery-links.zip) | 166.69 | 31.23 | 91.30 | 50.48 | 339.95 | 8.19e-12 | 0 |
| [build123d](53181908123-1/matrix-ubuntu-24.04/build123d-links.zip) | 165.74 | 31.42 | 89.32 | 50.62 | 337.51 | 8.19e-12 | 0 |
| [Manifold](53181908123-1/matrix-ubuntu-24.04/manifold-links.zip) | 40.95 | 3.40 | 0.83 | 26.45 | 71.61 | 0.194 | 0.00133853 |
| [CGAL](53181908123-1/matrix-ubuntu-24.04/cgal-links.zip) | 102.90 | 3.54 | 0.84 | 26.29 | 133.63 | 0.194 | 0.00133853 |

### Equal resources, time and accuracy

The batch columns show numerical time in ms. The throughput test includes independent verification in sets of ten. A count of 1,000 means the catalogue ran out. The 0.01 mm test refines paths for 100 designs.

| Method | 10 | 100 | 1,000 | Checked in 50 ms | Admitted | Time to target (ms) | Error (mm) |
|---|---|---|---|---|---|---|---|
| Xel control | 1.40 | 12.12 | 115.11 | 370 | 7 | 45.19 | 0.002772 |
| Python | 2.56 | 25.18 | 251.82 | 190 | 3 | 49.07 | 0.002772 |
| NumPy | 0.19 | 0.60 | 10.54 | 1000 | 20 | 1.80 | 0.002772 |
| Go | 0.10 | 0.47 | 4.36 | 1000 | 20 | 1.36 | 0.002772 |
| Rust | 0.07 | 0.23 | 2.18 | 1000 | 20 | 0.92 | 0.002772 |
| Blood | 0.07 | 0.17 | 1.54 | 1000 | 20 | 0.80 | 0.002772 |

[Raw matrix](53181908123-1/matrix-ubuntu-24.04/matrix.json) · [Budget tests](53181908123-1/matrix-ubuntu-24.04/budgets.json) · [E1 replay](53181908123-1/matrix-ubuntu-24.04/e1-replay.json)
