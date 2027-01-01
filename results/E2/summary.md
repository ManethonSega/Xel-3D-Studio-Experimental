# Experimental Run E2 · Speed at the same checked outcome

[Full matrix and time budgets](matrix.md) · [15 optimisation tests](techniques.md) · [Ten design families](families.md) · [Model audit](verification.md) · [Thread discrepancy](threads.md) · [Protocol and reproduction](../../e2/README.md) · [E1 results](../53174702687-1/README.md)

**Start with the CAD workflow.** With NumPy held constant, constructing the holes in the profile, using two workers and reusing unchanged STEP data saved 35.6% on Windows and 35.4% on Linux for new layouts. Repeating the request saved 62.5% on Windows and 54.3% on Linux. Changing one layout saved 53.7% on Windows and 51.8% on Linux. Each comparison includes a fresh numerical search and verification of every STEP file.

Both systems reproduced E1’s 20 feasible designs, 17 Pareto candidates and five selected IDs (535, 567, 863, 377, 428). All 30 implementation and geometry pairs ran on each system. CAD and mesh routes have separate accuracy criteria. The 15 experiments run where their operations apply. The 150-component edit and the ten design families are separate tests.

## Same process, same five checked STEP layouts

Each time is a median in ms over three measured trials after one warm-up. Each run screens 1,000 designs. A repeat keeps all five outputs. An edit changes both lower-link bores on the first design from 5 to 6 mm diameter and keeps four outputs. The original arm rebuilds all five every time. Savings use each row’s own original time.

### windows-2025

| Implementation | New base | New combined | New saved | Repeat base | Repeat combined | Repeat saved | Edit base | Edit combined | Edit saved |
|---|---|---|---|---|---|---|---|---|---|
| Xel control | 531.07 | 401.00 | 24.5% | 525.51 | 277.90 | 47.1% | 523.91 | 309.70 | 40.9% |
| Python | 645.89 | 508.84 | 21.2% | 649.92 | 402.65 | 38.0% | 654.68 | 422.32 | 35.5% |
| NumPy | 408.68 | 263.26 | 35.6% | 396.20 | 148.65 | 62.5% | 394.07 | 182.31 | 53.7% |
| Go | 391.57 | 241.92 | 38.2% | 385.52 | 148.34 | 61.5% | 396.24 | 157.66 | 60.2% |
| Rust | 374.89 | 237.38 | 36.7% | 382.73 | 141.20 | 63.1% | 391.35 | 155.52 | 60.3% |
| Blood | 393.52 | 237.06 | 39.8% | 406.76 | 141.52 | 65.2% | 384.85 | 158.88 | 58.7% |

[Raw data](53182208136-1/combined-windows-2025/combined.json) · [Five initial STEP files](53182208136-1/combined-windows-2025/new.zip) · [Five edited STEP files](53182208136-1/combined-windows-2025/edit.zip)

### ubuntu-24.04

| Implementation | New base | New combined | New saved | Repeat base | Repeat combined | Repeat saved | Edit base | Edit combined | Edit saved |
|---|---|---|---|---|---|---|---|---|---|
| Xel control | 765.30 | 580.20 | 24.2% | 771.25 | 465.69 | 39.6% | 766.60 | 480.50 | 37.3% |
| Python | 955.55 | 766.22 | 19.8% | 951.43 | 659.66 | 30.7% | 955.71 | 665.62 | 30.4% |
| NumPy | 541.97 | 350.07 | 35.4% | 538.23 | 246.20 | 54.3% | 537.52 | 258.97 | 51.8% |
| Go | 536.61 | 348.83 | 35.0% | 538.26 | 237.74 | 55.8% | 536.07 | 252.47 | 52.9% |
| Rust | 530.13 | 343.54 | 35.2% | 532.67 | 232.02 | 56.4% | 530.80 | 245.90 | 53.7% |
| Blood | 531.63 | 343.53 | 35.4% | 528.77 | 230.91 | 56.3% | 531.30 | 244.92 | 53.9% |

