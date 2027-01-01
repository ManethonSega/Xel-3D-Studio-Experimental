# Verification of retained E2 models

A new process on Linux loaded the examples saved on both operating systems. Each set contains 75 individual links, ten complete linkage layouts, 20 family examples, four thread retests, a separate STL and its matching 3MF. The checks use geometry read from the files. Both deliberate attempts to use the wrong bore diameter must fail on each platform.

| Source | Models checked | Max bore centre error (mm) | Max link volume error (mm³) | Wrong-diameter cases rejected |
|---|---|---|---|---|
| windows-2025 | 111 | 6.306e-13 | 9.326e-09 | 2 |
| ubuntu-24.04 | 111 | 6.306e-13 | 9.326e-09 | 2 |

The error columns apply to the retained five-layout STEP studies, including the edited versions. The audit also checks the STEP and STL link dimensions, validates family body counts and volumes, and matches the recentred STL vertices and triangles to the 3MF mesh.

[Audit code](../../e2/check_samples.py) · [Results](summary.md)
