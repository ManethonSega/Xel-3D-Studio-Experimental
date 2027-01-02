# Experimental Run E4

[Speed by stage](speed.md) · [Design tolerances](tolerances.md) · [Accuracy](accuracy.md) · [Evidence and raw data](verification.md) · [Method](../../../../e4/README.md)

**The six implementations agreed on the choices and all tested pass/fail decisions.** The same CAD and search pipeline used each implementation’s numerical functions. Accuracy against physical Xel prints is **pending**.

## Time to search, screen and return 15 checked models

Median milliseconds over three measured rounds per host. The timing includes E4 sensitivity tests. The more expensive shared 3D solver ran separately.

| Implementation | Windows ms | Linux ms | Windows saved | Linux saved |
|---|---|---|---|---|
| Original Xel | 2,898.51 | 1,891.21 | 0.0% | 0.0% |
| Scalar Python | 2,926.56 | 2,970.69 | -1.0% | -57.1% |
| NumPy | 828.16 | 736.65 | 71.4% | 61.0% |
| Go | 804.55 | 657.95 | 72.2% | 65.2% |
| Rust | 744.33 | 634.02 | 74.3% | 66.5% |
| Blood | 748.74 | 628.64 | 74.2% | 66.8% |

Rust and Blood were close enough that their timing ranges overlap on each platform. NumPy offers a large improvement while retaining the existing language. Scalar Python was slower than the control.

## Designs passing every tested scenario

The test covers the union of E3’s fixed and mixed shortlists for seed 3101. All 25 designs were feasible at nominal dimensions. Each row counts distinct designs, with both operating systems checking the same cases.

| Brief | Designs | Cases each | Passed all | Passing E3 IDs |
|---|---|---|---|---|
| Linkage | 9 | 65 | 7 | 1878, 3417, 3815, 3295, 2510, 2776, 1237 |
| Arm | 8 | 54 | 6 | 3084, 1232, 1670, 1493, 1204, 1146 |
| Vessel | 8 | 9 | 0 | None |

The fast beam model differed from the fine 3D simulation by up to 21.4%. The last mesh refinement changed deflection by at most 1.66%. In the separate external PLA comparison, mean absolute percentage error was 49.64% at 2,150 MPa and 5.96% with calibration from other specimens in the same material group.

Use sensitivity results when choosing designs. An efficient implementation cannot compensate for material assumptions or dimensions that the printer cannot reproduce.

[Finalist index](finalists.csv) · [All measured times](timings.csv) · [External coupon predictions](predictions.csv)
