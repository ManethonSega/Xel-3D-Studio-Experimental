# Run 36 | What would count as success?

[Design](plan.md) · [Task checklist](todo.md) · [Prior evidence](../README.md)

**Proposed tests. No Run 36 measurements yet.** Percentages in the target column are proposed engineering goals. Freeze tests, thresholds, fixtures and reference outputs before timing the candidate. Keep failed attempts and record any protocol change as a new attempt.

## Three different comparisons

| Comparison | Hold constant | Question |
|---|---|---|
| A. Matched production | Same production revision, host, seed, input, proposal order, number of delivered designs, settings and mandatory verification. Run the existing policy and compare it with optimised execution of that policy. | How much time does an existing user save for the same result? |
| B. Research replay | Frozen E1 to E6 inputs, fixture-specific search budget, target geometries, checks and output count. Run archived controls and candidate adapters side by side. | Did the numerical, engineering and visual algorithms transfer correctly? |
| C. New capabilities | Same brief and explicit preferences. Compare the old policy, mixed selection and an equal-budget random control. Report time to first verified design, third design, final set and adoption. | What extra choice or quality does the new policy buy, and what does it cost? |

Never divide a three-result time by a five-result time and call it a speed gain. Distinguish fewer results from faster execution. Compare the same completed output count or label the case unmatched. Include unmatched and failed cases in the completion table. Count one decision per unique geometry or brief when platforms agree.

## Timing protocol

- Pin the production revision, builder, package, native engines, dependency versions, slicer profile and input hashes. Record platform, CPU, RAM, worker count, thread settings, free disk and available GPU. Use Windows Server 2025 x64 and Ubuntu 24.04 x86-64. Pair control and candidate on the same host. Do not compare raw time from separate historical runners.
- Time five independent cold launches per variant with no session cache. Separate first installation and dependency downloads from cold starts. For warm tests perform one untimed warm-up, then ten measured pairs per workload. Alternate control-first and candidate-first. Isolate their caches. Reset artefacts for fresh jobs. Preload exactly the specified study for repeats and edits. Measure worker startup and cleanup.
- Report all individual values, median, observed range, paired wins, peak process-tree memory, failures and timeouts. Publish per-platform medians. Time saved is `100 × (1 − candidate median / control median)`. Speedup is `control median / candidate median`. Report matched outputs, baseline choice and denominator next to every headline.
- Clock numerical screening, selection, CAD, STEP write and reimport, mesh, preview, plate packing, slicing, report, project commit and UI readiness separately. Also record elapsed wall time across overlapping stages. The exact benchmark ends at the last required inspection. The packaged workflow ends when the correct saved project and downloads can be opened. Report conversational latency separately if observable.
- For a reproducible slicer comparison feed the exact same 3MF bytes and printer profile to each version. Also test each generated package independently. Preserve differences between file generation and slicer behaviour. Never skip an expensive verification step to meet a target.

### Proposed performance targets

| ID | Matched workload | Windows target | Linux target | Prior evidence |
|---|---|---:|---:|---|
| P1 | 1,000 linkage candidates to five verified fresh STEP layouts | ≥45% less time | ≥45% | [E2](../results/E2/summary.md), 50.4% and 54.3% with NumPy plus CAD changes against original Xel |
| P2 | Same inputs, fresh search, five reused and reopened layouts | ≥60% | ≥60% | E2, 71.7% and 68.1% |
| P3 | First layout lower-link bores change from 5 to 6 mm, four outputs unchanged | ≥55% | ≥55% | E2, 65.2% and 66.2% |
| P4 | 12,288 candidates, 25 finalists, 1,089 scenarios, 15 fresh verified STEP models | ≥55%, aim for 60% | ≥55%, aim for 60% | [E5](../results/E5/reports/53286344352-1/speed.md), 62.3% and 60.6% against the Xel path in E5 |
| P5 | Edit a plate and pin in the 150-component assembly with all checks | ≥40% | ≥40% | [E2](../results/E2/techniques.md), 59.3% and 48.4% |
| P6 | Adaptive preview mesh only, full export unchanged | ≥70% | ≥70% | E2, 80.2% and 86.3% |
| P7 | Shared STEP exchange and verification of 24 parts | ≥45% | ≥45% | E2, 67.4% and 55.2% |
| P8 | Packaged Run 35 workflows at the same result count, including slicing and save | Measure actual gain | Measure actual gain | No established whole-product percentage |
| P9 | Five-way comparison, visual revision, cold startup, memory and first install | Report cost | Report cost | Distinct workloads, no inherited percentage |

