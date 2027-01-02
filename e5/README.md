# Experimental Run E5

[Published results and attempts](../results/E5/summary.md) · [Frozen test plan](plan.md) · [E4 engineering baseline](../e4/README.md) · [E3 design inputs](../e3/README.md)

E5 tests whether a faster pipeline can afford a better estimate of arm deflection. The two main tests ask whether the mean and worst deflection errors decrease on new geometries, and whether every implementation matches or improves its own E4 median wall time on each platform.

The [first complete test](../results/E5/reports/53285682174-1/summary.md) recorded a 1.1% regression for the original Xel implementation on Windows. The [retest protocol](retest.md) explains the scaling optimisation added in response. The accuracy fit was held fixed. The links above point to the result index, including the first comparison, the retest and the earlier startup failure.

## What changes in E5

The frozen Xel functions, scalar Python, NumPy, Go, Rust and Blood 0.0.30 still evaluate the E1 numerical kernels. The control uses the E3 NumPy blank adapter. Every implementation uses the same search controller, section correction, CAD workers and independent reference checks. This measures the effect of numerical implementation within a shared pipeline. Each compiled library is built on its host.

* **Search.** Each adaptive generation retains the previous non-dominated candidates and compares them with the incoming batch. Previously dominated designs remain dominated when more candidates are added. Candidate IDs stay in generation order. The full feasible set, original scores and every design remain available for inspection.
* **Motion.** Lengths determine the motion path. Width and thickness determine the blank and affect the load response and clearance threshold. Evaluate each unique four-length path once per scenario batch, compute beam response for the distinct crank sections and expand to every original case. The 257 poses, all 585 scenario rows and the acceptance limits are unchanged.
* **Linear response reuse.** Evaluate each distinct arm height with its own implementation, then recover the response for each load, breadth and modulus through linear scaling. Verify this against 256 additional direct responses per implementation per platform. This optimisation applies only to the 80 mm straight, linear, prismatic arm.
* **Arm.** Keep the original estimate. Apply a correction to vertical and lateral deflection on the finalist scenarios using the actual section shape. Fields for nominal search costs and strain remain unchanged. Preserve both the original and revised pass/fail results. The calibration applies to the E4 fixture only.
* **Vessel.** Keep the 85 to 85.5 mL requirement. Invert the volume equation to determine the radius-error interval that meets the target at fixed height. Also compute a lower bound on capacity variation under the tested ±0.10 mm radius bias. The audit substitutes both endpoints into a separate 17-station integration.
* **Delivery.** Preserve E2 profile construction with bores, two warm CAD worker processes, exact byte reuse on repeats and one-model rebuild on edits. E5 starts fresh builds as each shortlist becomes available while the controller runs its remaining checks. The user-facing elapsed time includes waiting for the last reopened STEP model. Repeat and edit timings are reported separately.

The comparison keeps identical E3 selections so both versions return the same geometry. The new estimate is a second check after selection. It does not silently change the original Pareto front or optimise the search for a different objective.

## Calibration and independent test

The development input is the [E4 Linux full-resolution arm archive](../results/E4/53282716034-1/elastic-ubuntu-24.04/elastic.json), eight sections with two load directions. The original fixture has a clamped root, 80 mm length, a 5 mm rigid load extension, separate vertical 12 N and lateral 6 N loads, modulus 2,150 MPa and Poisson ratio 0.35. Linear response is assumed. The numerical fit does not measure a material property of an actual print.

[solver.py](solver.py) uses a small two-dimensional mesh of the actual section. Bilinear cells assemble a scalar Laplacian K with two centred coordinate loads B. Solve K U = B after removing the constant mode. For each bending direction, let J be the corresponding diagonal of BᵀU, I the bending second moment, A the area and L the length. The two dimensionless inputs follow from the section and the bending span.

1. A shear compliance estimate, (J / I) × 2(1 + ν) × 3L / ((L + 5)³ − 5³).
2. A section slenderness measure, 12I / (A L²).

The target is the ratio of the E4 fine-mesh prediction to the fast beam prediction, minus one. Fit two coefficients by ordinary least squares without an intercept. The corrected value multiplies the original prediction by one plus the weighted sum of the inputs. The fit record also contains leave-one-geometry-out coefficients. The method is empirical. It was chosen using E4 data, so only new geometries count towards the primary accuracy comparison. The fit, formula and evaluation rules were [fixed before scoring](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/commit/19541113f3e59eca21a492096cf51ab3d5bb068f).

