# Experimental Run E3

[Results](../results/E3/summary.md) · [Finalists and models](../results/E3/finalists.md) · [Search quality](../results/E3/quality.md) · [Speed](../results/E3/speed.md) · [Audit](../results/E3/verification.md)

E3 asks which search strategy finds good engineering alternatives at the same evaluation budget, how well a shortlist of five represents those alternatives and how long it takes to return verified models. All experiments use the frozen Xel snapshot from E1. There is no production deployment step.

## Search protocol

[search.py](search.py) samples 1,024 distinct designs, evaluates constraints, computes a non-dominated frontier and repeats for three more generations. A design is dominated when another feasible design is at least as good in all four objectives and better in one or more. Identical scores can correspond to different designs. Parameter ticks prevent repeated geometries in a catalogue.

The control continues sampling uniformly over the parameter ticks. The adaptive strategy generates about 20% new random proposals per generation. It uses the current frontier and winners of random weighted objectives as parents for the rest. It mixes their parameters, mutates them with a shrinking Gaussian step and clips to the declared bounds. Repeated proposals are replaced. Both searches begin with the same population for each of seeds 3101, 3102 and 3103. They may share candidates across searches. This is a fixed evaluation budget. A larger frontier can cost more to rank.

| Brief | Geometry and acceptance checks | Four objectives in order |
|---|---|---|
| Linkage | Ground 58 to 70 mm. Crank 17 to 25, rod 54 to 66, follower 45 to 60 mm. Width 7 to 13, thickness 3 to 7 mm. Two 5 mm bores per moving link. Screen crank deflection at 0.20 mm and strain at 1.2%. Require travel of at least 19 mm and point-to-bar distance of at least the larger of 11.55 mm and half-width plus 4.5 mm. | Minimise actual three-link solid volume and unbored crank deflection. Maximise minimum reference gap and endpoint travel. |
| Arm | Prismatic 80 mm arm. Solid, I, hollow box, two-cell box or cruciform. Width and height 10 to 22 mm. Wall parameter 1.2 to 3.2 mm, doubled for the cross. Check separate 12 N vertical and 6 N lateral cases with the load 5 mm past the tip. Require at most 1.5 mm deflection and 0.4% peak outer-fibre strain. | Minimise solid volume, vertical deflection, lateral deflection and larger of the two strains. |
| Vessel | Four varying inner radii, 16 mm rim radius and 17 axial stations. Radial wall 1.8 mm. Bottom 2.4 mm. Height rounded up in 0.2 mm layers. Require 85 to 85.5 mL, total height at most 95 mm, radial slope at most 0.75 and foot radius at least 22% of height. | Minimise material volume, height and diameter. Maximise foot radius. |

The linkage uses E1’s 65 poses from 30 to 100 degrees, a linear crank fixture under 8 N and a 5 mm rigid load extension. Finalists are rescreened at 1,025 poses. Gaps concern joint centres and nonincident bar centrelines. Pins, a fixed base and a complete collision model are outside this model. Arm section properties use rectangular regions and voids. Each bending plane uses an equivalent rectangle with identical second moment of area and extreme fibre distance. The audit measures the section moments directly on the STEP bodies. Both beam tests assume a homogeneous 2,150 MPa material. They exclude anisotropy, local buckling, stress concentrations, shear, creep and simultaneous loads.

## What differs between implementations

Xel calls the frozen trace, clearance, frame and frustum calculations, with NumPy blank coordinates as in E1. Scalar Python, NumPy, Go, Rust and Blood 0.0.30 run the corresponding E1 numerical kernels. The three compiled implementations are built on each platform from [the E1 sources](../e1/). All use the same Python search controller, constraints, ranker and CAD workers. The experiment evaluates these combinations, not six complete CAD rewrites.

[compare.py](compare.py) verifies computed objectives and signed margins against an independent E1 motion reference, integrated beam expressions or Simpson integration of the radial profile. The maximum absolute permitted numerical difference is 0.0000001 in the relevant units. Rounding to six decimals defines the decision precision. Each shortlist must agree in order, and candidates, feasible sets and Pareto membership must match exactly. A second all-pairs calculation checks the skyline. Higher-resolution checks use the unrounded results with a 0.0000001 feasibility allowance.

## How five are chosen

