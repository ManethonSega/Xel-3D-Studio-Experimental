# Xel 3D Studio Experimental

## E6 · Autonomous visual criticism on Windows

Across 16 revision tasks, the experimental controller reduced mean contour error from **4.807 to 0.153 pixels** in two new views of reopened CAD models. It left all five clean controls unchanged. All six scoring implementations chose the same edits. The directed search beat random proposals 14 times and tied twice.

In a separate unlabelled comparison, the assistant preferred 14 revisions and two originals. A more symmetric clock face lost marker clarity, and a vessel that matched its brief more closely looked top-heavy. Human preferences remain untested.

[Full results and galleries](results/E6/summary.md) · [Visual review](results/E6/visual-review.md) · [Six timings and case results](results/E6/53289677711-1/summary.md) · [Critiques and STEP files](results/E6/53289677711-1/critiques.md) · [Code and method](e6/README.md)

### Median search time for all 21 cases

| Implementation | Windows ms |
|---|---:|
| Original Xel control | 472.21 |
| Scalar Python | 6,786.36 |
| NumPy | 464.64 |
| Go | 456.52 |
| Rust | 433.86 |
| Blood | 429.59 |

Blood used 9.0% less search time than Xel. The Blood and Rust ranges overlap across four passes. These times include the shared controller and preview drawing. They exclude final CAD generation and export.

## E5 · More accurate arm deflection at lower median time

E5 improved the mean absolute percentage error from **3.32% to 0.85%** across 30 deflection predictions on 15 new arm designs. The worst error fell from **12.69% to 2.14%**. The comparison uses a 3D elastic simulation. Of the 30 predictions, 21 improved and nine got worse. Doubling mesh resolution confirmed the overall improvement, with mean error dropping from 3.60% to 0.63% on that grid. Direct measurements on these printed parts are still pending.

[Verified comparison](results/E5/reports/53286344352-1/summary.md) · [Paired timings](results/E5/reports/53286344352-1/speed.md) · [All deflection errors](results/E5/reports/53286344352-1/accuracy.md) · [Sensitivity and limitations](results/E5/reports/53286344352-1/scenarios.md) · [Evidence](results/E5/reports/53286344352-1/verification.md) · [All runs](results/E5/summary.md) · [Code and method](e5/README.md)

![Paired timing and accuracy comparisons](results/E5/reports/53286344352-1/comparison.svg)

### Final matched retest

Each host ran six measured pairs per implementation after warm-up. Every median improved, with 70 of 72 individual pairs faster. Time saved is relative to the same implementation running E4 on that host. These new measurements use their own E4 controls because runner performance varies.

| Implementation | Windows E5 ms | Windows saved | Linux E5 ms | Linux saved |
| --- | ---: | ---: | ---: | ---: |
| Original Xel | 1996.03 | 32.5% | 1864.73 | 31.4% |
| Scalar Python | 2277.06 | 24.4% | 2530.68 | 23.6% |
| NumPy | 751.90 | 11.5% | 734.36 | 9.4% |
| Go | 745.19 | 10.4% | 694.04 | 8.5% |
| Rust | 726.69 | 8.0% | 674.68 | 6.2% |
| Blood | 692.19 | 8.9% | 666.76 | 6.0% |

All six implementations produced the same candidate and shortlist IDs. Each timed request searched 12,288 designs, checked 25 finalists in 1,089 scenarios, predicted coupon deflections and returned 15 freshly built and verified STEP models. The correction runs on finalist arm predictions. The separate 3D reference solves are outside the timed request. Six of eight arms and seven of nine linkages passed every scenario. The tested vessel designs still exceeded their fill tolerance under dimensional changes.

The [first paired run](results/E5/reports/53285682174-1/summary.md) showed a 1.1% Windows slowdown for the Xel control. The [retest](e5/retest.md) reused the linear response of equal-height arms within each batch. Each platform checked that change against 256 direct solves per implementation. Both complete comparisons and the earlier startup failure remain archived here.

## E4 · How fast and how accurate?

All six implementations recovered the same E3 choices and agreed on the scenario decisions on Windows Server 2025 and Ubuntu 24.04. Each round searched 12,288 designs, checked 25 finalists in 1,089 scenarios, predicted deflection for an external dataset and returned 15 verified STEP models using the E2 CAD optimisations and E3 mixed selection.

[Full comparison](results/E4/reports/53283336455-1/summary.md) · [Verification](results/E4/reports/53283336455-1/verification.md) · [All attempts](results/E4/summary.md) · [Code, data dictionary and reproduction](e4/README.md) · [Raw six-way comparison](results/E4/53282551259-1/) · [Raw 3D elasticity and motion study](results/E4/53282716034-1/)

