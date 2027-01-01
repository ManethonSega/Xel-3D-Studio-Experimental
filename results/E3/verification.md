# Cross-platform verification

The audit recomputes feasible sets, Pareto fronts, weighted choices, profile comparisons and coverage selections from the saved numerical archives. It compares all six numerical result matrices between systems and against the analytical reference. Every retained plate is checked against its STEP geometry, STL triangles and 3MF mesh. Changed STEP files are remeasured, and unchanged files must retain their bytes. Both execution jobs also challenge the cache with mismatched geometry in each direction.

195 archived files matched their recorded SHA-256 digests, including failed attempts. Metrics below use successful runs only.

## PrusaSlicer estimates

A shared model can receive a different time estimate on different platforms. The table shows every nonzero time difference. The XML comparison uses the uncompressed 3D model entry, so ZIP creation time is irrelevant. For surface distance we project points from one mesh onto the nearest triangle of the other mesh with VTK, then reverse direction. This avoids comparing unrelated triangles by their file position. These times are estimates, not physical measurements.

| Selector | Brief | ID | Win s | Linux s | Delta s | 3MF XML | Surface sample (mm) | Mass delta (g) |
|---|---|---|---|---|---|---|---|---|
| Fixed priorities | Linkage | 3815 | 1929 | 1930 | 1 | different | 1.11e-15 | 0.000000 |
| Fixed priorities | Linkage | 3295 | 1938 | 1939 | 1 | different | 1.332e-15 | 0.000000 |
| Fixed priorities | Linkage | 2510 | 1864 | 1863 | 1 | different | 1.332e-15 | 0.000000 |
| Fixed priorities | Vessel | 952 | 6172 | 6521 | 349 | different | 1.299e-06 | 0.000009 |
| Fixed priorities | Vessel | 3869 | 5525 | 5713 | 188 | different | 7.969e-07 | 0.000000 |
| Mixed priorities | Linkage | 2510 | 1864 | 1863 | 1 | different | 1.332e-15 | 0.000000 |
| Mixed priorities | Linkage | 2776 | 2488 | 2489 | 1 | different | 1.11e-15 | 0.000003 |
| Mixed priorities | Linkage | 3681 | 1564 | 1562 | 2 | different | 1.332e-15 | 0.000027 |
| Mixed priorities | Linkage | 2003 | 2129 | 2128 | 1 | different | 1.332e-15 | 0.000000 |
| Mixed priorities | Linkage | 1237 | 3668 | 3671 | 3 | different | 1.332e-15 | 0.000000 |
| Mixed priorities | Vessel | 952 | 6172 | 6521 | 349 | different | 1.299e-06 | 0.000009 |
| Mixed priorities | Vessel | 2783 | 4889 | 4648 | 241 | different | 9.488e-07 | 0.000009 |
| Mixed priorities | Vessel | 3833 | 4938 | 4709 | 229 | different | 7.853e-07 | 0.000006 |

Across all 30 paired plates, the largest sampled surface distance was 1.298772e-06 mm. This samples vertices, edge midpoints and triangle centres in both directions. It is not a continuous upper bound.

## Reslicing the same bytes

We sent each affected vessel file to both systems twice. Input hashes must match the archived 3MF data, including its ZIP container. Each cell reports the two independent slicer estimates in seconds. A difference within a row cannot be explained by changing the model file. Differences between rows for the same design may reflect how a reader processes the mesh.

| Vessel | 3MF source | Original (s) | Windows reruns (s) | Linux reruns (s) |
|---|---|---|---|---|
| 952 | windows-2025 | 6172 | 6172 / 6172 | 6172 / 6172 |
| 952 | ubuntu-24.04 | 6521 | 6521 / 6521 | 6521 / 6521 |
| 3869 | windows-2025 | 5525 | 5525 / 5525 | 5525 / 5525 |
| 3869 | ubuntu-24.04 | 5713 | 5713 / 5713 | 5713 / 5713 |
| 2783 | windows-2025 | 4889 | 4889 / 4889 | 4889 / 4889 |
| 2783 | ubuntu-24.04 | 4648 | 4648 / 4648 | 4648 / 4648 |
| 3833 | windows-2025 | 4938 | 4938 / 4938 | 4938 / 4938 |
| 3833 | ubuntu-24.04 | 4709 | 4709 / 4709 | 4709 / 4709 |

