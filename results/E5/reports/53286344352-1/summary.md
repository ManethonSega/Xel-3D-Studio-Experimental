# Experimental Run E5

[Speed and raw timings](speed.md) · [Deflection accuracy](accuracy.md) · [Other checks](scenarios.md) · [Raw archives and verification](verification.md) · [Code and method](../../../../e5/README.md)

E5 met the median speed target in **12 of 12** comparisons. The six implementations agreed on the candidate and shortlist IDs. The new arm correction is applied after search. The 3D reference is separate from the timed workload.

![Paired timing and model accuracy](comparison.svg)

The [first complete test](../53285682174-1/summary.md) recorded a 1.1% slowdown for original Xel on Windows. This follow-up includes the [linear response optimisation](../../../../e5/retest.md), leaving the calibration and test criteria unchanged. Earlier attempts remain in the evidence index.

## Matched wall time in milliseconds

Medians from six paired runs per host. A positive saving means E5 finished faster.

| Implementation | Windows E4 | Windows E5 | Saved | Linux E4 | Linux E5 | Saved |
|---|---|---|---|---|---|---|
| Original Xel | 2,957.30 | 1,996.03 | 32.5% | 2,718.95 | 1,864.73 | 31.4% |
| Scalar Python | 3,011.05 | 2,277.06 | 24.4% | 3,310.43 | 2,530.68 | 23.6% |
| NumPy | 849.78 | 751.90 | 11.5% | 810.52 | 734.36 | 9.4% |
| Go | 831.49 | 745.19 | 10.4% | 758.89 | 694.04 | 8.5% |
| Rust | 789.85 | 726.69 | 8.0% | 719.20 | 674.68 | 6.2% |
| Blood | 759.54 | 692.19 | 8.9% | 709.10 | 666.76 | 6.0% |

## Accuracy on 15 new geometries

The test covers two load directions per arm. Errors are absolute percentages relative to a numerical reference. The same test cases are counted once across languages and operating systems.

| Reference | E4 mean | E5 mean | E4 worst | E5 worst | Improved |
|---|---|---|---|---|---|
| Original resolution | 3.32% | 0.85% | 12.69% | 2.14% | 21/30 |
| Double resolution | 3.60% | 0.63% | 13.08% | 1.68% | 24/30 |

The finer check confirms the direction of the overall change. Individual predictions can get worse. The correction does not establish accuracy on printed Xel parts. Use measurements before relying on a narrow tolerance. All eight vessels still miss their fill band in some scenarios.

[Full prediction table](deflections.csv) · [All timings](timings.csv) · [Machine-readable evidence](verification.json)
