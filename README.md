# Xel 3D Studio Experimental

## E2 · Comparing 1,000 designs and delivering five verified STEP layouts

**Optimise CAD first.** With the same NumPy calculations, extruding the two bores with each profile and using a warm two-worker pool cut total fresh-build time by 35.6% on Windows and 35.4% on Linux. Reusing the five unchanged files saved 62.5% and 54.3% on repeats. Each repeat includes a new search and a full check of all five reopened layouts.

[Full report and raw data](results/E2/summary.md) · [30 combinations](results/E2/matrix.md) · [15 optimisation tests](results/E2/techniques.md) · [Ten CAD families and their STEP files](results/E2/families.md) · [Model audit](results/E2/verification.md) · [Protocol and code](e2/README.md)

### Same outcome, elapsed milliseconds

These medians use three measured runs per platform in the same combined experiment. All six numerical methods picked the same five IDs as E1. Every combined method uses the same CAD changes. The edit changes the first layout’s bottom-link holes from 5 to 6 mm diameter. The Xel control uses the frozen numerical routines and NumPy blank generation.

| Method | Windows new | Repeat | Edit | Linux new | Repeat | Edit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Xel control, original CAD | 531.07 | 525.51 | 523.91 | 765.30 | 771.25 | 766.60 |
| Xel control, combined | 401.00 | 277.90 | 309.70 | 580.20 | 465.69 | 480.50 |
| Scalar Python, combined | 508.84 | 402.65 | 422.32 | 766.22 | 659.66 | 665.62 |
| NumPy, combined | 263.26 | 148.65 | 182.31 | 350.07 | 246.20 | 258.97 |
| Go, combined | 241.92 | 148.34 | 157.66 | 348.83 | 237.74 | 252.47 |
| Rust, combined | 237.38 | 141.20 | 155.52 | 343.54 | 232.02 | 245.90 |
| Blood, combined | 237.06 | 141.52 | 158.88 | 343.53 | 230.91 | 244.92 |

**Blood and Rust were effectively tied.** Blood had the lowest median time for 1,000 numerical evaluations. Their fresh end-to-end times differed by less than 1 ms on both hosts and their measured ranges overlap. The case for adding a language depends on how much numerical work future searches need.

**Keep startup and verification costs visible.** The first pooled request, using the Xel control, took 3.10 s on Windows and 3.56 s on Linux including worker startup. These are single observations. On a repeated 1,000-hole vent, file validation still dominated the wait. Three of seven performance targets held on both platforms. Repeat, single-layout edit, 150-part regeneration and peak memory fell short.

**Use adaptive integration for threads.** On the three-turn screw and nut, the default volume estimate failed the cross-platform tolerance despite passing the local STEP checks. Remeasuring the saved models and rebuilding both pitch variants with adaptive integration brought the largest cross-platform difference in total volume across the four thread cases from 0.135418 mm³ down to 0.00000204 mm³ or less. The [thread audit](results/E2/threads.md) retains the original failures and separates additional integration time from the benchmark.

The [final audit](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53184625692) checked 162 file digests, reopened 111 saved models per host and rejected all four deliberate bore-size mismatches.

Direct OCCT was the fastest STEP path for the 15 separate links. Manifold was fastest for STL. CadQuery and build123d share OCCT. The tests keep exact STEP and polygonal STL results separate. The benchmark uses the E1 baseline and does not deploy changes to Xel.

## E1 · Speed and accuracy when comparing designs

**Batch the calculations in NumPy first.** On this test the NumPy version saved 35.4% on Windows and 30.2% on Linux. Blood had the lowest median screening time. Once the five STEP layouts were built and checked, Blood saved only another 15.5 ms on Windows and 17.5 ms on Linux versus NumPy. Three trials on shared runners cannot reliably separate the native implementations at that scale.

**Accuracy was preserved on the tested cases.** All four implementations on both hosts returned the same five IDs. The 85 mL vessel test showed little change in total time from replacing one volume calculation. Each method retained the same three radial profiles and the same preferred vessel. The production plugin is unchanged by E1.

[Windows and Linux results](results/53174702687-1/README.md) · [Per-operation timings and audit](results/53174702687-1-review.md) · [Method](METHODS.md) · [Run history](HISTORY.md) · [CI evidence](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53174702687)

