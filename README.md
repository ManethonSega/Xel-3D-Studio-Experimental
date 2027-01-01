# Xel 3D Studio Experimental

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

