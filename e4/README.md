# Experimental Run E4

[Results and archived attempts](../results/E4/summary.md) · [E3 design inputs](../e3/README.md) · [E2 CAD implementation](../e2/combined.py) · [Independent checks](audit.py)

E4 tests speed and accuracy together. It asks whether the six numerical implementations agree on the same designs, how close the E3 predictions are to a more detailed model, and which alternatives still meet the original limits when dimensions, load or stiffness change. It also checks beam predictions against a separate published experiment. No production code is deployed.

## Equal work across implementations

The frozen Xel functions, scalar Python, NumPy, Go, Rust and Blood 0.0.30 handle the E1 numerical operations. The native libraries are built on each platform. For the control, blank coordinates use the same NumPy adapter as in E3. All six share the Python search controller, section geometry, selection, CAD, verification, fitted coefficients and high-resolution reference solvers. These are six combinations of numerical kernels with one pipeline. They do not measure six CAD packages or six independent 3D solvers.

Each round uses the same E3 adaptive catalogue (seed 3101, four generations of 1,024 distinct candidates per brief). The fixed selector and the coverage selector must recover the exact E3 IDs and ordering. The union gives nine linkages, eight arms and eight vessels. All are checked. The mixed shortlist supplies the five delivered STEP models per brief. Holding these IDs fixed allows the fastest approach and the most accurate approach to be compared on the same output. A failed stress check remains visible, including for a delivered model.

The E2 CAD path uses profile construction with bores, two warm worker processes and exact byte reuse. Each phase writes and reopens every STEP model. Repeat reuses five files. Edit changes the first design only, increasing the first link’s bore radius to 3 mm, arm span to 82 mm or radial vessel wall to 2 mm. The other four files must remain identical. The audit rejects stale files in both directions. Model and simulation comparisons refer to the unedited geometry.

Both runners use two logical CPUs, Python 3.12 and single-thread BLAS settings. A shuffled warm-up is followed by three shuffled measured rounds. For each implementation, sum the times for the three briefs within a round, then take the median across rounds. The fresh time includes search, selection, nominal and scenario calculations, external prediction, model creation and STEP verification. Repeat and edit are CAD-only timings. The independent all-candidate audit, archive I/O, initialisation, coefficient fitting, finite element study and further resolution checks are separate. No print or slicer time is included. This is one seed and a short series on hosted runners. Small differences require confirmation.

## Scenario definitions

Dimensions are in mm, loads in N, effective modulus in MPa. Strain is dimensionless. Numerical equivalence uses an absolute tolerance of 0.0000001. E3 ranking still rounds to six decimals. Signed test margins must be at least negative 0.0000001. The perturbations are declared sensitivity scenarios, with no assigned frequencies or claim that a particular printer exhibits these errors.

| Brief | Cases per design | Changes and checks |
|---|---:|---|
| Linkage | 65 | Nominal and all 64 sign combinations of 0.10 mm changes to four centre distances, width and thickness. Evaluate 257 poses through 30 to 100 degrees. Check deflection, strain, joint clearance and travel. Independently sample 65, 257, 1,025 and 4,097 poses. |
| Arm | 54 | Nominal and all eight sign combinations of 0.10 mm changes to width, height and wall, crossed with 2,150, 1,200 and 840 MPa and load multipliers 1 and 1.25. Vertical and lateral loads act separately. For the solid section the wall parameter has no effect, so some checks coincide. |
| Vessel | 9 | Independently vary inner height and uniform radius bias by -0.10, 0 or +0.10 mm. Use the original rounded layer height as a starting point. Do not solve for a new height after perturbation. Check 85 to 85.5 mL, overall height, radial slope and foot radius. |

The linkage model screens the unbored crank under 8 N, using a 5 mm rigid extension, plus the same joint-to-bar distances as E3. The detailed STEP assembly includes bores. Sampling does not exclude contacts between samples or simulate pin joints. Arm checks use the E3 limits of 1.5 mm deflection and 0.004 strain. The lower moduli are illustrative round values near the external coupon study. They are not property measurements of the Xel parts.

## Independent validation

[elastic.py](elastic.py) uses a small-displacement, homogeneous, isotropic 3D elasticity model at 2,150 MPa and assumed Poisson ratio 0.35. Cross-section cells follow the walls exactly. A 12-node tensor-product element uses linear interpolation in each section direction and quadratic interpolation along the span, with full 2 by 2 by 3 integration. Three nested grids use 4, 8 and 16 axial elements and corresponding section refinement. Each arm has a fixed root and a rigid end plane. The 12 N vertical and 6 N lateral force cases include the equivalent moments for a load 5 mm beyond the tip. Report the work-conjugate displacement at the load point.

