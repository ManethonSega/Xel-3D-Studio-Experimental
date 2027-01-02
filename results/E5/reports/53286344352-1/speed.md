# Paired speed test

Each pair is a fresh E4 run and a fresh E5 run on the same host, with a warm two-process CAD pool. Within each implementation, run order alternates. Round 0 warms both paths. The table shows medians of rounds 1 to 6. The last column counts individual E5 wins, with no tolerance applied.

Every timed round searches 12,288 designs, checks 25 finalists across 1,089 scenarios, computes the 100 baseline coupon predictions and creates and verifies 15 fresh STEP files. E5 also computes the revised arm estimates, capacity bias intervals and 40 first-reading estimates. No generated STEP files or prior search results are reused between timed rounds.

Timing covers the full call through the last STEP inspection. Independent reference solves, model fitting, startup, output archiving, audit, repeat and edit tests are outside the clock. E5 overlaps CAD and numerical work, so individual stage times need not sum to elapsed time. The archival E4 timings are historical context only.

[Paired times](timings.csv) · [Per-brief stages](stages.csv)

## Windows

Windows-2025Server-10.0.26100-SP0 · AMD64 Family 25 Model 1 Stepping 1, AuthenticAMD

| Implementation | E4 ms | E5 ms | Time saved | E5 range ms | Pairs won |
|---|---|---|---|---|---|
| Original Xel | 2,957.30 | 1,996.03 | 32.5% | 1883.16 to 2146.26 | 6/6 |
| Scalar Python | 3,011.05 | 2,277.06 | 24.4% | 2204.66 to 2487.12 | 6/6 |
| NumPy | 849.78 | 751.90 | 11.5% | 726.21 to 825.86 | 6/6 |
| Go | 831.49 | 745.19 | 10.4% | 719.51 to 764.75 | 6/6 |
| Rust | 789.85 | 726.69 | 8.0% | 700.95 to 975.03 | 5/6 |
| Blood | 759.54 | 692.19 | 8.9% | 683.18 to 773.84 | 5/6 |


## Linux

Linux-7.0.0-1020-azure-x86_64-with-glibc2.39 · AMD EPYC 7763 64-Core Processor

| Implementation | E4 ms | E5 ms | Time saved | E5 range ms | Pairs won |
|---|---|---|---|---|---|
| Original Xel | 2,718.95 | 1,864.73 | 31.4% | 1843.31 to 1877.07 | 6/6 |
| Scalar Python | 3,310.43 | 2,530.68 | 23.6% | 2500.11 to 2557.61 | 6/6 |
| NumPy | 810.52 | 734.36 | 9.4% | 725.20 to 737.11 | 6/6 |
| Go | 758.89 | 694.04 | 8.5% | 691.21 to 709.42 | 6/6 |
| Rust | 719.20 | 674.68 | 6.2% | 666.44 to 682.57 | 6/6 |
| Blood | 709.10 | 666.76 | 6.0% | 663.58 to 675.95 | 6/6 |

Short series on shared runners do not prove a guaranteed latency or a durable ranking between closely matched languages. Compare each row with its own E4 control. The change combines scheduling and numerical improvements.
