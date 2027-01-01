# E1 test protocol

[Summary](README.md) · [Frozen source](baseline/) · [All runs](results/) · [Test history](HISTORY.md)

## What is timed

Use the numbers for the question they answer. All CPU comparisons within one OS use the same job, processor, dimensions, float64 inputs and quality checks. Windows and Ubuntu use separate GitHub-hosted machines. Their relative times cannot isolate the effect of the operating system.

| Question | Measurement | Included in the timer |
| --- | --- | --- |
| Which implementation evaluates the same equations fastest? | [Kernel definitions](e1/kernels.py), four operations, 10, 100 and 1,000 designs | A call from Python into a preallocated batch. Geometry, motion, clearance, bending and their combined time are recorded separately. |
| How does this compare with current Xel routines? | [Reference and adapters](e1/cases.py), shared outputs | Setup and three results from Xel's general trace, clearance and beam functions, versus a batch of specialized equations. |
| How much fits in 50 ms? | [Fixed time](e1/bench.py), three trials | Prepare batches of ten, evaluate, verify and screen. The timer discards the last batch if it crosses the deadline. Counts stop at 1,000 unique candidates. |
| How quickly is a target accuracy reached? | [Nested grids](e1/bench.py), first 100 designs | Starting at nine poses, double the intervals until the worst linear midpoint error against the independent analytical solution is at most 0.01 mm. The target samples are precomputed. |
| Is parallel execution worthwhile? | One and two processes on 1,000 candidates | Reused worker pools, prepared batches, feature extraction and collection. Pool startup is outside the measurement. |
| Is design comparison faster? | [Shortlist](e1/selection.py) | Screen 1,000 candidates, verify results, rank trade-offs, recheck five choices at 1,025 poses, build five layouts and reopen the STEP files. |
| Does the full Xel operation finish sooner? | [Capacity](e1/pipeline.py), Run 35 | Xel samples 460 profiles for an 85 mL vessel, selects three, builds solids, reopens STEP, checks capacity, produces STL and 3MF, slices each, ranks, packages and renders the review. Only the volume integral changes. |

The shortlist is an experimental use of the pinned Xel routines. The capacity task calls the original [invent.main](baseline/native/invent.py) in a temporary working directory. Xel's desktop host, model interpretation, installation, UI and download time are outside both tests.

## Calculation and screening

[The fixture generator](e1/cases.py) uses seed 35001. All 1,000 variants share a planar four-bar topology. This tests parameter exploration within one family. It gives no evidence about inventing novel topologies. Catalogue columns contain ID, ground spacing, crank, connecting rod and follower lengths, width, thickness, blank volume, displacement, strain, minimum centerline distance and output travel. Dimensions are millimetres. Volume is mm³.

- Each path uses 65 poses from 30 to 100 degrees. The experiment compares circle intersection with an independent law-of-cosines solution. Clearance uses distances to nonincident bars and the short-link guard from Xel. The independent calculation uses perpendicular projections and endpoint distances.
- The rectangular blank has eight corners. Its **unbored** volume is the material proxy. The bending check is for this blank in an ideal fixture with 8 N, 2,150 MPa and a 5 mm rigid extension. A closed-form beam result is compared with the original frame solver. There is no material testing, fatigue analysis or physical strength certification.
- A candidate needs displacement below 0.20 mm, strain below 0.012, centerline clearance at least 11.55 mm, output travel at least 19 mm and enough space for the actual bar width. These are E1 test conditions only. The width check is redundant within the sampled range.
- The Pareto frontier contains choices no other candidate improves on in at least one objective without worsening another. Minimize blank volume and deflection, maximize clearance and travel. Start with the lightest blank and repeatedly take the frontier point farthest from the selected set in normalized six-dimensional parameter space.
- Each STEP layout contains three distinct bored links in their first pose. Check validity, three solids, six cylindrical faces and agreement with analytical volume within 0.00001 mm³. These are comparison layouts without mounting hardware. They are unsuitable for inferring the strength or printability of a complete mechanism.

## Fairness and tolerances

[Source generation](e1/kernels.py) translates the same arithmetic into scalar Python, Go, Rust, Blood and CUDA. Native CPU libraries receive contiguous arrays through a C ABI. [The build](e1/build.py) records generated source and checks each CPU implementation against scalar Python. A separate vectorized NumPy path controls for the benefit of batching within Python. Xel's general beam and motion routines solve a broader problem. Speed differences from those routines include specialization. Use the same-equation measurements to compare languages.

E1 rejects non-finite results or absolute deviations above 1e-9 for motion and clearance, 1e-11 for beam response, and 1e-8 for coordinates or blank volume, in their corresponding units. Five deliberately corrupted results cover all four operations and NaN. [The regression checks](e1/audit.py) also require exact equality for every volume integral captured from Xel's 85 mL search.

Within a platform, all three vessel profiles must match exactly. Dimensions, volume, capacity, filament, support and rank use absolute tolerance 0.00001 plus relative tolerance 1e-7. The preferred option must match. Across platforms, all three reopened designs must agree within 0.001 mm in dimensions, 0.01 mm³ in volume and 0.001 mL in capacity. The winner, feasibility decisions, Pareto frontier, selected IDs and accuracy refinement level must agree. File timestamps can change binary hashes between builds.

## Interpreting speed and resource use

Five numerical samples follow a warmup. Very short calls repeat within each sample to reduce timer noise. Each full workflow rotates execution order and takes the median of three measured trials per method after one warmup. Speed factor equals baseline time divided by measured time. Percentage saved equals 100 times one minus the measured time divided by the baseline time. Small differences inside run-to-run variation remain inconclusive.

JSON retains wall time and process CPU time per numerical sample and sampled resident memory across the process tree. Parent CPU excludes children. Peak memory includes the test harness and worker startup, can double-count shared pages and can miss brief peaks. The same worker limits apply across languages. Use [the exact build environment](.github/workflows/e1.yml) to interpret compiler versions. No cross-host speed ratio is a hardware-independent property of a language.

GPU execution uses CuPy when an NVIDIA device is available. The CUDA path includes host transfers. GPU telemetry covers the device and is sampled, not attributed to an individual kernel. [Offline compilation](validation/cuda.py) checks five PTX entry points independently on both systems. A compiler pass cannot measure GPU throughput or establish runtime correctness.

## Reproduce

Use the **E1 identical outcomes** workflow on this experimental repository's main branch. Both measurement jobs have read access only. The final job writes the outputs back into a new results directory, including evidence from failed attempts. Run **E1 evidence verification** to independently check complete archives. The original source never needs a writable remote.

For a local run use Python 3.12, Git, Go with CGo and a C compiler, Rust, LLVM and an x64 system. Windows needs Visual Studio C++ build tools. Follow the workflow for Linux shared libraries. The build downloads and checks Blood 0.0.30 and the capacity test checks PrusaSlicer 2.8.1. Use a fresh checkout with the same BLAS and OpenMP thread settings as CI.

```sh
python -m pip install -r e1/requirements.txt
python e1/build.py
python e1/audit.py
python e1/bench.py
python e1/selection.py
python e1/pipeline.py
```

Local results go to the ignored out directory. For optional GPU execution install a CuPy build compatible with the host's CUDA runtime before running the benchmarks. All Python adapters and patches are local to the test process. No production install, plugin publication or automatic merge is part of E1.
