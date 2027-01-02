# Run 36 | Implementation checklist

[Design decisions](plan.md) · [Acceptance tests, workload IDs and rollback](acceptance.md)

All tasks are open. Paths under `native/`, `tests/`, `editor/`, `packaging/` and `xel-3d-studio/` refer to the future staged production candidate. Paths starting with `e1/` through `e6/` are read-only research references. New module names are suggestions. Mark a task complete only with the passing test record or the documented decision to keep the existing path.

## A. Controls

- [ ] **01. Pin both source trees.** Start here. Record the production and research SHAs, diff changed modules, freeze a clean control and stage a separate candidate. Confirm the frozen baseline and earlier run directories are unchanged. Retain the source manifest and reproducible patch in this repository.
- [ ] **02. Reproduce the installable control.** After 01. Follow the production build workflow with `tests/run35_download.py`, `native/build.py`, `tests/projects.py` and `tests/workflow.py`. Verify binaries, editor assets and package inventory on Windows and Linux. Preserve a clean workspace and a saved legacy study for rollback.
- [ ] **03. Freeze the comparator.** After 02. Add the paired timer, independent file reader and manifests for P1 to P9 and Q1 to Q11. Run the control twice with the same seeds. Explain any changing IDs, geometry or file content before comparing implementations. Log stage times and full wall time independently.

**Checkpoint A.** The same control runs on both systems and old studies reopen. Record unresolved pre-existing failures independently.

## B. Faster execution at the same result

- [ ] **04. Batch numerical screening.** After 03. Port validated operations from `e1/kernels.py` and `e1/selection.py` into a dedicated NumPy module alongside `native/invent.py`. Map only equations with matching physical meaning. Compare every acceptance decision, selected ID and boundary case with Q1.
- [ ] **05. Reuse repeated calculations.** After 04. Adapt `e5/pipeline.py` and `e5/linear.py` where supported. Preserve poses, loads and case ordering. Compare 256 additional direct responses per platform and the full Q4 scenario table. Retain the original path for unsupported cases.
- [ ] **06. Optimise one CAD build.** After 03. Use `e2/geometry.py` and `e2/techniques.py` in the corresponding builders in `native/invent.py`, `native/composition.py` and `native/manufacture.py`. Test profile holes, grouped operations, sketch reuse, located instances and adaptive thread verification individually against Q2.

**Checkpoint B1.** Build and inspect a single equivalent product with the new calculations and with the original calculations. No clearances, feature counts or checks may disappear.

- [ ] **07. Reuse unchanged components.** After 06. Add versioned keys and a component dependency map in the candidate. Verify a fresh request, an identical repeat, a single bore edit, a dependent assembly change and a profile-only change against clean builds. Record hits, misses and invalidations for P1 to P3 and P5.
- [ ] **08. Supervise reusable CAD processes.** After 07. Update `native/assembly.go`, the embedded module list, temporary extraction and worker entry point. Test two workers, serial fallback, cancellation, process exit, ownership of temporary files and simultaneous studies under Q10. Confirm recovery after restart.
- [ ] **09. Verify exports and preview.** After 06 to 08. Adapt `native/manufacture.py`, `native/print_project.py` and the applicable editor preview path. Check shared STEP records, STL/3MF mesh reuse, streaming, lower-cost preview and independent full export. Run P5 to P7 and memory tests with each change enabled separately. Retain the established route if an alternative fails equivalence.

**Checkpoint B2.** Run P1 to P8 in compatibility mode. Verify the last STEP, slicer output and reopened project. Publish actual stage and request savings for each host.

## C. Engineering and design comparison