P1 to P7 use the corresponding research controls. P8 is the production claim. Report every single and combined brief separately. For P8 flag a per-brief warm median slowdown above 5%, cold slowdown above 10% or peak process-tree memory increase above 10% for investigation. Repeat a flagged comparison on a fresh matched host. Disable the change for the affected route if the regression persists without a documented reason. A missed performance target cannot justify a lower accuracy standard. An inconclusive speed result stays inconclusive.

## Correctness and quality matrix

Run each automated row on both systems. For Q1 to Q7 reuse the archived six-way outputs as regression evidence. Rerun the frozen Xel and NumPy paths in the candidate comparison. Rebuild any additional back end only if it is proposed for shipment or needed to resolve a disagreement. Keep all existing tests intact for the default mode. Add separate tests for changed behaviour.

| ID | Input and independent check | Required outcome |
|---|---|---|
| Q1 | [E1](../results/53174702687-1/README.md) motion paths, 1,000 catalogue entries, 65 poses and near-boundary inputs | Restore IDs 535, 567, 863, 377 and 428 in compatibility replay. Worst midpoint error ≤0.01 mm. No changed feasibility after reference recheck. |
| Q2 | [E2 audit](../results/E2/verification.md), ten CAD families, four wrong-bore cases, threaded screw and nut at both pitches | Reject all deliberate mismatches. Reopen and verify all selected STEP files. Reproduce the [thread audit](../results/E2/threads.md) within its existing tolerances. Use both relative precision settings, 10⁻⁶ and 10⁻⁸. Require a difference below 0.002 mm³ per body and cross-platform agreement at 10⁻⁵ relative or 0.001 mm³ absolute. Record adaptive integration cost. |
| Q3 | [E3](../results/E3/quality.md), three briefs, three seeds, 256 test profiles. Compare fixed and mixed selections on the same frontier. | Reproduce the archived result before policy changes. Proposed new-policy goal ≥45% lower average gap than fixed and more wins than losses versus random. Record ties and per-family losses. |
| Q4 | [E4](../results/E4/reports/53283336455-1/summary.md), 9 linkages × 65, 8 arms × 54 and 8 vessels × 9 scenarios | The frozen control for seed 3101 reproduces 7/9, 6/8 and 0/8 robust passes respectively. Show all 1,089 outcomes. Explain every revised classification independently. No failing vessel labelled robust. |
| Q5 | [E5](../results/E5/reports/53286344352-1/accuracy.md), 15 unseen-at-fit sections, two loads each. Repeat the direct-response and finer mesh checks. | Reproduce baseline and corrected errors at archived reporting precision. For a fresh locked set of 15 further sections within scope, target mean absolute percentage error ≤1%, maximum ≤3%, better mean and worst error than uncorrected. Report every regression. |
| Q6 | [E6](../results/E6/53289677711-1/summary.md), 12 reference revisions, four symmetry revisions, five controls, 45 proposals per task and the original random baseline | Replay original Windows results. On each host independently require all five controls unchanged, 16/16 lower two-view contour error for the original protocol, and valid reopened solids. Investigate different camera or raster behaviour. |
| Q7 | Revised visual policy, DM2, V2, deliberately asymmetric briefs, infeasible edits and unrelated control geometry | Preserve protected features and marker scale for symmetry-only edits. Retain the original when no permitted edit helps. Report every before/after pair, camera scores and rejected proposal. No automatic claim of improved taste. |
| Q8 | [Run 34](https://github.com/ManethonSega/Xel-3D-Studio/blob/3aa4bdea16c92118f10dc38942a72127fff8704e/tests/run34.py), [Run 35 single](https://github.com/ManethonSega/Xel-3D-Studio/blob/3aa4bdea16c92118f10dc38942a72127fff8704e/tests/run35.py) and [combined](https://github.com/ManethonSega/Xel-3D-Studio/blob/3aa4bdea16c92118f10dc38942a72127fff8704e/tests/run35_combined.py) | Pass ten fitting briefs, ten single-goal and ten combined trials plus their negative cases. Check joint interfaces, travel, cavity, flexures, bed fit, slicer outputs, download, restart and recall. |
| Q9 | Old saved studies and requests for 1, 3 and 5 alternatives, too few feasible designs, no solution, duplicate candidates, malformed count, pick 4, stale proposal and wrong image | Default behaviour remains compatible. Deliver five unique checked designs when five pass and are requested. Invalid selections fail before saving. Restore old projects without migration loss. |
| Q10 | Worker exit, cancel, interrupted commit, low disk, two simultaneous studies, corrupt cache, changed engine, material, unit, nozzle and profile | No stale reuse, cross-study data, orphan workers or partial saved project. A serial retry produces the same verified result or a specific failure. Compare each recovered project to a clean build. |
| Q11 | Exact packaged binaries in standalone editor, local plugin protocol, browser bridge and supported desktop clients | Exercise create, open, revise, compare, adopt, undo, export, print preparation, recovery and reprint. Capture screenshots and package hashes. Identify actual client checks separately from protocol or browser simulations. |

### Independent transfer tests

Freeze a manifest of 12 new measurable briefs after the implementation commit and before first scoring. Use three single-function studies, three combined moving products, two tight-tolerance vessels, two intentionally asymmetric reference designs and two impossible combinations. Include at least one request outside the E5 calibration range. Provide dimensions, tolerances, material, printer profile, protected features and an independent acceptance gauge for each. Publish the exact manifest with the attempt. The solver must not read the gauge answers or branch on fixture IDs.

For the ten feasible tasks report valid completion, verified design count, preferred trade-off, independent measurements and all failures. Require every advertised pass to meet its stated constraints. Both impossible tasks must fail cleanly without a project. Treat a failed supported task as an integration issue. Report unsupported domains explicitly. Freeze a new evaluation set if a failure is used to tune the implementation.

### Visual and physical evidence

For independent taste feedback, generate randomised A/B sheets with hidden labels, allow ties and retain choices before revealing the key. Include original and revised versions of new designs. Report the number of people, preferences by design, ties and disagreements. Keep assistant and human results separate. Without human ratings describe measured reference fit or symmetry only.

For physical validation, export a print pack with at least three in-scope arm sections spanning the calibrated range, a linkage and a vessel. Retain the exact 3MF, material lot, orientation, wall count, infill, printer profile, dimensions and measurement uncertainty. Use three specimens per design. Record displacement under the specified fixture conditions, motion/clearance and filled mass with tare and fluid density. Compare predictions with each specimen. Record leakage separately from capacity. If the test fixture, material or print construction differs from calibration, flag it as a different condition. Leave unmeasured rows pending. Simulation results alone cannot support a measured print-accuracy claim.

## Build, evidence and decision

Base the automation on the [Run 35 workflow](https://github.com/ManethonSega/Xel-3D-Studio/blob/3aa4bdea16c92118f10dc38942a72127fff8704e/.github/workflows/run35.yml). Build with the pinned prerequisites, verify binaries and editor assets before testing and run the existing workflow checks plus Run 34 and the new suites. Include projects, CAD, assembly, structural, creative, reference, direction, fitting, live editor, plate, packaging and recovery tests. Exercise Windows and Linux paths even where the previous workflow ran a check only on Linux. Record explicit skips and dependencies. A skipped check is not a pass.

Archive each attempt to `results/Run36/<run-id>-<attempt>/<platform>/` in this repository. Include source and baseline SHAs, candidate patch and build manifest, package records, inputs and seeds, command logs, raw timings, decisions, tolerances, full scenario rows, catalogue, masks, before/after views, STEP/STL/3MF, slice summaries, project recovery evidence and errors. Keep checksummed archives in Git, split large files into restorable parts if needed and verify extraction. Use only synthetic or explicitly authorised fixtures. Keep manifests free of credentials and personal paths. Publish a stable index with links to successful and failed attempts. A separate clean checkout must verify every digest and recompute each summary.

| Decision | Rule |
|---|---|
| Ready for release review | Both platforms pass applicable correctness, package and rollback tests. Required client tests are documented. Report which performance goals were achieved. Claim savings only for measured scopes. |
| Partial candidate | Isolate a failing or inconclusive optimisation behind its own switch, rerun with it off and document the limitation. An unvalidated correction or visual policy remains off for affected inputs. |
| Hold | Any false pass, protected-feature change, data loss, broken previous workflow, missing critical evidence or failed rollback blocks the affected release. No automatic deployment. |

**Rollback rehearsal.** Start from a copy of a 0.41.0 workspace, open it in the candidate, create and adopt a fifth option, export files, interrupt a second operation, then disable each new path and restore the prior package. Confirm that original projects, revisions and exports still open. Keep newer study metadata in separate versioned records and preserve standard exports for old clients. Do not ask an old client to parse a new five-item record. Test re-upgrade and recover the new study. Record all hashes and outcomes.
