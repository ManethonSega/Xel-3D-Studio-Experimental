# E3 finalist catalogue

Each row identifies a design within seed 3101 and its brief. Five options appear for each selector. The same ID can appear in both. Each ZIP contains the STEP files, separate STL meshes, 3MF build plates and slicer summaries. The numbered folders follow the displayed order starting at zero.

Estimated print times and material use come from PrusaSlicer 2.8.1. Material-only cost assumes 1.24 g/cm³ and €20/kg. The strength model uses homogeneous solids. Slicing uses 15% infill. Slicer output cannot validate the predicted deflection, strength or liquid retention. The linkage consists of the three moving links and excludes the base and pins.

[All values for each platform as CSV](finalists.csv) · [Search quality](quality.md) · [Overview](summary.md)

## Fixed priorities

![Model comparisons](delivery.svg)

### Linkage · Fixed priorities

[Windows model ZIP](53214834626-1/delivery-windows-2025/motion-models.zip) · [Linux model ZIP](53214834626-1/delivery-ubuntu-24.04/motion-models.zip)

[Windows edited STEP set](53214834626-1/delivery-windows-2025/motion-edit.zip) · [Linux edited STEP set](53214834626-1/delivery-ubuntu-24.04/motion-edit.zip)

| ID | Priority | Solid cm³ | Crank deflection (mm) | Gap (mm) | Travel (mm) | Win print | Linux print | Win g | Win cost |
|---|---|---|---|---|---|---|---|---|---|
| 1878 | least material | 3.70 | 0.1630 | 22.60 | 20.45 | 0h 24m 49s | 0h 24m 49s | 3.48 | €0.070 |
| 3417 | stiff crank | 11.09 | 0.0249 | 21.80 | 19.93 | 0h 49m 43s | 0h 49m 43s | 8.00 | €0.160 |
| 3815 | more clearance | 5.46 | 0.0900 | 25.00 | 25.14 | 0h 32m 09s | 0h 32m 10s | 4.82 | €0.096 |
| 3295 | more travel | 5.57 | 0.0939 | 25.00 | 25.34 | 0h 32m 18s | 0h 32m 19s | 4.87 | €0.097 |
| 2510 | balanced | 5.16 | 0.1030 | 25.00 | 25.34 | 0h 31m 04s | 0h 31m 03s | 4.62 | €0.092 |

The CSV includes grams, material price, layers and support volume for both platforms. Priorities are weighted preferences. A priority label does not guarantee the best individual value.

### Arm · Fixed priorities

[Windows model ZIP](53214834626-1/delivery-windows-2025/arm-models.zip) · [Linux model ZIP](53214834626-1/delivery-ubuntu-24.04/arm-models.zip)

[Windows edited STEP set](53214834626-1/delivery-windows-2025/arm-edit.zip) · [Linux edited STEP set](53214834626-1/delivery-ubuntu-24.04/arm-edit.zip)

| ID | Priority | Solid cm³ | Vertical (mm) | Lateral (mm) | Peak strain (%) | Win print | Linux print | Win g | Win cost |
|---|---|---|---|---|---|---|---|---|---|
| 3197 | least material | 4.70 | 0.5266 | 0.4578 | 0.1749 | 0h 52m 00s | 0h 52m 00s | 5.65 | €0.113 |
| 3084 | vertical stiffness | 15.26 | 0.0842 | 0.0998 | 0.0456 | 1h 46m 32s | 1h 46m 32s | 19.78 | €0.396 |
| 1232 | lateral stiffness | 15.05 | 0.0934 | 0.0467 | 0.0427 | 1h 20m 09s | 1h 20m 09s | 18.38 | €0.368 |
| 1670 | lower strain | 19.25 | 0.0783 | 0.0392 | 0.0358 | 1h 35m 44s | 1h 35m 44s | 20.82 | €0.416 |
| 1493 | balanced | 7.99 | 0.1581 | 0.0791 | 0.0722 | 0h 48m 32s | 0h 48m 32s | 9.55 | €0.191 |

