# Run 36 | Faster comparison of verified designs

**Design specification, 2 January 2027.** This is a proposed integration and acceptance plan. Implementation, measurements, release and plugin publication are pending.

[Implementation checklist](todo.md) · [Test matrix and decision rules](acceptance.md) · [Experimental evidence](../README.md) · [Production source at design time](https://github.com/ManethonSega/Xel-3D-Studio/tree/3aa4bdea16c92118f10dc38942a72127fff8704e)

## Product decision

Keep Python and NumPy for engineering calculations, the existing Go host for the plugin and the current JavaScript editor. Keep CadQuery and OCCT for exact solids. The first release candidate should require no additional language runtime, GPU, cloud service or separate installation. The objective is to let someone compare several viable designs quickly, see which constraints each design meets and keep control of the final shape.

The most relevant [E5 result](../results/E5/reports/53286344352-1/speed.md) was 752 ms on Windows and 734 ms on Linux for NumPy, compared with 1,996 and 1,865 ms for the Xel numerical control inside the same E5 pipeline. Blood saved a further 60 and 68 ms. These timings end at STEP inspection. They exclude cold start, slicing, reviewing the result and conversational latency. Reconsider a compiled accelerator only if a profile of the packaged product identifies a material remaining bottleneck.

### Example of a successful study

Use the existing Run 35 sorting head as the first migration case. Ask for 21 mm of rightward travel over 32 degrees within 2 mm, a 55 mL cup with a 34 mm opening under 80 mm high and a grip for a 16 mm tag at 2.2 N per side. Xel checks motion, fit and capacity together, then shows the feasible alternatives side by side. It identifies the best match to the stated priorities and explains the cost of choosing a lighter or faster-printing option. In a separate linkage edit, changing a bore rebuilds affected parts and triggers a new assembly check. A style revision remains available for comparison with the earlier design. Neither an attractive preview nor a quick simulation can override a required clearance.

## Release boundary

| Item | Decision |
|---|---|
| Product baseline | [Run 35, version 0.41.0](https://github.com/ManethonSega/Xel-3D-Studio/blob/3aa4bdea16c92118f10dc38942a72127fff8704e/docs/Run35.md). Record the actual production commit at implementation start. Review any drift and regenerate the matched control. |
| Research baseline | Keep [baseline](../baseline) at tree `223fc3e793eaef4994cffffe845bde64f29b2b10`. It represents the earlier 0.40.0 source. The production tree has since added combined goals and changed the editor, host and package. |
| Staging | In this experimental repository, stage a separate Run 36 candidate from the pinned production tree. Preserve project-relative paths and record a reproducible patch against that tree. Never build production by replacing it with the older experimental snapshot. |
| Platforms | Windows x64 on Windows Server 2025 and Linux x86-64 on Ubuntu 24.04, followed by packaged local-use checks. E6 has historical Windows evidence only. |
| Deliverables | Candidate packages, migration notes, evidence and a go, partial go or hold decision. Keep source, raw trials, failed attempts, checksums and reports here. A later authorised production release would update documentation, package and private plugin together. |
| Compatibility | Preserve existing projects, studies, revisions, named actions, editor routes, manufacturing checks and exports. Keep every legacy path available for unsupported geometry and rollback. |

## What changes for the user

1. **Invent from a goal** keeps the existing one to three results for old calls. Add **Compare up to five** to the editor and map an explicit conversational request for several alternatives to this mode. Keep **Explore fittings** at three and **Refine** at one. Never fill empty places with duplicates or failed builds.
2. **Compare** shows the recommended option and the most useful trade-offs. Include key dimensions, fit or travel error, load response, capacity, filament, slice time, support needs and the worst tested margin where relevant. Show units, active printer and profile, assumptions and unavailable measurements. Display actual sliced estimates only after slicing. Distinguish an estimated screening result from a reopened and verified export.
3. **Choose priorities** such as fit, lower material use, shorter print time or reduced deflection. Fixed requirements remain mandatory. Allow re-ranking saved feasible candidates, inspecting the full non-dominated set and requesting a checked build of a different candidate. A non-dominated design has no alternative that is at least as good in every objective and better in one.
4. **Inspect changes** shows original and proposal with the same camera, scale and lighting, a difference image and a short explanation of what moved and why. Users can keep either version. Reopening a study restores the selected alternative, earlier project link and original evidence.
5. **Save and export** preserves the current automatic save of the best valid invention as a new project. Compare mode saves one verified winner and keeps alternatives in the study. Choosing another creates a separate project or an explicit new revision. Never replace the source project silently. No valid option means a precise explanation of the failing requirement and no partial project.

## Technical design

### 1. Match the numerical result first

Use [E1](../results/53174702687-1/README.md) and [E5](../e5/README.md) to implement NumPy batches for suitable motion, cross-section, clearance and volume calculations. Use double precision, explicit units, stable candidate IDs and deterministic tie-breaking. Keep scalar reference checks for boundary values, degeneracy and unsupported geometries. Reject non-finite results. Recompute any near-threshold acceptance decision with the verified reference method. Preserve original tolerances.

Group repeated length combinations within a scenario batch and reuse identical motion paths. Evaluate repeated arm-height responses once only where linear scaling is valid. Keep every original case, pose, scenario and ID in the expanded output. Separate the numerical implementation from the search policy so a speed comparison can hold the design outcome fixed.

### 2. Reduce CAD work and preserve export quality

Apply the [E2 techniques](../results/E2/techniques.md) where applicable. Profile each stage with profiling disabled in headline timing runs.

| Operation | Integration rule | Required check |
|---|---|---|
| Repeated geometry | Cache immutable profiles, sketches and verified shapes. Track part dependencies and rebuild changed nodes plus their dependants. | Change a bore, wall, pitch or placement. Compare with a clean build and recheck all dependent interfaces. |
| CAD construction | Include holes in the initial profile when equivalent. Group compatible cuts and fillets, reuse sketches for thickness changes and use located instances for repeated parts. | Inspect dimensions, topology, placement and interference. Retry the original operation order on a mismatch. |
| Concurrency | Start with two reusable CAD processes per active session. Overlap independent finalist builds and numerical checks. Limit numerical library oversubscription. | Isolate working directories, cancel on request, reclaim idle workers and retry a worker fault once on the serial path. Avoid duplicate saves. |
| STEP | Share identical representations, validate independent files in parallel and reopen every delivered model, even on a cache hit. Use direct OCCT only for equivalence-tested paths. | Check solids, volume, units, feature centres, assembly transforms and required names. Use [adaptive integration](../results/E2/threads.md) for threaded volumes. |
| Mesh and preview | Share a checked mesh index between STL and 3MF where semantics permit. Stream repeated instances. Generate coarse interactive previews separately from final tessellation. | Compare final output to full-resolution controls. Preserve scale, mesh closure, colours, plate transforms and print metadata. Preview geometry cannot supply final output. |
| Alternative mesh route | Evaluate Manifold only for compatible mesh-only operations with a packaged dependency and measurable benefit. Keep the existing route otherwise. | No mesh substitution for exact STEP. Report this option separately if it would change installation requirements. |

**Cache boundaries.** Use content fingerprints for source geometry, units, tolerances, transforms, dependent features, engine and algorithm versions. Include material and loads for simulation, and exact 3MF bytes, slicer version, nozzle and profile for slicing. A change to a profile invalidates slicing without discarding identical CAD. Scope mutable state to a study. Verify file hashes before reuse, write atomically, evict corrupted entries and exclude partial jobs. Begin with session-local reuse. Persist immutable study assets through the existing project store.

**Process lifetime.** The [Go host](https://github.com/ManethonSega/Xel-3D-Studio/blob/3aa4bdea16c92118f10dc38942a72127fff8704e/native/assembly.go) currently launches an isolated Python command in a temporary directory per study. A Python pool created and destroyed per command cannot deliver cross-request warm timings. Supervise reusable workers from the host, with a version handshake, one request directory per job and cleanup on host exit. Keep the current isolated command as the fallback. Measure cold runs explicitly.

### 3. Search and select useful alternatives

Use [E3](../results/E3/quality.md) as the starting policy for supported parameter spaces. The reference workload starts with 1,024 unique candidates and adds three generations of 1,024. Mix about 20% fresh random exploration with mutations and combinations of strong candidates. This is a benchmark budget, not a new product-wide cap. Preserve the existing solver for unrelated products and combined layout generation.

Filter hard constraints before ranking. Retain the non-dominated set across batches and preserve all candidate records. Select one balanced option and up to four alternatives covering distinct trade-offs. For explicit user weights keep the strongest matching candidate in the set. Respect the existing score in compatibility mode. Track geometric duplicates separately from equal scores. Build from a reserve list after a manufacturing failure. Recompute final ranking with actual sliced estimates using only verified designs. Explain changes to the preferred ID.

**Ranking contract.** For research replay use [the exact archived objectives and weights](../e3/README.md). For new briefs keep hard pass/fail separate. Convert each applicable objective to a lower-is-better cost, normalise over the same feasible set, ignore constant columns and normalise the remaining nonnegative weights to sum to one. Use equal weights when none are specified. Freeze the ranges with the catalogue. When a requested metric needs slicing, identify the shortlist as provisional, evaluate every finalist with the same profile and report the ranking scope. A missing required measurement prevents a verified recommendation. Resolve exact ties by stable candidate ID. Display measured differences from the runner-up in physical units.

**Host contract.** Extend the existing `assembly` action `invent` with optional `compareCount`, an integer from 1 to 5, default 3. Restrict it to that action in schema, argument validation and payload forwarding. Update pool selection, the production Python acceptance loop and the Go result-count validation together. The existing `pick` field is zero-based and already permits 0 through 4. Validate against the actual saved candidate count and image digest. Keep existing `preferred`, `candidates`, `proposal`, `concept`, project and revision fields. Add optional, versioned comparison metadata for stable candidate IDs, scores, reasons, uncertainty, source hashes and a reference to the full study catalogue. Keep large masks, meshes and catalogues out of the tool response.

Use the existing assembly tool with proposed actions `catalogue` for non-mutating lookup and `promote` for an explicit checked build. Provide a read-only paged catalogue and a checked promotion operation bound to a saved proposal, its input digest and a candidate ID. Promotion runs the same manufacture and proof pipeline before saving. Keep the old proposal immutable. Detect stale input or missing assets and explain how to regenerate. The editor and plugin must use the same service and ranking.

### 4. Separate engineering evidence from assumptions

- **Robustness.** Repeat the [E4 scenario checks](../results/E4/reports/53283336455-1/summary.md). Show nominal status, worst tested margin and the responsible scenario. An explicitly required tolerance must hold in every specified scenario. Unrequested sensitivity checks are advisory. A nominal pass cannot be labelled robust when the scenarios fail.
- **Arm deflection.** Use the [E5 section correction](../e5/README.md) after selection only within its calibration domain. The test fixture uses a straight 80 mm arm, fixed root, 5 mm rigid extension, 12 N vertical or 6 N lateral load, 2,150 MPa modulus and Poisson ratio 0.35. Check section family and range too. Retain original and corrected results. Do not extrapolate to curved springs, grips, coupled loads, fatigue or other materials. Keep independent 3D reference solves outside the timed request.
- **Vessels.** Evaluate fill at dimensional extremes, solve for the allowable radius range and report the required manufacturing tolerance. Recheck the finished cavity after joining. For the 85 to 85.5 mL study all eight original vessels missed the band in some scenarios. Search alternative proportions if allowed. If none pass, explain the conflict and offer measured calibration or a revised requirement without silently widening the band.
- **Physical evidence.** Keep numerical validation and measured prints in separate report columns. The proposed physical protocol is in [the test matrix](acceptance.md). Successful earlier prints cannot establish a numerical error for these new fixtures.

### 5. Keep visual revisions reversible

Expose the visual objective as an optional control in the invention editor and the plugin request. Carry a reference asset digest or symmetry axis, allowed parameter IDs and locked feature IDs with the study. Reuse existing reference and direction checks. Unsupported parameter mappings return an explanation with the unchanged design. Use the [E6 comparison](../results/E6/summary.md) only with a reference image or a stated objective such as symmetry. Preserve intentional asymmetry. Without an objective, offer alternatives and avoid inventing a preference score. Continue to support existing creative, reference and manual workflows.

Lock openings, mating faces, functional holes, clearances, grip and motion envelopes, minimum walls, assembly interfaces and any user-protected feature. Permit edits only to mapped parameters. For symmetry-only requests, freeze unrelated parameters such as marker scale. Compare feasible edits by measured goal improvement, then minimise unrelated change and edit magnitude. Detect tied scores and stop if no legal improvement remains. Retain the original when no suitable edit exists.

Reproduce the original E6 policy separately before testing the revised policy. Its search uses 180 square masks, a 4 by 4 region grid, five rounds and nine proposals per round. Search proposals are internal. Do not expose them as dozens of saved revisions. Verify the proposed solid, two additional views, affected engineering scenarios and manufacturing package before offering it. Preserve both renders and an undo path. The [DM2 and V2 disagreements](../results/E6/visual-review.md) are permanent regression cases. A closer contour alone cannot establish subjective improvement.

## Delivery sequence

| Milestone | Work items | Exit decision |
|---|---|---|
| A. Control | 01 to 03 | Freeze inputs and show baseline reproducibility on both systems. |
| B. Same-output optimisation | 04 to 09 | Demonstrate faster equivalent builds, safe invalidation and a working fallback. |
| C. Engineering and selection | 10 to 15 | Confirm scoped predictions, honest tolerance reporting and usable five-way comparison. |
| D. Visual revision | 16 to 18 | Prove edit isolation, replay and reversibility on both systems. |
| E. Candidate decision | 19 to 22 | Audit packaged builds, document real gains, verify rollback and preserve evidence. |

The [task list](todo.md) defines dependencies and checks. The [acceptance plan](acceptance.md) defines release decisions. No additional language, public deployment or change to the original repository is part of this design step.