[Raw data](53182208136-1/combined-ubuntu-24.04/combined.json) · [Five initial STEP files](53182208136-1/combined-ubuntu-24.04/new.zip) · [Five edited STEP files](53182208136-1/combined-ubuntu-24.04/edit.zip)

## Which changes helped with NumPy?

The profile arm extrudes a sketch with both holes. Serial reuse adds a cache. The combined arm adds a two-process pool. The initial observation is shown separately. It may include worker startup for the first configuration using the pool. It excludes environment setup, imports and compilation.

| System | Method | First observation | New | Repeat | Edit | New CAD stage |
|---|---|---|---|---|---|---|
| windows-2025 | original | 384.53 | 408.68 | 396.20 | 394.07 | 394.55 |
| windows-2025 | profile | 300.70 | 296.56 | 284.32 | 293.06 | 282.51 |
| windows-2025 | serial-reuse | 371.03 | 282.34 | 168.04 | 201.65 | 268.73 |
| windows-2025 | pool-reuse | 245.45 | 263.26 | 148.65 | 182.31 | 249.52 |
| ubuntu-24.04 | original | 547.66 | 541.97 | 538.23 | 537.52 | 528.06 |
| ubuntu-24.04 | profile | 417.00 | 398.13 | 408.25 | 398.24 | 385.72 |
| ubuntu-24.04 | serial-reuse | 399.03 | 406.91 | 282.83 | 316.91 | 388.37 |
| ubuntu-24.04 | pool-reuse | 358.08 | 350.07 | 246.20 | 258.97 | 337.42 |

## What happens when the worker pool starts?

The first pooled request starts two workers. Each host has only one such observation. The timing includes selection and all five STEP checks. The warm comparison is the same configuration with an empty geometry cache and workers already alive. Keep workers running across requests if using this approach. For one-off work the serial profile deserves preference.

| System | First pooled method | Worker startup included (ms) | Warm workers (ms) | Original serial (ms) |
|---|---|---|---|---|
| windows-2025 | Xel control | 3102.42 | 401.00 | 531.07 |
| ubuntu-24.04 | Xel control | 3557.84 | 580.20 | 765.30 |

## How much did the numerical implementation change the result?

The ranges show the minimum and maximum of three measured runs for the combined fresh build. The last columns compare with the original Xel control using the original CAD steps. These ratios reflect changes to both numerical work and CAD. Use the tables above to isolate the CAD improvement.

| Combined method | Win range (ms) | Win speedup | Linux range (ms) | Linux speedup |
|---|---|---|---|---|
| Xel control | 388.63 to 416.08 | 1.32× | 578.56 to 582.65 | 1.32× |
| Python | 508.16 to 640.08 | 1.04× | 763.92 to 786.42 | 1.00× |
| NumPy | 243.26 to 264.51 | 2.02× | 347.26 to 358.19 | 2.19× |
| Go | 239.96 to 249.71 | 2.20× | 348.31 to 350.12 | 2.19× |
| Rust | 235.49 to 244.85 | 2.24× | 343.14 to 345.71 | 2.23× |
| Blood | 234.23 to 243.52 | 2.24× | 343.44 to 346.20 | 2.23× |

## Performance goals

These thresholds apply to the named workload. The first three rows hold the NumPy front end fixed. The remaining rows use the larger paired fixtures. A goal passes only when both systems meet it.

| Measure | Target saving | Windows | Linux | Both |
|---|---|---|---|---|
| New CAD stage | 30% | 36.8% | 36.1% | Met |
| Full repeat | 80% | 62.5% | 54.3% | Missed |
| Full one-layout edit | 90% | 53.7% | 51.8% | Missed |
| 150-component edit with checks | 60% | 59.3% | 48.4% | Missed |
| STEP exchange with checks | 30% | 67.4% | 55.2% | Met |
| Preview mesh creation | 70% | 80.2% | 86.3% | Met |
| Peak sampled process RSS | 25% | 11.1% | 7.5% | Missed |

## When does reuse help least?

A cached STEP still needs verification. The figures below isolate the cost of reopening and checking the larger vent panel on a repeat. The geometry is unchanged.