The CSV includes grams, material price, layers and support volume for both platforms. Priorities are weighted preferences. A priority label does not guarantee the best individual value.

### Vessel · Fixed priorities

[Windows model ZIP](53214834626-1/delivery-windows-2025/vessel-models.zip) · [Linux model ZIP](53214834626-1/delivery-ubuntu-24.04/vessel-models.zip)

[Windows edited STEP set](53214834626-1/delivery-windows-2025/vessel-edit.zip) · [Linux edited STEP set](53214834626-1/delivery-ubuntu-24.04/vessel-edit.zip)

| ID | Priority | Solid cm³ | Height (mm) | Diameter (mm) | Foot radius (mm) | Win print | Linux print | Win g | Win cost |
|---|---|---|---|---|---|---|---|---|---|
| 2871 | least material | 15.60 | 54.60 | 59.60 | 15.50 | 1h 14m 28s | 1h 14m 28s | 18.21 | €0.364 |
| 3895 | shorter | 18.70 | 44.20 | 59.60 | 29.00 | 1h 33m 41s | 1h 33m 41s | 20.06 | €0.401 |
| 952 | narrower | 21.43 | 90.80 | 40.20 | 20.10 | 1h 42m 52s | 1h 48m 41s | 24.74 | €0.495 |
| 3869 | wider foot | 19.06 | 44.40 | 59.60 | 29.80 | 1h 32m 05s | 1h 35m 13s | 20.32 | €0.406 |
| 3213 | balanced | 19.06 | 44.20 | 59.60 | 29.80 | 1h 32m 01s | 1h 32m 01s | 20.32 | €0.406 |

The CSV includes grams, material price, layers and support volume for both platforms. Priorities are weighted preferences. A priority label does not guarantee the best individual value.

## Mixed priorities

![Model comparisons](cover.svg)

### Linkage · Mixed priorities

[Windows model ZIP](53214834585-1/cover-windows-2025/motion-models.zip) · [Linux model ZIP](53214834585-1/cover-ubuntu-24.04/motion-models.zip)

| ID | Priority | Solid cm³ | Crank deflection (mm) | Gap (mm) | Travel (mm) | Win print | Linux print | Win g | Win cost |
|---|---|---|---|---|---|---|---|---|---|
| 2510 | balanced | 5.16 | 0.1030 | 25.00 | 25.34 | 0h 31m 04s | 0h 31m 03s | 4.62 | €0.092 |
| 2776 | option 2 | 7.98 | 0.0492 | 25.00 | 25.15 | 0h 41m 28s | 0h 41m 29s | 6.49 | €0.130 |
| 3681 | option 3 | 3.92 | 0.1879 | 24.60 | 24.27 | 0h 26m 04s | 0h 26m 02s | 3.69 | €0.074 |
| 2003 | option 4 | 6.24 | 0.0422 | 21.60 | 19.00 | 0h 35m 29s | 0h 35m 28s | 5.37 | €0.107 |
| 1237 | option 5 | 14.65 | 0.0279 | 25.00 | 25.34 | 1h 01m 08s | 1h 01m 11s | 9.99 | €0.200 |

The CSV includes grams, material price, layers and support volume for both platforms. Priorities are weighted preferences. A priority label does not guarantee the best individual value.

### Arm · Mixed priorities

[Windows model ZIP](53214834585-1/cover-windows-2025/arm-models.zip) · [Linux model ZIP](53214834585-1/cover-ubuntu-24.04/arm-models.zip)