- [ ] **10. Report tolerance sensitivity.** After 05 and 06. Adapt `e4/protocol.py` and `e4/experiment.py`. Reproduce Q4 and show nominal versus worst-case margins. Include the failing vessel envelope, permitted radius interval and a joined-product cavity recheck. Verify zero false robust passes.
- [ ] **11. Scope the deflection correction.** After 10. Port the calibrated terms from `e5/solver.py`. Store fit version, applicability, original and revised predictions. Execute Q5 and out-of-scope negative tests for curved springs, grip, changed material and load. Keep the uncorrected path available.
- [ ] **12. Search and retain alternatives.** After 05 and 10. Adapt `e3/search.py` and `e3/compare.py` to compatible spaces. Verify deterministic unique inputs, hard constraints, the complete frontier and the balanced plus four selection with Q3. Store enough information to re-rank without repeating the search.

**Checkpoint C1.** Explain any altered decision with recorded evidence. A measured accuracy gain must identify its reference and domain.

- [ ] **13. Deliver up to five verified inventions.** After 08, 09, 11 and 12. Change `native/invent.py` selection, generation, manufacture and review sheet, `native/composition.py` options and `native/assembly.go` validation together. Keep the prior default count and reserve policy for unchanged requests. Exercise Q9, including a failed finalist replaced from the reserve pool.
- [ ] **14. Preserve the study contract.** After 13. Update `native/assembly.go`, `native/main.go` and project persistence. Page saved candidate summaries, verify proposal and image hashes, promote a new candidate after fresh checks and ensure old records remain readable. Verify selection 5 through save, restart, recall, download and adoption.
- [ ] **15. Put the comparison in the editor and plugin.** After 14. Update `editor/explore.html`, `editor/explore.js`, `editor/invention.js` and the existing plugin instructions. Cover one, three and five cards, keyboard selection, compact layouts, units, priority changes and unavailable estimates. Match preferred IDs, export hashes and explanations across entry points.

**Checkpoint C2.** Run Q8 and Q9 end to end. Mixed-goal products must preserve each function, including after edits. Keep the separate fitting and refine actions compatible.

## D. Visual revisions

- [ ] **16. Reproduce the visual control.** After 09. Adapt `e6/core6.py`, `e6/search6.py` and `e6/models6.py` to `native/direction.py` and `native/artwork.py`. Embed and extract every transitive module needed by the host. Run Q6 on both systems and archive original masks and per-round decisions.
- [ ] **17. Constrain visual edits.** After 10, 11 and 16. Add a protected-feature map and a minimum-change tie-break. Freeze unrelated dimensions, exercise DM2 and V2, rerun engineering checks and reject invalid changes before saving. Compare old and revised policies separately under Q7.
- [ ] **18. Offer reversible proposals.** After 15 and 17. Add the original, proposal, difference image and change explanation to the study. Verify alternate choice, return to the original, explicit adoption, previous project integrity, restart and regenerated exports. Produce the unlabelled human review pack without claiming votes.

**Checkpoint D.** No visual change can silently replace a saved design. Retest original creative and reference workflows and the new revision flow on Windows and Linux.

## E. Candidate review

- [ ] **19. Run the complete regression matrix.** After 15 and 18. Build the actual candidate package with all new modules embedded. Replay P1 to P9, Q1 to Q11, older projects, Run 34 and both Run 35 suites. Test clean installation and upgrade. Record package hashes and real client coverage. Preserve all failures.
- [ ] **20. Test new briefs and prepare physical validation.** After the implementation freeze in 19. Lock the 12 new briefs before scoring. Publish their measurements and rejected cases. Export labelled physical specimens, settings and a measurement sheet. Keep measured, simulated and pending statuses distinct.
- [ ] **21. Rehearse recovery.** After 19. Test candidate switches, fallback and restoration of the previous package on a copy of the workspace. Verify the old revision, a fifth candidate export and the re-upgraded study. Repeat any affected workload after disabling a change.
- [ ] **22. Publish a decision record in the experimental repository.** After 19 to 21. Verify the archive from a clean checkout. Index all attempts with SHA256SUMS, summarise per-platform times and errors, attach screenshots, record limitations, prepare documentation and package changes, and classify the candidate. Keep release and private plugin publication separate from testing.

**Checkpoint E.** Provide a tested candidate, rollback proof, evidence index, unresolved issues and an explicit list of changes suitable for production. No experiment result alone authorises a production release.