| 1,000 holes | Fresh (ms) | Repeat (ms) | Saved | Repeat check (ms) |
|---|---|---|---|---|
| windows-2025 | 17344.47 | 15910.75 | 8.3% | 15908.75 |
| ubuntu-24.04 | 16176.37 | 13073.47 | 19.2% | 13071.72 |

## Verification and limits

**The default volume estimate failed the cross-platform tolerance on the three-turn screw and nut.** The [thread review](threads.md) shows the default values, remeasurement of the two systems’ files and results from rebuilding both pitch variants with adaptive integration. This follow-up kept the original comparison threshold and added a check per body. The family timing data retain the original measurement cost.

The audit recomputed the tables from the raw records, checked 162 file digests and opened 64 ZIP or 3MF containers including samples. It confirmed the E1 choices, the analytical volume of each combined layout, the exact cache invalidation pattern and the body counts and volumes across systems for 20 family cases and their edits.

The comparison uses two logical CPUs per job. Timings are local to each hosted runner. Small differences between languages can be runner noise. Memory in the combined records describes the parent, excluding pool workers. The separate memory trial measures a child directly. The frozen source was checked for changes. This benchmark does not exercise every plugin feature or certify a physical design.

## Raw data and run history

Failed attempts are included for diagnosis and excluded from timing tables. The initial matrix run stopped because the spacing test was missing a math import. The corrected run repeated all cells.

| Job | Platform | CPU as reported by OS | Python | Host RAM (GiB) |
|---|---|---|---|---|
| [matrix](53181908123-1/matrix-windows-2025/host.json) | windows-2025 | AMD64 Family 25 Model 1 Stepping 1, AuthenticAMD | 3.12.10 | 15.99 |
| [matrix](53181908123-1/matrix-ubuntu-24.04/host.json) | ubuntu-24.04 | Intel(R) Xeon(R) 6975P-C | 3.12.16 | 15.33 |
| [techniques](53182053327-1/techniques-windows-2025/host.json) | windows-2025 | AMD64 Family 25 Model 17 Stepping 1, AuthenticAMD | 3.12.10 | 15.99 |
| [techniques](53182053327-1/techniques-ubuntu-24.04/host.json) | ubuntu-24.04 | AMD EPYC 7763 64-Core Processor | 3.12.16 | 15.61 |
| [combined](53182208136-1/combined-windows-2025/host.json) | windows-2025 | AMD64 Family 25 Model 17 Stepping 1, AuthenticAMD | 3.12.10 | 15.99 |
| [combined](53182208136-1/combined-ubuntu-24.04/host.json) | ubuntu-24.04 | AMD EPYC 7763 64-Core Processor | 3.12.16 | 15.61 |
| [families](53182474347-1/families-windows-2025/host.json) | windows-2025 | AMD64 Family 25 Model 1 Stepping 1, AuthenticAMD | 3.12.10 | 15.99 |
| [families](53182474347-1/families-ubuntu-24.04/host.json) | ubuntu-24.04 | AMD EPYC 9V74 80-Core Processor | 3.12.16 | 15.61 |
| [threads](53184324084-1/threads-windows-2025/host.json) | windows-2025 | AMD64 Family 25 Model 1 Stepping 1, AuthenticAMD | 3.12.10 | 15.99 |
| [threads](53184324084-1/threads-ubuntu-24.04/host.json) | ubuntu-24.04 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 3.12.16 | 15.61 |


| Run and attempt | Test | Result | Archive | Actions |
|---|---|---|---|---|
| 53181663877-1 | matrix | failure | [data](53181663877-1/) | [job](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53181663877) |
| 53181908123-1 | matrix | success | [data](53181908123-1/) | [job](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53181908123) |
| 53182053327-1 | techniques | success | [data](53182053327-1/) | [job](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53182053327) |
| 53182208136-1 | combined | success | [data](53182208136-1/) | [job](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53182208136) |
| 53182474347-1 | families | success | [data](53182474347-1/) | [job](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53182474347) |
| 53184324084-1 | threads | success | [data](53184324084-1/) | [job](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53184324084) |

[Probe outputs](probe.json) · [Geometry dependency smoke test](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53181307967) · [Report generator](../../e2/report.py)
