# Cross-platform verification

The audit recomputes feasible sets, Pareto fronts, weighted choices, profile comparisons and coverage selections from the saved numerical archives. It compares all six numerical result matrices between systems and against the analytical reference. Every retained plate is checked against its STEP geometry, STL triangles and 3MF mesh. Changed STEP files are remeasured, and unchanged files must retain their bytes. Both execution jobs also challenge the cache with mismatched geometry in each direction.

184 archived files matched their recorded SHA-256 digests, including failed attempts. Metrics below use successful runs only.

## PrusaSlicer estimates

A shared model can receive a different time estimate on different platforms. The table shows every nonzero time difference. The XML comparison uses the uncompressed 3D model entry, so ZIP creation time is irrelevant. Coordinate differences are the maximum absolute difference in corresponding STL coordinates when the triangle order matches. An ordering difference alone can increase that value. These times are estimates, not physical measurements.

| Selector | Brief | ID | Win s | Linux s | Delta s | 3MF XML | STL delta (mm) | Mass delta (g) |
|---|---|---|---|---|---|---|---|---|
| Fixed priorities | Linkage | 3815 | 1929 | 1930 | 1 | different | 63.73 | 0.000000 |
| Fixed priorities | Linkage | 3295 | 1938 | 1939 | 1 | different | 63.93 | 0.000000 |
| Fixed priorities | Linkage | 2510 | 1864 | 1863 | 1 | different | 63.25 | 0.000000 |
| Fixed priorities | Vessel | 952 | 6172 | 6521 | 349 | different | 34.31 | 0.000009 |
| Fixed priorities | Vessel | 3869 | 5525 | 5713 | 188 | different | 56.79 | 0.000000 |
| Mixed priorities | Linkage | 2510 | 1864 | 1863 | 1 | different | 63.25 | 0.000000 |
| Mixed priorities | Linkage | 2776 | 2488 | 2489 | 1 | different | 46.51 | 0.000003 |
| Mixed priorities | Linkage | 3681 | 1564 | 1562 | 2 | different | 63.93 | 0.000027 |
| Mixed priorities | Linkage | 2003 | 2129 | 2128 | 1 | different | 69.44 | 0.000000 |
| Mixed priorities | Linkage | 1237 | 3668 | 3671 | 3 | different | 53.85 | 0.000000 |
| Mixed priorities | Vessel | 952 | 6172 | 6521 | 349 | different | 34.31 | 0.000009 |
| Mixed priorities | Vessel | 2783 | 4889 | 4648 | 241 | different | 31.07 | 0.000009 |
| Mixed priorities | Vessel | 3833 | 4938 | 4709 | 229 | different | 39.97 | 0.000006 |

## Run history

A name collision between E1 and the frozen native build script interrupted the original slicer invocation. The corrected workflow resolves the E1 module explicitly. Both the failed run and its successful replacement remain accessible.

| Job | Status | Actions | Archive | Revision |
|---|---|---|---|---|
| compare | success | [53214054485](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53214054485) | [Data](53214054485-1/) | 2d9ccda4cf |
| delivery | failure | [53214461017](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53214461017) | [Data](53214461017-1/) | 5fd54a88e6 |
| cover | success | [53214834585](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53214834585) | [Data](53214834585-1/) | efc785a0f0 |
| delivery | success | [53214834626](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53214834626) | [Data](53214834626-1/) | efc785a0f0 |

## Host records

| Job | Platform | CPU | Python | Dependencies |
|---|---|---|---|---|
| compare | [windows-2025](53214054485-1/compare-windows-2025/host.json) | AMD64 Family 25 Model 1 Stepping 1, AuthenticAMD | 3.12.10 | [Packages](53214054485-1/compare-windows-2025/packages.txt) |
| compare | [ubuntu-24.04](53214054485-1/compare-ubuntu-24.04/host.json) | AMD EPYC 7763 64-Core Processor | 3.12.16 | [Packages](53214054485-1/compare-ubuntu-24.04/packages.txt) |
| delivery | [windows-2025](53214834626-1/delivery-windows-2025/host.json) | AMD64 Family 25 Model 17 Stepping 1, AuthenticAMD | 3.12.10 | [Packages](53214834626-1/delivery-windows-2025/packages.txt) |
| delivery | [ubuntu-24.04](53214834626-1/delivery-ubuntu-24.04/host.json) | Intel(R) Xeon(R) 6975P-C | 3.12.16 | [Packages](53214834626-1/delivery-ubuntu-24.04/packages.txt) |
| cover | [windows-2025](53214834585-1/cover-windows-2025/host.json) | Intel64 Family 6 Model 207 Stepping 2, GenuineIntel | 3.12.10 | [Packages](53214834585-1/cover-windows-2025/packages.txt) |
| cover | [ubuntu-24.04](53214834585-1/cover-ubuntu-24.04/host.json) | INTEL(R) XEON(R) PLATINUM 8573C | 3.12.16 | [Packages](53214834585-1/cover-ubuntu-24.04/packages.txt) |

[Audit source](../../e3/audit.py) · [Methods](../../e3/README.md) · [Overview](summary.md)
