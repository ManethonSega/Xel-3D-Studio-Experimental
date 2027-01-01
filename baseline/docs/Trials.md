# Design trials, Runs 28 to 31

[Studio overview](../README.md) · [Feature guide](Guide.md) · [Latest measurements](Run31-results.md) · [Version history](../CHANGELOG.md)

These are historical results. Each section describes its own engine version, sample set and review criteria. Use the current guide for setup and export instructions.

[Run 31](#run-31-results) · [Run 30](#run-30-results) · [Run 29](#run-29-results) · [Run 28](#run-28-results) · [0.34.0 verification](#windows-checks-for-0340)

## Run 31 results

Ask ChatGPT to draw a new profile, link dimensions or replace a feature on an existing exterior. Open **Design**, then **Inspect sections** on the fitted result. Orange shows the original section and teal shows the revised profile. The section on the right includes the cuts and neighbouring parts in the reopened STEP.

> Keep the mounting faces and through-hole fixed. Change the grip so the grooves fade into the collar. Show two sections and explain where the new form is still too bulky.

**Windows qualification.** All 56 software trials across 26 briefs passed their scripted checks. The five artwork reconstructions remain below their original thresholds. In a masked internal review the GPT reviewer preferred the directly edited driver, clock and jar. The car and lamp tied. This is a preliminary judgement with prior exposure. None has independent artistic sign-off or a physical print test.

[Read the 20 requirements and remaining gaps](Run31-results.md) · [Open all 56 trial records](Run31-trials.csv) · [Review the edit format](Run31.md)

![Actual STEP sections through the car roof, with the original profile overlaid](screenshots/Run31-Coast-step.webp)

The assembly checks include the steering and door limits, independent wheel rotation and insertion samples. STEP and 3MF checks, simulated host interaction and physical performance are reported separately. All CAD and checks run on local engines. New GPT decisions use the current chat, with no separate AI key or paid model service.

## Run 30 results

The same picture can inspire several designs. Tell ChatGPT which dimensions are fixed, which surfaces it may change, and how you want the change to look. Try **“Keep the aperture exactly as it is. Make the shoulders softer and wider. Show me where the section changed.”**

| Mode | What Xel checks |
| --- | --- |
| Replicate | Rebuild against supplied views and dimensions. Each original target still counts. |
| Reinterpret | Preserve protected interfaces and search for the requested form. Show photo overlap separately. |
| Invent | Develop an editable shape from a written request and dimensional constraints. No picture required. |

ChatGPT interprets the request and proposes construction methods, section controls, bounds and tests. Xel builds the geometry locally. A word like “light” needs an interpretation such as a slimmer edge, a smaller cross-section or lower mass. A **Keep** note needs a corresponding pin, gauge or mechanical test to enforce it. Unmeasured features remain review questions.

In **Design brief** use **Edit brief** to change a target, adjust freedom or lock a dimension. Ask in chat to change the mode or describe a new feature. Compare the neutral studies, fit a finalist or rebuild as a new revision. Preferences are off by default. **Preferences** lets you store, edit or remove a local style note. An explicit current request takes priority.

[Edit and pin a dimension](screenshots/Run30-pin.webp) · [Compare actual studies](screenshots/Run30-Cairn-T-choices.webp) · [Measurement protocol](Run30-protocol.md) · [Trial evidence](Run30-results.md)

### What changed in the actual solids

**All five pairs changed in the requested direction. Two of five directed designs won the masked visual review.** The visual target was four wins. The extra words helped control dimensions more reliably than appearance in this pilot. Use the creative modes deliberately and keep exact replacements in Replicate.

| Inspect the assembled CAD | Directed brief | Opposite brief | Directed vs neutral |
| --- | ---: | ---: | --- |
| [Coast 130, canopy span](screenshots/Run30-Coast-review.webp) | 50.25 mm | 82.38 mm | Directed won |
| [Ember, leaf thickness](screenshots/Run30-Lamp-review.webp) | 2.36 mm | 5.58 mm | Tie |
| [Prism, jar shoulder width](screenshots/Run30-Iris-review.webp) | 147.47 mm | 135.71 mm | Tie |
| [Driver, grip relief](screenshots/Run30-Driver-review.webp) | 4.72 mm | 0.78 mm | Neutral won |
| [Clock, dial rim](screenshots/Run30-Clock-review.webp) | 3.00 mm | 5.75 mm | Directed won |

The values come from specific exported STEP sections. The two comparisons answer different questions. Opposite prompts test direction. A second review compares the directed version to the same design with no styling instruction. GPT supplied the interpretations and reviewed neutral views with the labels hidden. It had seen preliminary alternatives. User preference remains open. **All five original exact-copy trials still require a rebuild.**

### A design improved after review

| First ring | Revised ring |
| --- | --- |
| ![Ruled sections formed a sharp ridge](screenshots/Run30-Tide-T-studio.webp) | ![Smooth loft with the same bore](screenshots/Run30-Tide-revised.webp) |

The first Tide ring passed its size checks. Its wave looked like a ridge. After a critique, a continuous loft softened the waist and preserved a 38 mm passage. A conflicting height change was rejected. The three text-only designs each produced three fitted alternatives. ChatGPT supplied dimensions and functional cuts after the engine freeze. None required a reference image or a product-specific engine change.

**Verification.** 38 primary Windows trials across 23 briefs. [The main suite](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52962210273) recorded 54 passes and seven test-script failures. [The corrected batch](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52962994080) passed all 28 jobs, including those seven. See the [new briefs](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52962721162) and [revision tests](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52964628224). The Windows runs used the packaged plugin and a simulated host in Edge. Independent Linux checks reopened 257 STEP files and 26 combined print projects holding 50 plates from the 26 assembly trials. The other 12 geometry benchmarks were checked separately.

The signed-in ChatGPT Desktop session on the user's own PC and physical prints were not tested. See the [full trial ledger, assembly limitations and 15 requirements](Run30-results.md) before treating a design as ready to print.

## Run 29 results

**Results at a glance.** Three blind geometry tests passed on retest, seven designs need review and ten need rebuilding. The biggest improvement was predicting a new size or pose from existing geometry. The artwork trials still missed the five original targets.

**Verification.** All 61 [Windows jobs](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52932658044) and three [held-out retests](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52932657999) passed on the release commit. The tests used the packaged local Xel server and an Edge frame simulating the host. Independent checks reopened eight assembly exports, 66 component solids, eight combined 3MF projects across 14 planned plates and the nine sets of reference, prediction and target STEP files. The 49 new screenshots and comparison images come from the final test artifacts.

**Where to use judgement.** An editable diameter, a sampled surface match and a visually approved product are different outcomes. The local tools propose a construction. ChatGPT must still interpret the brief, review the renders and flag unresolved details. No extra inference service, API key or AI subscription is required.

**Can Xel change the right dimension after importing a model?** On a hexagonal sleeve supplied as triangles, Xel recovered the 8 mm bore, changed it to 8.5 mm and confirmed the new diameter after opening the STEP copy. It rejected a 55 mm request. The original mesh remained available.

[Compare fits](screenshots/Run29-fit.png) · [Change a dimension](screenshots/Run29-edit.png) · [Check the result](screenshots/Run29-features.png) · [25 requirements](#requirements) · [20 product results](#acceptance-tests)

![Editing a recovered bore in the Windows test workspace](screenshots/Run29-edit.png)

### Try it with your own part

1. Open a saved design or import a STEP or STL in **Design**. Save any pending changes first. Measurement uses the original file at its original size. Supply the intended dimensions in millimetres and identify critical interfaces.
2. On STEP, choose **Recognise features**. Check any reported hole against the intended diameter, position and axis. A cylindrical face can also be a shaft, a blind hole or one stage of a counterbore.
3. On a closed, single-body STL, choose **Compare solid fits**. Inspect the error, face count and reasons for rejected fits. If the selected script exposes a verified dimension, enter a different size within 10% and choose **Rebuild edited copy**. This range limits the trial. It does not specify a manufacturing tolerance.
4. Open the STEP as a new design. Repeat the feature check, confirm moving and mating parts still fit and verify print preparation. If the fit fails, keep the source and retry with a cleaner mesh, a measured dimension or the original STEP.

The workspace creates a separate project for an import. Its STEP contains geometry. For editable construction history keep the generated script and measurements from the local command below. Assembly fitting continues to use saved revisions. A STEP surface fit does not recover the original feature tree.

### How Xel chooses a construction

| Input | Evidence | What can go wrong |
| --- | --- | --- |
| Artwork | ChatGPT describes the intended shape and unresolved depth. OpenCV and Xel compare matched views. Xel fits sections, curved guides and alternative lofts to the remaining outline error. | A single picture may leave both scale and hidden surfaces ambiguous. Supply another view or a dimension before deciding a fit. |
| STEP | [Quiddity](https://github.com/pzfreo/quiddity) 0.7.7 recognises features. Open CASCADE reads analytic faces and checks cylinder radius, position and axis. | Symmetry and correspondence are hypotheses. Review unmatched faces and changes to repeated parts. |
| Prismatic mesh | [mesh2cad](https://github.com/emirmrkaljevic/mesh2cad) 0.44.0 generates a local CadQuery script. Xel tests a named size change and reopens the solid. | Dense or curved shapes may be refused. A change can close a hole or remove a feature. |
| Curved or mixed mesh | [SurfaceCraft](https://github.com/d0pawlus/SurfaceCraft) 0.4.0 fits surfaces locally. Xel independently checks the exported STEP. | Many patches can approximate a simple shape. Prefer a simpler fit when both satisfy the specified tolerance. |
| Repeated section or changing assembly | NumPy and SciPy measure harmonics, phase, twist and body correspondence. The solver tests rigid transforms, scaling and bounded changes of shape. | Similar solids can exchange identities. New bodies, contact behaviour and non-linear dependencies can require another configuration. |

For a mesh fit, Xel rejects an invalid or multi-solid STEP. The default 0.1 mm threshold applies to P95 and bounding extents. Worst sampled distance must be at most twice that value, relative volume error at most 1%, and reported surface coverage at least 99%. Within 20% of the threshold from the best P95, fewer faces, patches, parameters, operations and control points reduce the cost. The score for the source fit is separate from the intentional edit.

<details>
<summary><strong>Reproduce a measurement or prediction</strong></summary>

After engine setup, run the bundled <code>xel.exe reconstruct INPUT NEW_DIRECTORY</code> in a local working folder. Each run needs a fresh output directory. Commands use only local engines. Keep reference scripts outside the fitting directory.

| INPUT | Neighbouring files | Inspect |
| --- | --- | --- |
| A STEP file | None | Measurements.json, Features.json when recognised, Surfaces.json, Relations.json and Continuity.json |
| JSON containing `{"format":"xel-features-1"}` | Start.step and End.step | Correspondence.json when available, plus the original measurements |
| JSON containing `{"format":"xel-recover-1","tolerance":0.1,"seconds":300}` | Input.stl | Measurements.json and, for accepted candidates, Recovered.step and Comparison.png. A successful script also yields Parameters.py, Edits.json and a trial Edit.step. |
| Same recovery JSON with a `change` object containing `name` and `mm` | Input.stl | Use the tested field name and bounds in Edits.json. Inspect Edited.py, the new STEP and the measured change. |
| A binary STL file | None | Sections.json, Patterns.json, Recovered.stl and Comparison.png. Adjust a harmonic gain in Sections.json, then reconstruct the JSON to change the section profile. |
| JSON containing `{"format":"xel-pair-1","fraction":0.5}` | Start.step and End.step | Motion.json, Predicted.step and comparison meshes |
| JSON containing `{"format":"xel-multi-1","fractions":[0.4,0.65]}` | Start.step, End.step and Other.step, each endpoint changing just one control | Inspect both assignments in Motion.json. Shared changes require additive translations. Replay Motion.json beside Start.step to try new fractions between 0 and 1. |
| JSON containing `{"format":"xel-audit-1"}` | Target.stl, Start.stl and Predicted.stl | Compare predicted and unchanged errors in Measurements.json. Save the prediction before generating the target. |

[Solid recognition](../native/recognition.py) · [Section model and prediction](../native/section_model.py) · [Construction fitting](../native/reconstruct.py) · [Ranking and rollback](../native/artfit.py)

</details>

### Requirements

The scope below describes what the software checks. Open questions about individual designs remain in the results.

| ID | Capability | Evidence and limits |
| --- | --- | --- |
| 1 | Decompose | STEP bodies, face indices and openings are enumerated. Solid fitting rejects disconnected meshes. Section recovery can merge touching parts. |
| 2 | Analytic geometry | Extract planes, cylinders, cones, spheres and tori from STEP. Sample deviations for recovered solids. Unclassified faces keep their surface type. |
| 3 | Organic geometry | Estimate bend, taper and radial variation. Compare exterior constructions and measure normal breaks on sampled seams. |
| 4 | Patterns | Group parallel equal-radius cylinders. Test reflection, spacing, phase and irregular intervals. Missing members are hypotheses. |
| 5 | Relationships | Learn endpoint changes, record stationary and unresolved bodies and test independence against withheld configurations. |
| 6 | Propose | Route a model by source type, connected components, planar area and density. Record rejected methods. |
| 7 | Compare | Evaluate script and surface fits on eligible scans. Test lofts and a guided construction against assembled artwork. |
| 8 | Fit dimensions | Solve bounded size and guide changes across views. Keep baseline, candidate and residuals. |
| 9 | Bézier and spline fits | Count poles and freeform faces and sample normal mismatch and projected gaps. Diagnostics cap the work per body. They cannot establish exact continuity everywhere. |
| 10 | Spines and sections | Fit a curved centreline and varying radii with fixed end stations. Check solid validity, bores and volume. Local thinning still needs inspection. |
| 11 | Select | Exclude failed solids or assemblies. Use visual and geometric fit, then complexity for close alternatives. |
| 12 | Apply and undo | Save an assembled revision or open a recovered STEP separately. Preserve the source. Inspect comparisons before accepting. |
| 13 | Editable script | Rebuild a tested named size in millimetres from a generated script. Check volume, face count and reopened diameter. |
| 14 | Dependencies | Check independent and combined motion with reordered components. Reject unsupported joint changes. |
| 15 | Protect interfaces | Recheck declared seats, bores, keep-out volumes, clearance and sampled motion. Unspecified fits and threads require measurements. |
| 16 | Compare views | Compare outlines, openings and details where annotated. Sample 4,096 points in each direction for mesh distances. |
| 17 | Critique | Record the matched views and proposed corrections. Keep the 90/100 review threshold and critical-feature checks. No automated artistic approvals. |
| 18 | Predict | Compare saved predictions with unchanged geometry and Run 28 where available. Report non-improvements. |
| 19 | Recover | Exercise missing files, repair, rejected edits, timeout, cancellation and revision recovery. A failed trial must preserve the previous model. |
| 20 | Qualify | Windows runner, packaged executable, embedded Edge test host and reopened exports. Signed-in Desktop and physical prints remain unverified. |
| 21 | SurfaceCraft | Run the local fitter on curved and mixed meshes. Independently reopen and sample each returned STEP. |
| 22 | Quiddity | Check hole evidence against analytic cylinders. Compare revisions and deliberately reordered assemblies. A missed hole is possible even with no false matches. |
| 23 | mesh2cad | Test suitability before conversion, check size edits and report refusals or timeouts separately. |
| 24 | Periodic geometry | Estimate up to eight radial components from 288 sections. Reserve every fifth usable section for model selection. Compare the inferred family with the source. |
| 25 | Complexity | Compare fit errors on the same input. Penalise excess construction cost and report candidate counts. |

The [Windows recognition log](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52932658044/job/163879020049) records a bounded timeout, an accepted 9-face script at 0.006 mm P95, a 216-face fit at 0.004 mm P95 and the reopened 8.5 mm cylinder. The [test](../tests/recognition_check.py) also requests an invalid size and checks that no asset was published.

### Acceptance tests

[Windows suite](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52932658044) · [First blind run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52931706074) · [Blind retest](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52932657999) · [Code tested](https://github.com/ManethonSega/Xel-3D-Studio/commit/6e4fedd0e813870e68cadab4ee570765d6389078)

**Eight artwork briefs.** The [fixture builder](../tests/fidelity_check.py) supplies starting geometry, dimensions, protected regions and reference images. Earlier manual design choices remain in the fixtures. Xel runs the same construction logic for each input. The first five use artwork and sketches. The last three use simpler drawings. Both view columns show silhouette overlap and target. Click the product to inspect the actual workspace, the main score for comparisons or the candidate numbers for construction history.

| ID | Product | Run 28 main | Main / target | Second / target | Candidate change | Solids / plates | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | [Coast 130](screenshots/Run29-Coast-studio.png) | 75.5% | [75.5% / 93.0%](screenshots/Run29-Coast-Visual.png) | 59.8% / 55.0% | [8 → 8](screenshots/Run29-Coast-rebuild.png) | 24 / 2 | Rebuild |
| 2 | [Ember lamp](screenshots/Run29-Lamp-studio.png) | 94.0% | [94.0% / 95.0%](screenshots/Run29-Lamp-Visual.png) | 53.8% / 55.0% | [9 → 9](screenshots/Run29-Lamp-rebuild.png) | 2 / 1 | Rebuild |
| 3 | [Prism iris jar](screenshots/Run29-Iris-studio.png) | 90.8% | [90.8% / 95.0%](screenshots/Run29-Iris-Visual.png) | 91.2% / 55.0% | [14 → 14](screenshots/Run29-Iris-rebuild.png) | 13 / 5 | Rebuild |
| 4 | [Ratchet driver](screenshots/Run29-Driver-studio.png) | 88.8% | [87.9% / 95.0%](screenshots/Run29-Driver-Visual.png) | 90.6% / 55.0% | [14 → 21](screenshots/Run29-Driver-rebuild.png) | 6 / 1 | Rebuild |
| 5 | [Open clock](screenshots/Run29-Clock-studio.png) | 52.4% | [52.4% / 90.0%](screenshots/Run29-Clock-Visual.png) | 30.6% / 55.0% | [6 → 6](screenshots/Run29-Clock-rebuild.png) | 9 / 2 | Rebuild |
| 6 | [Cartridge sharpener](screenshots/Run29-Sharpener-studio.png) | 96.6% | [96.6% / 85.0%](screenshots/Run29-Sharpener-Visual.png) | 97.7% / 85.0% | [13 → 21](screenshots/Run29-Sharpener-rebuild.png) | 2 / 1 | Review |
| 7 | [Folding headphone stand](screenshots/Run29-Stand-studio.png) | 89.1% | [89.0% / 85.0%](screenshots/Run29-Stand-Visual.png) | 99.5% / 85.0% | [13 → 20](screenshots/Run29-Stand-rebuild.png) | 3 / 1 | Review |
| 8 | [Ring-driven flower](screenshots/Run29-Flower-studio.png) | 86.5% | [86.5% / 85.0%](screenshots/Run29-Flower-Visual.png) | 99.5% / 85.0% | [10 → 10](screenshots/Run29-Flower-rebuild.png) | 7 / 1 | Review |

**Visual review.** All eight assembly tests produced manufacturing outputs. The engineering checks and the visual decision answer different questions. Review of the actual overlays led to these recommendations for the next design edit.

* **Coast 130** still has a heavy lower body and a short, thick canopy. Move the canopy tips out, slim the pillars and rebuild the wheel arches around the steering envelope. Xel kept the earlier candidate.
* **Ember** has two separated tips, but its side view is too broad and the veins are absent. Narrow the side profile, then model the edge ribs and veins.
* **Prism** has a raised lid stack and flatter facets than the drawing. Recess the upper mechanism and extend the folds towards the lip while preserving full opening and thread clearance.
* **Driver** needs a wider shoulder, a visible selector and stronger facets. The extra fit worsened the main outline from 88.8% to 87.9%. An improved composite score can still lose a particular view.
* **Clock** needs a thinner side profile. Separate the arch and dial planes from the deep drive housing and check the exact side camera before altering the gears.
* **Sharpener, stand and flower** meet their supplied silhouette thresholds. The simple views do not establish how easily the cartridge comes out, whether the stand holds under load or how closely the petals match the intended detail. Check those details before approving the appearance.

These are review notes. They do not claim that a subsequent redesign passed. No product received automatic artwork approval. The independent manufacturing check reopened each assembly and compared its solid count and volume with the component STEP files, then loaded the combined project with lib3mf. The plate count is the planned layout. No physical printing or signed-in ChatGPT Desktop session was performed.


**Nine ParCAD references.** The [test harness](../tests/gallery_check.py) replays pinned scripts for reference geometry. Anonymous STL recovery sees triangles only. A separate STEP trial receives two configurations, then predicts a third before the source creates it. All distances below are in mm. Compare mesh overlap with mesh P95, and the unchanged mean with the prediction mean. The Run 28 column gives the previous predictor’s mean. Click a measurement to see missing and excess geometry.

| ID | Reference | Min overlap / mesh P95 | Hidden control | Mean before → after | Run 28 | Predicted P95 | Unresolved | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 9 | Saturn V F-1 engine | [99.3% / 0.3260](screenshots/Run29-f1-engine-Comparison.png) | PUMP_X 50.5 | [0.0388 → 0.0198](screenshots/Run29-f1-engine-Midpoint.png) | 0.0388 | 0.0503 | 10/1315 | Rebuild |
| 10 | Wright J-5 Whirlwind | [97.4% / 0.5261](screenshots/Run29-wright-j5-Comparison.png) | CRANK_DEGREES 7.5 | [0.0448 → 0.0279](screenshots/Run29-wright-j5-Midpoint.png) | 0.0279 | 0.0482 | 9/328 | Rebuild |
| 11 | Block Island lighthouse lens | [98.0% / 0.5333](screenshots/Run29-lighthouse-lens-Comparison.png) | SCALE 0.102 | [0.9631 → 0.1856](screenshots/Run29-lighthouse-lens-Midpoint.png) | 0.1856 | 1.3059 | 1/196 | Rebuild |
| 12 | Armillary sphere | [95.7% / 0.4460](screenshots/Run29-armillary-sphere-Comparison.png) | TILT 22.7 | [0.1142 → 0.1081](screenshots/Run29-armillary-sphere-Midpoint.png) | 0.1081 | 0.7844 | 2/8 | Rebuild |
| 13 | Ship’s screw | [98.1% / 0.2449](screenshots/Run29-ship-screw-Comparison.png) | R 101.5 | [0.1592 → 0.1017](screenshots/Run29-ship-screw-Midpoint.png) | 0.1592 | 0.3214 | 0/1 | Rebuild |
| 14 | Folding fan | [96.4% / 0.1964](screenshots/Run29-folding-fan-Comparison.png) | OPEN 0.94 | [0.4148 → 0.0018](screenshots/Run29-folding-fan-Midpoint.png) | 0.0018 | 0.0157 | 0/26 | Review |
| 15 | Camera iris | [99.5% / 0.1785](screenshots/Run29-camera-iris-Comparison.png) | CLOSED 21 | [0.0684 → 0.0021](screenshots/Run29-camera-iris-Midpoint.png) | 0.0021 | 0.0172 | 0/22 | Review |
| 16 | Pleated lampshade | [99.0% / 0.2511](screenshots/Run29-pleated-shade-Comparison.png) | height 203 | [0.3033 → 0.0063](screenshots/Run29-pleated-shade-Midpoint.png) | 0.3060 | 0.0194 | 0/1 | Review |
| 17 | Pendant lamp | [99.3% / 0.4289](screenshots/Run29-pendant-lamp-Comparison.png) | MOUTH -33 | [0.0367 → 0.0301](screenshots/Run29-pendant-lamp-Midpoint.png) | 0.0367 | 0.0513 | 0/3 | Review |

All nine predictions reduced mean error relative to unchanged geometry. The F-1, ship’s screw, pleated shade and pendant improved materially over Run 28. The other five were essentially unchanged at the reported precision. The fan, Wright engine and shade had small differences between runs, so the table reports the final run. **Rebuild** flags a non-improving mean, a predicted P95 above 0.1 mm, an unresolved body or a membership mismatch. **Review** still requires local checks on the critical features. Improvements near the tessellation tolerance can be numerical. The geometry trials defer pairwise clearance checks.

The fan improved from 71.2% minimum overlap to 96.4%, with surface P95 falling from 7.354 mm to 0.196 mm. More samples along a thin axis preserved considerably more detail. The pendant illustrates the trade-off. Trimming its shell helped the midpoint prediction, while its STL surface P95 rose from 0.421 to 0.429 mm. The F-1 fitted 320 moving bodies but left 10 unresolved and 12 endpoint bodies unmatched. It cannot infer newly added geometry from motion alone.

**Pleated shade.** From 288 sections, Xel estimated 24 pleats, a sixfold underlying profile and 44.65° of twist. The [source](https://github.com/ierehon1905/parcad/blob/e68875b8b50f8ae7349236bef009d3776dff6c49/examples/pleated-shade.js) uses 24, six and 45°. Xel reserved 58 sections for formula selection. Separately, the STEP predictor inferred an axial stretch and reduced the hidden-height mean error from 0.3033 mm to 0.0063 mm. The independent section analysis did not generate that STEP prediction. A dimensionally close stretch remains an approximation to regenerating the original offset shell.

**Volume warning for the shade.** Default STEP volume integration on the two reopened spline shapes gave a 14.75% discrepancy. Independent signed volumes from newly tessellated surfaces differed by 0.082% at 0.05 mm deflection and 0.090% at 0.02 mm. At the finer setting the target measured 252,094 mm³ and the prediction 252,322 mm³. Neither estimate certifies the wall thickness. Keep this design in review and avoid using the default volume to order material.

**Three unseen briefs.** The [implementation was frozen](https://github.com/ManethonSega/Xel-3D-Studio/commit/29aa5a210dffa454f3875a1f77552a841fba5c3f) before the [fixture generator](../tests/blind29.py) was written. It uses CadQuery to make test inputs in a separate process. Xel receives anonymous STEP files. Each prediction is hashed before generating its target. These are geometry tests. A pass requires the expected body count, no unresolved or unmatched bodies, a P95 of 0.1 mm or less, improvement of at least 0.01 mm and a worst sample of 0.2 mm or less.

| ID | Brief | First attempt | Unchanged P95 | Retest P95 | Worst sample | Retest |
| --- | --- | --- | --- | --- | --- | --- |
| 18 | [Drilling jig, vary thickness and keep three 6 mm holes](screenshots/Run29-Jig.png) | Pass | 0.6000 mm | 0.0004 mm | 0.0013 mm | Pass |
| 19 | [Palm rest, enlarge a curved loft](screenshots/Run29-Rest.png) | Pass | 1.1366 mm | 0.0138 mm | 0.0298 mm | Pass |
| 20 | [Carriage, move a sculpted grip along two axes](screenshots/Run29-Carriage.png) | Blocked on combined edit | 3.2589 mm | 0.0031 mm | 0.0290 mm | Pass |

On the first attempt, the carriage passed its individual controls but stopped on the combined change. Registration reported a rotation below 0.0000000000001 radians. The retest bounds both the angular error and its displacement at model scale. It also checks that a real 0.1 radian rotation is refused. The fixtures and acceptance tolerances stayed fixed.

A separate inspection of the five predicted STEP files confirmed valid solids and matched the target extents within 0.001 mm. The jig illustrates an important limitation. After the thickness change, STEP represents the hole walls as B-spline surfaces. At five heights, 128 samples per hole stayed within 0.000001 mm of the specified 3 mm radius. The sampled holes stayed round, but a reader looking only for analytic cylinders can miss them. Preserve the editable script when you need explicit diameter controls.

Separate mesh trials on the first Windows build used the same two fitting routes. The jig yielded a 9-face script and a 480-face surface, both with full sampled coverage at 0.1 mm. SurfaceCraft took 5.1 seconds and measured 0.0014 mm P95. The simpler script measured 0.0004 mm and won. On the curved rest, mesh2cad declined the tilted faces. SurfaceCraft returned 342 faces with full reported coverage and 0.0156 mm P95 in 9.4 seconds. Runtime depends on hardware and input.

## Run 28 results

### Reconstructing the product exterior

In **Design**, open **Visual review** and **Construction history**. Xel starts with the best of three assembled candidates. It samples eight sections of each selected exterior, back-projects remaining outline errors from aligned orthographic views and rebuilds those sections. It can replace an exterior with a new loft or turn an annular wall around its original bore. If the first two attempts fail, the third can make a smaller change to an existing dimension. Inspect the new geometry, declined changes and rejected assembly checks before you choose a design.

The eight [product trials](../tests/fidelity_check.py) supply starting shapes, reference views and design limits. The first five use the original artwork and elevation sketches. The last three use simpler drawings. Each trial starts with 12 candidates and six refinements. Of 24 additional changes, 16 reached visual scoring after the design checks. Xel adopted changes on 4 of 8 products. The links show the tested workspace, comparisons and actual candidate numbers.

| Product in Xel | Main view / target | Other view / target | Before → after | Scored / tried | Visual decision |
| --- | --- | --- | --- | --- | --- |
| [Ember lamp](screenshots/Run28-Lamp-studio.png) | [94.0% / 95.0%](screenshots/Run28-Lamp-Visual.png) | 53.8% / 55.0% | [9 → 9](screenshots/Run28-Lamp-rebuild.png) | 2 / 3 | Rebuild |
| [Coast 130](screenshots/Run28-Coast-studio.png) | [75.5% / 93.0%](screenshots/Run28-Coast-Visual.png) | 59.8% / 55.0% | [8 → 8](screenshots/Run28-Coast-rebuild.png) | 1 / 3 | Rebuild |
| [Prism jar](screenshots/Run28-Iris-studio.png) | [90.8% / 95.0%](screenshots/Run28-Iris-Visual.png) | 91.2% / 55.0% | [14 → 14](screenshots/Run28-Iris-rebuild.png) | 1 / 3 | Rebuild |
| [Ratchet driver](screenshots/Run28-Driver-studio.png) | [88.8% / 95.0%](screenshots/Run28-Driver-Visual.png) | 91.2% / 55.0% | [14 → 21](screenshots/Run28-Driver-rebuild.png) | 3 / 3 | Rebuild |
| [Open clock](screenshots/Run28-Clock-studio.png) | [52.4% / 90.0%](screenshots/Run28-Clock-Visual.png) | 30.6% / 55.0% | [6 → 19](screenshots/Run28-Clock-rebuild.png) | 1 / 3 | Rebuild |
| [Cartridge sharpener](screenshots/Run28-Sharpener-studio.png) | [96.6% / 85.0%](screenshots/Run28-Sharpener-Visual.png) | 97.7% / 85.0% | [13 → 21](screenshots/Run28-Sharpener-rebuild.png) | 3 / 3 | Review |
| [Folding headphone stand](screenshots/Run28-Stand-studio.png) | [89.1% / 85.0%](screenshots/Run28-Stand-Visual.png) | 99.5% / 85.0% | [13 → 20](screenshots/Run28-Stand-rebuild.png) | 3 / 3 | Review |
| [Ring-driven flower](screenshots/Run28-Flower-studio.png) | [86.5% / 85.0%](screenshots/Run28-Flower-Visual.png) | 99.5% / 85.0% | [10 → 10](screenshots/Run28-Flower-rebuild.png) | 2 / 3 | Review |

The five original artwork briefs still need redesign. The driver improved from 86.9% to 88.8% in the main view. The lamp reached 94.0%, and Coast retained its earlier 75.5% candidate after a smaller canopy correction failed to improve the score. The three simpler briefs await review.

**Rebuild** identifies a missed requirement. **Review** still needs a visual critique. A silhouette can hide a wrong feature, an obstructed opening or a poorly shaped surface. The checks cover the brief, assembly and export workflow. Artist approval and print testing remain separate.

### Can Xel recover the geometry in the ParCAD gallery?

![Reference, reconstruction and differences in three views](screenshots/Run28-armillary-sphere-Comparison.png)

The [gallery tests](../tests/gallery_check.py) use nine [editable designs](https://github.com/ierehon1905/parcad/tree/e68875b8b50f8ae7349236bef009d3776dff6c49) by Leon Minasian. Xel runs the original scripts through ParCAD to obtain reference solids and a changed setting. Two independent tasks use the same local executable, with different inputs.

1. **Recover the surface.** A separate process receives only an anonymous STL. Xel samples planar contours, saves an editable section model, rebuilds the mesh and verifies a 5% height change. The overlap column links to three fixed-camera comparisons. Orange shows missing area, blue shows excess. Surface P95 is the 95th percentile of sampled point-to-triangle distances, using 4,096 area-weighted points in each direction.
2. **Predict a hidden setting.** Xel receives two ordered STEP assemblies. It fits per-solid rotations, translations and uniform scales. It writes the halfway prediction before ParCAD creates the target at that value. The error column links to the comparison. Both errors use the same target and matching tessellation settings for the starting geometry and the prediction. The mean error decreased in 5 of 9 cases.

| ParCAD source | Lowest of 3 overlaps | Surface P95 | Control and hidden value | Mean error before → after | Unresolved solids |
| --- | --- | --- | --- | --- | --- |
| [Saturn V F-1 engine](https://github.com/ierehon1905/parcad/blob/e68875b8b50f8ae7349236bef009d3776dff6c49/showcase/f1-engine.js) | [99.1%](screenshots/Run28-f1-engine-Comparison.png) | 0.399 mm | PUMP_X 50.5 | [0.0388 → 0.0388 mm](screenshots/Run28-f1-engine-Midpoint.png) | 1315 / 1315 |
| [Wright J-5 Whirlwind](https://github.com/ierehon1905/parcad/blob/e68875b8b50f8ae7349236bef009d3776dff6c49/showcase/wright-j5.js) | [97.3%](screenshots/Run28-wright-j5-Comparison.png) | 0.584 mm | CRANK_DEGREES 7.5 | [0.0448 → 0.0279 mm](screenshots/Run28-wright-j5-Midpoint.png) | 9 / 328 |
| [Block Island lighthouse lens](https://github.com/ierehon1905/parcad/blob/e68875b8b50f8ae7349236bef009d3776dff6c49/examples/showpieces/lighthouse-lens.js) | [97.5%](screenshots/Run28-lighthouse-lens-Comparison.png) | 0.672 mm | SCALE 0.102 | [0.9631 → 0.1856 mm](screenshots/Run28-lighthouse-lens-Midpoint.png) | 1 / 196 |
| [Armillary sphere](https://github.com/ierehon1905/parcad/blob/e68875b8b50f8ae7349236bef009d3776dff6c49/showcase/armillary-sphere.js) | [95.7%](screenshots/Run28-armillary-sphere-Comparison.png) | 0.446 mm | TILT 22.7 | [0.1142 → 0.1081 mm](screenshots/Run28-armillary-sphere-Midpoint.png) | 2 / 8 |
| [Ship's screw](https://github.com/ierehon1905/parcad/blob/e68875b8b50f8ae7349236bef009d3776dff6c49/examples/showpieces/ship-screw.js) | [97.4%](screenshots/Run28-ship-screw-Comparison.png) | 0.292 mm | R 101.5 | [0.1592 → 0.1592 mm](screenshots/Run28-ship-screw-Midpoint.png) | 1 / 1 |
| [Folding fan](https://github.com/ierehon1905/parcad/blob/e68875b8b50f8ae7349236bef009d3776dff6c49/examples/showpieces/folding-fan.js) | [71.2%](screenshots/Run28-folding-fan-Comparison.png) | 7.354 mm | OPEN 0.94 | [0.4148 → 0.0018 mm](screenshots/Run28-folding-fan-Midpoint.png) | 0 / 26 |
| [Camera iris](https://github.com/ierehon1905/parcad/blob/e68875b8b50f8ae7349236bef009d3776dff6c49/examples/showpieces/camera-iris.js) | [99.4%](screenshots/Run28-camera-iris-Comparison.png) | 0.764 mm | CLOSED 21 | [0.0684 → 0.0021 mm](screenshots/Run28-camera-iris-Midpoint.png) | 0 / 22 |
| [Pleated lampshade](https://github.com/ierehon1905/parcad/blob/e68875b8b50f8ae7349236bef009d3776dff6c49/examples/pleated-shade.js) | [99.0%](screenshots/Run28-pleated-shade-Comparison.png) | 0.268 mm | height 203 | [0.3060 → 0.3060 mm](screenshots/Run28-pleated-shade-Midpoint.png) | 1 / 1 |
| [Pendant lamp](https://github.com/ierehon1905/parcad/blob/e68875b8b50f8ae7349236bef009d3776dff6c49/examples/showpieces/pendant-lamp.js) | [99.3%](screenshots/Run28-pendant-lamp-Comparison.png) | 0.421 mm | MOUTH -33 | [0.0367 → 0.0367 mm](screenshots/Run28-pendant-lamp-Midpoint.png) | 2 / 3 |

**What the predictions missed.** The F-1 assembly changed from 1,315 to 1,321 solids between the two supplied settings. Xel could not pair them and retained the start geometry. Changing blade radius on the propeller, height on the pleated shade or rim position on the pendant also exceeded the fitted transformations. A prediction with no error reduction is a miss. The folding fan shows the opposite result. Xel recovered the motion of 24 sticks from the STEP files even though section sampling lost detail on the thin sticks.

**A useful failure on thin parts.** The default scan missed sticks in the folding fan. In an extra Linux test I normalized each axis by its measured span before scanning and reversed that scaling in the recovered section pitch and origin. Xel rebuilt and measured the resulting models in millimetres. The [fan](screenshots/Run28-fan-sampling.png) improved from 71.2% to 96.4% in its weakest view. The sampled surface P95 fell from 7.354 to 0.199 mm on the fan and from 0.754 to 0.179 mm on the [camera iris](screenshots/Run28-iris-sampling.png). These two manual experiments are separate from the Windows scores above.

The comparison meshes use the same tolerances on both candidate states. For dense assemblies Xel adapts the tessellation and records both triangle counts and tolerances in Benchmark.json. The STEP files retain their exact solids.

The geometry trials use [ParCAD’s deferred clearance mode](https://github.com/ierehon1905/parcad/blob/e68875b8b50f8ae7349236bef009d3776dff6c49/crates/parcad-occt/src/protocol.rs) to avoid spending the export budget on every possible body pair. In a separate Linux run with those checks enabled, ParCAD reported 44 overlapping pairs of named groups in the F-1 display model. Treat the gallery as a reference for shape and movement.

The two tests answer different questions. Contour recovery can join moving parts or lose thin walls. The STEP predictor reuses the start solids and assumes stable body order. Unresolved bodies keep their initial pose. A low average error can conceal a missed change on a small moving part. Differences near the tessellation tolerance may be numerical. Neither test establishes mechanical function, recovers the author's feature tree or creates hidden geometry from a photograph.

<details>
<summary>Repeat with your own inputs</summary>

After local engine setup, use the bundled executable with a new destination directory for each run. Keep inputs in millimetres. Run only trusted scripts.

| Command | Input and output |
| --- | --- |
| `xel.exe reconstruct Source.js Example` | Runs ParCAD locally and exports Reference.step, part.stl, views and measurements. |
| `xel.exe reconstruct scan.stl Surface` | Recovers Sections.json, Recovered.stl and a comparison. |
| `xel.exe reconstruct Surface/Sections.json Edited` | Rebuilds the mesh after editing contours, axis scales or twist. |
| `xel.exe reconstruct Pair.json Estimate` | Put Start.step and End.step beside Pair.json containing `{"format":"xel-pair-1","fraction":0.5}`. |
| `xel.exe reconstruct Motion.json Pose` | Copy the generated Motion.json beside Start.step and change the fraction between 0 and 1. |
| `xel.exe reconstruct Audit.json Check` | Place Start.stl, Target.stl and Predicted.stl beside Audit.json containing `{"format":"xel-audit-1"}`. |

</details>

[Construction logic](../native/reconstruct.py) · [Mesh recovery and STEP prediction](../native/section_model.py) · [Earlier results](../CHANGELOG.md#run-27-results)

## Windows checks for 0.34.0

The Windows archive for 0.34.0 contains an executable with SHA-256 `ea70fff3b654afb68f0d2c509fdf0417bfd8ff92fba8b5368331ccaeaa9e34e8`. This matches the executable used for the three additional designs. The evidence covers numerical geometry and simulated host behaviour. Test fit and load on physical samples before relying on the result.

[Windows checks](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52932658044) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/6e4fedd0e813870e68cadab4ee570765d6389078) · [Release history](../CHANGELOG.md)

All 61 Windows jobs passed. The tests used the packaged executable, local CAD engines and Microsoft Edge in a simulated ChatGPT host. The gallery trials invoked the Windows executable directly. No additional AI subscription or API key was used. A signed-in ChatGPT Desktop session and physical prints remain unverified.

An independent Linux check reopened 74 STEP files from the eight product packages, compared 66 assembly solids with the individual parts and read eight combined 3MF projects with lib3mf. The packages declare 14 build plates. Another check reopened 27 gallery STEP files across the starting, predicted and reference settings.