| ID | Priority | Solid cm³ | Vertical (mm) | Lateral (mm) | Peak strain (%) | Win print | Linux print | Win g | Win cost |
|---|---|---|---|---|---|---|---|---|---|
| 1493 | balanced | 7.99 | 0.1581 | 0.0791 | 0.0722 | 0h 48m 32s | 0h 48m 32s | 9.55 | €0.191 |
| 1670 | option 2 | 19.25 | 0.0783 | 0.0392 | 0.0358 | 1h 35m 44s | 1h 35m 44s | 20.82 | €0.416 |
| 1194 | option 3 | 6.11 | 0.1766 | 0.2678 | 0.1224 | 1h 08m 06s | 1h 08m 06s | 7.32 | €0.146 |
| 1204 | option 4 | 38.72 | 0.0585 | 0.0293 | 0.0267 | 1h 05m 04s | 1h 05m 04s | 17.05 | €0.341 |
| 1146 | option 5 | 11.64 | 0.1146 | 0.0573 | 0.0523 | 1h 11m 14s | 1h 11m 14s | 14.03 | €0.281 |

The CSV includes grams, material price, layers and support volume for both platforms. Priorities are weighted preferences. A priority label does not guarantee the best individual value.

### Vessel · Mixed priorities

[Windows model ZIP](53214834585-1/cover-windows-2025/vessel-models.zip) · [Linux model ZIP](53214834585-1/cover-ubuntu-24.04/vessel-models.zip)

| ID | Priority | Solid cm³ | Height (mm) | Diameter (mm) | Foot radius (mm) | Win print | Linux print | Win g | Win cost |
|---|---|---|---|---|---|---|---|---|---|
| 3213 | balanced | 19.06 | 44.20 | 59.60 | 29.80 | 1h 32m 01s | 1h 32m 01s | 20.32 | €0.406 |
| 952 | option 2 | 21.43 | 90.80 | 40.20 | 20.10 | 1h 42m 52s | 1h 48m 41s | 24.74 | €0.495 |
| 2783 | option 3 | 16.18 | 51.20 | 56.20 | 19.20 | 1h 21m 29s | 1h 17m 28s | 18.52 | €0.370 |
| 2852 | option 4 | 19.31 | 63.60 | 47.40 | 23.50 | 1h 36m 52s | 1h 36m 52s | 21.72 | €0.434 |
| 3833 | option 5 | 16.36 | 47.00 | 59.60 | 21.80 | 1h 22m 18s | 1h 18m 29s | 18.39 | €0.368 |

The CSV includes grams, material price, layers and support volume for both platforms. Priorities are weighted preferences. A priority label does not guarantee the best individual value.

## If print time or filament is decisive

Only the finalists were sliced. These minima apply to five options at a time. They can differ from the lowest CAD volume and the most balanced design.

| Selector | Brief | OS | Fastest ID | Time | Lightest ID | Grams |
|---|---|---|---|---|---|---|
| Fixed priorities | Linkage | Windows | 1878 | 0h 24m 49s | 1878 | 3.48 |
| Fixed priorities | Linkage | Linux | 1878 | 0h 24m 49s | 1878 | 3.48 |
| Fixed priorities | Arm | Windows | 1493 | 0h 48m 32s | 3197 | 5.65 |
| Fixed priorities | Arm | Linux | 1493 | 0h 48m 32s | 3197 | 5.65 |
| Fixed priorities | Vessel | Windows | 2871 | 1h 14m 28s | 2871 | 18.21 |
| Fixed priorities | Vessel | Linux | 2871 | 1h 14m 28s | 2871 | 18.21 |
| Mixed priorities | Linkage | Windows | 3681 | 0h 26m 04s | 3681 | 3.69 |
| Mixed priorities | Linkage | Linux | 3681 | 0h 26m 02s | 3681 | 3.69 |
| Mixed priorities | Arm | Windows | 1493 | 0h 48m 32s | 1194 | 7.32 |
| Mixed priorities | Arm | Linux | 1493 | 0h 48m 32s | 1194 | 7.32 |
| Mixed priorities | Vessel | Windows | 2783 | 1h 21m 29s | 3833 | 18.39 |
| Mixed priorities | Vessel | Linux | 2783 | 1h 17m 28s | 3833 | 18.39 |

CSV dimensions are in mm. Linkage order is ground, crank, connecting rod, follower, width and thickness. Arms give section, width, height and wall parameter when applicable. Vessels give the four free inner radii followed implicitly by the 16 mm rim radius. The three metric columns follow each brief’s table from left to right.