Largest difference between repeat estimates on a single system was 0 s. The largest difference between platform medians on identical input was 0.00 s.

[Windows reruns](53215883039-1/recheck-windows-2025/recheck.json) · [Linux reruns](53215883039-1/recheck-ubuntu-24.04/recheck.json)

For these plates, the timing difference followed the generated 3MF. Both systems reproduced each file’s original estimate exactly. This isolates an input-file effect. The test does not determine which detail of the tessellation or toolpath changed the estimate.

## Run history

A name collision between E1 and the frozen native build script interrupted the original slicer invocation. The corrected workflow resolves the E1 module explicitly. Both the failed run and its successful replacement remain accessible. A [follow-up report check](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53216286547) also found a duplicate module name for the mesh comparison helper. The report now imports E3 helpers by their qualified module names.

| Job | Status | Actions | Archive | Revision |
|---|---|---|---|---|
| compare | success | [53214054485](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53214054485) | [Data](53214054485-1/) | 2d9ccda4cf |
| delivery | failure | [53214461017](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53214461017) | [Data](53214461017-1/) | 5fd54a88e6 |
| cover | success | [53214834585](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53214834585) | [Data](53214834585-1/) | efc785a0f0 |
| delivery | success | [53214834626](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53214834626) | [Data](53214834626-1/) | efc785a0f0 |
| recheck | success | [53215883039](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53215883039) | [Data](53215883039-1/) | 8e33c612b9 |

## Host records

| Job | Platform | CPU | Python | Dependencies |
|---|---|---|---|---|
| compare | [windows-2025](53214054485-1/compare-windows-2025/host.json) | AMD64 Family 25 Model 1 Stepping 1, AuthenticAMD | 3.12.10 | [Packages](53214054485-1/compare-windows-2025/packages.txt) |
| compare | [ubuntu-24.04](53214054485-1/compare-ubuntu-24.04/host.json) | AMD EPYC 7763 64-Core Processor | 3.12.16 | [Packages](53214054485-1/compare-ubuntu-24.04/packages.txt) |
| delivery | [windows-2025](53214834626-1/delivery-windows-2025/host.json) | AMD64 Family 25 Model 17 Stepping 1, AuthenticAMD | 3.12.10 | [Packages](53214834626-1/delivery-windows-2025/packages.txt) |
| delivery | [ubuntu-24.04](53214834626-1/delivery-ubuntu-24.04/host.json) | Intel(R) Xeon(R) 6975P-C | 3.12.16 | [Packages](53214834626-1/delivery-ubuntu-24.04/packages.txt) |
| cover | [windows-2025](53214834585-1/cover-windows-2025/host.json) | Intel64 Family 6 Model 207 Stepping 2, GenuineIntel | 3.12.10 | [Packages](53214834585-1/cover-windows-2025/packages.txt) |
| cover | [ubuntu-24.04](53214834585-1/cover-ubuntu-24.04/host.json) | INTEL(R) XEON(R) PLATINUM 8573C | 3.12.16 | [Packages](53214834585-1/cover-ubuntu-24.04/packages.txt) |
| recheck | [windows-2025](53215883039-1/recheck-windows-2025/host.json) | AMD64 Family 25 Model 1 Stepping 1, AuthenticAMD | 3.12.10 | [Packages](53215883039-1/recheck-windows-2025/packages.txt) |
| recheck | [ubuntu-24.04](53215883039-1/recheck-ubuntu-24.04/host.json) | AMD EPYC 9V74 80-Core Processor | 3.12.16 | [Packages](53215883039-1/recheck-ubuntu-24.04/packages.txt) |

[Audit source](../../e3/audit.py) · [Methods](../../e3/README.md) · [Overview](summary.md)
