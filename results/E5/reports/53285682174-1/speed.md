# Paired speed test

Each pair is a fresh E4 run and a fresh E5 run on the same host, with a warm two-process CAD pool. Within each implementation, run order alternates. Round 0 warms both paths. The table shows medians of rounds 1 to 6. The last column counts individual E5 wins, with no tolerance applied.

Every timed round searches 12,288 designs, checks 25 finalists across 1,089 scenarios, computes the 100 baseline coupon predictions and creates and verifies 15 fresh STEP files. E5 also computes the revised arm estimates, capacity bias intervals and 40 first-reading estimates. No generated STEP files or prior search results are reused between timed rounds.

Timing covers the full call through the last STEP inspection. Independent reference solves, model fitting, startup, output archiving, audit, repeat and edit tests are outside the clock. E5 overlaps CAD and numerical work, so individual stage times need not sum to elapsed time. The archival E4 timings are historical context only.

[Paired times](timings.csv) · [Per-brief stages](stages.csv)

## Windows

Windows-2025Server-10.0.26100-SP0 · AMD64 Family 25 Model 1 Stepping 1, AuthenticAMD

| Implementation | E4 ms | E5 ms | Time saved | E5 range ms | Pairs won |
|---|---|---|---|---|---|
| Original Xel | 2,827.46 | 2,857.94 | -1.1% | 2782.97 to 2957.76 | 1/6 |
| Scalar Python | 2,925.74 | 2,231.24 | 23.7% | 2209.85 to 2266.78 | 6/6 |
| NumPy | 840.61 | 731.65 | 13.0% | 724.68 to 743.32 | 6/6 |
| Go | 789.49 | 712.45 | 9.8% | 710.27 to 735.06 | 6/6 |
| Rust | 751.41 | 694.10 | 7.6% | 684.69 to 705.22 | 6/6 |
| Blood | 747.44 | 682.05 | 8.7% | 674.73 to 701.30 | 6/6 |


## Linux

Linux-7.0.0-1020-azure-x86_64-with-glibc2.39 · AMD EPYC 9V45 96-Core Processor

| Implementation | E4 ms | E5 ms | Time saved | E5 range ms | Pairs won |
|---|---|---|---|---|---|
| Original Xel | 1,198.59 | 1,102.27 | 8.0% | 1078.07 to 1117.71 | 6/6 |
| Scalar Python | 1,891.76 | 1,418.45 | 25.0% | 1389.56 to 1864.15 | 6/6 |
| NumPy | 508.99 | 437.73 | 14.0% | 418.80 to 454.77 | 6/6 |
| Go | 455.26 | 403.57 | 11.4% | 384.07 to 425.37 | 6/6 |
| Rust | 436.17 | 390.92 | 10.4% | 381.25 to 402.36 | 6/6 |
| Blood | 424.54 | 381.20 | 10.2% | 365.56 to 395.34 | 6/6 |

Short series on shared runners do not prove a guaranteed latency or a durable ranking between closely matched languages. Compare each row with its own E4 control. The change combines scheduling and numerical improvements.