Controls check a unit pure moment at zero Poisson ratio against length / (modulus × second moment) for all five sections. The solver checks reactions, virtual work, residuals and increasing compliance under refinement. Last-step mesh change describes numerical sensitivity. It cannot establish physical accuracy or an exact discretisation error. The model omits print structure, joint compliance, anisotropy, local failure, large deflections, creep and buckling.

The [external dataset](source.md) covers ten printed PLA beams. For each of 50 readings, compare E3’s 2,150 MPa assumption with a fit that excludes every reading from the specimen being predicted. With x = force × length³ / (3 × second moment), fit 1/E through the origin on x and measured deflection using just the other four specimens of that material with deflection at most 10 mm. Each E1 beam call models 95 flexible mm and a 5 mm rigid extension. Adding the missing last 5 mm curvature contribution, force × 5³ / (3 × E × second moment), restores the 100 mm elastic tip. The independent reference uses the full-span formula directly. Repeated readings are correlated. Interpret this as within-study calibration only.

## Actual Xel measurements

A [separate user report](https://github.com/ManethonSega/Xel-3D-Studio/blob/3aa4bdea16c92118f10dc38942a72127fff8704e/README.md#physical-validation) records successful Xel prints. It supplies neither E3 finalist IDs nor the numerical measurements needed to score these cases. No outcome has been assigned to a specific E4 design on that basis.

[measurements.csv](measurements.csv) starts with headings only. Each observation requires an archived source file under e4/observations, its relative path in the source field, the SHA-256 of those bytes, a unique specimen and metric pair for that design, its measured value and positive uncertainty in the same units. Keep the print profile, measurement method, specimen identity, fixture and repeat information in the source record. A checksum confirms file identity only. Evidence requires review before interpretation.

| Task | Metric | Unit | Compared outcome |
|---|---|---|---|
| motion | travel or gap | mm | Endpoint travel or minimum nonincident joint clearance under the E3 definition |
| arm | vertical_12N or lateral_6N | mm | Separate E3 load-point displacement |
| vessel | capacity | mL | Internal capacity |

The importer checks identifiers, units, finite positive values, duplicates, paths and source hashes. Its controls use temporary synthetic inputs that never enter the evidence. Reported discrepancies compare directly with nominal predictions. The uncertainty is recorded separately. No physical observation is inferred from CAD, FEA or slicing.

## Verification record

The [initial report check](../results/E4/reviews/53283156896-1.txt) stopped on a variable name collision in the reviewer. After correction, the [completed verification](../results/E4/reports/53283336455-1/verification.md) replayed the same two measurement archives without changes. Both measurement workflows and the corrected review passed.

## Reproduction and data retention

Run the [six-way comparison](../.github/workflows/e4-experiment.yml) and [elastic reference](../.github/workflows/e4-elastic.yml) on this experimental repository’s main branch. Both workflows save the available evidence for each attempt, including diagnostics on failures. The [review](../.github/workflows/e4-review.yml) has pinned input run IDs in [report.py](report.py). To review a different pair, point RUNS at those exact archived attempts. Review checks that the executing source matches those runs. A new review publishes its own numbered report and updates the index. All data stay in this repository.

For local replay from a complete checkout, use the toolchain versions and compiler steps in the workflow, with Bash or Git Bash and a fresh Python 3.12 environment.

```sh
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pip install -r e1/requirements.txt
python e1/build.py
E2_OUT=out4/experiment python e4/experiment.py
E2_OUT=out4/elastic python e4/elastic.py
python e4/report.py
```

Local timing files are kept apart from CI inputs. The report reads the committed, pinned attempts and uses a separate local report directory. Use a fresh checkout for a second local report to retain the first one.

### Raw data dictionary

* Each attempt under results/E4 includes run.json, SHA256SUMS and platform subdirectories. The CI ID and attempt number identify the run. The manifests include all archived files except the manifest itself.
* trials.json contains all phase clocks in milliseconds, process RSS snapshots in MiB where recorded, IDs, solver errors, STEP checks and per-file hashes. Each SHA-256 maps to a .step entry in models.zip. Repeated identical bytes are stored once per host. The five hashes follow mixed selection order.
* Load the NPZ archives with NumPy and allow_pickle=False. Each trial stores genes in E3 ticks, objective and margin columns as in e3/search.py, feasible IDs, Pareto IDs, dense checks, scenario inputs, values and margins. Arm trials also contain the two coupon predictions per reading. Reference arrays preserve the independent values. The named CSV columns in the report give the scenario field order and units.
* The elastic archives include section node coordinates, faces, cell sizes, axial stations, nodal displacements, root reactions, tip motion, loads, balance and work matrices. The last axis of nodal_mm identifies vertical, lateral and pure moment cases. resolution.npz stores deflection, strain, gap and travel for every tested motion grid.
* The original E3 STEP, STL, print profiles and 3MF inputs remain under [results/E3](../results/E3/). E4 measures new STEP production and checks without repeating identical slicing.
