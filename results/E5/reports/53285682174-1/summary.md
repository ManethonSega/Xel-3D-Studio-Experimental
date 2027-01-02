# Experimental Run E5

[Speed and raw timings](speed.md) · [Deflection accuracy](accuracy.md) · [Other checks](scenarios.md) · [Raw archives and verification](verification.md) · [Code and method](../../../../e5/README.md)

E5 met the median speed target in **11 of 12** comparisons. The six implementations agreed on the candidate and shortlist IDs. The new arm correction is applied after search. The 3D reference is separate from the timed workload.

## Matched wall time in milliseconds

Medians from six paired runs per host. A positive saving means E5 finished faster.

| Implementation | Windows E4 | Windows E5 | Saved | Linux E4 | Linux E5 | Saved |
|---|---|---|---|---|---|---|
| Original Xel | 2,827.46 | 2,857.94 | -1.1% | 1,198.59 | 1,102.27 | 8.0% |
| Scalar Python | 2,925.74 | 2,231.24 | 23.7% | 1,891.76 | 1,418.45 | 25.0% |
| NumPy | 840.61 | 731.65 | 13.0% | 508.99 | 437.73 | 14.0% |
| Go | 789.49 | 712.45 | 9.8% | 455.26 | 403.57 | 11.4% |
| Rust | 751.41 | 694.10 | 7.6% | 436.17 | 390.92 | 10.4% |
| Blood | 747.44 | 682.05 | 8.7% | 424.54 | 381.20 | 10.2% |

## Accuracy on 15 new geometries

The test covers two load directions per arm. Errors are absolute percentages relative to a numerical reference. The same test cases are counted once across languages and operating systems.

| Reference | E4 mean | E5 mean | E4 worst | E5 worst | Improved |
|---|---|---|---|---|---|
| Original resolution | 3.32% | 0.85% | 12.69% | 2.14% | 21/30 |
| Double resolution | 3.60% | 0.63% | 13.08% | 1.68% | 24/30 |

The finer check confirms the direction of the overall change. Individual predictions can get worse. The correction does not establish accuracy on printed Xel parts. Use measurements before relying on a narrow tolerance. All eight vessels still miss their fill band in some scenarios.

[Full prediction table](deflections.csv) · [All timings](timings.csv) · [Machine-readable evidence](verification.json)