[holdout.py](holdout.py) generates three new envelopes for each of five section types with seed 55057. It excludes training geometries and evaluates both directions for every section. The reference uses the E4 full 3D linear elastic solver with levels 1, 2 and 4. The primary metric is the mean of absolute differences divided by the level 4 deflections, expressed as a percentage. The other primary check is the largest of those errors. The test set contains 30 responses. Counting each host and implementation as a new specimen would exaggerate the evidence.

[refine.py](refine.py) independently assembles a quarter-domain model for each direction using the symmetry planes of the centred load. It eliminates internal planes by static condensation, combines identical slabs by doubling, solves the two end-plane degrees of freedom under a quarter load and recovers the displacement field. It checks equilibrium and work. The level 4 result must reproduce the full-domain model before interpreting the level 8 refinement. The two levels use 16 and 32 axial elements respectively with proportional section refinement. Both solves assume the same idealised material. Neither can establish real print stiffness, anisotropy, creep, strength or safety.

The [E4 external coupons](../e4/source.md) form a separate exploratory check. E5 uses each specimen’s first observation to estimate its own compliance and predicts its other four readings. Comparisons on the same remaining readings include the original constant modulus and the E4 estimate derived from the other specimens. The primary subset excludes deflection above 10 mm. The first-reading method needs an actual measurement of the specimen and is unsuitable for predicting an unseen print without that input.

## Timing protocol

[paired.py](paired.py) invokes [pipeline.py](pipeline.py) in a single process per host with two logical CPUs, single-thread BLAS and a common two-process CAD pool. Each implementation runs one warm-up pair and six measured pairs. The order of implementations is shuffled deterministically. Each pair alternates which version goes first across rounds. Fresh E4 uses the original search, numerical screens, E3 selector and serial scheduling of CAD batches. E5 uses the changes above. Both are timed with the same outer wall clock. Do not compare directly with historical times from another machine.

Each round includes 12,288 candidate designs, 25 finalists, 1,089 scenario checks, 100 original coupon predictions and 15 newly constructed and reopened STEP models. E5 includes the additional predictions. Raw artifact capture, cold startup, compilation, fitting the two coefficients, independent replay and the separate high-resolution simulations are excluded. Results cover these three briefs and one search seed. Six pairs are too few to establish a universal ranking. The median saved percentage is 100 × (1 − median E5 / median E4).

## Reuse and reproduction

Use the [holdout](../.github/workflows/e5-holdout.yml), [refinement](../.github/workflows/e5-refine.yml) and [paired measurement](../.github/workflows/e5-bench.yml) workflows in this experimental repository. Each publishes full results under its own GitHub run ID and attempt. The [verification workflow](../.github/workflows/e5-review.yml) reviews pinned attempts in [verify5.py](verify5.py) and writes a numbered report. Pin new input IDs explicitly when repeating the comparison. Preserve earlier attempts.

For a local run in a complete checkout, use Python 3.12 and the compilers used in the workflow. From Bash or Git Bash in an isolated environment, use separate output directories.

```sh
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pip install -r e1/requirements.txt
python e1/build.py
E2_OUT=out5/holdout python e5/holdout.py
E2_OUT=out5/refine python e5/refine.py
E2_OUT=out5/bench python e5/paired.py
python e5/report5.py
```

The report reads committed measurement directories. A local review uses a separate local report ID. The reviewer expects the original commit history and checks the recorded source versions.

### Raw evidence

* The attempt manifest covers raw outputs, environment, compiler details when relevant, source IDs, generated kernels, diagnostics and the run status. The failed pre-timing attempt remains available. GitHub artifacts serve only as an intermediate transfer.
* Each trials.json entry records version, implementation, order, round, elapsed wall time and per-brief stages. The task’s npz field identifies arrays/<hash>.npz. Identical arrays are stored once per host after measurement. Use numpy.load with allow_pickle=False. Genes are in E3 ticks. Metrics, inputs, margins and original outputs follow the [E4 dictionary](../e4/README.md). Additional arrays include section factors, updated values and margins, distinct motion input counts, radius intervals and first-reading predictions.
* The five ordered model hashes for each brief map to entries in models.zip. Identical STEP bytes share one entry. Fresh artifacts are first generated from scratch. No model or result is read from the archive during a timed call. Repeat and edit regression checks are stored for the first measured pair.
* The predictions files contain each implementation’s two estimates on the new sections. The two mesh archives retain parametric dimensions, coordinates, connected cells, displacement fields, residuals and timing. For full-domain files, the final field axis indexes vertical, lateral and pure moment cases. For the quarter model it indexes vertical and lateral cases. The signed errors in deflections.csv use (prediction / reference − 1) × 100.
* The verification report links the full numerical and geometry evidence. Each review has its own manifest. Keep these records in Xel-3D-Studio-Experimental with the code that generated them.