| Implementation | Windows median ms | Linux median ms |
| --- | ---: | ---: |
| Original Xel | 2,898.51 | 1,891.21 |
| Python | 2,926.56 | 2,970.69 |
| NumPy | 828.16 | 736.65 |
| Go | 804.55 | 657.95 |
| Rust | 744.33 | 634.02 |
| Blood | 748.74 | 628.64 |

NumPy cut time by 71.4% on Windows and 61.0% on Linux relative to the control. Rust and Blood had the lowest medians, with overlapping ranges on both platforms. Medians use three rounds after warm-up. The shared 3D solver ran separately. These combinations use the same search and CAD pipeline.

**Model limits mattered more than numerical precision.** All designs met the nominal limits. Seven of nine linkages and six of eight arms passed every tested scenario. None of the eight vessels held 85 to 85.5 mL across the tested changes of up to 0.10 mm in inner radius and height. The fast arm model predicted up to 21.4% less deflection than the finest 3D mesh. Physical measurements tied to these specific designs remain pending.

### Keeping results reusable

Keep all experiment code and full results in Xel-3D-Studio-Experimental. For every run, retain the input versions, raw trials, platform details, generated models, diagnostics, checksums and verified report in Git. Give reruns their own attempt directories. Keep earlier data intact, including failed attempts. Use GitHub Actions artifacts for transfer only. Each new comparison should link the exact earlier inputs it reused. Keep experimental work out of the original repository.

## E3 · Finding and comparing five design alternatives

**Which five designs should Xel show?** E3 tested a linkage, a load-bearing arm and an 85 mL vessel. Each search evaluated 4,096 unique candidates for one brief. Windows and Linux ran all six numerical implementations. All six agreed on feasibility, the non-dominated alternatives and the five selected IDs for every matched search.

[Full E3 report](results/E3/summary.md) · [Search quality](results/E3/quality.md) · [Speed by brief](results/E3/speed.md) · [STEP, STL and 3MF models](results/E3/finalists.md) · [Cross-platform audit](results/E3/verification.md) · [Code and method](e3/README.md)

### How well did the five represent the available choices?

With identical budgets and the same shortlist method, adaptive search beat uniform random sampling in 1,948 of 2,304 paired preference comparisons, tied 93 and lost 263. This follow-up used 256 test profiles across three briefs and three seeds. The two platforms produced the same decisions and count only once.

A separate comparison held the adaptive catalogue fixed. Keeping the balanced design and choosing four others to cover varied priorities reduced the average score gap from the full frontier by **59.5%** compared with five fixed priorities. It improved 885 cases, tied 1,090 and worsened 329. The recommendation is to show the mixed set when priorities remain open and let the user return to the full frontier for a specific need.

![Fifteen alternatives drawn from the archived dimensions](results/E3/cover.svg)

### Speed at identical output

Each timed round searched 12,288 designs across the three briefs and returned 15 verified STEP results with the original fixed priorities. The table shows medians of three rounds in milliseconds. Each method used the same E2 profile construction and warm worker pool. The timings exclude common slicing and the coverage follow-up.

| Numerical implementation | Windows | Linux |
| --- | ---: | ---: |
| Xel control | 1,592.21 | 1,190.90 |
| Python | 1,706.44 | 1,434.66 |
| NumPy | 609.58 | 410.74 |
| Go | 596.82 | 372.41 |
| Rust | 563.89 | 362.38 |
| Blood | 563.38 | 360.89 |

Blood and Rust finished within 1.5 ms of one another on both systems. Their three-round ranges overlap. The NumPy workflow took about 46 ms more on Windows and 50 ms more on Linux than Blood. The largest numerical gains came from the motion task.

### A practical trade-off

In the fixed arm set, design 3197 used an estimated 5.65 g of filament and took 52 minutes to print in the slicer. Design 1493 used 9.55 g but sliced to a shorter estimated print of 48 minutes 32 seconds. Its predicted vertical deflection was 0.158 mm compared with 0.527 mm. These predictions assume homogeneous solid sections. The slicing profile used 15% infill. Physical performance and fit remain untested.

The [CSV](results/E3/finalists.csv) lists both platforms’ estimates. The largest difference was 349 seconds on vessel 952. In 32 repeat slices of eight archived files, both systems reproduced the estimate for each file exactly. The difference followed the exported 3MF. Use the same 3MF bytes for a direct slicer comparison. The [audit](results/E3/verification.md) preserves the initial failed slicer invocation and the corrected runs. E3 does not install or change the production plugin.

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