### From 1,000 candidates to five reopened STEP layouts

Each row ends with the same five IDs. Timings are medians of three trials per host, in milliseconds. A negative saving means the test ran more slowly than the Xel control.

| Engine | Windows screening | Windows total | Saved | Linux screening | Linux total | Saved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Xel control | 277.3 | 775.0 | 0.0% | 222.7 | 695.5 | 0.0% |
| Python scalar | 345.6 | 845.5 | -9.1% | 370.2 | 839.0 | -20.6% |
| Python NumPy | 11.6 | 500.8 | 35.4% | 18.2 | 485.3 | 30.2% |
| Go | 9.22 | 490.3 | 36.7% | 6.66 | 474.4 | 31.8% |
| Rust | 3.67 | 487.6 | 37.1% | 3.37 | 471.4 | 32.2% |
| Blood | 2.86 | 485.4 | 37.4% | 2.49 | 467.8 | 32.7% |

Screening includes numerical setup. Total time adds independent verification, comparison and ranking, a denser check of the selected motion paths, CAD construction and STEP round trips. Xel uses its general numerical routines and the same NumPy blank geometry control. The specialized paths batch one linkage family. The [four-language tables](results/53174702687-1-review.md) isolate identical equations.

**Why the difference shrinks.** With Blood, CAD and STEP exchange accounted for roughly 99% of both median totals. The next performance experiment should measure repeated CAD work and reuse of unchanged geometry. Even perfect screening cannot remove that part of the wait.

**Fixed time.** Go, Rust and Blood each reached the 1,000-candidate catalogue limit in a 50 ms budget on both hosts. That test cannot distinguish their maximum throughput. Scalar Python finished 120 on Windows and 130 on Linux. For the separate accuracy test, all implementations reached the 0.01 mm midpoint target at 65 poses. Worst midpoint error was 0.002773 mm or less.

### What the five alternatives offer

![Five selected linkages at the same scale](results/53174702687-1-layouts.svg)

All 20 feasible variants came from one four-bar mechanism family. The 17 non-dominated variants trade off material, deflection, clearance and output travel. The selected five differ in their dimensions. Of those five, #535 uses the smallest blank, #567 has the least predicted deflection, and #428 has the greatest travel. The beam and blank figures concern the unbored crank in a test fixture. The three-link STEP layouts omit pins and the base.

[Windows STEP layouts](results/53174702687-1/E1-windows-2025/five-layouts.zip) · [Linux STEP layouts](results/53174702687-1/E1-ubuntu-24.04/five-layouts.zip) · [Input dimensions and scores](results/53174702687-1/E1-ubuntu-24.04/selection.json)

### Full Xel capacity workflow

Each trial searches 460 radial profiles for an 85 mL vessel, builds and checks three designs, slices their plates and creates the review. The only replacement is the volume integral. The numbers below include CAD and slicing.

| Integral | Windows | Saved | Linux | Saved |
| --- | ---: | ---: | ---: | ---: |
| Xel control | 20.31 s | 0.0% | 16.81 s | 0.0% |
| Python scalar | 19.89 s | 2.1% | 16.76 s | 0.3% |
| Go | 19.73 s | 2.8% | 16.73 s | 0.5% |
| Rust | 19.82 s | 2.4% | 16.71 s | 0.6% |
| Blood | 19.80 s | 2.5% | 16.80 s | 0.1% |

[Vessel preview](results/53174702687-1/E1-ubuntu-24.04/capacity.png) · [Windows checked vessel](results/53174702687-1/E1-windows-2025/winning-product.zip) · [Linux checked vessel](results/53174702687-1/E1-ubuntu-24.04/winning-product.zip)

### Scope and isolation

The CUDA compiler produced identical output on both systems for five entry points. These hosts had no accessible NVIDIA GPU. [CUDA compilation records](results/cuda.json) contain no device performance claim. The results describe these runners and fixtures. Mechanical strength and print fit require physical testing.

This independent repository keeps the [Run 35 source](baseline/) and the [pinned 0.40.0 commit](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/commit/37f5ca36058468fcdbf282f654da2dfbcbe9504a) in its history. All experiment code, workflows, failed attempts, raw data and verification records live here. Nothing in E1 installs or publishes a plugin.

