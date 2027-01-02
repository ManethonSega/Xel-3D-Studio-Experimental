# Deflection accuracy

The reference is displacement at the load point from a 3D continuum simulation. Higher resolution checks sensitivity to discretisation. Neither mesh is a physical test. Absolute percentage errors use the respective mesh displacement as the denominator. The 15 held-out sections were excluded from the coefficient fit. Each contributes separate vertical and lateral cases.

[Full prediction and mesh data](deflections.csv) · [All error metrics](metrics.csv)

## Mean absolute percentage error by section

The primary comparison uses the full-domain level 4 mesh. The separate level 8 check doubles resolution in each direction and exploits section symmetry. These rows show the same 30 predictions on both reference grids. Values are displayed once using the Linux NumPy records. Both systems and all six implementations are checked individually.

| Section | E4 vs 4 | E5 vs 4 | E4 vs 8 | E5 vs 8 |
|---|---|---|---|---|
| solid | 1.090% | 1.087% | 1.181% | 0.779% |
| I | 6.000% | 0.660% | 6.484% | 0.659% |
| box | 5.082% | 0.796% | 5.454% | 0.580% |
| twin cell | 3.490% | 0.705% | 3.875% | 0.539% |
| cross | 0.948% | 1.005% | 1.007% | 0.585% |

## Individual predictions

Deflections in mm. Positive error means overprediction. The two error columns use the level 4 reference.

| ID | Load | E4 | E5 | Level 4 | Level 8 | E4 error | E5 error |
|---|---|---|---|---|---|---|---|
| H00 | vertical | 0.62816 | 0.63195 | 0.61878 | 0.62149 | +1.52% | +2.13% |
| H00 | lateral | 0.09026 | 0.09216 | 0.09203 | 0.09235 | -1.92% | +0.14% |
| H01 | vertical | 0.19266 | 0.19615 | 0.19523 | 0.19590 | -1.31% | +0.47% |
| H01 | lateral | 0.20970 | 0.21144 | 0.20785 | 0.20868 | +0.89% | +1.73% |
| H02 | vertical | 0.17885 | 0.18174 | 0.18017 | 0.18080 | -0.73% | +0.87% |
| H02 | lateral | 0.10620 | 0.10764 | 0.10638 | 0.10677 | -0.17% | +1.18% |
| H03 | vertical | 0.39550 | 0.43019 | 0.42537 | 0.42771 | -7.02% | +1.13% |
| H03 | lateral | 0.11527 | 0.11749 | 0.11831 | 0.11893 | -2.57% | -0.70% |
| H04 | vertical | 0.24298 | 0.27507 | 0.27745 | 0.27856 | -12.43% | -0.86% |
| H04 | lateral | 1.10982 | 1.11979 | 1.11009 | 1.11666 | -0.02% | +0.87% |
| H05 | vertical | 0.23024 | 0.26403 | 0.26370 | 0.26490 | -12.69% | +0.12% |
| H05 | lateral | 0.34676 | 0.35215 | 0.35121 | 0.35322 | -1.27% | +0.27% |
| H06 | vertical | 0.49587 | 0.51825 | 0.51164 | 0.51371 | -3.08% | +1.29% |
| H06 | lateral | 0.13675 | 0.14286 | 0.14254 | 0.14308 | -4.06% | +0.23% |
| H07 | vertical | 0.22354 | 0.23892 | 0.24019 | 0.24113 | -6.93% | -0.53% |
| H07 | lateral | 0.24648 | 0.26526 | 0.26106 | 0.26218 | -5.58% | +1.61% |
| H08 | vertical | 0.19984 | 0.21247 | 0.21094 | 0.21175 | -5.26% | +0.72% |
| H08 | lateral | 0.08690 | 0.09237 | 0.09202 | 0.09236 | -5.56% | +0.39% |
| H09 | vertical | 0.28302 | 0.29128 | 0.28808 | 0.28914 | -1.76% | +1.11% |
| H09 | lateral | 0.07664 | 0.08103 | 0.08096 | 0.08126 | -5.34% | +0.09% |
| H10 | vertical | 0.30201 | 0.31200 | 0.31215 | 0.31347 | -3.25% | -0.05% |
| H10 | lateral | 0.39924 | 0.41974 | 0.41331 | 0.41535 | -3.40% | +1.56% |
| H11 | vertical | 0.16205 | 0.16759 | 0.16690 | 0.16748 | -2.91% | +0.41% |
| H11 | lateral | 0.10584 | 0.11170 | 0.11058 | 0.11102 | -4.29% | +1.02% |
| H12 | vertical | 0.90615 | 0.91263 | 0.89833 | 0.90407 | +0.87% | +1.59% |
| H12 | lateral | 0.18923 | 0.19201 | 0.19133 | 0.19224 | -1.10% | +0.35% |
| H13 | vertical | 0.34797 | 0.35333 | 0.35286 | 0.35447 | -1.39% | +0.13% |
| H13 | lateral | 0.67059 | 0.67386 | 0.65974 | 0.66485 | +1.64% | +2.14% |
| H14 | vertical | 0.40698 | 0.41229 | 0.40944 | 0.41148 | -0.60% | +0.70% |
| H14 | lateral | 0.27154 | 0.27434 | 0.27130 | 0.27279 | +0.09% | +1.12% |

## Interpretation

The largest level 4 to level 8 change was 0.767%. On the primary mesh the correction increased error for 9 of the 30 responses. On the finer comparison it increased error for 6. Retain a detailed solve for small margins. The calibration applies to this span, end condition and material model. It does not validate printed-part behaviour.

## Separate check on the original E4 arms

For each of the eight development arms, refit both coefficients on the other seven and predict both omitted directions. The choice of features used the E4 data, so this check is exploratory. The 15 new geometries above remain the primary test. [All 16 development responses](development.csv)

| Estimate on E4 designs | Mean error | Worst error |
|---|---|---|
| Original beam | 9.551% | 21.383% |
| One design left out | 0.295% | 0.939% |

