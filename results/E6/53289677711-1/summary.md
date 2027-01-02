# Experimental Run E6

Windows Server 2025 only. All six adapters were checked against an independent pixel counter. The test compares directed revisions with random proposals on the same initial geometry. The camera angles used for the final measurement were unavailable during search.

[Unlabelled pairs 1 to 8](blind-1.png) · [Pairs 9 to 16](blind-2.png) · [Reveal](key.json) · [Design table](designs.csv) · [Critiques](critiques.md) · [STEP and STL](models/) · [Raw search](../53289157376-1/)

## Held-out CAD views

Lower contour distance is better. The value is the average nearest-boundary distance in pixels in both directions, averaged over two new 420 by 420 masks. For mirror cases the comparison uses the reflection of the current view. Here a win requires more than 0.000001 pixel difference.

| Task | Cases | Initial px | Revised px | Random px | Improved | Worse | Beat random |
|---|---|---|---|---|---|---|---|
| brief | 12 | 5.148 | 0.205 | 1.446 | 12 | 0 | 12 |
| mirror | 4 | 3.786 | 0.000 | 0.508 | 4 | 0 | 2 |
| combined | 16 | 4.807 | 0.153 | 1.212 | 16 | 0 | 14 |

All five clean controls retained their original parameters, including intentionally asymmetric image briefs. Controls are excluded from the improvement counts. All six implementations agreed on the complete candidate traces. The same 16 revision tasks are counted once.

**Scope.** These metrics measure adherence to a silhouette brief or a requested symmetry. They do not measure human preference, style originality, appearance in a real room or print quality.

## Windows timing

Median milliseconds over four measured passes after warm-up. Each pass covers all 21 cases, each with 45 proposals plus the start. Identical settings within a case reuse the first score. The full search includes preview drawing, scoring, localisation and revision decisions. Model export, high-resolution views, independent replay and compilation are separate.

| Implementation | Search ms | Scoring ms | Search range ms | Unique scores |
|---|---|---|---|---|
| Original Xel | 472.21 | 155.88 | 465.70 to 476.31 | 879 |
| Scalar Python | 6,786.36 | 6,428.79 | 6,721.63 to 6,893.04 | 879 |
| NumPy | 464.64 | 145.75 | 456.33 to 466.17 | 879 |
| Go | 456.52 | 132.51 | 444.19 to 468.16 | 879 |
| Rust | 433.86 | 115.57 | 426.02 to 435.13 | 879 |
| Blood | 429.59 | 111.01 | 422.28 to 443.82 | 879 |

[Timings by brief](timings.csv). These are six back ends for one search. The original Xel path uses its existing mask operations and ranking. Scalar Python, NumPy, Go, Rust and Blood evaluate the three pixel operations through their respective adapters. The rendering and search logic are shared. Input conversion and regional reduction count in scoring time.

## Models and critique

[Clock faces](Dial.png) · [Vent covers](Vent.png) · [Vessels](Vessel.png) · [All view scores](assessment.json) · [Geometry checks](solids.json)

| Case | Mode | Initial px | Revised px | Random px | Revised STL |
|---|---|---|---|---|---|
| D1 | brief | 3.1861 | 0.6159 | 0.7295 | [Model](models/Dial-94de9e90e231b35b/solid.stl) |
| D2 | brief | 4.0497 | 0.3003 | 0.3965 | [Model](models/Dial-4ad2cd6eaeb7c9ea/solid.stl) |
| D3 | brief | 4.9546 | 0.3331 | 2.3606 | [Model](models/Dial-32c523e551d49d8e/solid.stl) |
| D4 | brief | 5.0939 | 0.0730 | 1.9899 | [Model](models/Dial-eec002a462a368e5/solid.stl) |
| D5 | control | 0.0000 | 0.0000 | 0.0000 | [Model](models/Dial-53037aec39eac92c/solid.stl) |
| DM1 | mirror | 3.5365 | 0.0000 | 0.0000 | [Model](models/Dial-db4533d013cdcef4/solid.stl) |
| DM2 | mirror | 4.0929 | 0.0000 | 0.0000 | [Model](models/Dial-267930cef03e9d2f/solid.stl) |
| DM3 | control | 0.0000 | 0.0000 | 0.0000 | [Model](models/Dial-94de9e90e231b35b/solid.stl) |
| G1 | brief | 3.5463 | 0.0000 | 0.6526 | [Model](models/Vent-5d95a9510f3967c0/solid.stl) |
| G2 | brief | 3.5148 | 0.0000 | 0.6512 | [Model](models/Vent-27da929b55d287b4/solid.stl) |
| G3 | brief | 3.6857 | 0.0000 | 0.8755 | [Model](models/Vent-5ac4d8ddfea26328/solid.stl) |
| G4 | brief | 3.6654 | 0.0000 | 0.7397 | [Model](models/Vent-f9d4b08c42de1313/solid.stl) |
| G5 | control | 0.0000 | 0.0000 | 0.0000 | [Model](models/Vent-3c553a83948bcb4c/solid.stl) |
| GM1 | mirror | 3.8524 | 0.0000 | 0.7774 | [Model](models/Vent-4f48664e7a5b589c/solid.stl) |
| GM2 | mirror | 3.6613 | 0.0000 | 1.2545 | [Model](models/Vent-cc00400256246862/solid.stl) |
| GM3 | control | 0.0000 | 0.0000 | 0.0000 | [Model](models/Vent-94de9e90e231b35b/solid.stl) |
| V1 | brief | 5.8572 | 0.6722 | 1.2725 | [Model](models/Vessel-ee4e2abdf0be775b/solid.stl) |
| V2 | brief | 9.1059 | 0.4598 | 3.3420 | [Model](models/Vessel-2b6905cb34f9e6a4/solid.stl) |
| V3 | brief | 9.3130 | 0.0000 | 1.7713 | [Model](models/Vessel-8676979c0cfe2fad/solid.stl) |
| V4 | brief | 5.7993 | 0.0000 | 2.5715 | [Model](models/Vessel-64f0b44ada48e074/solid.stl) |
| V5 | control | 0.0000 | 0.0000 | 0.0000 | [Model](models/Vessel-cfcfd7dfa297777f/solid.stl) |

## Reproducibility

Independent replay checked 252 traces, 1816 distinct masks and 58 distinct models. Every stored parameter set maps to a reopened solid with checked dimensions and volume. See [the method](../../../e6/README.md) and [input attempts](inputs.json).
