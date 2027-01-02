# Model accuracy and limits

## Arm deflection

Deflection in mm at the load point. Each row represents a separate load direction. Signed bias is (beam / fine mesh minus 1) × 100. A negative value means that the fast calculation predicts less motion. The change between meshes is relative to the fine result.

The largest absolute difference from the fine mesh was 21.38%. The largest change from the middle mesh to the fine mesh was 1.66%. The mesh study is a numerical comparison, with no bound on error against an actual print. The table uses Linux, with Windows agreement checked at each resolution.

| ID | Load | Beam | Coarse | Middle | Fine | Last change | Beam bias |
|---|---|---|---|---|---|---|---|
| 3197 | vertical | 0.52661 | 0.57680 | 0.59209 | 0.59848 | 1.07% | -12.01% |
| 3197 | lateral | 0.45779 | 0.44025 | 0.45869 | 0.46620 | 1.61% | -1.80% |
| 3084 | vertical | 0.08416 | 0.09762 | 0.10058 | 0.10178 | 1.18% | -17.32% |
| 3084 | lateral | 0.09983 | 0.09715 | 0.10119 | 0.10275 | 1.52% | -2.85% |
| 1232 | vertical | 0.09342 | 0.10066 | 0.10358 | 0.10473 | 1.10% | -10.80% |
| 1232 | lateral | 0.04671 | 0.05033 | 0.05179 | 0.05236 | 1.10% | -10.80% |
| 1670 | vertical | 0.07832 | 0.08325 | 0.08559 | 0.08650 | 1.05% | -9.46% |
| 1670 | lateral | 0.03916 | 0.04162 | 0.04280 | 0.04325 | 1.05% | -9.46% |
| 1493 | vertical | 0.15815 | 0.17549 | 0.17988 | 0.18171 | 1.01% | -12.96% |
| 1493 | lateral | 0.07907 | 0.08775 | 0.08994 | 0.09085 | 1.01% | -12.96% |
| 1194 | vertical | 0.17655 | 0.21639 | 0.22216 | 0.22457 | 1.07% | -21.38% |
| 1194 | lateral | 0.26785 | 0.26056 | 0.27174 | 0.27632 | 1.66% | -3.07% |
| 1204 | vertical | 0.05852 | 0.05708 | 0.05909 | 0.05974 | 1.09% | -2.05% |
| 1204 | lateral | 0.02926 | 0.02854 | 0.02955 | 0.02987 | 1.09% | -2.05% |
| 1146 | vertical | 0.11458 | 0.12569 | 0.12881 | 0.13009 | 0.98% | -11.92% |
| 1146 | lateral | 0.05729 | 0.06285 | 0.06441 | 0.06504 | 0.98% | -11.92% |

## Motion resolution

Across the 585 cases, the largest difference in sampled minimum gap between any of 65, 257 and 1,025 poses and the 4,097-pose check was 3.55e-15 mm. These checks cover joint-to-bar distances over the specified angle interval. They do not prove continuous collision freedom.

## External beam data

[Data source and scope](../../../../e4/source.md) · [All predictions](predictions.csv)

Ten specimens contribute five readings each. Fit one effective modulus per held-out specimen from the other four specimens of that same material, using only small-deflection readings. The ten readings above 10 mm are excluded from fitting and reported separately. MAPE is mean absolute percentage error. Bias is predicted minus measured.

| Subset | Model | Readings | Bias mm | MAE mm | RMSE mm | MAPE |
|---|---|---|---|---|---|---|
| Primary | 2,150 MPa | 40 | -3.712 | 3.712 | 3.915 | 49.64% |
| Primary | Held out | 40 | -0.005 | 0.427 | 0.496 | 5.96% |
| Virgin | 2,150 MPa | 25 | -2.880 | 2.880 | 2.949 | 42.89% |
| Virgin | Held out | 25 | -0.003 | 0.447 | 0.514 | 6.73% |
| Recycled | 2,150 MPa | 15 | -5.099 | 5.099 | 5.136 | 60.90% |
| Recycled | Held out | 15 | -0.010 | 0.395 | 0.463 | 4.69% |
| Extrapolation | 2,150 MPa | 10 | -6.931 | 6.931 | 6.943 | 60.96% |
| Extrapolation | Held out | 10 | -0.030 | 0.505 | 0.596 | 4.40% |

The primary set combines the next two material rows. The model was calibrated within one study. This result cannot be transferred directly to Xel geometry, a different print profile or another printer.

## Physical Xel observations

0 recorded comparisons. Pending. The repo contains no direct test measurements of the Xel finalists. Sliced estimates, simulations and external coupons do not establish physical performance.
