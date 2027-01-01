# Experimental Run E2

[Results](../results/E2/summary.md) · [Matrix](../results/E2/matrix.md) · [Techniques](../results/E2/techniques.md) · [Family examples](../results/E2/families.md) · [Verification](../results/E2/verification.md)

E2 measures how long it takes to compare designs, generate geometry and return checked files. The frozen [Run 35 source](../baseline/) and [E1 harness](../e1/) provide the comparison. Experimental changes are confined to this repository. There is no production installation or publication step.

## Six implementations, five geometry routes

[The matrix](matrix.py) uses the E1 seed 35001. All six paths evaluate 1,000 four-bar candidates at 65 poses and screen geometry, motion, clearance and linear beam response. E1’s independent reference uses the law of cosines, point-to-segment distances and integrated bending moments. Every selection must agree with the reference, including the feasible set, Pareto set and five selected IDs. The five choices are screened again at 1,025 poses.

* Xel runs the frozen trace, clearance and beam functions. As in E1, NumPy supplies the rectangular blank coordinates for this control.
* Python evaluates the scalar equations. The NumPy version evaluates the batch by columns.
* Go, Rust and Blood 0.0.30 run as compiled CPU libraries using the E1 interface. The same Python harness handles selection, calls into CAD and checks all six methods.

[The adapters](geometry.py) make the same three individual links for each of five selected layouts. The three STEP paths use direct OCCT through OCP, CadQuery and build123d. All three share the OCCT kernel and use common STEP exchange. Their construction strategies also differ. Manifold uses mesh subtraction. CGAL performs constrained planar triangulation, with E2 generating the extrusion walls and end faces. These are five implementation paths, with two distinct output formats.

The matrix checks STEP validity, size, bore positions and areas, and analytical volume to 0.00001 mm³. Its mesh paths use 96 segments per bore, check topology, bore polygon coverage and volume against the polygonal reference, and also report deviation from circular bores. They cannot substitute for analytic STEP in a CAD comparison. Separately, each implementation reruns the original E1 assembly test.

The time budget uses batches of ten and counts only batches completing verification within 50 ms, up to 1,000 designs. The accuracy test refines 100 trajectories until the maximum midpoint interpolation error is at most 0.01 mm for the tested midpoints. Reference data are prepared outside that timer.

## Fifteen experiments

[Tests 01 through 14](techniques.py) run at two sizes. Each uses the operation it can change. They include profiling, geometry reuse, dependent rebuilds, parallel creation, Boolean batching, fillet batching, sketch reuse, STEP sharing, shared STL and 3MF indexing, adaptive previews, assembly instances, memory streaming, geometry alternatives and parallel validation. Profiling measures overhead. Mesh export and preview check output identity for the final model. The streaming comparison serialises the same binary STL data and matches digests in fresh worker processes.

[Test 15](combined.py) repeats the 1,000-design search for every front end. It compares an original cut-based build with an extruded multi-hole profile, a two-worker pool and request-local STEP reuse. NumPy also runs the profile alone and serial reuse. Each comparison goes through a fresh build, an unchanged repeat and a bore edit with one invalidated layout. Cache keys include size, pose, radius and construction version. Every STEP is reopened, including cache hits. This tests 14 configurations in three states. The technique experiments are separate from the 30 matrix cells. Applying every technique to every cell would mix tasks such as STL streaming and exact STEP exchange.

[Ten additional families](families.py) test two complexity levels, repeat requests and separate edits. They include a vent with 1,000 through-bores and a 150-part assembly. Dimensions, volume and solid count are checked after STEP exchange. The models are geometry fixtures. Functional design qualification, slicer validation and physical prints are outside E2.

## Precision follow-up

The default volume estimate for the three-turn threaded parts differed across platforms even though local STEP checks passed. [The thread experiment](threads.py) reads the original STEP files from both hosts on each system. It also regenerates both lengths and pitch edits, checks both solids before and after exchange and records adaptive integration at two precisions. The [thread report](../results/E2/threads.md) keeps the original measurements alongside the follow-up. It uses the same cross-platform volume tolerances, now applied per body as well as to the total. The additional integrations are outside the original end-to-end times.

## Timing and evidence

The Windows Server 2025 and Ubuntu 24.04 jobs use Python 3.12. The benchmark process is restricted to two logical CPUs, with single-thread settings for OpenMP and BLAS. The initial round is retained separately. Medians use three more rounds, with seeded rotation or alternating order. Family edits are single verification observations. Read times within the same job. Runner hardware and host load can vary between jobs. The clocks exclude dependency installation, imports and compilation. Parallel steady-state measurements use a warm pool. The numbers are elapsed time to checked output on the runner, excluding end-user UI and network latency.

Each run folder has job logs, package information, host details, input commit IDs, raw observations, retained samples and file digests. The [collector](collect.py) keeps failed attempts. [The report](report.py) uses the latest successful archive for each experiment. [The model audit](check_samples.py) reloads the files from both hosts on Linux, checks reference positions independently, and requires deliberately wrong bore sizes to fail.

## Reproduce

From the repository root, use 64-bit Python 3.12, Rust, Go with a C compiler, Clang and curl. The E1 build retrieves and verifies the pinned Blood compiler. Use a fresh virtual environment and the same thread settings as the workflows. Use separate output folders for each job so logs and host records remain distinct.

```sh
python -m pip install -r e2/requirements.txt
python e1/build.py
E2_OUT=out2/matrix python e2/matrix.py
E2_OUT=out2/techniques python e2/techniques.py
E2_OUT=out2/combined python e2/combined.py
E2_OUT=out2/families python e2/families.py
E2_OUT=out2/threads python e2/threads.py
```

These commands use Bash, including Git Bash on Windows. The [Actions workflows](../.github/workflows/) are the reference run instructions. Run the four main E2 measurements and the thread follow-up, then wait for the archives before starting E2 evidence verification. The thread remeasurement reads the fixed original family archive from run 53182474347 for comparison. The workflows guard the repository name and only archive to the experimental main branch.

Run `python e2/report.py` on a complete checkout to recompute the tables with the standard library. Run `python e2/check_samples.py` with the dependencies installed to also verify retained geometry, test negative controls and refresh the audit.
