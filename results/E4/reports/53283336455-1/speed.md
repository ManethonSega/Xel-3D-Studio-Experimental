# Equal-output times in milliseconds

One round searches 12,288 designs, evaluates both selectors, checks all 25 finalists, runs 1,089 tolerance and load cases, makes 100 coupon predictions and delivers 15 reopened STEP files. Each brief returns the E3 mixed set. The stress screen flags weak designs without silently replacing them.

Round 0 warms up each implementation. Times below are medians of the next three rounds, with the three full totals shown individually. Short, shuffled hosted trials can suggest differences but cannot establish a winner between near ties. Compare implementations within a host. The two hosts use different processors.

Fresh total sums search, nominal verification, stress screening, coupon prediction and fresh CAD. Repeat and edit are separate CAD-only timings. Timing excludes compilation, process startup, the external archive audit, model storage, fitting coupon coefficients, shared finite element analysis and slicing. A sum of median stage times need not equal the median total.

## Windows

Windows-2025Server-10.0.26100-SP0 · AMD64 Family 25 Model 1 Stepping 1, AuthenticAMD


| Implementation | 1 | 2 | 3 | Median | Time saved vs Xel |
|---|---|---|---|---|---|
| Original Xel | 2876.37 | 2902.94 | 2898.51 | 2898.51 | 0.0% |
| Scalar Python | 2932.79 | 2904.82 | 2926.56 | 2926.56 | -1.0% |
| NumPy | 828.16 | 820.41 | 849.39 | 828.16 | 71.4% |
| Go | 809.41 | 804.55 | 782.87 | 804.55 | 72.2% |
| Rust | 744.33 | 741.34 | 753.48 | 744.33 | 74.3% |
| Blood | 759.06 | 748.74 | 748.19 | 748.74 | 74.2% |


| Implementation | Search + select | Nominal checks | Stress | Coupons | Fresh CAD | Repeat CAD | Edit CAD |
|---|---|---|---|---|---|---|---|
| Original Xel | 2060.51 | 18.51 | 251.35 | 8.78 | 548.85 | 312.05 | 355.64 |
| Scalar Python | 1606.61 | 18.01 | 763.51 | 0.15 | 539.70 | 310.80 | 353.45 |
| NumPy | 228.98 | 18.40 | 47.73 | 0.13 | 530.92 | 309.80 | 358.77 |
| Go | 219.49 | 17.80 | 23.13 | 0.12 | 544.32 | 310.47 | 353.91 |
| Rust | 190.35 | 17.89 | 9.83 | 0.11 | 525.78 | 311.61 | 355.96 |
| Blood | 185.56 | 17.85 | 7.18 | 0.11 | 538.84 | 311.89 | 354.04 |

## Linux

Linux-7.0.0-1020-azure-x86_64-with-glibc2.39 · INTEL(R) XEON(R) PLATINUM 8573C


| Implementation | 1 | 2 | 3 | Median | Time saved vs Xel |
|---|---|---|---|---|---|
| Original Xel | 2000.16 | 1891.21 | 1887.95 | 1891.21 | 0.0% |
| Scalar Python | 3005.60 | 2970.69 | 2949.56 | 2970.69 | -57.1% |
| NumPy | 736.65 | 731.45 | 738.59 | 736.65 | 61.0% |
| Go | 657.42 | 657.95 | 661.28 | 657.95 | 65.2% |
| Rust | 729.34 | 632.36 | 634.02 | 634.02 | 66.5% |
| Blood | 628.64 | 633.51 | 626.32 | 628.64 | 66.8% |


| Implementation | Search + select | Nominal checks | Stress | Coupons | Fresh CAD | Repeat CAD | Edit CAD |
|---|---|---|---|---|---|---|---|
| Original Xel | 1237.44 | 18.57 | 154.58 | 4.78 | 476.47 | 307.39 | 322.91 |
| Scalar Python | 1647.53 | 18.57 | 824.53 | 0.12 | 474.29 | 302.05 | 321.94 |
| NumPy | 198.49 | 18.02 | 47.42 | 0.09 | 472.21 | 303.71 | 322.74 |
| Go | 151.74 | 18.10 | 15.69 | 0.12 | 472.10 | 303.41 | 323.92 |
| Rust | 136.80 | 17.99 | 7.39 | 0.08 | 471.59 | 303.94 | 322.73 |
| Blood | 132.18 | 18.13 | 5.59 | 0.08 | 471.75 | 302.65 | 322.89 |

[All phase and brief times, including warm-up](timings.csv)