For ranking, divide the four signed costs by fixed scales. The linkage scales are 5,000, 0.2, 25 and 25. The arm uses 30,000, 1.5, 1.5 and 0.004. The vessel uses 28,000, 95, 60 and 30. Maximised quantities enter with a negative sign. Smaller scores are preferred. The first selector reserves an equal-weight compromise and adds four distinct finalists prioritising each objective with 85% weight and 5% for each other objective. Input order breaks ties. The balanced solution appears last in the fixed set.

A panel of 64 weight vectors evaluates both search strategies on the full feasible frontier and the five fixed choices. The first results motivated a follow-up. [cover.py](cover.py) replays each saved numerical matrix, retains the balanced design first and greedily adds four choices to minimise mean loss against the complete frontier for 256 training weights. It checks all six methods and evaluates the result on a fresh panel of 256 profiles. Half of each follow-up panel uses a uniform Dirichlet distribution and half uses concentration 0.4 in each dimension. Lower scores win, rounded to ten decimals. Weights and dimensions describe test assumptions. Human preference data were not collected.

## E2 optimisations and manufacturing evidence

[delivery.py](delivery.py) runs the full adaptive search with seed 3101, screens the five fixed choices, and builds and reopens every STEP on a warm two-process pool. It reuses E2’s profile extrusions, grouped bores, parallel creation and verification. A parameter-keyed cache reissues five files, then reuses four after one change. The edit varies lower-link bores from 5 to 6 mm, arm length from 80 to 82 mm or radial wall from 1.8 to 2 mm on the first design. These are geometry invalidation tests outside the optimiser. The repeat and edit costs exclude a new search. Reversed inputs also have to fail. E2 optimisations specific to unrelated features such as many identical assembly instances are outside these cases.

The [CAD checks](models.py) use analytical volumes, actual cylinder locations and sizes, arm section moments and vessel ring positions, with adaptive volume integration for arm and vessel solids. [Slicing](slicing.py) uses a coarse preview mesh and a separate fine mesh, with a shared STL and 3MF index. The print material assumption is 1.24 g/cm³ at €20/kg. The 0.4 mm nozzle, 0.2 mm layers, 15% infill and three perimeters define a generic comparison profile. Arms stand on their section, vessels on their base, and the links lie flat separately. Slicing one common set per selector and host avoids attributing the same slicer work to six different languages. Filament and time inform comparison after screening. They are not direct search objectives. No print or physical certification is claimed.

## Matched slicing retest

The Windows and Linux timing estimates differed for four vessel designs. [The follow-up](recheck.py) uses the original plate bytes from both sources, twice each on both hosts. [The surface audit](surfaces.py) checks the saved STL files with bidirectional nearest-surface sampling. It does not depend on triangle ordering. The reported distances are sampled values. They are separate from the CAD solid volume, dimensions and axis checks.

## Reproduction and isolation

Run the E3 compare and delivery workflows in this experimental repository. The coverage follow-up replays the pinned comparison archive 53214054485. The report job verifies the committed files before publishing. The same workloads run on Windows Server 2025 and Ubuntu 24.04 with two logical CPUs, single-thread BLAS and OpenMP settings, and Python 3.12. The comparison uses seed 3199 for a separate warm-up. Numerical medians span three seeds. Delivery medians use the same seed across three timed rounds after warm-up. These short hosted trials do not reliably distinguish near ties.

Local reproduction uses the E1 dependencies, Rust, Go, a C compiler and the pinned Blood and PrusaSlicer downloads in the workflows. From a complete experimental checkout with a fresh virtual environment in Bash or Git Bash, run the following. Use separate working output folders for the jobs.

```sh
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pip install -r e1/requirements.txt
python e1/build.py
E2_OUT=out3/compare python e3/compare.py
E2_OUT=out3/delivery python e3/delivery.py
E2_OUT=out3/delivery python e3/slicing.py
E2_OUT=out3/cover python e3/cover.py
E2_OUT=out3/recheck python e3/recheck.py
python e3/report.py
```

E2_OUT is inherited from E2’s measurement helper. The report reads the archived CI outputs, including raw NPZ matrices, host information, compiler versions, slicer profiles and failed-run diagnostics under results/E3. Generated Go, Rust, Blood and Python kernel sources are archived with the build logs. The original source, E1 and E2 trees are checked before the jobs run.
