# Xel 3D Studio changelog

[Studio overview](README.md) · [Current guide](docs/Guide.md) · [Design trials](docs/Trials.md) · [Earlier Windows runs](#verification) · [Earlier user guide](#start-or-continue-a-design) · [Roadmap](#product-roadmap)

## 0.40.0

[Run 35](docs/Run35.md) adds **Invent from a goal** to the native plugin and standalone editor. It searches for planar linkages, compliant springs, mirrored grips and hollow forms from functional targets. It ranks the checked candidates and automatically saves the winner as a separate STEP project.

- Added the `invent` action to `assembly`. Existing tools, including the earlier `kind=invent` workflow, keep their interfaces.
- Added motion, load and fill controls, with build instructions and measured exports in each study. Use the study ID for simulation and the project for the static STEP.
- Added [ten independent acceptance cases](tests/run35.py) and [cross-platform checks](.github/workflows/run35.yml). Elastic and kinematic predictions still require prototype testing.

## 0.39.0

[Run 34](docs/Run34.md) adds **Explore a product** to Projects on Windows and Linux. Describe mating requirements, compare three actual STEP-derived designs, refine the outline or material distribution, and save a separate project. Each design includes an STL, sliced 3MF plate, STEP and verification report.

- Added explore, recall, refine and adopt actions to the existing assembly tool. The native plugin keeps all 19 tools and both design skills.
- Bound refinements to a saved proposal, image hash and selected candidate. Failed changes leave the earlier study intact.
- Added [ten new product trials](tests/run34_cases.json), [export measurements and browser checks](tests/run34.py) and a [two-platform workflow](.github/workflows/run34.yml).
- Updated the editor controls and version label. The private plugin keeps the same identity, command and local project store.

## 0.38.1

The ChatGPT listing now includes the approved chameleon in light and dark PNG formats, [five workspace screenshots](docs/Gallery.md), examples, website and support links, and descriptive names for both skills. The native engine remains at 0.38.0. The original Run 33 downloads predate the listing update.

## 0.38.0

[Run 33](docs/Run33.md) packages native Windows and Linux x64 servers for the same local ChatGPT Desktop plugin. It adds Linux automatic setup, targeted repair, a native Save As dialog and folder opening. All 19 tool registrations, local projects, standalone browsers and the optional Run 32 web connection remain available.

## 0.37.0

[Run 32](docs/Run32.md) adds standalone browser hosts for Windows and Linux, a Linux engine installer, private Streamable HTTP MCP and a launcher for OpenAI Secure MCP Tunnel. The 19 existing tool registrations and Windows stdio plugin remain. Browser exports use host downloads. The geometry readers now use fixed JavaScript bindings for browsers that restrict runtime code generation.

## 0.36.1

The chameleon now appears in the plugin picker, composer, workspace, Studio, Replay, About and GitHub banner. The [light](xel-3d-studio/assets/xel.svg) and [dark](xel-3d-studio/assets/xel-dark.svg) icons share the same outline. Earlier test captures retain their original branding.

## 0.36.0

### Run 31

[Editing guide](docs/Run31.md) · [Results and known gaps](docs/Run31-results.md) · [Trial records](docs/Run31-trials.csv)

* Edit mounted features with closed local profiles, surface stations, additions, cuts and replacements. Link dimensions with unit and bound checks.
* Preserve parent geometry, protected regions, probes and camera settings between corrections. Supply a specific defect and prediction tied to the previous STEP and inspection sheet.
* Inspect sampled sections, material changes, reference discrepancies and neutral views of reopened STEP solids in the existing workspace.
* Compare supplied creative inputs and original reconstruction criteria separately. Keep incomplete evidence visible. The five artwork reconstructions remain open.

## 0.35.0

### Run 30

[User guide](docs/Trials.md#run-30-results) · [Trial results](docs/Run30-results.md) · [Frozen protocol](docs/Run30-protocol.md)

* Use Replicate, Reinterpret or Invent. ChatGPT connects a written brief to dimensions and proposed constructions. The local worker evaluates candidate shapes, then checks the fitted result and reports the measured controls.
* Edit a target, pin its current value, choose a finalist or adjust creative freedom in one workspace. Earlier revisions remain available. Style preferences are optional and stored on the current PC.
* Keep image overlap, written targets, engineering and visual approval separate. Creative mode is opt-in. The pilot did not reach four masked visual wins.
* The Windows executable SHA-256 is `e88d520ff804e88b33b5aab86aa80a40664f212ddc13a764bec996158423f41a`. No new AI key, subscription, viewer or separate compute service is required.

## 0.34.0

### Run 29

[Results and limitations](docs/Trials.md#run-29-results) · [Windows suite](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52932658044) · [Blind retest](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52932657999)

* Inspect original STEP features or compare independent solid fits for a closed STL in **Design**. Rebuild a tested size, reopen the result and save it as a new project. Keep the original file.
* The local startup check covers Quiddity, mesh2cad, trimesh, Rtree and SurfaceCraft. No additional inference service or paid API is required.
* Analyse section harmonics, compare lofts with a guided fit and record construction complexity. Try changed dimensions with two separate configuration endpoints. Reject ambiguous shared transforms.
* The first carriage test stopped on numerical rotation noise. The solver now bounds both the angular and displacement errors and refuses meaningful rotation in additive motion.
* The 20 tests distinguish reference artwork, geometry recovery and withheld edits. Software validation does not establish physical fit. Keep B-spline, tessellation and missing-feature limits in mind before printing.

## 0.33.0

### Run 28

[Results, source links and screenshots](docs/Trials.md#run-28-results) · [Windows run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52919883818) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/cf21b3b316ca23908e2f892cdbf4443357ceaf89)

* Added bounded exterior reconstruction after the original three assembly trials. The selected forms, view errors, active constraints, actual assembly checks and prior scores guide the next construction.
* Added explicit protected regions, bore preservation for compatible revolved walls, a fallback for rejected surface changes and a history of attempts and outcomes.
* Added local ParCAD script replay, anonymous STL section recovery, editable profiles, paired STEP fitting and held-out comparisons. The nine benchmark scripts are pinned and checked by the tests. The plugin contains no gallery lookup.
* Added gallery controls and eight product regression tests covering the measured workflow. Claims about appearance, inferred design intent and physical performance remain open.

### Run 27 results

[Windows checks](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52863617214) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/41ca56ea63ed38b7f4f22b69bcf0c30490dc71d9)

Independent Linux checks reopened 74 STEP files, matched the 66 assembly solids to the individual parts and read all eight print projects with lib3mf. OrcaSlicer retained 14 build plates across the eight projects. The Windows motion tests sampled 121 positions each for the stand and flower.

All 51 Windows jobs passed. The suite exercised the packaged executable and Microsoft Edge in a simulated ChatGPT host. The eight product tests check that missing requirements stay visible. A signed-in ChatGPT Desktop session and physical prints remain unverified.

Each brief uses the same local fitting process. ChatGPT defines dimensions and visible features. Xel builds 12 initial candidates, refines three and attempts to assemble three finalists. It compares the resulting CAD with the same references. You can inspect the selected dimensions in **Fitted.json** inside the manufacturing ZIP.

The first five trials reuse the original artwork and the separate elevation sketches. The last three use two new simple drawings each. These drawings test the mechanism and shape workflow, with less detail than the original artwork. Select a product to see its Windows workspace. Select the first percentage for the original comparison or the state for the heatmap. Candidate numbers show how the choice changed after assembly.

| Product | Primary overlap / target | Second view / target | Study → fitted | State | Review |
| --- | --- | --- | --- | --- | --- |
| [Ember lamp](docs/screenshots/Fidelity-Lamp-studio.png) | [94.0% / 95%](docs/screenshots/Fidelity-Lamp-Visual.png) | 53.8% / 55% | 18 → 9 | [Rebuild](docs/screenshots/Fidelity-Lamp-heatmap.png) | The two curls read clearly. The central veins and the side opening need work. |
| [Coast 130](docs/screenshots/Fidelity-Coast-studio.png) | [75.5% / 93%](docs/screenshots/Fidelity-Coast-Visual.png) | 59.8% / 55% | 8 → 8 | [Rebuild](docs/screenshots/Fidelity-Coast-heatmap.png) | The access path must stay open. The canopy and chassis still look heavier than the drawing. |
| [Prism jar](docs/screenshots/Fidelity-Iris-studio.png) | [90.8% / 95%](docs/screenshots/Fidelity-Iris-Visual.png) | 91.2% / 55% | 16 → 14 | [Rebuild](docs/screenshots/Fidelity-Iris-heatmap.png) | The vessel has facets. The upper drive still conceals the blades. |
| [Ratchet driver](docs/screenshots/Fidelity-Driver-studio.png) | [86.9% / 95%](docs/screenshots/Fidelity-Driver-Visual.png) | 89.7% / 55% | 16 → 14 | [Rebuild](docs/screenshots/Fidelity-Driver-heatmap.png) | The collar and shaft are visible. The selector and sculpted facets remain understated. |
| [Open clock](docs/screenshots/Fidelity-Clock-studio.png) | [52.4% / 90%](docs/screenshots/Fidelity-Clock-Visual.png) | 30.6% / 55% | 13 → 6 | [Rebuild](docs/screenshots/Fidelity-Clock-heatmap.png) | The central gear train fills too much of the open dial. |
| [Cartridge sharpener](docs/screenshots/Fidelity-Sharpener-studio.png) | [96.3% / 85%](docs/screenshots/Fidelity-Sharpener-Visual.png) | 95.8% / 85% | 13 → 13 | [Review](docs/screenshots/Fidelity-Sharpener-heatmap.png) | Shavings cavity and removable fit gauge. A metal cutter is still required. |
| [Folding headphone stand](docs/screenshots/Fidelity-Stand-studio.png) | [88.8% / 85%](docs/screenshots/Fidelity-Stand-Visual.png) | 99.5% / 85% | 14 → 13 | [Review](docs/screenshots/Fidelity-Stand-heatmap.png) | The arm folds 89°. Retention and loaded stability need a physical test. |
| [Ring-driven flower](docs/screenshots/Fidelity-Flower-studio.png) | [86.5% / 85%](docs/screenshots/Fidelity-Flower-Visual.png) | 99.5% / 85% | 15 → 10 | [Review](docs/screenshots/Fidelity-Flower-heatmap.png) | A 17° ring movement turns all five petals by 51.08°. Test friction and pin retention before use. |

Assembly changed the preferred candidate in six of eight trials. Each original brief varied two controls. That lets Xel adjust a grip or an arch, but it cannot relocate a gear train when the brief only permits changes to rim radii. To change the layout, ask ChatGPT to revise the brief and compare the new build with the same drawings. The percentages measure silhouette overlap in each view. They are separate from the artistic review score.

Compared with [Run 26](https://github.com/ManethonSega/Xel-3D-Studio/blob/41ca56ea63ed38b7f4f22b69bcf0c30490dc71d9/README.md), the lamp gained 6.5 percentage points in the primary view but lost 2.0 in the second. The car stayed at 75.5%. The jar, driver and clock gained 0.8, 0.9 and 1.1 points. These are raw overlap differences. The primary targets increased for all five designs.

In a separate Linux experiment, ChatGPT proposed changes to the lamp's width, tilt, lateral position, level and height. Four of 30 candidates extended outside the reference. The fitted result measured 93.9% and 54.7%. It still missed both targets. The Windows table above retains the original two-control test.

The Windows driver test rejected one grip because its mesh volume differed from the solid. Xel retained the reason and evaluated other candidates. The driver measured 86.9% on Windows and 88.0% in local development. This table uses the Windows measurements.

**Artistic acceptance remains open.** The five original designs still miss the requested visual standard. A successful export or an accurate outline can hide a missing feature. The new sketches can advance to review without proving that the printed mechanisms work.

![The Windows overlay compares an actual assembly with the reference](docs/screenshots/Fidelity-Lamp-heatmap.png)

A [four-view calibration check](tests/calibration_check.py) starts from a known rectangular object with deliberately incorrect dimensions. Xel applies the supplied correction, searches 24 proposals and six refinements, assembles three, and tests both the camera and scoring. The clock test submits a deliberately excessive rating to verify rejection. These are software controls. No test score stands in for a person's design approval.

[All 24 capabilities and limits](CHANGELOG.md#run-27) · [Five original test briefs](tests/fidelity_check.py) · [Three new client briefs](tests/new_briefs.py) · [Camera and surface controls](tests/fit_units.py)

## 0.32.0

### Run 27

[Engine](native/artfit.py) · [Surface construction](native/surfaces.py) · [Windows client](tests/fidelity_check.py) · [New briefs](tests/new_briefs.py) · [Calibration](tests/calibration_check.py)

ChatGPT describes features and proposes dimensions in the current conversation. Xel builds, renders, measures and packages them locally. OpenCV and scikit-image join the pinned Windows environment. The existing SciPy sampler covers this bounded search without another optimization framework. The product names and example controls belong to test clients. The fitting engine takes the same JSON for new designs.

| Item | Implementation and boundary |
| --- | --- |
| 1. Decompose artwork | GPT labels regions, parts and defining cues. Local processing separates foreground, openings and internal edges on plain backgrounds. |
| 2. Calibrate cameras | Solve perspective pose with known focal length and at least six noncoplanar XYZ to pixel correspondences. Reject excessive reprojection error. Orthographic inputs use the supplied direction and roll. |
| 3. Multiple views | Evaluate two to four fixed projections of the same assembly. The calibration control uses front, side, top and perspective. The product trials use two supplied projections. |
| 4. Landmarks | Detect corners and contour bends. Test named scan lines separately. Detected points are candidates for review, without automatic semantic labels. |
| 5. Describe form | Record aspect, mirror agreement, contour turning, dominant repetition and internal edge count. Outline curvature cannot establish surface smoothness in 3D. |
| 6. Dimensioned brief | Record scale, bounds, mounted geometry, parameter sources and numeric ranges. Exact given and measured dimensions stay fixed. |
| 7. Curves | Sample cubic Bézier chains and clamped cubic B-splines before building a periodic section loft. |
| 8. Continuity | Check tangent and second derivative agreement for Bézier C2 joins and request smooth OCCT interpolation. Imported face joins still require inspection. |
| 9. Control cage | Apply tensor product cubic offsets in the moving section frame. |
| 10. Variable shells | Inner and outer lofts share a spine and cage. Reject pinches and invalid hollow solids. Nominal radial thickness can differ from normal thickness. |
| 11. Surface detail | Apply positive relief or negative engraving with a signed profile. |
| 12. Curved patterns | Adjust repetition, phase, width and turns along the loft. Check available samples. |
| 13. Interfaces | Existing fit envelopes, protected cuts, solid and empty gauges, clearance and motion checks apply to rebuilt parts. |
| 14. Components | A depth buffer identifies the frontmost part. Measure named part coverage of the reference foreground in marked rectangles. |
| 15. Internal detail | Compare interior edges using distances in both directions. Report image structure separately. |
| 16. Negative space | Compare enclosed openings and their overlap. Exterior notches also affect silhouette and scan lines. |
| 17. Joint search | Vary two to twelve bounded controls together, including linked controls on multiple forms. |
| 18. Refinement | The starting proposal and a deterministic Latin hypercube give 12 to 24 samples. Try two local changes around each of the best three. |
| 19. Critique | ChatGPT can supply a reason and a corrected control vector in the next study. The four-view control tests this handoff. No local process calls an AI service. |
| 20. Assembly | Fit the three strongest valid exterior proposals separately. Recompute the same image measures after construction, reject engineering failures and record the selected dimensions in Fitted.json. |
| 21. Overlay | Choose the view and blend reference and fitted geometry with a slider. |
| 22. Difference map | Orange shows missing area, blue shows excess and purple marks unmatched interior edges. Lighting can create edge differences. |
| 23. Independent review | A revision-bound critique requires all cues, applicable checks and at least 90/100. No automatic artistic approval. |
| 24. Generalization | After the engine commit, three new client briefs exercised a cartridge housing, folding pivot and linked radial followers. Each used ordinary study and assembly operations. These are engineering sketches with explicit constraints, not evidence that Xel invents every mechanism from text. |

The score allocates 15 points each to silhouette, proportions, continuity and identity, 10 each to internal detail, negative space and artistic judgment, and 5 each to material and cross-view coherence. Measured values cap silhouette, proportions, detail, negative space and coherence. Mean color and projected curvature are diagnostics. GPT remains responsible for material and continuity judgment. The search rank orders candidates and has no authority to approve artwork. Historical studies without a design block retain the older evaluation rules.

The three new briefs use simplified drawings. They do not prove detailed visual similarity. A supplied cutting insert, a physical folding lock, drive retention, wear, load capacity and physical printing are outside the demonstrated tests.


### Earlier eight Windows trials

Open a product for its Windows workspace, the first percentage for the comparison sheet, or the choice for the alternatives. Each view shows **measured overlap / required overlap**. A local region can fail even when the overall percentage passes.

| Product (parts) | Primary view | Second view | Choice | Before critique |
| --- | --- | --- | --- | --- |
| [Ember lamp (2)](docs/screenshots/Direction-Lamp-view.png) | [87.5% / 90%](docs/screenshots/Direction-Lamp-visual.png) | 55.8% / 55% | [1 of 3](docs/screenshots/Direction-Lamp-choices.png) | Rebuild |
| [Coast 130 (24)](docs/screenshots/Direction-Coast-view.png) | [75.5% / 88%](docs/screenshots/Direction-Coast-visual.png) | 60.2% / 55% | [2 of 3](docs/screenshots/Direction-Coast-choices.png) | Rebuild |
| [Prism iris jar (13)](docs/screenshots/Direction-Iris-view.png) | [90.0% / 92%](docs/screenshots/Direction-Iris-visual.png) | 90.7% / 55% | [1 of 3](docs/screenshots/Direction-Iris-choices.png) | Rebuild |
| [Ratchet driver (6)](docs/screenshots/Direction-Driver-view.png) | [86.0% / 88%](docs/screenshots/Direction-Driver-visual.png) | 89.2% / 55% | [3 of 3](docs/screenshots/Direction-Driver-choices.png) | Rebuild |
| [Open clock (9)](docs/screenshots/Direction-Clock-view.png) | [51.3% / 85%](docs/screenshots/Direction-Clock-visual.png) | 30.4% / 55% | [1 of 3](docs/screenshots/Direction-Clock-choices.png) | Rebuild |
| [Self-centering vise (9)](docs/screenshots/Direction-Vise-view.png) | [88.2% / 70%](docs/screenshots/Direction-Vise-visual.png) | 98.8% / 80% | [1 of 3](docs/screenshots/Direction-Vise-choices.png) | Review |
| [Planetary winch (14)](docs/screenshots/Direction-Winch-view.png) | [63.2% / 60%](docs/screenshots/Direction-Winch-visual.png) | 99.4% / 85% | [1 of 3](docs/screenshots/Direction-Winch-choices.png) | Review |
| [Cable guide (1)](docs/screenshots/Direction-Guide-view.png) | [91.8% / 85%](docs/screenshots/Direction-Guide-visual.png) | 92.4% / 80% | [1 of 3](docs/screenshots/Direction-Guide-choices.png) | Review |

**Five designs need another revision.** All five original artworks missed their primary targets. The fluted driver passed the exterior study, then fell short once its mechanism was fitted. The iris jar illustrates the limitation of outline matching. The shell follows the reference closely but the cover hides the iris. The vise, winch and cable guide cleared simpler diagram checks and entered review. None received automatic visual approval.

![The iris comparison shows the raised lid and hidden blades despite a close outline](docs/screenshots/Direction-Iris-visual.png)

**Separate lamp experiment.** I used the same reference files and adjusted the scale and tilt of the projected sections. Xel selected one of six variants. The main view rose from 87.5% to 94.3% and all three landmarks passed. The second view fell from 55.8% to 52.9%. It is a coarse polygon sketch, so a better second drawing would help resolve the disagreement. The [actual render](docs/screenshots/Lamp-render.png) still lacks the fine leaf veins. Xel kept **Rebuild**. This additional experiment used the Linux development harness.

![Two views of the rebuilt lamp with three measured scan lines](docs/screenshots/Lamp-landmarks.png)

The seven returning trials use existing functional briefs. The new cable guide tests a curved passage with variable wall thickness. Product dimensions and alternatives live in [test inputs](tests/direction_check.py). The [comparison engine](native/direction.py) and [surface tools](native/surfaces.py) receive the geometry and criteria without choosing a product by name. ChatGPT proposes constructions and critiques the result. Xel builds, ranks, fits and checks them locally.

[All twenty capabilities, scoring method and critique of each design](CHANGELOG.md#run-26) · [Earlier exterior studies](CHANGELOG.md#run-25)

## 0.31.0

- **Startup.** Opening the workspace starts a shared background check. Headless callers use `cad_setup` until ready. Use `poll: true` to read status without waiting and `retry: true` to request a new check after completion. Windows serializes installations. Repair stages replacement files before swapping directories. A disposable Windows test removes a CAD module and verifies its contents after restart.
- **Production.** One project carries object IDs, positions, bed dimensions and OrcaSlicer plate assignments. The `printProject` field identifies the production file, SHA-256, bed, plate count and plates with breakaway geometry. Trial filenames and hashes describe intermediate slices. Reslicing reads back each plate and verifies the mesh, using the matching clean XML for comparison when fins are present. No printer commands are embedded.
- **Visual design.** A bounded equation reader builds section lofts from named parameters. Measured and given parameters are fixed. Xel can refine a named inferred or design variable within its range. Each reference accepts up to eight horizontal or vertical scans. Crossing count and largest edge displacement contribute to selection and are checked again after assembly. Proportional fitting to a centered square removes global scale, so absolute dimensions require independent checks.

## Run 26

**0.30.0 · Surface design and visual review**

[Windows jobs](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52774751505) · [Code under test](https://github.com/ManethonSega/Xel-3D-Studio/commit/4038b38f030580a5270fff6b9cfa808f7f842825) · [Input briefs and assertions](tests/direction_check.py) · [Results and screenshots](https://github.com/ManethonSega/Xel-3D-Studio/blob/eacb48db88cf210186d0ec46362ebcbb0e31b847/README.md#eight-windows-trials)

### What the twenty requirements cover

| # | Capability | How to check it and where it stops |
| --- | --- | --- |
| 1 | GPT design direction | ChatGPT describes the intended character, dimensions and constraints in the current conversation. No external model call, key or paid AI extension. |
| 2 | Different constructions | Supply named replacement surfaces. Inspect the gallery before fitting. Xel rejects identical projected masks. A small change can still look too similar. |
| 3 | Multiple references | Lock one to four supplied images, view directions, rolls and thresholds. The tests use two per design. |
| 4 | Feature extraction | GPT names cues. Xel records image extents and enclosed empty area and traces a selected foreground band across explicit height stations. Depth, scale and hidden features still require input. |
| 5 | Subdivision | Refine a regular section cage up to twice. Open ends stay fixed along the length. The bent frame refines only around each ring. Arbitrary mesh topology is unsupported. |
| 6 | Curves and surfaces | Cubic Bézier chains and natural cubic interpolation feed Open CASCADE lofts with periodic section splines or ellipse sections. |
| 7 | Bent sweeps | Transport cross-sections along a changing spine with an initial transverse direction and per-station twist. Check the cable guide. |
| 8 | Continuity | Check tangent joins on chained Béziers and request C1 or C2 loft interpolation. Inspect highlights and seams. No numerical certification of curvature across arbitrary joined faces. |
| 9 | Branching forms | Build independent Blender implicit branches with local blends, then join the resulting solids. Disconnected branches fail. Intersections between branches may leave seams. |
| 10 | Variable walls | Subtract an inner loft with radial reductions at each control. Reject collapsed profiles and volume discrepancies. Check sloped surfaces separately for true minimum thickness. |
| 11 | Detail | Add radial relief, ribbed profiles, custom section ridges and precise cuts. Check the actual feature against the drawing. |
| 12 | Hybrid solids | Combine curved exteriors and analytic seats, holes or joints. Reopen STEP and verify component volumes. |
| 13 | Multiple view comparison | Compare each reference with a projection of the fitted parts. Use the existing three aligned views separately to check absolute fit. |
| 14 | Feature comparison | Test local mismatch in up to four regions per view. GPT checks features invisible to an outline test, including surface treatment and color. |
| 15 | GPT critique | Inspect the actual render and comparison. Record scores and cue explanations in a new revision with assembly action `judge`. |
| 16 | Automatic revisions | Evaluate up to five exterior changes per study. Tune a section control from the best candidate so far using signed, shrinking steps. Full redesigns after fitting require another chat-directed study. |
| 17 | Alternative selection | Rank the viable studies or choose an explicit index with a documented reason. The winch illustrates why the highest outline rank can be wrong. |
| 18 | Mechanical packaging | Reuse the chosen exterior with reserved spaces and bound tools, or use a dimensional guide around an existing mechanism. Failed layouts can retry numeric dimensions. |
| 19 | Revalidation | Repeat CAD, fit, applicable motion and print checks. For load-sensitive briefs, require a fresh structural study tied to the same project, revision and STEP. Linear screening cannot certify printed strength. |
| 20 | Workspace | Open Visual review in Design. Inspect alternatives, regional comparisons and cue results in the same workspace. Saved manufacturing archives retain the images and report. |

### How to read the measurements

For each camera, Xel centres and scales the reference and the projected CAD independently inside a 180 × 180 square. Overlap is foreground intersection divided by union. This comparison can hide scale or translation errors. The exterior checks retain their common physical frame. The older 72 pixel comparison is retained for comparisons with Run 25. Report both where they differ. Raising a score by changing a camera is possible, so a change in score alone cannot prove better shape.

The ranking averages overlap minus one quarter of the worst regional mismatch per view. The selected candidate must still meet every threshold on the assembled geometry. The qualitative score weights silhouette and proportion at 15% each, surface continuity and identity at 20% each, negative space and detail at 10% each, material and coherence at 5% each. A score of 85/100 is necessary. A failed essential cue, missing required load study, failed view or failed engineering check prevents acceptance.

**Review** means all configured image checks passed and a critique is pending. **Rebuild** means one or more checks failed. **Accepted** requires an explicit review of the current render. The automated test uses an isolated control object to verify rejection, stale inputs, acceptance and unchanged geometry. Product trials never receive scripted approval.

The eight briefs contain dimensions, reference assets, construction alternatives and functional constraints. The geometry and comparison engines have no switches for these products. Existing mechanical generators remain in use. The eighth brief was introduced after freezing the engine for this run. This was an internal holdout, with the developer choosing both the challenge and its acceptance criteria.



### Review of the eight Windows renders

This is a qualitative assessment by ChatGPT after inspecting the rendered outputs. The automated jobs leave the products in their measured states. No score was inserted by a test fixture. Numbers in order are silhouette, proportions, continuity, identity, negative space, detail, material and coherence. Each is out of 10. The second column uses the earlier comparison method on both releases.

| Product | Earlier metric, Run 25 → 26 | Eight scores | /100 | Cue assessment | Evidence and limitations |
| --- | --- | --- | --- | --- | --- |
| Ember lamp | 79.3% → 87.8% | 9 / 8 / 8 / 8 / 9 / 4 / 5 / 8 | 77 | Missing surface relief | The removable shade seats over the LED recess. Xel sampled 288 light rays. The offset tips and open centre read clearly. The right leaf is broad and smooth. The fine vein and translucent edges in the drawing are missing. |
| Coast 130 | 75.5% → 75.5% | 6 / 5 / 4 / 5 / 6 / 5 / 5 / 4 | 50 | Broken roof line | Xel checked 1,080 coupled poses, 864 wheel samples and six connections. Four wheels and the open cabin are visible. A high boxy frame, exposed steering opening, pierced canopy and flat deck interrupt the rounded body. The chosen roof is unchanged from Run 25. |
| Prism iris jar | 88.0% → 90.2% | 8 / 7 / 7 / 5 / 5 / 5 / 7 / 6 | 63 | Hidden leaves and raised lid | Xel checked 121 aperture positions and 145 screw withdrawal samples. The bowl carries the faceted treatment, but a stepped cover hides the iris blades and rises above the rim. Aperture travel alone cannot establish full access to the mouth. |
| Ratchet driver | 77.7% → 87.7% | 8 / 8 / 6 / 7 / 7 / 4 / 6 / 6 | 67 | Grip and collar need detail | The reversing mechanism completed 97 poses and a blocking check. The grip is faceted and the slider is visible. The plain collar, flat handle panels and tiny orange tab lack the depth and texture of the drawing. |
| Open clock | 50.6% → 51.2% | 6 / 5 / 5 / 6 / 4 / 6 / 5 / 5 | 53.5 | Dial and frame need revision | The gear train completed 1,441 poses. Both hands are visible. The centre bar crosses the open dial. The feet read as heavy angular blocks and the lower arch is shallow. The side diagram also misses the actual depth. |
| Self-centering vise | New diagrams | 9 / 9 / 8 / 9 / 9 / 8 / 8 / 9 | 86.5 | All three cues visible | Xel checked 113 openings, opposed travel and radial clearance. Both cheeks are clear, the central slot is open and the orange handwheel is reachable. The squared cheeks meet the simple diagram. The exposed ends still look unfinished. |
| Planetary winch | New diagrams | 8 / 8 / 8 / 9 / 8 / 8 / 8 / 8 | 82 | Cues visible, refine supports | Both ratios and reverse blocking were checked. Bench demonstrator only. The open gears, raised crank and circular base are legible. The thin posts and deep opening below the gear train explain the weaker side match. |
| Cable guide | New diagrams | 9 / 9 / 9 / 9 / 9 / 8 / 8 / 9 | 88.5 | All three cues visible | The bore cleared eleven spherical gauges and two reserved volumes. The broad foot blends into a smooth quarter turn. The outlet is clear. Slight banding around the foot is visible in the render. |

The five artworks come from the earlier test set. Supplemental diagrams are schematic elevations created for these trials. Both views for the vise, winch and cable guide are engineering sketches. Their scores are easier to satisfy than a match to shaded artwork. The primary drawings for the first five products retain the original targets. The driver also changes camera roll, which contributes to the measured gain.

The first winch study favored a shallow drum. Its fitted side view overlapped only 54.3% of the planned envelope against the 60% minimum. The client explicitly selected the deeper drum on the next study. The lamp required a change to the lower attachment after an Open CASCADE intersection returned zero retained volume. The revised attachment stays upright at the seat before twisting. The lighting check now handles dense meshes in batches and counts each ray at most once.

The original seven cases reuse existing functional briefs, including the vise and transmission solvers. The new cable guide uses a transported skin, variable walls, two reserved boxes and eleven spherical clearance gauges along the path. Those samples cannot prove the passage of a rigid plug or a given cable's minimum bend radius.

## Run 25

**0.29.0 · Outside-in product design**

[Windows run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52758926263) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/8e824fc2df1bbd702054f51e58b1815e56315258) · [Seven examples](https://github.com/ManethonSega/Xel-3D-Studio/blob/192767d5a309edd963c19dc175888910fd41741e/README.md#seven-windows-trials)

1. Call assembly with action `study`, a JSON string in `outside` and an optional reference asset. Use `studioRender` for field and petal tools. Xel builds 1 to 18 independent shapes before any mechanism. Chat receives an oblique view, three projections and a content-addressed envelope. No project revision is created yet.
2. Declare six bounds in mm, up to 12 empty boxes, a minimum overlap for each projection and optional fixed solids. Attach a solid to one named part with `new` or `add`. Unbound shapes are guides. A cut may remove material subject to the specified retention fraction. The default is 25%. A volume check alone cannot protect surface detail.
3. After inspecting the images, call assembly `correct` with the selected envelope, a written decision and the engineering inputs. Use each bound solid exactly once with `useOutside`. Use a single art concept for a locked fit. Alternative studies remain separate. Xel can try up to three explicit numeric alternatives after the initial layout. It records rejections and the first passing option. It does not search arbitrary architectures here.
4. The saved pose must satisfy CAD bounds, clearance solids, retained volumes and all three projected overlaps. Masks use 288 × 288 pixels and the same model frame for both shapes. Front is XZ, side is YZ and top is XY. Small features can fall below pixel resolution. A pose check cannot guarantee clearance through a complete motion. Use the mechanical tests as well.
5. Revisions retain the selected study, decision and reference. Changing the exterior requires a fresh study. Run 25 also aligns the Blender camera with CAD when looking along the vertical axis. The clock test checks orientation in the actual render.

In an additional local lamp review, the same locked exterior passed its engineering checks. A subjective 62.5/100 score and a failed leaf profile check produced a new revision in **Rebuild**. The Windows comparison table reports the earlier, unreviewed output. The software never infers user approval from a percentage.

A separate pin guide trial in the live workspace rejects mixing mechanism inputs into a study, a blocked opening, excessive removal, an oversized part, a changed mount, a replaced envelope and a shifted silhouette. It also verifies a valid cut and a second revision under the same envelope. [Protocol tests](tests/outside_check.py) · [Creative workflow](xel-3d-studio/skills/xel-creative/SKILL.md)

## Run 24

**0.28.0 · Organic surfaces and Blender studio views**

[Windows run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52748326429) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/8bb7e134bcf87627f827c4f2d174fd399e6e1216) · [Product tests](tests/atelier_check.py) · [Worker](native/atelier_worker.py)

### Geometry and review

* Xel can fetch the [official Blender 4.5.18 LTS Windows x64 archive](https://download.blender.org/release/Blender4.5/). The first studio request verifies the 398,359,975 byte archive against its SHA-256 digest before extraction. It caches the portable installation in the local Rendering folder. Regular builds still work without Blender.
* The packaged worker receives numeric profiles, colours and checked triangle data. A request cannot supply a Blender script, an executable path or a .blend file. Blender runs in the background with factory settings and automatic script execution disabled. Cycles uses four CPU threads. Processing stays local. Calling ChatGPT is subject to the user's plan and usage limits.
* With `studioRender` enabled, define a `petal` feature with 2 to 12 rising sections of [x, y, z, half width, half depth, twist in degrees]. A reference guide can move and resize intermediate profiles. Blender interpolates the centres, radii and angles with cubic curves. Open CASCADE lofts the elliptical profiles while preserving the seam. Use `ruled` for straight spans between successive profiles.
* Use a `field` feature with 2 to 12 overlapping spheres of [x, y, z, radius]. The Blender worker combines their signed distances with a smooth union and fits contours at 15 heights using 32 radial directions. Xel builds periodic splines through the samples and lofts a CAD solid. This approximates the field and trims the poles. Use separate features for branches, through holes and precision seats. Sampling can miss small features or disconnected regions. Inspect the exported solid before relying on its dimensions.
* The chat supplies a design brief and critical interfaces. The engine has no new product dispatch table. The five reference trials reuse test-side CAD and constraints, including prior mechanical designs. The vise and winch use existing mechanism generators. Their purpose here is to stress a common renderer and export path. These tests do not demonstrate autonomous invention of seven machines.
* The studio image uses component tessellations from the successful build, tied to the exact STEP file by its digest. Xel includes Studio.png and render metadata in the ZIP and can recall the image through assembly review. The studio view shows the saved pose. Changing the interactive camera or motion slider does not change the stored image.
* A scorecard is optional on reference briefs. For each category, the reviewer gives an integer rating from 0 to 10. The weights are silhouette 20%, proportion 20%, continuity 15%, identity 15%, negative space 10%, detail 10%, material 5% and coherence 5%. An accepted result requires at least 80 points, every mandatory feature and the geometric comparison thresholds. The scores come from the reviewer. They do not measure physical performance.

### A minimal reproducible request

Pass this object as arguments to the assembly tool after CAD setup. This uses the same dimensions as the comparison below.

```json
{
  "action": "correct",
  "kind": "form",
  "studioRender": true,
  "art": "{\"brief\":\"A two-lobed test envelope\",\"aspect\":0.7,\"concepts\":[{\"name\":\"Envelope\",\"features\":[{\"part\":\"Shell\",\"op\":\"new\",\"type\":\"field\",\"balls\":[[0,0,-4,9],[0,0,4,9]],\"blend\":2}]}]}"
}
```

### libfive evaluation

Built [libfive at ea5096f](https://github.com/libfive/libfive/tree/ea5096faaa12a2953b4480ec94b1c8151e641212) on Linux. For two spheres of radius 9 mm centred at z = ±4 mm, combine the two signed distances using `min(a,b) - max(2 - abs(a-b),0)^2 / 8`. Integrating the cross-sectional areas over z gives 5,001.565 mm³. For libfive the sampling region was a 30 mm cube centred on the origin. Mesh volume was measured with signed tetrahedra.

| Output | Triangles | Volume in mm³ | Relative volume error |
| --- | ---: | ---: | ---: |
| libfive, resolution argument 1 | 4,860 | 5,011.340 | 0.195% |
| libfive, resolution argument 2 | 19,420 | 5,003.932 | 0.047% |
| libfive, resolution argument 4 | 77,740 | 5,002.156 | 0.012% |
| Xel fitted CAD solid | N/A | 5,004.494 | 0.059% |

The finest libfive mesh was closer in volume on this example. Volume error cannot establish local accuracy or fit. The chosen Xel path produces a CAD solid for STEP and subsequent booleans. The libfive mesh would need a separate conversion and validation path. Keep libfive as a candidate for more complex topology. No libfive binaries ship in this release.


## Run 23

**0.27.0 · Reference matching and breakaway supports**

[Windows run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52634800195) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/29f96af3c0b425fffb5d737a2a753a66fb5a8cfc) · [Reference checks](native/fidelity.py) · [Fin planning](native/fins.py) · [Assembly integration](native/artwork.py) · [Regression tests](tests/reference_gate.py)

### What changed

1. **Attach the reference.** Matching mode requires a local image asset. The matching workflow stores a copy and its digest. Open-ended design and older projects remain available.
2. **Describe visual features.** ChatGPT reads the reference in the conversation and specifies 2 to 12 visible checks, viewing direction and important dimensions. The local engine has no separate vision service.
3. **Reconstruct shapes.** Use a cropped foreground region to generate a stack of sections, or guide an existing spine with nearby silhouette spans. The designer supplies depth and scale. Isolate the subject from shadows and other drawings.
4. **Inspect three projections.** The comparison sheet shows the reference, matching CAD view, front, top and silhouette differences. Orange marks missing areas, teal marks excess and navy marks overlap.
5. **Review the actual image.** ChatGPT records a finding and an explanation per feature. Xel rejects reviews for a different render or construction.
6. **Reject poor matches.** Default limits are 72% minimum filled exterior overlap, 45% minimum foreground overlap, 20 percentage points maximum difference in void fraction and 18% maximum relative aspect error. These are screening thresholds. A negative visual finding still requires a rebuild.
7. **Replace geometry.** ChatGPT can supply up to three alternate constructions to test after a failed build or outline. After rejection, replace the feature construction. Locked reference, visual checks, tolerances and declared fit constraints carry forward. The plugin cannot infer arbitrary unseen geometry.
8. **Vary sections.** Place 2 to 18 offset, scaled and twisted profiles along a path with increasing Z. Choose an ellipse, ribbon or polygon.
9. **Shape asymmetric surfaces.** Combine separate spines for branches. Use lofts for smooth profiles or triangulated panels for faceted shells.
10. **Add detail.** Use geometry for cuts, relief and repeated texture. Assign colours and material labels by part. Check the actual mechanical surfaces after changes. Colour previews do not program a printer.
11. **Generate breakaway fins.** Opt in selected parts. The planner samples reachable downward-facing surfaces in print orientation, creates tapered fins and joins them to a print-only copy. [Wingman](https://starthere00.com/tools/wingman) inspired the workflow. Xel generates these solids locally.
12. **Edit placement.** Use [Breakaway fins](docs/screenshots/Match-Clock-fins.png) to adjust neck width, spacing and per-part XY rows. Blank rows for the entire part disable its fins. Automatic placement recomputes the grid.
13. **Record calibration.** Only a clean release recorded for the same printer, stock, layer height, nozzle and neck counts. Trial values stay uncalibrated. A synthetic test exercises profile selection.
14. **Check access.** Set exclusion rectangles around functional and finished areas. The planner checks a straight downward exit envelope after neck fracture. It cannot predict snap force, scarring, bed adhesion or every tool approach.
15. **Separate exports.** Clean STEP and normal 3MF plates remain available. Optional fin plates have matching numbers under `Breakaway/`. The slicer compares automatic supports on clean plates with built-in fins and automatic supports disabled. A long bridge move is a reason to review the toolpath.
16. **Keep the verdicts separate.** A passing engineering result can coexist with **Review** or **Rebuild**. Only a passing outline and positive, current per-feature feedback qualify for **Accepted**. A provisional export is still available for inspection.
17. **Retest five products.** The [client inputs](tests/reference_briefs.py) supply editable design features and prepared reference crops. The [Windows tests](tests/reference_check.py) rebuild and check motion or clearance, verify the exported image, STEP and 3MF data, and exercise the embedded interface. A separate synthetic shape checks rejection, reconstruction and stale feedback. No visual winner is encoded in the product tests.

The CAD installer also retries short-lived Windows file locks. First-run engine downloads still require access to the dependency hosts. All new calculation and slicing work runs locally without a paid inference endpoint.


## Run 22

**0.26.0 · 29 December 2026**

[Windows run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52624187464) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/937c64fd361399ac0a45f9a51220acc74d02a67a) · [Native search](native/creative.py) · [CAD integration](native/artwork.py) · [Client briefs](tests/creative_briefs.py) · [Acceptance tests](tests/creative_check.py)

### What changed

1. ChatGPT leads the industrial design brief, including intended use, proportion, contact and visual direction.
2. Creative instructions are separate from the mechanical reference. Both use the same local workspace.
3. ChatGPT can sketch concepts automatically with included image generation. Local CAD studies always run, even without image generation.
4. Xel samples 8 to 12 bounded variants. Shared engineering features remain fixed.
5. Construction signatures distinguish different CAD operations. A palette change alone cannot create a new family.
6. Shape evaluation uses isolated design features. Mechanical checks use actual assembled solids.
7. Three views determine pair similarity. The rejection threshold follows the median overlap plus 0.075, limited to 0.86 through 0.956. It is an engineering heuristic for visual variety.
8. The search compares admissible trios. Each finalist advances through the project checks. If three distinct options cannot pass, Xel asks for revised constructions.
9. ChatGPT reviews all three pairs using renders from the current revision. Comparisons refer to exact image hashes.
10. Each vote needs an explanation. The selected design carries a silhouette, proportion and detail assessment. An override or tie requires a reason.
11. Two distinct CAD changes are required to reach **Reviewed**. An optional third revision is available. Preview exports can still be inspected.
12. Each change rebuilds the selected design with its protected regions, gauges, declared motion tests and exchange checks. Earlier versions remain available.
13. Before review, a preference selector can regenerate the shortlist. Restrained and expressive first respect the requested end of the parameter range. Balanced trades off distance from the middle against shape separation.
14. **Finalists**, **Revisions** and the construction sheet show the real geometry and reasoning. The sheet displays the isolated tools, including removed material in copper. Study images use their own scales.
15. The README now starts with one product, a short workflow and five examples. Earlier instructions and development history are preserved below.

### Windows evidence

All 16 Windows jobs passed. The Windows workflow used the packaged local Xel server and an Edge test host. The five input briefs and pairwise reviews are client fixtures. ChatGPT examined CAD renders and wrote the reviews during development. The tests replay those decisions against newly generated images in the recorded order, without a billed API call. These results do not prove that the visual judgments generalize to all products. There was no physical build or test inside a signed-in Desktop account.

| Product | Selected dimensions and evidence | Construction tools | Three designs | Final assembly |
| --- | --- | --- | --- | --- |
| Coast 130 V3 | 10.4 mm canopy rise, steering ±22°, each door 80°, roof lift 48 mm. 864 independent wheel poses. Overall length 207 mm. | [Studies](docs/screenshots/Review-Coast-studies.png) | [Compare](docs/screenshots/Review-Coast-compare.png) | [Motion](docs/screenshots/Review-Coast-motion.png) |
| Iris jar V7 | 67.2 mm waist radius. Six blades, 121 iris samples, three turns of screw withdrawal. Inspect support removal and long bridge paths. | [Studies](docs/screenshots/Review-Iris-studies.png) | [Compare](docs/screenshots/Review-Iris-compare.png) | [Motion](docs/screenshots/Review-Iris-motion.png) |
| Luma V2 | 127 mm petals. At elevations of 20°, 40°, 60° and 75°, the shade intercepted 54, 54, 54 and 0 of 72 rays. These are geometry samples only. | [Studies](docs/screenshots/Review-Lamp-studies.png) | [Compare](docs/screenshots/Review-Lamp-compare.png) | [Revisions](docs/screenshots/Review-Lamp-history.png) |
| Index palm ratchet | 23 mm grip radius. 97 poses, reverse obstruction and reset. The slider follows a computed clearance envelope. Elastic return, wear and printed strength remain unmeasured. | [Studies](docs/screenshots/Review-Driver-studies.png) | [Compare](docs/screenshots/Review-Driver-compare.png) | [Motion](docs/screenshots/Review-Driver-motion.png) |
| Twelve desk clock | 173 mm dial envelope. Two ideal spur ratios of 1:3 and 1:4. A hand-driven 4,320° input produces 360° output. The display has no time source. | [Studies](docs/screenshots/Review-Clock-studies.png) | [Compare](docs/screenshots/Review-Clock-compare.png) | [Motion](docs/screenshots/Review-Clock-motion.png) |

### Reproduce a product trial

Use the Windows versions and packages pinned in the [workflow](.github/workflows/run0.yml). From the repository root run `python native/build.py` and `python -u tests/view.py --creative Lamp`. Replace Lamp with Coast, Iris, Clock or Driver. The workflow retains revision packages and UI screenshots. The lamp job also tests duplicate shapes, invalid review data, changed design preference and the study count boundaries.

The executable SHA-256 for 0.26.0 is `83d563c4fdcfb851dfa43c203c51d6acad1ec97a3847d27b82f55843bb25ab39`.

## Archived material through Run 21

The following guide and test records describe earlier releases. See the [current README](README.md) for the new review controls. Existing projects keep their original workflow.

## Verification

### Run 21

[Windows test run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52614931078) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/1867bc31a27f20bfdc111571946944c8fe622a28) · [Product inputs](tests/art_briefs.py) · [Acceptance tests](tests/art_check.py)

All eleven Windows jobs passed. The packaged Xel executable built two shapes for each of three briefs. Edge exercised the actual embedded interface with a simulated ChatGPT host. These checks cover Windows x64, the stdio process, CAD engines and panel. They do not establish behaviour in a particular signed-in Desktop session. The three product briefs live under tests. GPT supplied the design directions, geometry inputs and critique. Xel handled the builds, measurements, ranking and regression checks. CI replays the inputs without calling an AI service.

| Design | Checked result | Parts / plates | Windows views |
| --- | --- | ---: | --- |
| Coast 130 V2 | Saltwater coupe and Dune scout. The selected car retains the original steering, four rolling snap-fit wheels, two doors and removable roof. Overall length is 207 mm. | 24 / 2 | [Compare](docs/screenshots/Art-Coast-compare.png) · [Motion](docs/screenshots/Art-Coast-motion.png) |
| Iris jar V6 | Reeded porcelain and Tidal chalice. Six leaves retract from the 28 mm mouth. A separate collar bonds under the fixed lid and screws onto the vessel. | 13 / 5 | [Compare](docs/screenshots/Art-Iris-compare.png) · [Open](docs/screenshots/Art-Iris-motion.png) |
| Luma desk lamp | Dawn spiral and Lantern bloom. The removable shade uses a fluted loft. The second revision changes ten ribs to nine and deepens the copper trim colour. | 3 / 2 per revision | [Design](docs/screenshots/Art-Lamp.png) · [History](docs/screenshots/Art-History.png) |

| Coast 130 V2 | Iris jar V6 |
| --- | --- |
| ![Coast with sculpted front fairings and alternate roof designs](docs/screenshots/Art-Coast.png) | ![Iris jar with a threaded collar, fluted grip and brass-coloured control ring](docs/screenshots/Art-Iris.png) |

**What was measured**

- The Coast study reuses the Run 16 component sources. Both designs passed the coupled solver. The selected version checked 276 part pairs, 1,080 coupled poses and 864 independent rolling samples. The panel test moved the steering and one door. Printed snap retention, friction and durability still need trials.
- The jar uses the existing diaphragm solver. Xel checked 241 forward and return poses and sampled 145 positions along three turns of screw removal. The projected opening varied from zero to 615.72 mm². The interior has a flat floor and a wider chamber below the neck. The iris clears the mouth. The opening is narrower than the chamber. **Inspect supports and bridge paths**, particularly the vessel shoulder on plate 2. A long slicer extrusion is not a measurement of free air span. Check thread fit, collar bonding, support removal and operation on a print.
- The lamp test used a plain-background sketch. R1 front silhouettes overlapped it by about 90% and 71% after cropping and rescaling. The selected 159 mm housing fits an assumed 40 mm diameter, 12 mm tall battery LED puck in CAD. Electronics, thermal performance, stability and illumination remain untested.
- Xel reopened the STEP assemblies and checked their volumes. Strict lib3mf reads verified manifold oriented meshes. The tests compared saved and returned preview hashes, reloaded earlier geometry, exercised selection and preserved the last good revision after a failed gauge. An additional independent read of the exported assemblies checked the mouth, floor, light cavity and per-object 3MF colour and material records.

Windows executable SHA-256 for 0.25.0 is `f41380f7bccce4c3936b6dceda60d6a4c7cfdb6bb76596867d0d0f92e7683388`.

### Run 20

[Windows test run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52576853832) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/tree/7962503eb13cffa94a75b58b6c43c8e93e6cddfa)

All ten Windows jobs passed. The four goals supplied no part files, tooth counts, linkage layouts, cam profiles or solved frames. The table shows peak position errors in mm.

| Motion goal | Pinion / driven teeth | Tracks / slides | Centred | At either wall | Limit | Parts / plates |
| --- | --- | --- | ---: | ---: | ---: | --- |
| Dwell and lift | 22 / 18 | 1 / 1 | 0.0021 | 0.3451 | 0.45 | 13 / 2 |
| Independent return | 18 / 20 | 2 / 2 | 0.0031 | 0.4258 | 0.45 | 19 / 2 |
| Proportional slides | 20 / 22 | 1 / 2 | 0.0800 | 0.4082 | 0.45 | 17 / 2 |
| Oblique input | 22 / 18 | 1 / 1 | 0.0026 | 0.3846 | 0.42 | 13 / 2 |

The independent return needed two tracks. The proportional slides shared one. On the selected shared layout, Xel moved the pin and reduced worst contact error from 0.478 to 0.408 mm. An earlier layout still exceeded tolerance after adjustment and was discarded. The oblique shaft test measured 12 mm of journal engagement along the actual shaft axis.

![Oblique horizontal input driving an inclined output through a face cam](docs/screenshots/Cam-Oblique.png)

**Verification.** Xel checked 1,194 dial positions at 0.5° spacing, 121,827 moving part pairs across those positions, 239,980 additional pairs at groove contact and 109,145 insertion pairs. The contact sweep tests both walls on each track and every combination for independent tracks. The intentional pin contact is solved from the groove walls. Each bevel mesh was checked through one pitch at 25 positions with two additional flank probes per position. The packaged app also exercised an invalid path, reopening the saved projects, archive checksums, motion controls, reset and narrow layouts.

**Independent export review.** Reopened four assembled STEP files and 62 component STEP files, checked volumes and verified eight 3MF plates for mesh orientation, placement and part coverage. Measured the grooves, pin axes, balls and sockets from the exported parts and reconstructed motion at 11,904 positions spaced 0.05° apart. Both wall contacts stayed inside the targets. Solid interference checks also covered three intermediate poses per assembly.

**Test environment.** Windows runners used the packaged Xel executable and Edge with a simulated ChatGPT host. The test did not cover a signed-in Desktop session or physical printing. Sampled motion cannot rule out every collision between samples.

Windows executable SHA-256 for 0.24.0 is `8ac7125bbe91595f22d33d42db45c0680cf1831ce9d2ffdee1704f3fecdb249c`.

### Run 19

[Windows test run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52562979515) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/tree/909b3917ecb8db36304aa9f741e4e66575a8a957)

| Goal | Gear teeth | Sliders | Input poses | Peak / allowed error | Parts / plates |
| --- | --- | ---: | ---: | ---: | ---: |
| Inclined transfer | 20 / 21 | 1 | 241 | 0.200 / 1.10 mm | 9 / 2 |
| Twin lift | 24 / 22 / 28 | 2 | 193 | 0.637 / 1.20 mm | 15 / 2 |
| Oblique travel | 22 / 30 | 1 | 161 | 0.006 / 0.05 mm | 9 / 2 |

All nine Windows jobs passed. The three spatial tests supplied no parts, connections or solved frames. The first generated one geared output. The second selected a branching transmission driving two distinct inclined guides. The third moved a single point in X, Y and Z simultaneously. Xel checked pitch distances and both tooth flanks over a tooth cycle, matched shaft bores, tested insertion and checked moving meshes at half-degree intervals. A noncollinear rail request failed without saving a design.

**Independent checks.** All three Windows assemblies and 33 individual STEP solids reopened with matching volumes. Strict 3MF checks covered all six plates. A separate calculation used sphere centers from the exported solids to reconstruct 5,923 poses at 0.05° intervals. Three additional solid-intersection checks per assembly tested positions between the plugin samples.

**Gallery regression.** The Windows test created 12 local projects, verified both pages, searched across the full list, tested no matches, changed sort order and opened the oldest item. All 12 remained available.

**Limits.** Windows tests used the packaged executable and Edge with a simulated ChatGPT host. They did not exercise a signed-in Desktop session or physical prints. The results assume ideal gear ratios and centered bearings. The displayed rod pose selects one roll orientation. Actual backlash, rod roll, friction, strength, socket retention, adhesive fit and contact between samples still need physical testing.

Windows executable SHA-256 for 0.23.0 is `d93f433a7d4e828af994b9d14716c340987df6735e6ae714ddaa867ea88fb07d`.

### Run 18

[Windows test run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52547105953) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/tree/99ad4789b093267e9a60ff34113c725dde1b765f)

| Output goal | Graphs evaluated | Moving bars | Fixed pivots | Coordinates fitted | Poses | Peak / allowed error | Parts / plates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Straight-line guide | 47 | 5 | 2 | 6 | 201 | 0.275 / 0.50 mm | 11 / 1 |
| Rising transfer | 47 | 7 | 3 | 10 | 193 | 0.191 / 1.00 mm | 15 / 2 |

All eight Windows jobs passed. The interface tests ran packaged Xel with Edge in a simulated ChatGPT host. They checked the two different layouts, every sampled link length and input angle, the target knots, motion controls, reset, a narrow panel, save and reopen, STEP and 3MF exports, and refusal to save an infeasible one-bar request. Both selected designs have one degree of freedom. Xel checked coaxial engagement and collisions along sampled insertion and motion paths. Only selected layouts received the full CAD checks.

**Independent export check.** All 50 individual STEP parts reopened as valid solids and matched the three assembled models. The five 3MF plates contained every part once. A separate calculation sampled the two paths at 0.025° intervals (3,922 poses). The peak errors agreed with Xel to three decimal places. Solid intersection checks at three additional positions per path found no overlap.

**Coast 130.** Starting with the existing steering layout, Xel evaluated 37 pairs of dimensions. Spread changed from 0 to 6.0 mm and arm length from 18.5 to 19.0 mm. Peak angular error over −20° to +22° fell from 1.823° to 0.029° against a 0.12° limit. This test reuses the car geometry. The two path tests start without part definitions.

These tests exclude signed-in Desktop tab behavior, printed fit, friction, strength and contact between samples. Windows executable SHA-256 for 0.22.0 is `60c03adf631426e391b9b1dc446526aa0456ebb73ef4c05588bb7a435768edf8`.

### Run 17

[Windows run 52539333020](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52539333020) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/d4eefeafeac4a4c31491ca73dc47e64550afa858) · [Coast acceptance test](tests/synthesis_check.py) · [Alternate targets and rejection tests](tests/synthesis_test.py)

All seven Windows jobs passed. The original parallel-steering Coast 130 remains a separate regression test. The new test starts with zero arm spread. The fixture specifies adjustable geometry and acceptance criteria. The production search has no vehicle names, predetermined fit values or precomputed steering poses.

**What Xel selected.** With 32 mm between steering pivots and 130 mm to the rear axle, the search evaluated 21 values. One candidate could not complete the motion. The selected 6 mm outward offset per arm changed the tie-bar hole spacing from 32 to 44 mm. Because each wheel moves around its pivot, using the distance between the wheel centers at rest would give the wrong target for this layout.

| Coast 130 test | Windows result |
| --- | --- |
| Peak output error on the same required interval | 1.823° with parallel steering, 0.029° after fitting |
| Full working travel | 0.035° peak and 0.018° RMS error across 88 positions, with a 0.12° limit |
| Left turn at working limit | Inner 23.00°, outer 20.99° |
| Right turn at working limit | Inner 22.41°, outer 20.50° |
| First sampled contact | Tie bar against body at −22° and +24.5° input. Xel applied a 1.5° margin |
| Static checks | 24 parts, 276 pairs, six snap retainers and six sleeves |
| Moving checks | 3,007 states including 1,080 synchronized poses, 1,152 independent wheel samples and 252 combinations |
| Other functions | Both doors reach 80°, canopy lifts 48 mm and all four wheels rotate through 360° |
| Manufacturing | Assembled STEP, 24 individual STEP solids and two 3MF plates, 2 pieces on one and 22 on the other |

![Windows assembly with both doors open, canopy raised and steering engaged](docs/screenshots/Synthesis-Assembly.png)

The Windows test independently reconstructed the displaced wheel axes at every reported steering position. A separate audit remeasured the cylinders in the exported STEP parts and solved the constant tie-bar length at 871 positions spaced 0.05° apart. The peak output error rounded to 0.035°. Open CASCADE reopened every STEP solid. Strict lib3mf and a placement check confirmed that every part appears once, with at least 5 mm of plate border and spacing.

The numerical suite also varied reference distance on a linkage in another plane, fitted an unrelated input/output curve and rejected invalid targets and incompatible axes. Reproduce the Windows tests using the [workflow](.github/workflows/run0.yml), `python tests/synthesis_test.py` and `python tests/view.py --synthesis` after building.

**Limits.** The numerical fit assumes rigid, centered joints. The CAD model has 0.32 mm radial gaps at its pivots. Printed play, alignment and friction can dominate the small angular residual. Sampled checks cannot exclude contact between samples. The Windows executable and Edge ran in a simulated chat host. Physical printing and a signed-in Desktop session were outside this test. Xel adjusts one shared dimension on an existing graph. It does not invent a new linkage topology.

Windows executable SHA-256 for 0.21.0 is `a86139b8fcd72bdc90471463d863d61313c7f2e049037ea4f86823cd4239eb98`.

### Run 16

[Windows run 52530788981](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52530788981) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/57d1864b3380fcfceccd57bc19ce290e754c7342) · [Coast 130 design inputs](tests/fixtures/coast130.json) · [Independent constraint cases](tests/motion_test.py)

The Windows workflow passed all six jobs. The coupled test built nine CAD source designs through the packaged Xel tools, positioned twelve components, added six snap pins and six sleeves, then reopened the saved revision. The fixture contains the product geometry and requested joints. No Coast model, part list, predicted stops or motion frames are embedded in the solver.

| Coast 130 check | Windows result |
| --- | --- |
| Assembly | 24 parts, 276 static pairs, 2,506 insertion pair samples |
| Parallel steering | First link to body contact at ±24°. Usable input ±22°. Maximum numerical closure error 1.68e-14 mm |
| Doors | Opening contact at 82.5° each. Left travel from 0 to −80°, right from 0 to +80° |
| Removable canopy | 48 mm of vertical extraction checked |
| Four wheels | Full revolutions at three steering positions, 864 independent rotation checks |
| Combined motion | 1,080 synchronized poses and 189 combinations of steering, door and extraction positions |
| Full motion search | 2,659 sampled states and 419,508 moving pair tests, including the stop searches |
| Edge workspace | Eight sliders, visible motion, reset, switching to Joints and back, and a narrow layout check |
| Export | Assembled STEP, 24 individual solids and two 3MF plates on a 220 × 220 × 250 mm bed |

![Door and roof movement with the steering turned, rendered by Xel on Windows](docs/screenshots/Coupled-Lift.png)

![Wheel controls and measured motion checks on Windows](docs/screenshots/Coupled-Travel.png)

An independent Open CASCADE read of the Windows archive verified positive volumes for all assembly and individual solids. Strict lib3mf opened both plates. The first holds the frame and body, the second the other 22 pieces. Each appears once, with at least 5 mm of plate margin and spacing. Mesh volumes agree with the solids to within 1%.

The numerical suite checks a non-parallelogram linkage in the YZ plane, branch continuity, an unreachable input, ambiguous and nonparallel pivots, conflicting and cyclic parents, invalid ranges and a collision caused only by combined travel.

**Limits.** Windows tests used the packaged executable and Edge with a simulated chat host. A signed-in Desktop session and physical prints were outside this test. The loop error is a numerical residual. It says nothing about manufacturing tolerance. Coast has parallel steering, so the two front wheels turn together without an Ackermann angle difference. Xel samples geometry and does not guarantee continuous clearance between samples. Snap fatigue, friction, load capacity and real print fit remain unverified. The solver supports the constraint types above and requires a supplied graph.

To repeat on Windows, follow the [workflow](.github/workflows/run0.yml) for Go, Python and test dependencies. Run `python native/build.py`, `python tests/motion_test.py` and `python tests/view.py --coupled`. The test writes `build/Coast-130.zip` and three screenshots. The executable SHA-256 for 0.20.0 is `0e64ff6201ca25ce71154da4956d1457649b6395a9b05f08a9790571695506b0`.

### Run 15

[Windows run 52509696096](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52509696096) · [Tested source](https://github.com/ManethonSega/Xel-3D-Studio/commit/78096fdf61eff1e4f84deb01548f6f8b60ba37cf) · [Acceptance fixtures](tests/connector_check.py) · [Connector calculations and geometry](native/connectors.py)

The Windows job starts the packaged `xel.exe`, sends the test briefs through the plugin, uses Edge for the embedded workspace and retrieves the manufacturing archives through Xel. The tests supply design inputs and assert results. The shared connector engine receives solids, positions, motion and load data. The existing transmission, iris and vise builders expose their mating geometry to the same engine. The six mechanisms are acceptance cases, with no lookup by product name in connector selection.

| Assembly | Windows result | Inspect |
| --- | --- | --- |
| Roadster | Four split pins, four replaceable hubs and four independent wheels on one body. 25 positions per wheel plus 25 synchronized positions. A matching four-piece coupon is included. | [Assembled](docs/screenshots/Joint-car.png) · [Exploded](docs/screenshots/Joint-exploded.png) |
| Removable door | A 90° hinge with nine positions and two stop checks. Changing retention to a solid pin and the bearing to a direct bore saved revision 2. | [Hinge](docs/screenshots/Joint-door.png) |
| Planetary gearbox | Solid keyed input with a separate retainer. One input turn produced 0.25 output turns in reduction and 1.00 in direct drive. | [Drive](docs/screenshots/Joint-gearbox.png) |
| Iris | Eight captured journals with 0.38 mm radial clearance. The ring opened the aperture to 32 mm and closed it to 0 mm. Friction was not measured. | [Pivot](docs/screenshots/Joint-iris.png) |
| Fixed bracket | The PLA estimate rejected the snap at 9 N shear. A keyed sleeve, solid shank and transverse key passed the static checks. | [Bracket](docs/screenshots/Joint-bracket.png) |
| Self-centering vise | Preserved the opposing threads and solid hex drive, added a keeper and checked 113 jaw positions. The connector estimate used 200 N·mm. | [Vise](docs/screenshots/Joint-vise.png) |

<details>
<summary>What the twelve checks cover</summary>

1. Interpret relative travel and transmitted torque as free rotation, a stopped pivot, a fixed joint or a drive.
2. Generate parametric seats, pins, flexures, sleeves, keys and stops in CadQuery.
3. Choose a direct bore or replaceable hub from available stock and user preference.
4. Estimate arm deflection, root strain and the force to squeeze both arms together.
5. Check shoulder or keeper capacity, bending, shear and torsion against assumed limits.
6. Apply material, nozzle, layer height and per-surface tolerance to the estimates and fit.
7. Orient new split pins with flexing in the print bed plane.
8. Check approach, sleeve insertion, key access and geometric capture.
9. Check solids for collision, move joints individually, sample synchronized travel and test hinge stops.
10. Increase the pin size or replace the snap when a load estimate fails. Refuse an infeasible selection.
11. Add one coupon per distinct generated fit when requested.
12. Explain the decision and failed candidates, offer a preference in chat and allow a checked revision in the workspace.

A compact roller exercised automatic direct-bore selection. Reusing the hinge faces with zero relative travel, 22 N shear and 20 N·mm torque produced a 9 mm solid pin and a keyed drive. The blocked insertion, contradictory motion and torque, missing stock and 4,000 N pull cases all ended without a saved revision. The preference prompt also left the model unchanged until a selection was made.

</details>

**Export audit.** All six Windows archives reopened. Assembly hashes matched their reports. Open CASCADE checked 59 component solids and the matching individual STEP files. Strict lib3mf checks found 65 oriented, manifold mesh objects across ten plates, including four coupon pieces and two setup gauges. The 65 binary STL files passed length, coordinate and positive volume checks.

**Print review.** PrusaSlicer reported support material and bridge paths over the 30 mm setting for both the gearbox and the iris. Inspect those layers and support removal access. The other four assemblies have geometry-only plates. Test the fit and secure loose keys before use. The example loads have no certified capacity.

To repeat the joint tests on Windows, build the plugin with `python native/build.py`, install the workflow test dependencies and run `python tests/view.py --joints`. The **Xel-connectors-Windows** artifact contains seven screenshots and six manufacturing ZIPs. The gearbox and iris tests include PrusaSlicer. The embedded host is simulated. These checks cover Windows and Edge, without an authenticated ChatGPT Desktop session or physical print testing.

Windows executable SHA-256 for 0.19.0 is `a4298743e5726020a20c2000a32b76e3723c8301adbe337d2fcafbef20fad6b2`.

### Windows exports in 0.18.0

[Source](https://github.com/ManethonSega/Xel-3D-Studio/commit/bac4c6bf0ed856056e02bb68ebae0999ba3eadb3) · [Windows regression run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52500503991) · [Screenshots](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52500503991/artifacts/18136450916) · [Export test](tests/export_check.py) · [File checks](native/exports_test.go)

The [Windows workflow](.github/workflows/run0.yml) passed all four jobs (68 steps including setup and packaging). The export test ran the packaged `xel.exe` and the native Windows Save As dialog with the panel in Edge. The surrounding ChatGPT host was simulated. This leaves the signed-in Desktop app's permissions, picker focus and download handling unverified.

- Xel created a test car. The test cancelled the picker, retried and saved a manufacturing ZIP, checked STEP and renamed STL in a folder containing spaces and an accented character. It compared the actual files with the paths shown, checked the ZIP bytes, STEP hash and STL length, and confirmed Windows accepted **Open folder**.
- The panel stayed in one frame. The test held back a second transfer chunk to capture the first 192 KiB acknowledgement. It also checked a 375 px layout, a rejected ChatGPT download, retry and the unconfirmed location message.
- File tests rejected bad offsets, altered bytes, unexpected extensions and supplied paths. A failed integrity check left the existing destination intact. Only the Windows picker supplies a save path. The app-only `export_file` tool does not open a new workspace.

All 14 files in the private release were checked after publication. The 12 shared files matched the Windows build after accounting for private author metadata and the gzip platform byte on two identical WebAssembly payloads. The executable SHA-256 is `f174b45811b75d20acede8c9f514f895e7ead35bab473c558008a2a2f0128e82`.

### Run 14

[Source](https://github.com/ManethonSega/Xel-3D-Studio/commit/73960baf57240db834acec20479e2be61f6382de) · [Windows regression run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52493419924) · [Live build test](tests/live_check.py) · [Workspace test](tests/workspace_check.py)

**How the workspace stays open.** Only one of the 18 tools declares a display. For the first build, `open_studio` with `mode=live` returns a workspace ID and an operation ID called `run`. Subsequent operations use `live_build` with `action=start` and the same workspace. Pass the new run to one supported CAD, assembly, analysis, reinforcement or design operation. Call `live_build` with `action=status` until ready. A separate local worker lets the panel receive updates while the calculation runs. Mesh bytes travel through the app-only frame request. The final project and revision open automatically when there are no pending edits.

**Windows test.** The packaged Windows executable ran in two processes with an Edge panel in a simulated chat host. A draft was visible before the car finished. The panel received the chassis, rear axle and front axle, then opened the saved assembly. The test exercised pause, resume, cancellation, failure recovery, a second CAD correction trial, a narrow viewport and protection of an unsaved edit. One browser page and one embedded Xel frame remained open. A second workspace could not retrieve the first workspace's preview. The four Run 14 screenshots above came from [this Windows run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52493419924/artifacts/18134120328).

**Additional local checks.** In a second simulated host with model context updates disabled, Xel created a design and showed revisions 2 and 3 in the same frame using the ID from the initial response. Xel also streamed the nine-part vise, corrected a ParCAD shaft guide and tested two reinforcement options for a CadQuery bracket. With the same illustrative 20 N load, the selected 11 mm rib reduced estimated peak stress from 6.46 to 2.14 MPa. Xel reopened the saved study. This is a numerical screening example. No print or physical load test was performed.

**Desktop boundary.** The test drives Xel inside a simulated chat host. A signed-in ChatGPT Desktop session on the target PC was unavailable. The remaining check is to request a design followed by two edits in one Desktop conversation, observe the first draft before completion and confirm the same native tab is reused throughout. The test host cannot establish native tab behavior or the timing of GPT tool selection.

**Release verification.** All three Windows jobs passed, including all 56 workflow steps. The private 0.17.0 release was downloaded and checked against the prepared 14-file package. Its 12 public package files matched the Windows build after accounting for private author metadata and the gzip platform header on two identical WebAssembly payloads. The two compatibility manifests were checked separately. Windows executable SHA-256 is `200da63b49fff18bae859a908ffc39a264146d5412084761de557bb0b9ba4d1c`.

### 0.16.1 dropdown contrast

The workspace, Studio and Replay now set both the text and background colors on dropdown options. Studio uses the browser's customizable picker for side-panel fields where available. Other hosts keep the native picker. High-contrast mode uses system colors.

[Menu test](tests/menu_check.py) · [Windows run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52482705550) · [Source](https://github.com/ManethonSega/Xel-3D-Studio/commit/c96ed6ddded9727f002bb70dbc8dd815ec5a1d35)

The test opens the speedster's component list, checks all 30 options across the structural form in light and dark environments with forced colors on and off, and tests pointer and keyboard selection. The Windows test passed in Edge in a simulated chat host. Minimum measured text contrast was 6.78:1 in both standard themes and at least 14.37:1 with forced colors enabled. A signed-in ChatGPT Desktop session remains unverified.

### Run 13

[Source](https://github.com/ManethonSega/Xel-3D-Studio/commit/6bdece4f29de537dab6edaf037aaf9f5ef8481dd) · [Windows tests](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52428682697) · [Workspace](tests/workspace_check.py) · [Geometry preservation](tests/preservation.py) · [Print comparisons](tests/dfam_check.py) · [Printer profiles](tests/print_check.py)

| Requirement | Evidence and scope |
|---|---|
| 1. Preserve functional holes | Xel accepted a horizontal Ø8 mm circular STEP bore and rejected both pointed substitutes. A later edit with only a width check still retained the bore check. |
| 2. Make relief optional | Both captive axles keep round bearings. Pointed wheel decoration is optional. A custom CAD part needs declared bore checks. Xel cannot infer every mating surface from a mesh. |
| 3. Separate printer limits | The printer preset stores bridge span in mm independently of the angle from vertical. The original 25.6 mm axle bridge passed the 30 mm span check. A 22 mm limit stopped the unchanged build. |
| 4. Allow necessary support | Xel saved the original mechanisms with support warnings. The car passed a 360° sweep with zero generated support paths in the bearing regions. Optional adaptation reduced support from 3,719 to 871 mm³ in the comparison. |
| 5. Keep intermediate work quiet | Only `open_studio` among 17 registered tools declares a display. Two creates and 20 reads returned data without display requests. |
| 6. Reuse a live workspace | Two Xel processes delivered a revision to the intended panel. Another panel received nothing. An active draft survived an incoming update. The identifier persisted through 19 split updates and 7 plate updates in Windows Edge. |
| 7. Start without a sample | A clean profile showed Projects. Only explicit calibration opened the plate and built the STEP. |
| 8. Restore the last design | Reopening after a process restart returned to the last viewed design. The recent list showed three projects and fit a 355 px viewport. |
| 9. Verify Windows tab behavior | Windows Edge kept one page and one embedded Xel frame in the test host. The signed-in ChatGPT Desktop tab count still needs a live check. |
| 10. Recheck existing mechanisms | All three car and nine vise component volumes were preserved by default. Xel exercised 113 vise openings, two planetary transmission builds and two iris builds. |

**Release check.** All three Windows jobs passed. The private 0.16.0 release was downloaded again and all 14 files matched the prepared package, with manifests compared as parsed JSON. The Projects and printer screenshots show the packaged interface in local Chromium. The DfAM screenshots came from the Windows run.

**Run 13 Windows scope.** The workflow runs the packaged Windows executable, checks plugin discovery and drives the real workspace in an instrumented Edge host. It cannot certify how ChatGPT Desktop manages native tabs. To reproduce the remaining check, start a fresh Desktop chat with 0.16.0, open Xel, ask for a design and two revisions in the same chat and compare the Xel tab count before and after each request. Check that the last saved project returns on reopening. The expected count with live panel context is one. The plugin cannot close earlier tabs. No physical prints were tested.

**Test models.** The car is Xel's built-in speedster. In a separate local test, Xel generated three successive revisions with teardrop, diamond and round decorative wheel openings. Reopening each Chassis STEP in Open CASCADE confirmed two cylindrical Ø7.9 mm axle bores at X = ±27 mm. All three slices reported zero support paths in the bearing regions. No existing user car file was changed. A long slicer extrusion may include supported infill, so inspect flagged paths separately from the measured axle span.

Windows executable SHA-256 for 0.16.0 is `e6a4bb998965382cd533adf83ebc6f346b7397b2499d53aa7441f8e1a29a67ed`.

### Run 12

[Source tested](https://github.com/ManethonSega/Xel-3D-Studio/commit/1c612f8c28a57ffe0385de0a1397f8e61fc19a29) · [Windows workflow](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52382459724) · [Acceptance tests](tests/drive_check.py) · [Gear synthesis](native/gears.py) · [Transmission](native/transmission.py) · [Iris](native/iris.py) · [Assembly checks](native/linkage.py)

**What Xel chose.** The winch test supplied a drum output, 4:1 reduction, direct drive, reverse prevention and a 12 N pull. No tooth counts, gear sizes, geometry files or saved answers were input. Xel searched feasible integer gear sets and prioritized larger modules, planet count and a smaller ring. It chose one of 19 candidates. A second request for a 5:1 flange drive used the same code and changed the gear train and parts list.

**What the developer supplied.** The component families, constraints, search rules, static models and verification routines are programmed. The selector uses interchangeable printed keys. The pawl uses two flexible return arms. The iris uses stacked leaves. During development the pawl tip needed a relief cut, the test needed to allow the spring arms to deflect and the load calculation needed the direct-drive reaction. Xel resizes and tests these designs within the implemented families. It does not invent an arbitrary machine architecture from prose.

| Winch requirement | Evidence from the packaged Xel test |
|---|---|
| 1. Involute teeth | 20° pressure angle, module 1.75 mm, 18-tooth sun and four 18-tooth planets. The STEP flanks are splines fitted to involute samples. |
| 2. Internal gear | 54 teeth, pitch radius 47.25 mm. The ring profile bounds the tooth space. |
| 3. Backlash | Xel increased the initial 0.25 mm estimate to 0.421 mm for the assumed 0.10 mm per-surface tolerance. The sampled pitch clearance bracket was 0.351 to 0.491 mm. |
| 4. Planet phasing | Four axes at 90° intervals and 31.5 mm centre distance. The sum of the sun and ring counts divided by four is 18. |
| 5. Tooth engagement | Calculated external and internal contact ratios of 1.530 and 1.969. Xel performed 1,960 nominal and flank checks over 392 mesh positions spanning a repeating pitch. This is a geometric engagement test. |
| 6. Ratio switching | One crank turn gave 0.25 output turns with the ring fixed and 1.00 with ring and carrier locked together. The test switched both ways. |
| 7. Selector interlock | Both keys would occupy 11.94 mm² of the same socket cross section. The solver rejects both locked and neither locked as drive states. Swapping keys is an unloaded operation. |
| 8. Pawl and release | A 20-tooth ratchet, reverse interference at the catch, forward follower sweep and 0.93 mm released clearance. The nominal release stroke is 3.45 mm. |
| 9. Torque and root stress | At 16 mm winding radius the output demand was 192 N·mm. At assumed 80% efficiency the crank requires 60 N·mm in reduction or 240 N·mm in direct drive. The worst tooth-root estimate was 5.11 MPa. |
| 10. Elastic response | Predicted spindle deflection 0.123 mm, projected bearing pressure 0.0625 MPa, local bearing compression 0.000139 mm, guide deflection 0.039 mm and base deflection 0.127 mm. |
| 11. Automatic resizing | The solver increased gear face width from 6 to 12 mm, planet pin diameter from 4 to 8 mm, spindle diameter from 8 to 12 mm and base thickness from 4 to 7 mm. |
| 12. Support minimization | Compared eligible face-up and face-down orientations for every part. Kept tooth faces and the spring plane parallel to the bed. Ranked overhang area and bed contact, then sliced the actual plates. |
| 13. Assembly and removal | Tested the axial insertion sequence by section clearance. Reverse order provides the unloaded disassembly path. Check real tool and finger access on a print. |
| 14. Manufacturing files | Reopened the assembly STEP with CadQuery and ParCAD. The test downloaded Xel's bundle and checked part files, hashes and closed oriented 3MF meshes with lib3mf. |
| 15. Mechanism simulation | Drove both modes through 97 carrier angles each, checked engaged and released positions and exercised the interactive controls. The 67,558 section comparisons are discrete kinematic checks. |

**Iris acceptance.** Xel generated eight 1.2 mm leaves with a nominal 0.38 mm axial gap. The stepped posts separate the leaf planes. The ring rotates 12.996° and drives 35° of leaf swing. Xel projected the blades along the optical axis and checked monotonic opening, return travel, both end stops, follower clearance and lateral keeper insertion. The 241 positions include the return stroke. The measured projected opening ranged from 0 to 804.21 mm². The browser test dragged the ring itself, operated the buttons and downloaded the matching plates. A six-leaf variant reached a 28 mm opening.

**Windows manufacturing results.** All four used a 220 × 220 × 250 mm bed, 0.4 mm nozzle and 0.2 mm layer height. The 3MFs contain geometry only. Use your own slicer to generate printer commands. Use the supplied comparison settings as a reference and review supports and bridge paths with your printer profile.

| Xel design | Printed parts | Plates | Total filament | Support volume |
|---|---:|---:|---:|---:|
| Two-speed winch | 14 | 3 | 60.09 m | 79.894 mm³ |
| Eight-leaf iris | 13 | 3 | 45.16 m | 36.665 mm³ |
| 5:1 flange drive | 11 | 4 | 75.51 m | 0.000 mm³ |
| Six-leaf iris | 11 | 3 | 34.89 m | 34.072 mm³ |

**Where supports remain.** On the primary plates, support paths were confined to the cord eye in Drum on winch plate 1 and the keeper slots in Body on iris plate 2. A separate local Xel test changed the saved printer overhang limit from 45° to 60° and rebuilt both projects. Winch support changed from 79.824 to 71.472 mm³. Iris support stayed at 36.665 mm³. Both primary downloads retain the original Windows settings. Keep the 45° profile unless the printer and material have demonstrated steeper overhangs. Neither primary build is support-free at these settings.

**Interpretation.** The assumed elastic modulus is 1,800 MPa and the illustrative allowable stress is 8 MPa. The screening limit is 5.33 MPa after division by 1.5. The 5.28 MPa flexure estimate leaves little margin. Root strips, shafts, bearings, spring and frame use simplified elastic calculations. The separate Structure tool remains available for component studies. This run does not establish fatigue life, true load sharing, tooth wear, impact behavior, off-axis opacity or reliable operation after printing. The 0.27 mm nominal journal clearance and gear backlash need checking on the target printer. Stop if parts bind or the pawl does not return.

**Reproduction.** Run the Windows build and package steps, then `python -u tests/view.py --drives` with Edge, Playwright and lib3mf 2.5.0. The suite calls Xel over its packaged interface and uses a simulated chat host. It checks impossible ratios, excessive loads, a small envelope, insufficient backlash and invalid leaf counts and openings. The Windows workflow publishes `Xel-Motion-evidence`. The plugin does not depend on these test files.

**Independent checks on the Windows downloads.** Reopened all 49 individual STEP parts across the four builds, compared solid volumes with the four STEP assemblies and checked 13 plates with strict lib3mf. All 49 oriented STL meshes matched their plate triangles within 0.00001 mm. Each mesh had paired edges, positive volume and a bed contact plane, and the placed bounding boxes were disjoint. The exported winch profiles cleared 1,448 sampled mesh comparisons over a full output revolution. The eight exported leaf outlines reproduced the reported opening area within 0.00003 mm² across 121 positions. This measures consistency with the CAD model. It does not measure optical performance or manufacturing accuracy.

**Bridge review.** PrusaSlicer classified individual extrusions up to 141.53 mm on the winch and 138.81 mm on the iris as bridge infill. Some run across sparse infill. An independent re-slice of the exported 3MFs with the supplied settings measured the longest interval between crossings of previous-layer extrusion centerlines, including the ends of each move. The largest intervals were 13.25 mm on the winch and 15.60 mm on the iris. This screen ignores bead width, sag and bonding. Inspect the cord eye and keeper slots, remove support residue and check motion by hand.

**Release check.** All three Windows jobs passed, including the earlier printing and project recovery tests. Windows Edge ran the embedded interface in a simulated chat host. A signed-in ChatGPT Desktop session and physical prints remain unverified. The private 0.15.0 release was downloaded and compared with the tested package. Windows executable SHA-256 is `3c765aa89b909cf15d398e041a97964cb9c1d6a84ae70dc28b668962aa3c6521`.

For the gear constraints see [Drivetrain Hub’s planetary gear geometry reference](https://www.drivetrainhub.com/notebooks/gears/geometry/Chapter%204%20-%20Planetary%20Gears.html).

### Run 11

[Tested source](https://github.com/ManethonSega/Xel-3D-Studio/commit/d1451ce73cf88accea0db249fbe4c23be5bdb3dd) · [Windows workflow](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52356990966) · [DfAM acceptance tests](tests/dfam_check.py) · [Slicing and orientation](native/dfam.py)

Xel generated each reference design, built the alternative geometry and sliced the actual plates. These are results from the Windows run. Support volume counts extruded support and support interface material. Total filament includes the model.

| Test | Support before → after, mm³ | Support saved | Total filament before → after, m |
|---|---:|---:|---:|
| Self-centering vise | 4,969.74 → 1,519.49 | 69.43% | 56.35 → 59.14 |
| Print-in-place speedster | 3,969.89 → 984.24 | 75.21% | 13.78 → 13.58 |
| Flanged column, optional bonded cut | 2,477.40 → 0 | 100% | 3.21 → 3.30 |

**Less support can use more filament.** The vise used about 2.79 m more overall. Both mechanisms still need some support. The longest bridge moves were 52.46 mm on the vise and 49.51 mm on the car. A bridge extrusion can cross internal infill. Inspect those layers before printing, even though the redesigned axle span meets the 22 mm target.

- **Vise.** Xel checked 36 component pairs, 113 jaw openings and 15,621,120 thread samples. The matching screw and jaw depth is 1.32 mm. Maximum screw flank angle measured from vertical was 34.607°. Minimum radial gap was 0.471 mm, with 3.30 mm end clearance. The plate includes two alignment gauges in addition to nine parts.
- **Car.** Both axles turned through 360° in the swept-volume check. Radial and side clearances were 0.70 and 0.80 mm. There were zero generated support paths through the bearing regions. Xel rejected a 12 mm bridge limit without changing the saved design. In a separate local trial, diamond openings and a 20 mm bridge limit reduced support by 72.41%. The car stayed in one print group.
- **Column.** Turning the whole part reduced support to 862.57 mm³. Permitting a bonded two-piece cut eliminated support in this profile. Xel kept the original solid at revision 1. The viewport below shows the source. The downloaded plate contains the two oriented halves.
- **Feature sample.** A separate Xel recipe built a wall with a teardrop hole, diamond hole, 20 mm opening with a 6 mm flat bridge, and a sloped gusset. Additional local trials changed load and finish preferences on a block and rejected invalid layer, compensation, axis and span settings.

![The source column and support comparison for the bonded alternative in the local test panel](docs/screenshots/DfAM-part.png)

**Comparison settings.** PrusaSlicer 2.8.1, 220 × 220 × 250 mm rectangular volume, 0.4 mm nozzle, 1.75 mm filament, 0.2 mm layers, 0.15 mm elephant-foot compensation, 45° threshold, three perimeters and 15% infill. Both versions use automatic snug support. The car uses build-plate-only supports to avoid trapping material. Changing the slicer, printer or material settings can change the result.

**Reproduction.** Follow the [Windows workflow](.github/workflows/run0.yml). After building, run `python tests/workflow.py` and `python -u tests/view.py --dfam` with Playwright, Edge and lib3mf 2.5.0. The suite drives Xel through a simulated chat host. It checks revision isolation, mechanism controls, narrow layout, download hashes, strict 3MF import, mesh orientation and closure. The workflow saves reports, comparison profiles, manufacturing files and screenshots as `Xel-DfAM-evidence`. On Linux the development harness uses `XEL_TEST_PARCAD`, `XEL_TEST_CHROMIUM` and `XEL_TEST_SLICER` for executable paths.

Both Windows jobs passed all 41 workflow steps, including setup and packaging. An independent check reopened the exported STEP files, compared the combined volume with the individual solids and checked each 3MF mesh with lib3mf. The Windows tests cover the packaged worker and embedded UI in Edge. They do not establish behavior in a particular signed-in ChatGPT session. No part was physically printed, load-tested or qualified for child use. Repeat the structural study after changing geometry.

Windows executable SHA-256 for 0.14.0 is `2cdf5a9f9fff30a6bed9bfddc0c5ba46e7fc1b2000edca2c83f594dc1fc93296`.

### Run 10

[Source tested](https://github.com/ManethonSega/Xel-3D-Studio/commit/ce8c22b66f10194f2642537f60f48fc51fe6d637) · [Windows workflow](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52322698692) · [Mechanisms and fields](tests/structural_check.py) · [Bracket](tests/improve_check.py) · [Fit and feedback](tests/split_check.py)

Xel generated each original, evaluated permitted changes and saved its chosen revision. The following comparisons use the [example inputs](#run-a-structural-study), identical loads before and after, and the finest mesh. The car was first tested at 20 N, then rerun at 40 N for both sides of the comparison.

| Component | Chosen change | Maximum displacement, mm | Reduction on coarser / finest mesh | Added solid volume | Peak von Mises stress, MPa | Ideal buckling factor |
|---|---|---|---|---|---|---|
| Right vise jaw, 100 N | 4.4 mm web on each jaw | 0.040319 → 0.035139 | 10.35% / 12.85% | 4.73% | 1.096 → 1.075 | 799 → 913 |
| Car chassis, 40 N | 2.8 mm roof supports | 0.008545 → 0.006832 | 21.52% / 20.05% | 5.70% | 0.520 → 0.485 | 958 → 1319 |

**Vise.** The reinforced jaws flex less, but predicted tension normal to the layers increases from 0.334 to 0.554 MPa. Xel flags the tradeoff. The small peak stress reduction is within mesh variation. The right sole is fixed, with force applied outwards at the pad lands and X as the layer normal. The motion check covers 113 openings and 36 part pairs. Reprint only the two mirrored jaws.

**Car.** Both upper axle seats are fixed. The force acts down on the roof and the layer normal is Z. Both captive axles retain full 360° rotation in the geometric checks. Reprint all three shells together because the axles are captive, even though only the chassis changed. The roof peak stress change is smaller than the reinforced mesh refinement difference. Use deflection for this comparison.

**Limits.** A positive buckling multiplier is an ideal linear result. Both examples reach an assumed stress threshold first. Neither test represents full contact, real infill, fatigue, impact or printed joint strength. No physical load test, print trial or child safety evaluation was performed.

**Other acceptance checks**

- A 60 × 20 × 24 mm CadQuery bracket with a 3 mm rib exceeded the example 4 MPa threshold under 20 N. With a 60% volume allowance, the stress priority selected an 11 mm rib. Predicted peak stress fell from 6.46 to 2.14 MPa and displacement from 0.324 to 0.139 mm at 34.04% extra volume. The peak changed by 25.9% across refinement, so the magnitude remains uncertain. The material priority selected 7 mm in comparison mode. A 1% cap rejected the proposed 11 mm rib and kept the original. Stale studies and protected geometry were rejected.
- Seam J1 measured −0.10 mm per side against a 0.20 mm target in the simulated fit test. Xel changed the nominal gap from 0.20 to 0.50 mm. The 212 mm section exceeded the available 210 mm. A minimum reach of 11 mm failed. With 6 mm permitted, Xel chose 9 mm, preserved the cuts and identified S1 and S2 for reprint. An image and deviation saved on R1 stayed off R2.
- The packaged workflow reopened both originals, matched the winning STEP files to the saved analyses, checked mechanism motion and read the 3MF exports in strict mode. The simulated host exercised the embedded interface. A live signed-in ChatGPT Desktop session on the user's PC remains unverified.

All 30 Windows workflow steps passed. The Windows job exercised the packaged executable and Edge. Local runs also checked buckling priority, duplicate values, infeasible gain and displacement limits, and revision isolation. Separate STEP readback confirmed nine valid vise solids and three car solids in each revision, unchanged outer dimensions and volume changes confined to the two jaws and chassis respectively. All 14 files in the downloaded private plugin matched the prepared release, comparing the manifests as JSON. The executable matched the Windows job byte for byte.

Windows executable SHA-256 for 0.13.0 is `2c6782bbaae763e13f0696183250a99b2b344ba3589b05ffe17295158197f52e`.

### Run 9

[Windows checks](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52305799614) · [Tested revision](https://github.com/ManethonSega/Xel-3D-Studio/commit/7aff817c261ec03cc2a5aec9815ce6457a04c6f7) · [Acceptance tests](tests/structural_check.py) · [Solver](native/structure.py) · [Study storage](native/structure.go)

All 29 Windows workflow steps passed. The private 0.12.0 plugin archive was downloaded after publication. Its executable matched the tested Windows binary byte for byte.

These values come from the packaged Xel workflow using the Run 9 example properties and three successive meshes on each component. Stress is von Mises stress in MPa. The percentile uses one peak per element. Deflection is the maximum nodal displacement.

| Component and load | Elements | Peak MPa | 95th percentile MPa | Deflection mm | Ideal buckling factor |
|---|---|---:|---:|---:|---:|
| Vise right jaw, 100 N outward | 563 → 1928 → 3470 | 1.096 | 0.7088 | 0.04032 | 799 |
| Rover chassis, 20 N downward | 602 → 2030 → 3936 | 0.2077 | 0.133 | 0.003241 | 3357 |

**Interpretation.** Neither factor is a usable load rating. Both examples reach an assumed stress threshold before ideal buckling. The vise model clamps the guide sole and omits the screw, pad and rail contacts. The rover model fixes the upper bearing lands and omits axle and wheel compliance. Real assembly strength remains inconclusive.

- **Vise.** The final two meshes changed the peak stress by 2.6%, displacement by 6.1% and buckling factor by 5.0%. The motion test covered nine components, 36 pairs and 113 openings. Xel corrected the wheel relief and exported eleven meshes including the gauges.
- **Rover.** Peak stress changed by **16.5%**, exceeding the 15% warning threshold. Treat the peak as unresolved. Displacement changed by 0.016%. Xel rejected a 0.05 mm gap, corrected it to 0.70 mm, verified both 360° sweeps and rejected a plate too small for the group. Strict 3MF import and STL checks confirmed a manifold print group and three grounded shells.
- **Interface.** The tests switched between motion and all three result maps, magnified the deformation, changed the roof load to 40 N, checked the downloaded report and tested a 375 px layout. They used a simulated chat host with Edge on Windows and Chromium locally. The signed-in Desktop client and actual prints remain unverified.

#### Reference checks

All reference models use 10 N, E of 2,000 MPa, Poisson ratio 0.30 and stiffness ratio 1. The beam and column are 100 × 10 × 8 mm with one fixed end.

| Check | Xel | Comparison |
|---|---:|---|
| Cantilever, load-weighted end deflection | 3.796 mm | 3.906 mm by beam theory |
| Interior bending stress, X = 49.648 mm, Z = 7.577 mm | 4.275 MPa | 4.222 MPa at the same point |
| Fixed-free column, ideal critical force | 215.99 N | 210.55 N by Euler theory |
| 120 × 40 × 6 mm panel, maximum displacement | 3.678 mm intact | 4.431 mm with a 4 mm bonded band at 10% stiffness |

With no seam stiffness Xel returns inconclusive. Additional local checks reproduced the intact panel at 100% seam stiffness and flagged column instability at 250 N. A separate CAD bar verified force scaling, layer orientation and stress warnings. On a 50 × 12 × 10 mm bar under 30 N axial compression, reversing both the ends and the load direction reproduced peak stress, 95th percentile stress, displacement and buckling factor. Tests also covered recovery after restart, stale revisions and a damaged field file.

#### What the solver assumes

Xel reopens the checked STEP, rasterizes one solid and solves small-strain elasticity with fully integrated eight-node bricks. Loads are distributed by face area. The layer axis scales the normal modulus by the specified ratio and transverse shear by its square root. The solver checks mesh connectivity, volume error, equilibrium and the first positive buckling eigenpair using the prestress geometric stiffness. The factor multiplies the applied force in that idealized linear model. A change over 15% relative to the final mesh or an unresolved mode triggers a warning. A smaller change alone does not establish convergence.

Voxel meshes can miss thin walls, fillets and small holes. The analysis assumes a continuum, with no explicit infill, defects, contact, friction, preload, plasticity, fatigue or nonlinear collapse. A saved split plan is evaluated on the intact original only. The joined panel is a separate bonded-band benchmark. It cannot predict joint separation, thread stripping, latch or fastener capacity.

Windows executable SHA-256 for 0.12.0 is `be38a468519e9bec5856cc1a703d23c9c3561e3836916def393aebecb632e670`.

### Version 0.11.0

[Windows checks](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52299902473) · [Tested revision](https://github.com/ManethonSega/Xel-3D-Studio/commit/be36fa977cce6554ee82db10e9320fb4e5ec8bbe) · [Interface tests](tests/branding.py)

The packaged plugin passed the Windows workflow, including the mandatory nine-part vise, CAD inspection, project recovery, interactive editing and manufacturing exports. The new checks cover the logo and navigation at nine widths from 320 to 1,240 px, opening and dismissing About, offline license text and returning to the same project. The packaged editor notices match version 0.10.0 byte for byte.

Host tests use a simulated ChatGPT panel in Edge on Windows and Chromium locally. The signed-in Desktop app and its icon cache require separate verification.

Windows executable SHA-256 for 0.11.0 is `af9daa25a4db750277ae965a988f612a9c94efe4c282d1661d3f40590f01a772`.

### Run 8

[Windows verification](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52295216109) · [Tested revision](https://github.com/ManethonSega/Xel-3D-Studio/commit/5f174a5145878fbab267c7cad299501bc62de2b4) · [Mandatory acceptance test](tests/assembly_check.py)

The test invokes the packaged Xel server through its normal tool interface. It supplies the vise request, checks the returned measurements, exercises Studio in a simulated ChatGPT host and validates downloaded files. The test harness does not construct the mechanism or repair it.

| Trial | Result |
|---|---|
| Default vise | 9 solids, 36 component pairs, 113 positions at 0.5 mm intervals from closed to 56 mm. Measured leads of approximately +6 and −6 mm per revolution. Computed midpoint drift below 0.01 mm and 3.30 mm end clearance. |
| Thread fit | 15,621,120 radial comparisons across both sides. Minimum sampled nominal gap about 0.446 mm. A deliberately half-turn misalignment produced interference. Sampling can miss collisions between positions. |
| Wheel correction | The initial wheel intersected the bed by 177.54 mm³. Xel relieved the bed by 4.5 mm and rechecked the rotating envelope. |
| Changed design | A 42 mm opening, 5.5 mm lead and 180 × 180 × 200 mm bed produced 85 positions and multiple plates. Xel corrected a 3 mm midpoint offset from one skipped turn, an invalid order, inadequate thread allowance and wheel interference. |
| Failure handling | Xel rejected a blocked sequence, excessive tolerance, wheel clash, overtravel, wrong indexing and negative clearance. Failed edits and stale revisions preserved the checked assembly across restart. |
| Separate hub and pin | Xel detected interference, rejected sideways insertion, corrected a 1 mm offset, reported a 0.4 mm radial gap and enabled 360° rotation. |
| Studio and downloads | Checked the two motion endpoints, play, pause, reset, visibility, explosion, 375 px layout and download hashes. The ZIP contained the identical assembly STEP. Strict lib3mf readback checked all 11 meshes for orientation and manifold geometry. |

Additional local tests used the same Xel tool. Both lead limits passed, 5 mm at 24 mm maximum opening and 7 mm at 56 mm. A stack of 12 instances with quarter-turn rotations returned 66 pairs and 11 planar seats. Xel rejected duplicate names and repeated a dry run without changing the saved revision. The manual creation path also opened all nine vise parts from the calibration panel.

Both STEP readers use Open CASCADE. Xel retries a failed ParCAD process once. A disagreement in solid counts or volumes stops publication immediately. Local fault tests covered transient failure, persistent failure and a mismatched result. The Windows workflow also runs the earlier CAD, Studio, storage, printer, split, plate and recovery tests. A simulated host does not verify a specific signed-in Windows account. No physical print or load test was performed.

Windows executable SHA-256 for 0.10.0 is `82d535c1ecb141af21de9372743615e49414bfe82926faee7bb656824c25d011`.

### Run 7

[Windows workflow](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52279767724) · [Tested revision](https://github.com/ManethonSega/Xel-3D-Studio/commit/f3f6cfe62fb665d2d637da0e432f28a82156b916) · [Interactive test](tests/open3d_check.py)

| Scenario | Evidence |
|---|---|
| Shaft guide | Selected two points, sectioned the model and saved a 3.5 mm radius note. The pin preserved the original STEP hash and the exported change request matched the saved coordinates. |
| Checked sketch | Rejected a 7 mm bore against its 8.4 mm target. A circular cut reduced the volume. Rebuilding the flange at 64 mm kept that sketch. The downloaded STEP matched the checked revision byte for byte. |
| Canvas and test controls | Replayed the ParCAD guide, navigated to the first and final stages and returned to Studio. Retrieved four CadQuery intermediate meshes. Verified peak speed after Drop, peak travel after Push and clearing both on Reset. |
| Bracket | Added a rectangular rib and removed a triangular prism. The measured net volume change was +248 mm³. Disconnected and incomplete sketches failed. |
| Assembly and layout | Selected and isolated a camera mount body, exploded the assembly, checked the narrow layout at 375 pixels, changed a parameter and opened six saved panel sections. |
| Additional local cases | Captured a PNG through the host, deleted a pin, recovered it on the earlier revision, verified read-only history and rejected malformed notes. Tested positive and negative cutting depth on XY, XZ and YZ against calculated cylinder volumes. |
| Earlier workflows | Checked plugin discovery, project recovery, both CAD engines, the six import formats, printer settings, section cuts, the interface, multi-plate packing and reprints. |

The tests run the packaged server and use simulated ChatGPT hosts in Edge on Windows and Chromium locally. This evidence does not establish tool routing, WebGL support or download permissions in the owner's signed-in Desktop session. No physical print or strength validation was performed.

Windows executable SHA-256 for 0.9.0 is `21031a0d555fb1b17bbf68a096fb484a8c56212d5894e49966d31308f209eb25`.

### Run 6

[Windows checks](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52267788757) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/1ff204116dbca90a7ccbbae519d925ece2f410ca) · [Functional tests](tests/cad_check.py)

| Test | Result |
|---|---|
| ParCAD shaft guide | Rebuilt an 8.0 mm bore to 8.4 mm. Checked all four 4.4 mm mounting holes and the 14.5 mm overall height. |
| CadQuery angle bracket | Built fillets, two counterbores and a transverse hole. Corrected its radius from 3.0 to 3.3 mm for a 6.6 mm pin bore. Verified mounting clearance and required material. |
| Failure cases | Rejected blind and broken-out holes, disconnected solids, unsupported code, stale edits, unchecked scaling and an unreachable target. Reopened and reinspected a restored revision after restart. |
| Interactive panel | Rejected a failing draft, rebuilt a 64 mm wide guide and matched the downloaded STEP hash to the saved asset. |
| Local print checks | Both corrected parts retained their overall dimensions in STL. Both 3MF plate files opened with strict lib3mf validation, consistent triangle orientation and closed edges. |
| Local setup checks | Verified and unpacked 43 pinned archives. Rejected altered download bytes and a path outside the extraction folder. Reused an intact cached download. |
| Additional local cases | Converged on two sleeve dimensions in five trials. Protected faces prevented replacement. Switching engines retained the requirements and preserved the earlier revision's split. Deliberate clearance and material violations each measured 8 mm³. |

The Windows workflow exercised the packaged server and Edge in a simulated chat host. A separate local run exercised Chromium. These tests do not verify live GPT tool selection, permissions in a specific signed-in Desktop session or a physical print.

Windows executable SHA-256 for 0.8.0 is `850fc20f4bb48c85acca8655339da2dba3e98bcac836cc518aff78ae63b0ca2b`.

### Run 5

[Windows checks](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52261227030) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/ae96bfe0048045448b1ffb8c9d543d559562e1e9) · [Interface tests](tests/interface.py) · [Plate tests](tests/jobs.py) · [Mixed cases](tests/packing_cases.py)

The Windows x64 workflow passed using Edge in a simulated chat host. All 11 local test groups passed, including Chromium, Codex discovery and nine independent Open CASCADE checks. A separate local restart test confirmed that another client could read the checkpoint and that stale writes were refused. The packaged Windows executable matched the tested Windows build. SHA-256 `14a4daa71c8f6751a331ceed80946daefbf9f826da76aa5a5086b85d056578be`.

| Test | Result |
|---|---|
| Interface | Checked all three tabs at 320, 375, 480, 740 and 1,100 px. Tested keyboard orbit, pan, view controls, face list, direct section picking, isolation, material changes and six explicit labels. Switching from calibration to Design created no example. |
| Drafts | A preview changing 180 × 180 to 600 × 400 mm replaced the old fit. Save retained the 160 mm bed edit. Refresh kept a draft width. A zero nozzle value focused the field with an inline error. Two different S1 meshes received distinct filenames. |
| Layouts | Both six-plate examples, the two-plate repack, manual movement, locked plate 9, an irregular footprint around an excluded region, circular bounds, height rejection, Z splitting, loose connectors and material separation were exercised. |
| Recovery | Paused, reopened, resumed and rechecked a 24-plate job. Checked unique IDs, earlier-revision access and replacement export with unchanged production count. |
| Exchange | Read exported 3MF files with lib3mf in strict mode and separately checked XML, mesh edges, placement bounds and manifest membership. Verified prior STEP, import, editing, printer and assembly workflows. |

The tests use simulated chat hosts. They do not establish live rendering or download permissions in the owner's signed-in Windows ChatGPT session, screen-reader behavior, slicer-specific behavior or physical print quality. There is no new AI service, API key or separate runtime installation.

### Run 4 regression evidence

[Run 4 Windows tests](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52220784428) · [Tested revision](https://github.com/ManethonSega/Xel-3D-Studio/commit/8947ff3c7c2494bd6d6bc092563b292828d87ca4) · [Geometry implementation](editor/sections.js) · [Section tests](tests/split_check.py)

| Windows test | Observed result |
|---|---|
| 3 × 2 panel | Six distinct sections and seven seams. The six downloaded STLs had matched directed edges. Their assembly preserved 600 × 400 × 8 mm and all four original bore centers. |
| 6 × 2 panel | Twelve 100 × 200 × 8 mm sections and sixteen seams. |
| Joint reach | A 12 mm tongue increased a 200 mm section to 212 mm. The panel rejected the 2 mm excess. A 6 mm tongue fit at 206 mm. The verified joint added 108 mm³ of tongue material with zero reported unplanned void or interference. |
| Protection | A cut through a protected bore was blocked. A shifted plane cleared it. An explicit thread reserve blocked a conflicting manual cut. Automatic cuts avoided protected intervals. |
| Vertical split | An 80 × 40 × 480 mm box yielded two 80 × 40 × 240 mm exports. |
| Assembly | Checked reverse pin insertion, loose key export, a trapped key, an accessible bolt, an obstructed fastener, inadequate wall thickness, plan save and reload, and the number of visible pieces in the exploded preview. |

Additional local checks covered unequal named planes, protected planar faces and edges, a circular bed, both directions across a complete grid, an irregular extruded profile, a camera holder and two STEP imports. The imported two-hole plate accepted a key and pocket. All these comparisons are digital. Edge ran the panel in a simulated chat host. A live signed-in Windows ChatGPT session and a physical print remain unverified.

The 0.6.0 Windows executable matched the tested build after packaging. SHA-256 `4db16a717747be6f3d0b42ef2dd79928bb03bb74216e0fecb77f99a235eafc10`.

### Run 3 regression evidence

[Run 3 Windows tests](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52219545197) · [Printer code](native/print.go) · [Test cases](tests/print_check.py)

The reference panel exceeded the usable rectangle by 390 mm in X and 190 mm in Y. A 251 mm part failed by exactly 1 mm on a 250 mm machine. A 160 mm square failed the corner test on a 210 mm usable circle. Tests included exact fits, margins, rotation, exclusions, shifts, raft, support and brim space, invalid settings, a thin-wall warning, saved presets, grade changes, unknown properties and per-piece overrides. Changing material preserved dimensions and bed size while changing the study key. An additional local search independently checked 600 bed placements. The camera holder returned a sampled span of 4 mm. Changing the overhang threshold from 10° to 90° changed the flagged triangle count from 112 to zero. The panel ran in Edge in a simulated chat host. A live signed-in Desktop session and physical printer were outside this test.

### Run 2 regression evidence

[Windows test results](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52213512840) · [Tested code](https://github.com/ManethonSega/Xel-3D-Studio/commit/f041198c5c3d0605498a06fbc62bb7e7c0dec030) · [Editor](editor) · [Tests](tests)

| Check | Evidence |
|---|---|
| Shared editing history | Two separate plugin processes used the same design. A model-side request changed width. The interactive panel previewed and saved depth. Comparing versions showed both changes. Restoring R1 as R4 retained R3. Stale updates and invalid dimensions were rejected. |
| Holder | The STL matched the 73 × 38 × 52 mm envelope. Each directed edge had one reverse edge. Volume matched the analytic design within 0.01%. Sectioning and exploding the view did not change the export. |
| Panel and references | The full-size panel retained two protected holes and two edges. Tests exercised selection, named settings, photo markup, a numbered measurement, sketch extrusion and project switching. |
| File exchange | Tested one example each of STEP, STL, OBJ, 3MF, DXF and SVG. Each was loaded, classified, resized, reopened and measured after STL export. Malformed examples were rejected without replacing the open design. These fixtures do not cover every file variant. |
| Regression | Codex discovered nine tools. The calibration tests exercised movement, STEP round trips, interrupted saves, restoration and recovery. Independent Open CASCADE checks covered five single-hole and four paired-hole cases. |
| Live Desktop | Edge ran the editor inside a simulated chat host. A tool request exercised the model side directly. This does not verify natural-language routing, panel rendering, file permissions or downloads in the owner's signed-in Windows ChatGPT session. No physical print was tested. |

The Run 2 Windows executable matched its tested build. Its SHA-256 is `be6af86ddd2fae3e23a202719b6d31b2575d75849357ba8ef8da5052563a2128`.

**Developer checks.** Use Go 1.26.4, Python 3.12 and Node.js with npm. Run `python native/build.py`, then `python tests/workflow.py`, `python tests/view.py --live`, `python tests/view.py --workspace`, `python tests/cad_check.py`, `python tests/view.py --cad`, `python tests/view.py --studio`, `python tests/projects.py`, `python tests/loader.py`, `python tests/view.py`, `python tests/view.py --design`, `python tests/view.py --printer`, `python tests/view.py --sections` `python tests/view.py --interface`, `python tests/view.py --jobs`, `python tests/view.py --cases` and `python tests/geometry.py`. The UI tests use Playwright and lib3mf 2.5.0. On Windows the CAD tests provision isolated engine copies. For Linux development only, install CadQuery 2.7.0 for the active Python and set `XEL_TEST_PARCAD` to the absolute path of the extracted ParCAD 0.0.95 CLI with its companion worker. The [Windows workflow](.github/workflows/run0.yml) installs test dependencies and packages the plugin. The [lockfile](editor/package-lock.json) pins build and viewer dependencies. The package includes Go and editor notices, the compressed STEP reader and Manifold 3.3.2 for section geometry. The runtime loads these components locally. To rebuild with another compatible reader, update the pinned occt-import-js package and lockfile, then rerun the build.

The CAD worker runs as the current user with a temporary working directory, a limited environment and a timeout. It is not an OS sandbox. The local server starts fixed calibration build and measurement roles with temporary working directories, restricted environment variables and a timeout. They run with the current user's OS permissions. The Design editor runs in the embedded panel. Inputs are parsed as data. File transfers use the local plugin, with no external CAD service or metered AI backend. Chat prompts, dimensions and view captions can be visible to ChatGPT.

### Earlier viewer issue

Version 0.2.0 used a startup path the [Codex plugin loader](https://github.com/openai/codex/blob/966b4b198f0ab6743ef3b98460abec5cd198d910/codex-rs/codex-mcp/src/agent_plugin_config.rs#L165-L177) rejected. Since 0.2.1 the package uses `./xel.exe`, supplies the required discovery cache fields and avoids automatically substituting a photo. Version 0.2.2 reversed vertical movement and preserved horizontal controls.

## Start or continue a design

Select Xel in a fresh ChatGPT Desktop chat on Windows. Check for **0.25.0** in **About**. Opening Xel resumes the most recently viewed or saved local design. On a new PC, **Projects** offers **New design**, **Import model**, **Open design** and **Printer & material**. Click **Projects** to browse the full local gallery. **Calibration** opens the plate tool only when requested.

### Find older projects

Earlier versions showed only the first three recent designs on the home screen. **Projects** now lists every readable local design, eight per page. Search by project name or ID, sort by name or recency, or choose **Next** and **Previous**. Each card shows the revision and a short ID to distinguish similar names. **Continue last design** keeps its meaning when the list is sorted or filtered.

![Windows gallery with 12 local projects sorted by least recent and two pages](docs/screenshots/Workspace-gallery.png)

If a project is missing, clear the search and check **Open design** on the same PC and Windows user profile. The gallery reads local project files. It cannot retrieve a deleted project or sync another PC. Calibration plates have separate storage.

### Watch a build

> Make a print-in-place toy car with captive wheels. Check the motion and show me the finished model.

For a new design request, Xel asks ChatGPT to open one workspace at the start. The request appears first. Once the CAD engine produces a solid, you can rotate it while Xel builds the rest. The log shows real operations and counts, such as the second of three components. A quick change can finish before you see a draft. Simple shapes may go straight to the saved result.

![Xel assembling the roadster while the local CAD worker checks the STEP](docs/screenshots/Live-roadster.png)

- **Inspect a draft.** Drag to orbit, Shift + drag to pan and scroll to zoom. Select a **3D** milestone to inspect an earlier shape, then choose **Return to latest** to follow the build again.
- **Pause or cancel.** Xel waits for the current operation to reach a checkpoint. Resume a paused worker within 30 minutes. Cancellation before saving preserves the previous revision. The controls disappear once saving begins.
- **Check the result.** The saved model replaces the draft in the same workspace. Select **Build log** to revisit the [chassis](docs/screenshots/Live-chassis.png) or a [dimension correction](docs/screenshots/Live-correction.png). Preview meshes are temporary. Use the saved design for export.
- **Continue in chat.** Ask for a change in the same conversation. Xel uses the current workspace ID when available. If local edits are pending, return to the workspace and save or reset them before switching. A failed operation leaves the last saved design available.

![The saved car in Studio with wheel controls and access to the build log](docs/screenshots/Live-result.png)

ChatGPT controls native tabs. Xel can reuse a connected panel, but it cannot close old tabs or guarantee how Desktop will display a tool response. [Windows test coverage and limits](#run-14) · [Local projects](docs/screenshots/Workspace-gallery.png)

## Design something beautiful that works

Ask Xel for a functional product and a visual direction in the same request. For example, try “Design a small tabletop object that casts leaf-shaped shadows. Give me two distinct silhouettes, leave room for my 40 × 12 mm battery light, and choose one after inspecting the CAD.”

![The Windows workspace showing the twisted lamp shade and two design directions](docs/screenshots/Art-Lamp.png)

**ChatGPT develops the design.** It interprets a photo, drawing or written brief, proposes distinct shapes, identifies dimensions that need confirmation and critiques the actual CAD views. It can sketch concepts through included image generation when available. The local process runs without an AI service, API key or extra subscription. When image generation is unavailable, use Xel's automatic CAD views. ChatGPT plan limits apply. Xel sends the requested CAD previews back to the conversation for inspection.

**Xel builds and checks the geometry.** It tries up to four proposals per request, checks each candidate before ranking it and returns the reasons for rejected shapes. The front view faces along Y. Automatic selection favours the requested width-to-height ratio, silhouette fill and optional reference overlap. Close reference matches trigger a warning. A colour change alone cannot count as a second shape. These comparisons cannot judge beauty, establish originality or infer dimensions from a picture.

1. Open **Design** in a project with concepts. Choose **Compare** for axonometric, front and top views rendered from each candidate. The views are fitted independently. Refer to dimensions for scale.
2. Select **Use this design** to override the automatic choice. Use **Refine** to edit exposed numeric parameters, part colour, material label or a design note. Add an optional PNG or JPEG up to 8 MiB and 12 megapixels. A single front silhouette on a contrasting plain background works best.
3. Choose **Recheck and save revision**. The parts, fit checks and declared motion tests rebuild together. A failed selection leaves the last saved revision in place. In **Compare**, choose **Compare with previous revision** to inspect both shapes.
4. Export the **Manufacturing ZIP** for assembly STEP, individual STEP and STL files, plate 3MFs, instructions, checks, editable design inputs, material assignments and the accepted CAD previews. 3MF base materials describe colour and stock. Confirm filament, extruder, orientation and supports in the slicer.

| Compare proposals | Inspect the revised shade |
| --- | --- |
| ![A sketch and real CAD projections in the comparison dialog](docs/screenshots/Art-Lamp-compare.png) | ![The ten-rib and nine-rib revisions side by side](docs/screenshots/Art-History.png) |

### Authoring a design from chat

Use the [design workflow](xel-3d-studio/skills/xel-plate/SKILL.md) with one live workspace. Pass an encoded JSON brief as `art` to `assembly` with `action=correct`. Start with `kind=form` for new solids, `custom` for versioned components with existing connections and controls, or `iris` to extend the existing diaphragm. Use `pick=0` for automatic ranking or a one-based candidate number. Use `assembly` with `action=review`, project and base revision to retrieve the stored CAD views without rebuilding.

- Specify `brief`, target `aspect`, optional `fill`, common features, and a `concepts` array with numeric parameter overrides, features, colours and materials. The bounded CAD expression reader handles profiles, rounded edges and boolean features. Fluted lofts add varying radius, amplitude and twist. Repeat additions or cuts for raised textures and engraving.
- Existing parts are locked by default. Allow changes only inside specified boxes in assembly coordinates. Use solid or empty gauges for mating geometry and access. Define motion checks explicitly. Static clearance alone cannot establish that an assembly works.
- Reuse the current project and base for another iteration. The saved design retains the construction inputs. The manufacturing package includes the custom part programs where available. Keep the local project for direct edits and history.

## Generate a bevel drive and a cam from motion goals

> Turn a horizontal dial from -75° to +75°. One carriage should rise and hold, while the other moves out, reverses and returns home. Choose the gearing, cut the grooves and decide whether the two slides can share a rocker. Allow 0.45 mm position error. Check both groove walls.

Give Xel the input position and direction, available space, and the 3D positions you need at specific dial angles. In **Test → Motion**, turn the dial and compare each slide with its gold target trace. Use **Side** to see how the horizontal shaft drives the vertical cam. The ball-ended links let the output slides travel on inclined guides.

![Two independently timed slides and their motion plots in Xel on Windows](docs/screenshots/Cam-Return.png)

| One track shared by two slides | Bevel mesh under the cam |
| --- | --- |
| ![Two link sockets attached to one rocker](docs/screenshots/Cam-Shared.png) | ![Side view of the input shaft, bevel pair, grooved disk and inclined guide](docs/screenshots/Cam-Profile.png) |

**How Xel chooses.** The search groups outputs by follower, tries the attachment orders and fits tooth counts, pivots, lever lengths and rod positions. It works backwards from the requested travel to cut each track. Then it solves motion forwards from the two spline walls. If contact puts a slide outside tolerance, Xel moves the pin along its lever, recuts the track and checks again. It can reject the layout and try another. A failed search leaves the previous saved design intact.

**Read the numbers.** Nominal error assumes the pin sits midway between the walls. Max shift to wall measures how far a slide can move from that nominal position. Error at wall compares each contact position to the requested travel. The last two numbers answer different questions. Both nominal and wall contact errors must meet the specified limit.

<details>
<summary>Reproduce the dwell and lift test</summary>

After CAD setup, use the assembly tool in the active workspace. This request contains motion targets and constraints only.

```json
{
  "action": "correct",
  "kind": "invent",
  "title": "Dwell and lift",
  "goal": {
    "input": [81, 102, 35],
    "axis": [-1, 0, 0],
    "envelope": [210, 204, 120],
    "error": 0.45,
    "paths": [[
      [-75, 166, 106.8, 95.12],
      [-50, 166, 106.8, 95.12],
      [-25, 168, 107.4, 95.56],
      [0, 170, 108, 96],
      [25, 172, 108.6, 96.44],
      [50, 174, 109.2, 96.88],
      [75, 174, 109.2, 96.88]
    ]]
  }
}
```

- Measure XYZ in millimetres from the lower left of the base. Input is the intersection of the gear axes. The horizontal unit vector points from that intersection towards the dial. The envelope limits the assembly, independently of the printer bed.
- Each row gives dial degrees, X, Y and Z of the carriage ball. Use 3 to 25 rows per rail, increasing in integer degrees through zero, over 10 to 180 degrees within ±150°. Use the same angle interval for both slides. The solver interpolates the travel between samples.
- Use straight rails with at least 4 mm of travel and an absolute vertical component of at most 0.32 in the unit direction. Repeated positions give dwells. Reverse travel by reversing the position sequence within a path.
- Inspect `evaluation.spatial` in `Report.json` for alternative connections, rejected layouts and the chosen design. See [the four test inputs](tests/cam_check.py) and [the solver](native/camdrive.py).

![The hold intervals appear as flat sections in the output trace](docs/screenshots/Cam-Dwell.png)

</details>

**Scope.** The search uses a right-angle bevel pair, one grooved face cam, one or two rockers and up to two sliding outputs. It generates geometry inside this family. It cannot establish worldwide novelty or synthesize arbitrary machines. The dial has bounded travel and no physical stops. Respect the indicated range. Use the home STEP and `Assembly.txt` to align the bonded parts and leave the bearings and sockets free. Treat these as hand-operated prototypes. Backlash, printed fit, friction, strength and wear still require physical tests.

## Design a spatial mechanism from XYZ targets

> Drive a marker from a hand-turned input at (32, 76) mm. At −60°, −30°, 0°, 30° and 60°, aim for (136, 76, 34), (140, 76, 35), (146, 76, 36.5), (152, 76, 38) and (156, 76, 39) mm respectively. Choose the gearing and linkage. Allow 1.1 mm path error and 198 × 152 × 55 mm of space.

Use **Test → Motion** to turn the orange input gear. Each slider has a travel plot, a live height and a position error. The gold trace shows the requested motion. Choose **Side** to see the rods change inclination and **Top** to inspect the gear arrangement.

![Two slider outputs driven from one input through separate gear branches](docs/screenshots/Spatial-Twin.png)

| Single output | Side view |
| --- | --- |
| ![Generated assembly with two spur gears and one guide](docs/screenshots/Spatial-Transfer.png) | ![Ball-ended rod connecting the gear stud to a carriage on an inclined rail](docs/screenshots/Spatial-Profile.png) |

**What the search decides.** The inputs describe positions and limits. Xel grows trees of meshing gears and assigns each output to a shaft. It removes unused and duplicate branches. It samples tooth counts and positions, fits crank offsets and phases, solves the link lengths and derives the rail geometry. The output follows the continuous intersection of a sphere around its moving crank pin with a straight guide. Ranked layouts proceed to solid and motion checks.

**What is fixed.** This search uses parallel-axis spur gears, straight prismatic guides and rigid rods with two ball joints. The rods change pitch and yaw. The gears remain parallel. The generator cannot combine arbitrary mechanisms or establish that a resulting design is unique. The older planar and custom builders remain available.

<details>
<summary>Specify a spatial motion goal</summary>

After CAD setup, use the assembly tool with the current workspace. Use plural `paths` for XYZ motion and singular `path` for the older planar search.

```json
{
  "action": "correct",
  "kind": "invent",
  "title": "Inclined transfer",
  "goal": {
    "input": [32,76],
    "envelope": [198,152,55],
    "error": 1.1,
    "paths": [[[-60,136,76,34],[-30,140,76,35],[0,146,76,36.5],[30,152,76,38],[60,156,76,39]]]
  }
}
```

- The input post is measured from the lower left of the base. Coordinates are in mm. Positive rotation is counterclockwise from above. Each output specifies 3 to 25 ordered [angle, X, Y, Z] points on a straight line. The point is the center of the slider ball. Use at least 4 mm of travel and a ball height of at least 32 mm. The unit travel direction must have an absolute Z component no greater than 0.32.
- One or two outputs may share an input range. Use whole degrees within ±150°, span 10° to 180°, and include zero. Xel interpolates the requested travel between targets. Use an error limit of 0.01 to 5 mm. The assembled envelope is separate from the printer bed.
- Optional `maxGears` is 2 to 4, default 3. Optional `seed` is 0 to 2147483647. Each graph gets 240 starting layouts with 20 to 32 teeth per gear and up to five local refinements. The tooth module is fixed at 1.8 mm. Xel ranks by normalized peak error plus 0.105 per extra gear beyond two. It checks up to six finalists and saves the first passing assembly.
- `Report.json` contains the graph, tooth counts, pivots, target paths, alternatives and rejected solid trials under `evaluation.spatial`. Read `Assembly.txt` before printing. Bond only the indicated seams, guide soles and retaining caps. Keep adhesive out of the bearings. There are no physical end stops.

</details>

[Windows results](#run-19) · [Spatial search](native/spatial.py) · [Motion goals and independent checks](tests/spatial_check.py)

## Give Xel a path and let it choose the links

> Design a mechanism that moves a marker in a straight line. Put the input pivot at (35, 42) mm. At input angles of −25°, 0° and +25°, the marker should reach (89, 80), (110, 80) and (131, 80) mm. Stay within 0.5 mm of the path inside 170 × 125 × 48 mm. Choose the parts and connections yourself.

![Straight-line guide in the Windows workspace with the moving point, target and error](docs/screenshots/Invent-Guide.png)

Open **Test → Motion** and move **Input rotation**. Track the amber collar in the 3D view and the output dot on the right. The thin line traces the calculated path over the thicker target. **Compare layouts** shows each graph and its error or reason for rejection.

| Guide from above | A curved path with a different layout |
| --- | --- |
| ![Plan view at the other end of travel](docs/screenshots/Invent-Plan.png) | ![Rising transfer and its live output coordinates](docs/screenshots/Invent-Rise.png) |

**What Xel decides.** ChatGPT supplies a fixed pivot, a sequence of angles and positions, the working envelope and a tolerance. Xel grows connection graphs, fits pivot positions together, ranks the results and builds solid parts. It checks insertion and motion before saving. Neither demonstration supplies a linkage, a library of complete mechanisms or solved motion frames. The existing named builders remain available separately.

**Scope.** One driven rotation, planar bars and revolute joints. The search covers a finite set of graphs. It cannot establish worldwide novelty, guarantee the best possible layout or rule out mechanisms outside its search. Keep the mechanism within the tested travel. The base has no end stops. Use the specified 0.5 mm shim and bond the retaining collars to the post tips only. Dry-fit before bonding. The measured errors assume ideal joint centers. Play in printed joints can exceed those errors.

<details>
<summary>Motion goal, search limits and saved evidence</summary>

After CAD setup, send the following to the assembly tool through the current workspace.

```json
{
  "action": "correct",
  "kind": "invent",
  "title": "Straight-line guide",
  "goal": {
    "input": [35, 42],
    "path": [[-25, 89, 80], [0, 110, 80], [25, 131, 80]],
    "envelope": [170, 125, 48],
    "error": 0.5
  }
}
```

- Coordinates are in mm from the lower left of the base. Positive input is counterclockwise from above. Use 3 to 25 increasing angle, X, Y triples including zero. Use half-degree increments within ±120° and span 5° to 180°. Each coordinate follows a shape-preserving cubic interpolant.
- The envelope is the assembled width, depth and height. The printer bed is separate. Allow 8 mm around the points. Optional `goal.maxBars` defaults to 7, `goal.gap` to 0.3 mm radial clearance and `goal.seed` to 0.
- The generator starts with an input bar. Each new moving pivot connects to two existing pivots. Duplicate graphs are removed while retaining the input and output roles. For adjustable graphs it refines up to six starts from 52 samples with bounded least squares. The score is peak error divided by tolerance plus 0.055 per bar. Up to five leading layouts can proceed to solid checks, stopping at the first verified result.
- See `Report.json` in the manufacturing ZIP. `evaluation.network` contains the home pivots, selected graph, fitted coordinates, targets and alternatives. `evaluation.controls[0].frames` holds positions at 0.25° increments. If no graph passes, Xel leaves the design unsaved.

</details>

[Windows results](#run-18) · [Graph generator](native/architect.py) · [Acceptance tests](tests/invention_check.py)

## Design a linkage for a motion target

> Start with parallel steering. Adjust the steering arms and tie bar together so the inner wheel turns farther than the outer wheel in either direction. Preserve the axle mounts and keep the doors, wheels and lift-off roof functional. Show the error and first contact in each direction.

In **Test → Motion**, move the steering slider. The input is the first carrier angle. **Output** is the other carrier angle solved from the CAD geometry. **Target** is the ideal angle. The graph plots how far the output differs from the input, which makes the small angle difference visible. The solid curve follows the linkage and the dashed curve shows the goal.

![Coast 130 with the left carrier at 22 degrees and the right carrier at 20.16 degrees in Windows](docs/screenshots/Synthesis-Coast.png)

Use **View linkage** for a plan view with the body and canopy hidden. Select **Full assembly** to put them back at the same steering position. Move the doors, canopy and wheels individually, or choose **Reset position**. The design search panel lists the original error, chosen dimension and final fit.

![Isolated steering arms, tie bar and carriers at the opposite steering angle](docs/screenshots/Synthesis-Linkage.png)

[Windows acceptance and limits](#run-17) · [Generic dimension search](native/synthesis.py) · [Coast test inputs](tests/fixtures/concurrence.json)

### How the design search works

For a known four-bar loop, ChatGPT supplies checked parts and one to four adjustable CAD dimensions. Xel searches within bounds, rebuilds candidate solids, measures their actual pivots and compares the resulting motion with the target. It checks the selected design against the original gauges with CadQuery and ParCAD, then runs the assembly and interference tests. Only the new assembly receives the adjusted parts. Export the **manufacturing ZIP from that assembly** for the final geometry. No additional AI subscription, paid API or external solver service is required.

<details>
<summary>Set up a dimensional search</summary>

Use the custom assembly workflow below with a four-bar control. Give each affected CadQuery source the same named parameter and starting value. Express the mating features with that parameter. Leave the fixed source gauges in place. Add a top-level `synthesis` field to the assembly request.

```json
{
  "synthesis": {
    "control": 0,
    "parameter": "spread",
    "bounds": [-8, 8],
    "precision": 0.05,
    "tolerance": 0.12,
    "concurrent": ["FrontL", "FrontR", "RearL", "RearR"]
  }
}
```

- To vary two to four dimensions together, replace the scalar `parameter`, `bounds` and `precision` fields with `"variables": [{"parameter":"spread","bounds":[-8,8],"precision":0.25},{"parameter":"armLen","bounds":[18,20],"precision":0.25}]`. Share each starting value across the affected parts. Xel samples the space with a Halton sequence and refines the best vector using joint and individual changes, up to 54 vectors.
- `control` is the zero-based loop index. Specify bounds containing the initial value and a precision that divides the span into 2 to 10000 increments. Xel samples the span, then refines near the best feasible candidate. The search does not guarantee a global optimum.
- `concurrent` lists four rotating connector members. The first two ride with input and output. The other two share the fixed reference line. At home, the moving axes must pass through the projected pivots. All four axes must be parallel. Xel derives the ideal output by making the two moving axes meet on the fixed line.
- For a different application replace `concurrent` with `targets`, an ordered list of 3 to 64 [input, output] angle pairs spanning travel through zero. Xel interpolates these samples. Use only one objective.
- `tolerance` caps peak output error in degrees. The search scores the required interval. Xel checks the collision-limited travel again before saving. If the final design fails a gauge, insertion, clearance or error check, revise the source constraints. Candidate history and the measured curve are in `Report.json` under `evaluation.design`.

</details>

## Test coupled motion

> Check the steering linkage through at least 21° either way. Find where the parts first touch and leave a 2° margin. Spin each wheel with the steering turned, open both doors and lift the roof. Show me which parts limit travel.

In a **custom assembly**, open **Test → Motion**. Set a position, then move another control. The first stays where you left it. A rotating member follows its carrier, with its own rotation applied about the moving axis. **Reset position** returns all controls to the assembled state. Use **Joints** to inspect individual retainers and **Mechanism** to review assembly order.

![Coast 130 in the Windows Motion panel, with steering, doors and roof controls](docs/screenshots/Coupled-Coast.png)

[See the moving assembly and Windows results](#run-16) · [Solver](native/motion.py) · [Rebuild the test](tests/coupled_check.py)

### What Xel solves

ChatGPT supplies ordinary checked solids, the intended connections, a motion graph and minimum travel. Xel measures pivots on the actual parts, closes planar loops, composes child motion, searches for travel limits and checks the moving meshes. The solver runs locally with the existing CAD runtime. No extra AI subscription, API key or Xel server is required.

| Joint or input | What to provide | What Xel does |
| --- | --- | --- |
| Planar four-bar | Ground, input, coupler and output in loop order | Finds four parallel pivot axes in the assembly, keeps the original branch and solves the other two angles for each input |
| Hinge | Parent and child with one shared axis | Measures the axis from coaxial faces and tests angular travel |
| Slide | Parent, child and XYZ direction | Normalizes the direction and checks linear motion in mm |
| Rotating connector | A connector site with signed travel | Carries the pin with the base and the sleeve with the rotating member |
| Fixed connector | A connector site with zero travel | Moves the parts together and allows multiple fixed fasteners on the same pair |

<details>
<summary>Control format for a custom assembly</summary>

Add the following field to the existing custom assembly request. Substitute the actual component names and travel requirements.

```json
{
  "kinematics": {
    "controls": [
      {"type":"fourbar","label":"Input angle","parts":["Stand","Arm","Bar","Follower"],"range":[-40,40],"required":[-15,15],"margin":2},
      {"type":"slide","label":"Extension","parts":["Follower","Guide"],"axis":[0,1,0],"range":[0,12]}
    ]
  }
}
```

Use one to five controls. Ranges include zero and use half-degree or half-mm increments. Each moving part has one parent. Declare rotating connector sites only once. Their controls appear automatically. Optional `up` and `colors` maps under `kinematics` specify signed print axes and hex colors per source component.

Without `required`, the entire requested range must pass. With a narrower required range, Xel stops at first sampled contact or loss of closure and backs off by the specified margin, at least one sample. The build fails if the remaining travel falls short. The combined check also rejects interference between motions that pass separately. See `Report.json` in the manufacturing ZIP for the control graph, sampled stops, closure error and counts.

</details>

## Choosing a connector

> Design a small car with four individually removable wheels in PETG. Keep the bores round. Try split snaps first, compare a direct bore with a replaceable hub, ask me before choosing the retainer and include a fit coupon.

ChatGPT supplies the part geometry, mounting faces, insertion axes, motion and assumed loads. Xel sizes and builds connectors from those inputs. A wheel, roller or pulley can use the same rule. A snap holds a part on the shaft. A smooth round surface lets it rotate. A hex sleeve can lock two parts together and transmit torque.

![Four independently turning wheels in the Joints panel](docs/screenshots/Joint-car.png)

Under **Test → Joints**, select a joint to inspect its size, clearance, load assumptions, rejected sizes and retention method. **Move selected only** isolates one moving joint. On an editable custom assembly, change the bearing or retainer, include a fit coupon if useful, then select **Rebuild and check**. A successful edit creates a new revision. A failed check leaves the previous revision intact.

![Exploded roadster with separate wheels, keyed hubs and split pins](docs/screenshots/Joint-exploded.png)

| What the joint must do | What Xel considers |
| --- | --- |
| Spin freely | A round bore and a split pin. A replaceable hex-sided bushing turns with the member. Where the wall is too thin for that bushing, a direct bore saves space. |
| Stop at a set angle | A follower and a curved slot. Xel samples the motion and checks interference just beyond both ends. |
| Stay fixed or transmit torque | A keyed sleeve bridges the faces. The retainer handles axial escape. |
| Preserve a working mechanism | Xel checks existing pivot capture or keeps the solid drive interface and fits a removable transverse key where supported. Explicit print-in-place designs keep their captive parts. |

### Give Xel a choice

For a custom assembly, specify one to eight sites on checked single-solid components. Each rotating member needs a separate site, access from the entry face and room for the retainer behind the base. The base can ride on a linkage in coupled motion. A connector member cannot also serve as a connector base. Use the six signed XYZ directions. The three grip lengths are member thickness, axial gap and base thickness in mm. Travel is relative to the shaft, signed 360° for full rotation, 10° through 320° in either direction for a stopped hinge, or 0° for a locked connection. Loads are per site in N and N·mm.

<details>
<summary>Example connection settings for two positioned solids</summary>

```json
{
  "connections": {
    "material": "PETG", "nozzle": 0.4, "layer": 0.2,
    "preference": "ask", "coupon": true,
    "sites": [{
      "base": "Support", "member": "Rotor",
      "origin": [0, 0, 30.6], "axis": "-Z", "grip": [8, 0.6, 22],
      "travel": 360, "pull": 2, "shear": 1, "torque": 0,
      "bearing": "auto", "diameter": 8, "maxDiameter": 10
    }]
  }
}
```

With `ask`, two candidates that pass the initial load screen trigger a chat choice before any assembly revision is saved. Submit `snap` or `solid` to run the geometry checks. With `auto`, Xel tries a snap first, increases diameter within bounds and considers a solid pin with a cross key. A site can override the global preference. Bearing options are `auto`, `direct` and `sleeve`. Locked connections require the sleeve.

</details>

**Before printing**, read `Assembly.txt` and `Report.json` in the manufacturing ZIP. The fit coupon reproduces the selected seat, grip and fastener. Print it first, check insertion and removal, measure play and make sure both tips reopen. Confirm the transverse key stays in place under actual use. Clearance is per side. PETG, PLA, ABS, ASA and PA defaults are illustrative. Supply measured modulus and stress limit in MPa and strain as a fraction for your material and orientation.

**Scope** covers straight through connections in solid stock and supported shaft and pivot interfaces. Blind holes, arbitrary joint discovery from imported files, friction, wear, fatigue, creep, vibration and retention under repeated use need separate evaluation. Sampled motion can miss contact between positions. A passing estimate provides no load rating or evidence of child safety.

[See all six Windows assemblies and the checks performed](#run-15)

## Save an export on Windows

1. Open a saved revision and choose **Export**. Pick **Manufacturing ZIP** for the kit, **Export checked STEP** for the editable solid or **Export full model STL** for the mesh. Use **Plate 3MF** after arranging plates.
2. Check the filename and revision. A project named `Trail 108 - full kit with snap doors` at R7 suggests `Trail-108-R7.zip`. Choose **Save As** to pick a folder or rename the file. Keep its file extension. Windows asks before replacing an existing file.
3. Watch the export panel. It tracks file preparation and transfer separately from the design job. If the panel says **Waiting for Windows**, look for the file picker behind ChatGPT. Small saves can finish before you see every stage.
4. Wait for **Saved and verified**. Xel rereads the file and checks its size and SHA-256 against the prepared export. Copy the full path from **Saved to** or click **Open folder** to go there.

| Choose a destination | Follow the transfer |
|---|---|
| ![Export choices and the short ZIP filename](docs/screenshots/Export-ready.png) | ![Transfer progress after Xel received 192 KiB](docs/screenshots/Export-progress.png) |
| **Verify the file and open its folder** | **Retry after cancelling** |
| ![Verified save with the full Windows path](docs/screenshots/Export-verified.png) | ![Cancelled Save As with the Retry option](docs/screenshots/Export-cancelled.png) |

**If saving fails**, check the message and select **Retry**. You can choose a different folder without rebuilding the model. Cancelling the picker leaves the revision intact. Windows Save As supports exports up to 256 MiB.

**Download via ChatGPT** is available when the host supports it. A download request does not confirm the destination or that a file reached disk. Search your Downloads folder by filename or use **Save As** for a verified copy. Xel cannot locate earlier ChatGPT downloads retroactively.

## Find your way around Xel

| Control | What it does |
|---|---|
| **[Export → Save As](#save-an-export-on-windows)** | Choose a Windows destination, verify the saved file and open its folder. |
| **Design → Open Studio** | Inspect the current model in the interactive 3D workspace. |
| **[Test → Mechanism](#try-the-winch-and-camera-iris)** | Compare gear modes or turn an iris by dragging its outer ring. |
| **[Test → DfAM](#reduce-supports-before-printing)** | Check the original geometry, compare optional changes and download the checked plates. |
| **Test → Structure** | Apply a load to a checked CAD solid or one assembly component. Compare stress, deflection and the first positive buckling mode. |
| **Automatic reinforcement** | Compare permitted sizes against a saved study. Save the best qualifying change as a new revision. |
| **Print feedback** | Attach an observation, measured deviation and optional image to the printed revision. |
| **Replay** | Review construction stages. Choose **Studio** to return to the 3D view. |
| **Home** | Return from Studio or Replay to the same project. |
| **About → Open-source licenses** | Read the bundled license texts and contributor credits without a network connection. About also shows your installed version. |

The same Xel mark identifies the plugin, calibration panel, design workspace, Studio and Replay. Narrow headers keep the mark visible and make room for the controls. Both [standard](xel-3d-studio/assets/xel.svg) and [dark background](xel-3d-studio/assets/xel-dark.svg) icons are included in the plugin. Existing projects keep their IDs and revision history.

## Try the winch and camera iris

In the Windows plugin choose **Projects → New design**. If the file panel is already open, go straight to **New design**. From the 3D view, use **Home** first. Select **Two-speed planetary winch** or **Ring-operated iris**, then **Create**. Xel opens **Test → Mechanism** for both. The first run downloads the local CAD and slicing engines. Version 0.15.0 adds Shapely to the pinned CAD environment, so an earlier installation may need to download the engine set again. No additional AI subscription, account or API key is required.

### Two-speed planetary winch

> Design a compact, printable manual winch for a tabletop pull. Give it a 4:1 reduction, 1:1 direct drive, reverse prevention and manual release. Choose the gears, check the assembly and prepare the print files. Use 12 N as an illustrative horizontal pull.

![Xel winch assembly with four planets, a hand crank and a mode switch](docs/screenshots/Motion-winch.png)

1. Press **Play** or drag **Crank**. One input turn gives a quarter turn of the drum in **Low** and a full turn in **Direct**.
2. Choose **See gears** to hide the handle and collar. Changing modes in the preview returns the train to its aligned pose. The real mechanism uses two removable printed keys sharing the same ring socket. Stop and unload before swapping them. The short key joins the ring to the fixed post. The long key joins the ring to the carrier.
3. Choose **See pawl** to inspect the printed spring arms and ratchet. **Release pawl** pulls the follower clear. Reengage before winding. Keep the spindle upright and secure the frame on a bench. The mechanism sits together under gravity.
4. Choose **Manufacturing ZIP** in the test panel. Open the numbered 3MF plates at 100%, keep the given orientations and follow `Assembly.txt`. The output drum sits under the gear carrier. Clear support from the cord eye on plate 1. Supply line separately. All mechanism parts are printable, including the pins, keys and return spring.

| Reduction, with the crank hidden | Direct drive, with the long pin engaged |
|---|---|
| ![Low gear with the ring fixed to the frame](docs/screenshots/Motion-gears.png) | ![Direct drive with the ring coupled to the output](docs/screenshots/Motion-direct.png) |

Compare the [engaged pawl](docs/screenshots/Motion-ratchet.png) with the [released pawl](docs/screenshots/Motion-released.png). These two views come from the separate Chromium test. The other seven screenshots in this section come from the Windows run.

**Bench prototype only.** The 12 N case is a design input. There is no verified working load. Keep the line horizontal, never suspend loads, and test the pawl, printed flexure and engagement by hand before applying any resistance.

### Manual camera iris

> Make a camera iris with eight blades and a 32 mm clear opening. I want to turn the outer ring by hand, inspect how each blade moves and verify both end positions.

Drag the orange outer ring on the model, use the **Outer ring** slider, or select **Close**, **Midway** and **Open**. **See blades** hides the front bezel so the followers and overlapping leaves are visible. Midway is halfway through the ring travel. The displayed diameter comes from the projected opening area, so it will not change linearly with ring rotation.

![Eight leaves driven by the slotted outer ring with the bezel hidden](docs/screenshots/Motion-blades.png)

| Closed | Partly open | Fully open |
|---|---|---|
| ![Closed iris with no projected central opening](docs/screenshots/Motion-closed.png) | ![Manual control of the aperture](docs/screenshots/Motion-iris.png) | ![Open iris with 32 mm aperture](docs/screenshots/Motion-open.png) |

Print the parts separately. Clear the keeper slots on plate 2. Start with the lowest pivot and fit the leaves counterclockwise in increasing height. Point the followers outward, seat each in a radial slot and align the bezel stop with the short curved slot. Slide both printed keepers through the tall posts. Turn the ring counterclockwise from the front to open and clockwise to close. Do not force the stops.

This is a manual aperture demonstrator. Stacked 1.2 mm leaves simplify printing but add depth. A closed projection along the axis cannot establish an off-axis light seal. Check the physical clearances and stray light before considering a camera installation. There is no lens mount or f-stop calibration.

## Reduce supports before printing

Open the latest revision of a speedster, a self-centering vise or a checked single CAD solid in **Studio → Test → DfAM**. DfAM means design for additive manufacturing. You can also ask Xel in chat.

> Prepare my self-centering vise for printing. Compare support volume and total filament against the original. Keep both jaws synchronized, check the exported threads and show me any remaining bridge warnings.

1. Choose a layer height, first-layer compensation and the longest unsupported bridge you have tested on your printer. Xel reads the printer profile. When limits are unknown, the comparison starts at **30 mm** for bridges anchored at both ends and **45° from vertical** for overhangs. These are starting values. A successful 30 mm bridge says little about a one-sided ledge. Set the limits separately for the chosen material.
2. On the vise or car, leave geometry changes unchecked to keep the original dimensions. Enable changes only if you accept a revised body or matched thread set. Choose **Slice & save revision**. Xel rebuilds the geometry, checks the mechanism, then slices the previous and proposed plates with the same settings. If the comparison passes, the new revision opens with the results. The old one stays accessible.
3. On a single solid, choose **Compare slices**. **Allow a bonded cut** adds two-piece alternatives to the comparison. The CAD revision stays intact. The optional cut produces flat faces that need adhesive. It does not design or qualify a structural joint.
4. Choose **Manufacturing ZIP** in the DfAM panel. Review the STEP geometry, STL meshes, 3MF plates, `Report.json` and `Xel.ini`. The 3MFs contain geometry. The INI records comparison settings. Use a matching printer and material profile before manufacturing. No G-code leaves the trial and Xel sends nothing to a printer.

![Speedster printing options with round openings, 30 mm bridge span, 45 degree overhang and body changes disabled](docs/screenshots/DfAM-defaults.png)

The next two examples explicitly allow geometry changes. The car example requests a shorter 22 mm bridge. Check the remaining supports and warnings even when the percentage reduction is large.

![Xel compares support for the speedster and displays the bridge span, bearing checks and warnings](docs/screenshots/DfAM-car.png)

![Xel compares vise support and displays measured flank angle and thread depth](docs/screenshots/DfAM-vise.png)

### What changes in the design

| Feature | How Xel uses it |
|---|---|
| 1. Horizontal holes | Axle bores stay circular. Only decorative wheel openings offer teardrop and diamond alternatives. For a custom CadQuery cut use `printHole("round", radius, length)` and declare a `bore` check for each functional hole. |
| 2. Chamfers and slopes | Optional body changes give the car chamfered sides, sloped bumpers and a roof that lies flat on the plate. |
| 3. Bridge limits | If the car needs a shorter bridge, Xel stops unless body changes are enabled. With permission it can adjust chassis and wheel widths while retaining overall width, down to an 18 mm span. `printArch` limits the flat top of an opening by adding sloped shoulders. |
| 4. Printable threads | By default Xel keeps the threads and flags steep flanks. If requested, it adjusts the screw and both jaw profiles together. It checks engagement, clearance, opposite leads and flank angles on the exported mesh. Replace the three parts as a set. |
| 5. Reinforcement | The adapted car uses angled window braces and a centre pillar. A recipe can add a `printGusset` rib, with rise checked against the permitted angle. Use **Structure** to reassess changed parts under load. |
| 6. Moving clearances | Both axle sweeps and axial retention are checked. The wheels stay grouped with the chassis. Xel checks generated support paths for intrusion into the bearings. |
| 7. Elephant foot | The slicer compensates the first layer by the chosen amount. Changing this setting leaves the STEP dimensions intact. |
| 8. Orientation | Xel scores eligible axis-aligned rotations for contact, overhangs, height, load direction and finish. The load axis discourages tension across layers. The finish face discourages bed contact. Threaded parts and the captive car have restricted orientations. |
| 9. Splitting | For a single solid, Xel can compare bonded cuts halfway along X, Y and Z with whole-part orientations. It skips unsuitable cuts and never splits a captive mechanism. |
| 10. Slicer verification | PrusaSlicer runs locally on the generated plates. Xel counts support and interface extrusion, compares total extruded filament with the slicer's own figure and flags long bridge moves. |

This workflow covers the two named mechanisms and checked single solids. Xel does not infer the function of every surface on an arbitrary mesh. Orientation scores are preferences, not a layer-strength calculation. Use a rectangular bed with margin and spacing up to 5 mm, no exclusions, additional allowances or per-piece overrides, and an unmarked revision. Xel refuses unsupported setups to preserve the existing constraints.

The first slice downloads the [portable Windows build of PrusaSlicer 2.8.1](https://github.com/prusa3d/PrusaSlicer/releases/tag/version_2.8.1) from Prusa Research, about 84 MB in addition to the CAD engines. Xel verifies the archive size and SHA-256, extracts the original distribution locally and runs its console program with an isolated profile. No separate installation, account, API key or extra AI subscription is required. See the [upstream source and license](https://github.com/prusa3d/PrusaSlicer/tree/version_2.8.1) and [Xel downloader](native/engines.go).

## Improve a design with Xel

> Build the self-centering vise. Test the right jaw at 100 N with the example properties below and X as the layer normal. Reduce flex by at least 3% with up to 10% more jaw volume. Reinforce both jaws, repeat the motion checks and tell me what to reprint.

> Create a new print-in-place car. Use the roof study at 40 N, example properties and Z as the layer normal. Reinforce the roof for stiffness within 10% extra chassis volume. Check both axles and export the improved print group.

1. In **Test → Structure**, choose a component or checked CAD solid. Set the load and material properties, then choose **Run analysis**. The search uses that saved study. Run it again first if an input changes.
2. Open **Automatic reinforcement**. Choose least deflection, lowest peak stress, highest ideal buckling factor or least added volume meeting the deflection target. Default limits are 3% minimum improvement and 10% maximum added solid volume of the studied part. Slicer filament use can differ.
3. Choose **Compare** for a preview or **Reinforce & save** to run the search and save the winner. Review both mesh results, warnings and the reprint list. The original revision stays available. If every candidate fails, inspect the reasons. No limit is relaxed automatically.

The [search](native/improve.go) tries two mirrored jaw web depths or two internal roof supports. For a checked parametric solid, choose one editable dimension such as a rib, wall or radius and supply one to five permitted sizes in mm. Xel reruns the saved geometry checks and verifies outer dimensions and printer fit. Specify critical interfaces as checks. An unrecorded requirement cannot be enforced. Assembly trials regenerate the mechanism and manufacturing files. Existing protection marks, pins, section plans and unsupported assembly printer settings block automatic structural changes.

Xel keeps the same loads, supports, material and layer inputs. It checks support and load areas and centres, rejects excessive stress and deflection, and requires the selected improvement on both of the two finest meshes. The minimum gain applies on the finest mesh. Peak and 95th percentile stress and a resolved buckling factor each have a 2% regression tolerance. Layer tension has its own limit and an increase above 1% triggers a warning. A component estimate cannot establish the strength of the assembly. See [Run 10 results](#run-10).

### Correct a printed joint

In **Design → Print feedback**, record a note, the measured size minus the nominal size in mm and an optional photo. Open the exact printed revision to retrieve these observations. They do not change the CAD geometry.

For a split part, open **Sections & joints → Advanced cuts and joints → Improve fit and packing**. Enter the measured per-side gap (negative for interference), target gap and minimum acceptable reach. A separate key is optional. Choose **Find a fitting joint**. Xel keeps the cuts, checks section geometry and allowed orientations, and prefers fewer plates, then longer reach. Review the affected neighbours before saving. Record a physical fit check after printing.

## Run a structural study

For an assembly, choose **Test → Structure → Custom faces → Component**. The checkmark identifies the selected part. Use the arrow keys and Enter to choose another part, or press Escape to close the list without resetting the form.

![Xel Structure menu with the current chassis checked and the rear axle highlighted](docs/screenshots/Structure-component-menu.png)

In a fresh Windows chat with Xel selected, try either request.

> Build the self-centering vise. Clamp the sole of the right jaw and push its pad lands outward with 100 N. Use the Run 9 example properties with X as the layer normal. Show stress, deflection and buckling.

> Make the print-in-place car. Check both axles through a full turn. Fix the two upper axle seats and press down on the roof with 20 N. Use the Run 9 example properties with Z as the layer normal. Show the result and manufacturing ZIP.

1. Choose **Test → Mechanism** to inspect motion, then **Structure** to select a study. The example cases load a single component of the saved STEP assembly. The motion slider does not change the study.
2. Choose **Custom faces** for another checked solid. On assemblies, select a component. Pick a fixed plane, a loaded plane and a signed force direction. For example, fix the minimum X end, load the maximum X end and apply force toward negative Z for bending. These planes select the outermost mesh faces. Overlapping supports and loads are rejected.
3. Enter total force in N, layer normal, in-plane modulus E in MPa, through-layer stiffness ratio, Poisson ratio and two stress thresholds in MPa. A material name is only a label. For a real comparison, enter properties measured on samples printed with the same settings.
4. Choose **Run analysis**. Switch between **Stress**, **Deflection** and **Buckling**. Magnification changes only the display. The buckling plot shows a normalized deformation pattern. An unresolved positive mode has no plot. Open **Refinement and limitations** before comparing results.
5. Choose **Download report** to keep the inputs, study ID, reaction, mesh changes, stresses, deflection, ideal load multiplier and warnings. Use the same project, revision and study ID to reopen a saved study. Change a parameter and rerun to create a new study.

**Run 9 example properties** use a PETG label, E of 2,000 MPa, layer stiffness ratio of 0.70, Poisson ratio of 0.30, equivalent stress threshold of 25 MPa and layer tension threshold of 12 MPa. These are illustrative inputs. They are not measurements of your filament.

### Print-in-place toy speedster

To create it from the panel, select **File → New design → Print-in-place car → Create**. New cars use the [toy speedster](native/car.py) with a rounded cabin, side windows, a short hood, raised lamps, a smiling grille and recessed wheel rims. Studio colours help distinguish details. The print group contains a chassis and two captive axles, each with a fixed pair of wheels. Xel checks each full rotation by swept volume and checks axial capture in both directions. The nominal envelope is **90.8 × 41.6 × 29.74 mm**. Existing classic cars keep their shape. The export retains the Rover filename.

Use **Export → Manufacturing ZIP**. Keep the grouped `Plates/Print-in-place.3mf` or combined `STL/Rover.stl` roof down at 100%. Do not auto-arrange the shells. Check the 25.6 mm axle bridges on the original (22 mm in the optional adapted example) in the slicer and keep supports and brim out of the 0.70 mm radial and 0.80 mm side gaps. The entire group must fit one plate. Verify free motion after cooling. This prototype has no physical print, durability or child safety qualification.

## Build and test a self-centering vise

Update the private **Xel 3D Studio** plugin in the Windows app if prompted. Start a fresh local chat with Xel selected and try this request.

> Design, assemble and test a self-centering parallel-jaw vise with a 56 mm opening, replaceable pads and opposing threads with 6 mm lead. Correct any interference. Open the mechanism in Studio and export the checked assembly and print package.

1. Alternatively, open **Design**, choose **File** if necessary, then **New design**, **Self-centering vise** and **Create**. The first CAD setup downloads verified engine packages to the PC. No separate script or model file is needed.
2. In Studio, press **Play** or drag **Jaw opening**. Both jaws move equally in opposite directions. A complete turn changes the opening by 12 mm. Select **Test** to review fit, joints, assembly order and any automatic repairs. Use **Explode** to inspect individual bodies.
3. Choose **Export** and then **Export checked STEP** or **Manufacturing ZIP**. The slider changes the preview only. The saved assembly opens at 24 mm.
4. Read `Assembly.txt` before printing. The ZIP includes the assembled STEP, nine individual STEP files, eleven STL files including two alignment gauges, geometry-only 3MF plates and `Report.json`. The two gauges help set the jaws at equal distances from the centre. Remove them before turning the wheel.

The default fixture measures **159 × 84 × 57 mm**. Xel assumes a 220 × 220 × 250 mm build volume, 0.48 mm radial thread allowance and 0.10 mm tolerance per surface. Give ChatGPT your usable bed dimensions to change the packing. The vise accepts a maximum opening from 24 to 56 mm in 0.5 mm increments and a thread lead from 5 to 7 mm. Inspect support, orientation and clearances in your slicer. Keep the bed upright because the gates and pads rely on gravity.

### What Xel does independently

The [assembly tool](native/assembly.go) accepts `{"action":"correct","kind":"vise"}` after CAD setup. Xel generates the components, positions them, measures the mechanism, applies bounded corrections, repeats the checks and saves the checked revision. The [vise design](native/vise.py) supplies the mechanism layout and the expected joint roles. This test demonstrates automated construction and verification of a supported mechanism. It does not show that Xel invented a new mechanism from a blank prompt.

| Run 8 requirement | Implemented behavior |
|---|---|
| Multi-component assembly | A revision stores named bodies, positions, checked geometry, constraints, motion and the export package together. |
| Automatic mates and joints | The [geometry checks](native/mechanics.py) find opposing planar faces and coaxial fits. The vise also checks guide faces, screw handedness, journals, pad slides and keyed drive against its design rules. |
| Synchronized drive | Measured opposite leads link the screw, handwheel, both carriages and both pads to one opening control. |
| Interference and clearance | Bounds and solid intersections check the saved pose. Swept envelopes and sampled thread profiles check travel. Xel accounts for the specified tolerance on both mating surfaces. |
| Assembly order | Xel checks prerequisites, end loading, gate and pad insertion, drive entry and gauge fit. The export contains six assembly steps. |
| Automatic correction | Supported repairs include wheel relief, jaw indexing, thread allowance and sequence. A failed trial preserves the last checked revision. |
| Interactive motion | Studio plays the constrained movement and lets you scrub, pause, reset, isolate and explode components. |
| Manufacturing export | [Xel](native/assembly.py) reopens the assembly in CadQuery and ParCAD and compares counts and volumes. The [print packer](native/manufacture.py) places separate meshes on plates without rescaling them. |

**Other assemblies.** ChatGPT can build individual checked solids with `cad_part` and give Xel 2 to 12 named instances with source revisions, intended transforms and insertion directions using `kind: custom`. Xel can detect supported axis-aligned mating faces and coaxial fits, centre a shaft up to 2 mm off axis when the bore is unambiguous, check straight insertion and preview a clear shaft rotating. A conservative check may reject a path that needs a turn. ChatGPT must supply the intended layout for unfamiliar mechanisms. Xel cannot automatically solve arbitrary linkages.

**Verification limits.** The mechanism tests check geometry and prescribed motion. They do not measure grip, backlash, wear, structural strength or print accuracy. The [Run 8 results](#run-8) distinguish the sampled sweep from the checks at the saved pose.

## Mechanical Design in Xel 3D Studio

For a saved full-size design, select **Open Studio** in Design or ask ChatGPT to open the project in Studio. The **Home** button takes you back to the same project. The integrated panels use WebGL 2 inside the host. A static image cannot provide these controls.

| Goal | In the panel |
|---|---|
| Inspect a feature | Drag to orbit, scroll to zoom, right-drag to pan and click an axis to align the view. Pick a body, hide others, show edges or turn on overall dimensions. |
| Measure and section | Use the ruler and pick two surface points to read distance and XYZ differences. Use Section to choose an axis, move the plane and flip the visible side. These are mesh measurements. Use the checked CAD model for precision. |
| Point out a change | Choose the pin and click the surface. Enter a note and an optional radius in mm. Choose **Save note**, then ask ChatGPT to review the pinned change. The new revision records the body, point, normal, radius and text. Saving a note alone does not start a new chat turn. |
| Change dimensions | Enter the new parameter and choose **Apply and rebuild**. On a generated CAD part the worker exports and inspects a new STEP. Failed checks keep the previous revision. Rebuilding geometry resets its split plan. Earlier notes remain with their original geometry. |
| Add or remove material | On a generated single CAD solid, select the pencil. Choose XY, XZ or YZ, draw a circle, rectangle or polygon, set the operation, offset and signed depth, then select **Add to change request** and **Apply and rebuild**. A disconnected result or an operation that misses the solid is rejected. |
| See how the part was built | Select **Replay** to review the design timeline. Scrub the timeline, change playback speed or choose a saved stage. Return with **Studio**. |
| Inspect an assembly | Use Explode on a multi-body design. For a saved split, open **Prepare**, expand the sections panel and select **Inspect saved assembly**. The parts start at their assembly positions. |
| Review or export | The revision button returns to Xel history. **Prepare** uses the saved printer and material settings. **Export** returns to Xel for the checked whole STEP, STL and 3MF plate workflow. |

**Replay scope.** For a generated CAD part, Xel re-evaluates named intermediate solids from the saved recipe. Some stages are cutting tools. The replay keeps up to 12 intermediate meshes, capped at 1 MiB per mesh and about 4 MB of encoded data in total. The final CAD frame uses the saved STEP display mesh. A short recipe can yield just one frame. Other designs replay by body. This is a reconstruction after the build. It does not stream every kernel operation while GPT is working.

**Test scope.** On a checked single CAD solid, the **Test** tab in Studio provides illustrative push and drop previews using cannon-es, a rigid bounding box and a uniform density assumption of 1.24 g/cm³. Peak horizontal travel and peak speed retain brief transients until the next trial or reset. A preview cannot establish stability, drop survival, joint motion or strength. Exact clearance and material checks are listed separately.

### Open-source attribution

Xel uses adapted [Studio](editor/open3d/studio.js), [Canvas](editor/open3d/replay.js) and [3D world](editor/open3d/world.js) code from [Open3DBuilds](https://github.com/limin112/Open3DBuilds/tree/1086cc4c4dc6f7a3936d0eb2235c5d1f3f8c191e). The [adapter](editor/open3d/bridge.js) connects the embedded controls to local Xel projects. No extra browser window, web server, model provider or account is required. Copyright 2026 The Open3DBuilds contributors. Xel retains the [Apache 2.0 license](editor/open3d/LICENSE), [NOTICE](editor/open3d/NOTICE), [third-party credits](editor/open3d/THIRD_PARTY_NOTICES.md) and modification notices in the adapted files. The [build](editor/build.mjs) assembles the editor notices in `EDITOR-LICENSES.txt`. The plugin also includes [GO-LICENSE.txt](xel-3d-studio/GO-LICENSE.txt). Both texts are available under **About → Open-source licenses**.

## Design a functional part in chat

Select Xel 3D Studio in a fresh local chat on Windows. Try this request.

> Make a 60 × 32 × 5 mm shaft guide with an 18 mm diameter boss rising 9.5 mm above the flange. Add four 4.4 mm mounting holes on a centered 40 × 18 mm pattern. An 8 mm shaft needs 0.2 mm radial clearance. Use ParCAD, check all five bores, correct the model if needed and show the checked STEP.

The intended bore is **8.4 mm**. Radial clearance applies on both sides. Ask for the same part with a wider flange to change a parameter while retaining the other requirements.

1. On first use, Xel downloads **290 MB** of versioned engine files from GitHub, python.org and PyPI. Allow space for the downloads and about 1 GB of unpacked files during setup. It checks every archive against [the pinned sizes and hashes](native/engines.json), unpacks the engines in the user's local application data and tests startup. No system Python, CAD application, remote CAD service or additional AI subscription is required. The Windows host must allow the initial downloads and local processes. If setup is interrupted, retry it to reuse completed downloads.
2. GPT writes a parametric recipe and separate geometry requirements. Choose **ParCAD** for centered primitives and boolean operations or **CadQuery** for workplanes, sketches, patterns, features and finishing operations. Both can generate a part outside the built-in templates. The [worker](native/cad.py) accepts a restricted set of native operations. It does not execute arbitrary Python, JavaScript or shell commands supplied by the model.
3. Xel exports one STEP solid, reopens it through both readers and checks solid count, validity and positive volume. The two volume measurements must agree within tolerance. Both use Open CASCADE, so this is a cross-check of two workflows using the same underlying geometry technology.
4. Open **Design** and expand **Measured checks**. Change a named parameter and choose **Rebuild and check**. Overall dimensions are read-only to prevent stretching a hole. A failure keeps the last saved solid. A successful rebuild resets the section plan. Review any protected faces before replacing geometry. Earlier revisions remain available.
5. Under **Export**, choose **Export checked STEP** for the exact saved solid. The STL and plate workflows use tessellated geometry. Review the split and recompute print placement after any geometry change.

### What GPT can check and correct

| Request | What Xel measures |
|---|---|
| Envelope or volume | Width, depth and height in mm or volume in mm³ |
| Through bore | Diameter on an X, Y or Z axis at a specified center. A full-length cylindrical gauge checks for blockage. A surrounding ring checks material over a chosen axial interval. Specify the actual wall and span required, especially for a flange or counterbore. |
| Keep space clear | Volume of material inside a specified rectangular region |
| Require solid material | Volume missing from a specified rectangular region |

The [CAD tool](native/cad.go) supports **preview** without saving, **build** to save a passing part, **inspect** to reopen a saved STEP and **correct** for up to five measured trials per call. Corrections can only adjust named parameters within specified bounds. Failed checks return actual values and reasons. GPT can revise the recipe and try again. An impossible requirement remains unresolved. [Examples and tool instructions](xel-3d-studio/skills/xel-plate/SKILL.md) cover the inputs.

**Limits.** For a single generated part, one connected solid, up to 48 parameters, 1 to 24 specified checks and an 8 MiB STEP limit. Measurements use the original CAD coordinates. A passing result covers the checks supplied. It cannot establish physical fit after printing, material strength, latch retention, motion or fatigue. Printer compensation, test coupons and physical measurements still matter.

## Try the panel and printer workflow

Update the private **Xel 3D Studio** plugin in ChatGPT Desktop on Windows if offered. Start a fresh local chat with Xel selected. Ask it to create a **600 × 400 × 8 mm panel with four 8 mm holes, 20 mm inset, PLA, a rectangular 220 × 220 × 250 mm bed, a 5 mm margin per side and a 5 mm piece gap**. Keep the model flat. Check for **0.25.0** in **About**. This public repository does not grant access to the private plugin.

| Tab | What to do |
|---|---|
| **Design** | Choose **File** to create, open, import or refresh. Enter dimensions, select a face or protect a feature. **Preview** updates geometry and the whole-model fit check without creating a revision. |
| **Prepare** | Set the printer and default material, inspect usable space and check the whole part. For an oversized model choose **Suggest a split**. Inspect the sections and choose **Save plan**. |
| **Export** | Choose a quantity, optionally add compatible saved designs and select **Arrange plates**. Review each plate and download one 3MF, all plates as a ZIP, the manifest or one replacement piece. The separate STL controls export in assembly coordinates. |

The [Fusion workspace](https://help.autodesk.com/cloudhelp/ENU/Fusion-GetStarted/files/GS-THE-FUSION-INTERFACE.htm) inspired selection and model navigation. [OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer/wiki/prepare_auto_arrange) inspired the plate workflow. Neither application is required.

**Navigation.** Drag to orbit. Use Pan, Shift plus drag or the middle mouse button to reposition the view. Scroll to zoom. The cube selects top, front and right views. Fit recentres the view. With the canvas focused, use the arrows to orbit, Shift plus arrows to pan, plus and minus to zoom and Home to fit. Select a face with the pointer or the face list. The list initially shows up to 1,000 entries. Picking another face adds it to the list. In a narrow panel the controls move below the model.

**What gets saved.** Save changes includes pending design and printer edits plus a checked, feasible split. An unchecked split stays in the panel as an unsaved draft. Check and save it before leaving. Refresh and project switches refuse to discard pending model, printer or split edits. Use **Reset edits** in Design to discard them deliberately. Attach sketches and photos using **Save view** before closing. A printer preset is a separate reusable copy. Chat changes use the same local revision history. Refresh after a chat edit and resolve any local draft first.

## Arrange plates and reprint

1. Save the checked plan, then open **Export**. Copies applies to the complete design including separate keys. For other parts, choose **Add saved parts**, list designs, select a design and add its quantity. Extra parts use their own saved geometry, split and material on the current bed. Nozzle, raft, brim and support settings must match. Different material families or grades go on separate plates.
2. Choose **Arrange plates**. Use **One piece per plate** for separate jobs. The plate selector and arrows move through the results. Click a footprint or use the piece list. **Show assembly** returns to the original positions. **Show plates** returns to the print layout.
3. Under **Position and lock**, enter a plate number, X and Y in mm from the upper left of the bed to the reserved footprint, and an allowed orientation. Choose **Apply position**. Placement checks include the gap, margins, exclusions, material, height and other pieces. A lock keeps the piece, position, orientation and plate number when arranging that job again. Other compatible pieces may still share the plate. Unlock and apply before moving. A new design revision has its own job.
4. Choose **Pause** during arrangement or reopen the revision after an interruption. **Resume** uses its last saved checkpoint. An incomplete job cannot export a production manifest or plate. If a placement fails, **Review split** returns to Prepare. Review printer settings and locked cuts before trying again.
5. Use **Plate 3MF** for the selected plate or **All plates ZIP** for every numbered 3MF and a JSON manifest. Each production instance occurs once, including separate keys. **Reprint** exports one selected instance at its stored orientation and position without increasing the order quantity. To repeat an older job, use **Design**, **Compare and restore**, then **Open for reprint**. Parts from different revisions may be incompatible.

**Coordinates and limits.** Xel projects oriented solid meshes including joint projections. It tries a finite set of translations near boundaries, neighboring parts, exclusions and the bed centre. It does not guarantee the minimum plate count or find every possible placement. Whole-model and split checks still use conservative bounding envelopes. Orthogonal rotations preserve handedness. Brim and support reserve space around a projected outline. Raft adds to the height check. The model stays at its original scale. The 3MF contains geometry placed on the bed with positive Y upwards and Z starting at zero. The provisional manifest records placement, process settings, orientation checks and geometry identifiers. It does not contain sliced toolpaths. In the slicer, confirm the bed origin, material, support, brim, raft and plate positions before printing. Some slicers recenter imports. Large jobs can reach local memory, checkpoint or host download limits.

**Worked example.** With the panel above, a locked 3 × 2 grid produces six 200 × 200 mm pieces on six plates. A 6 × 2 grid produces twelve 100 × 200 mm pieces on six plates, two per plate including a 5 mm gap. With the original 3 × 2 grid and a 420 × 420 mm bed, four pieces occupy 405 × 405 mm on the first plate and two fit on the second.

## Split a full-size part

In ChatGPT Desktop on Windows, update the private plugin if offered. Start a new local chat, select Xel and ask “Create a 600 × 400 × 8 mm panel with four 8 mm holes inset 20 mm. Set a 220 × 220 × 250 mm rectangular bed with a 5 mm margin. Keep it flat and split it into a locked 3 × 2 × 1 grid with straight seams.”

1. Save the dimensions and protected features in **Design**. In **Prepare**, save the **Printer & material** settings. Open **Sections & joints**. The whole panel should exceed the 210 mm usable width by 390 mm and depth by 190 mm. A successful section check leaves that whole-part warning intact.
2. Select **Automatic**, **Locked grid**, **Target count** or **Manual planes**. Choose **Generate planes** to edit the proposal, or **Check sections** to evaluate it directly. The example produces six 200 × 200 × 8 mm pieces with seven shared seams. The original model keeps its full size.
3. For unequal cuts, open **Advanced cuts and joints**, unlock a plane, drag its slider or type its position. Distances start at the minimum model corner. Give planes unique names. Generation retains locks. **Reset plan** resets the draft. **Remove saved plan** records a new revision without the plan.
4. Choose a joint. Leave the seam field empty for every interface, enter an ID such as `J1` for one pair, or enter a plane name for all its interfaces. Recheck after each change. The ledger reports the final sizes including projections, material assignments, orientations and fit. The model shows an exploded assembly. Pick a piece in the model or list to highlight it. Choose **Isolate** for a single-piece view. Select a material and choose **Apply material** to save an override.
5. Check the assembly order and reassembly report. **Save plan** records the actual plane positions, joint settings and protected regions in a revision. The editor rebuilds the plan when reopened. The selected STL button names the piece or loose key. It uses assembly coordinates. In Export, the full-model STL includes the whole part. Section filenames include the project, revision, grid, joint style, piece and a digest of the exported mesh.

### Joint controls

| Style | Geometry and checks |
|---|---|
| Straight seam | Two matching planar surfaces with no added features. Bonding and bond strength are separate decisions. |
| Integral key | A rectangular tongue and matching recessed socket. The key is twice as wide as its thickness. Reach extends the projecting section. |
| Round pin | An integral cylindrical pin and matching socket. Reverse insertion swaps the projecting side. |
| Separate key | A loose rectangular key with a pocket on each side. Reach applies to each half. Insert the key before closing the seam. **Insert key last** demonstrates a trapped connector. |
| Through bolt | Aligned through bores with a reported nominal bolt diameter and grip length. The bolt is purchased hardware. The test screens entry and nut-side obstruction. Thread engagement, head dimensions and wrench access still need engineering checks. |

Clearance applies per side. The planner checks joint wall reserve, pocket containment, protected regions, overlapping joint envelopes, connected solids, assembled size, extra material outside the original and interference. It separates intended gaps and bores from unexpected missing material. Blocked results stay visible for review and disable the panel's save and export controls. A split request sent through chat stores its input recipe. Check the resulting panel for feasibility before treating it as an approved design.

**Protection.** Mark holes, edges or faces in Design. Under **Keep cuts away from features**, enter additional boxes for critical areas, one per line. For example, `Load path=185 100 0 215 150 8` protects X from 185 to 215, Y from 100 to 150 and Z from 0 to 8. Automatic planes can move around protected intervals. A conflicting locked plane is refused. Recheck saved regions after dimension edits. Remove or revise invalid locks before shrinking a part.

**Practical limits.** The local Manifold kernel cuts closed, consistently oriented triangulated solids using axis-aligned planes. STEP inputs use the display mesh. A cut producing disconnected pieces in one cell is rejected. Automatic proposals are heuristics. They account for bed size, orientation and allowances, then check actual sections against exclusions. A blocked proposal can require manual adjustments. Target count describes grid cells and empty cells can reduce the output count. The planner checks selected insertion conflicts and reports assembly order. It does not simulate every motion or certify that a physical joint will fit. Dense plans can exhaust the interactive geometry budget. An unfinished plan cannot be exported. Arrange saved, checked sections in Export.

## Check a printer and material

Choose a model, open **Prepare**, then expand **Printer & material**. No printer brand or account is required. The initial 220 × 220 × 250 mm rectangular example has 5 mm of free space on each XY edge. Replace it with your actual usable dimensions. If your dimensions already exclude margins, enter zero for the edge margin.

1. Under **Advanced printer settings**, configure reservations and exclusions. For a circular bed, enter the diameter in X and height in Z. Enter excluded rectangles as **X Y width depth**, measured from the top left of the bed frame in mm. Separate rectangles with semicolons. The nozzle is used for wall screening. The gap between pieces is stored for packing.
2. Choose **As designed**, **Flat** or **All six axis orders**. The first locks XYZ. Flat also tests YXZ. The last choice allows an edge to face down. Brim and support reservations add space on both XY sides. A raft consumes Z height.
3. Choose or type a material family, optional grade and any known density, shrink, overhang or bridge limit. Save tested values with the printer preset. DfAM accepts a 3 to 80 mm bridge limit and a 30° to 60° angle from vertical. Check both again when changing material. Change the family before entering properties. Unspecified values remain unknown. A per-piece override such as `S1=PETG; S2=PLA` is separate from the default stock. Use `whole` for the intact part. A different material does not inherit the default grade's properties.
4. Choose **Check whole part** for a preview. **Save changes** stores a revision. Under **Printer presets**, **Save reusable setup** creates a named local copy. **List setups** and **Load settings** copy it into a draft. Saving a project change leaves the reusable setup untouched.

**What the result means.** The check tries orthogonal bounding boxes and translated placements around exclusion zones. For a circular bed every envelope corner must fit. An irregular body or a diagonal placement might fit even when the box fails. The map shows the first passing option or the first rejected orientation. The screen samples inward wall spans and flags downward triangles above the entered overhang angle. The two-nozzle wall warning and the 45° fallback angle are screening assumptions. They do not certify printability. The support reservation is an input, not a generated support toolpath. Material properties are recorded without rescaling geometry. A setup change invalidates prior study keys. No strength result is inferred.

![Separate overhang angle and bridge span in Advanced printer settings](docs/screenshots/Workspace-printer.png)

## Try the camera holder

1. In the Windows app, open **Plugins**, select your private **Xel 3D Studio** plugin, update if offered and start a fresh local chat. This source repository does not grant access to the private plugin.
2. Select Xel with `@` and ask “Create a camera holder for a 64 × 38 × 48 mm camera. Use 4 mm walls, 0.5 mm clearance on each side, a pivot 25 mm above the floor and 6 mm holes.” These are example measurements. The assembled holder spans 73 × 38 × 52 mm. The base and both ears use the same thickness and bore diameter.
3. Ask “Change the camera width to 68 mm in this design.” Choose **File** then **Refresh** in a previously open panel. Change **Depth** to 42 mm by hand, choose **Preview**, then **Save changes**. Preview alone leaves the saved version unchanged.
4. Choose **R1** under **Compare and restore**. Compare the earlier model and dimensions, then choose **Restore as new**. R4 should match R1 while R2 and R3 stay available.
5. Drag to rotate and scroll to zoom. Click a face to select it. For an axis-aligned face, **Edit width**, **Edit depth** or **Edit height** focuses the corresponding overall dimension. Move **Explode** to inspect separate bodies. Choose a section plane and move its slider to see inside. The full STL in **Export** always uses the assembled, unclipped saved design.

Choose **Projects** then **New design** to create a self-centering vise, camera holder, panel or box. A chat request can also supply an ordered polygon for extrusion. Use **File** then **Open design** to return to a saved project. Save drafts before refreshing, switching projects or closing the panel.

## Other design workflows

| Goal | How to do it |
|---|---|
| Record a missing measurement | Expand **Numbered views, photos and sketches**. Capture the model or add a PNG, JPEG or WebP reference. Circle the feature, place numbered pins, describe it and choose **Need width** or another dimension. Save the view. Select its numbered entry and apply the measurement in mm, or give ChatGPT the view number and value. The reference stays attached to the revision. Photos alone do not supply a reliable scale. |
| Turn a sketch into geometry | Draw a simple closed outline in one freehand stroke. Choose **Extrude last stroke** to start a new profile. Set its exact dimensions. Avoid self-intersections. |
| Save a repeatable edit | Under **Reusable commands**, name and save a dimension set. Reapply it to the same design with **Apply and save**. Each operation creates a revision. Commands contain numbers and labels only. |
| Protect features | Open a **Full-size panel**. The default is 600 × 400 × 8 mm with four 8 mm holes, each inset 20 mm. Select **hole-1**, **hole-4**, **edge-left** and **edge-back** under **Avoid cuts**. Save and reopen. Orange marks identify the selected regions. Face protection also records the picked surface or facet. A protected outer edge can block every transverse seam. Use the hole-only protection for the reference grids. |

## Imports and limits

Use **File** then **Import model** in Design. The original source is retained locally. Check units, bounds and holes before printing. Changing the overall dimensions of an import scales its geometry, including any holes. Unequal scaling can turn a circle into an ellipse.

| Input | Current support |
|---|---|
| STEP / STP | A bundled Open CASCADE reader generates display triangles and retains available face groups. The label distinguishes files declaring supported solid entities from surface sources. The source label alone cannot establish watertightness. Resizing operates on the derived geometry. Imported files do not recover their original feature tree or gain parametric STEP editing. Use a generated CAD recipe for editable STEP export. |
| STL / OBJ | Triangle meshes. Unitless coordinates are interpreted as mm. No external materials or textures are loaded. |
| 3MF | Single model XML with core meshes, component instances, units and build transforms. No printer settings, multi-file assemblies or texture reconstruction. |
| DXF / SVG | Extrusion of simple closed outlines. DXF supports straight closed polylines, connected lines and circles. Use plain SVG paths and shapes without linked resources. Verify drawing scale, especially SVG view boxes and unitless drawings. Default extrusion is 4 mm. |

Model files are limited to 8 MiB and 250,000 triangles, with up to 1,024 bodies. The editor expects nonzero dimensions on all three axes for 3D inputs. Reference images up to 16 MiB are rasterized onto the markup canvas. A revision can contain 20 reference views and 50 saved dimension sets. The host can impose smaller transfer limits. Imported meshes are not automatically repaired. Structural testing and physical qualification are outside this run.

## Calibration plates and STEP export

1. Select Xel with `@` and ask “Open a two-hole plate with 8 mm holes, PETG and the right hole as the load surface.” Or choose **Calibration** and use **Layout**, **Load surface** and **Material**. The orange ring identifies the bore wall assigned to the load. The dashed line marks the seam.
2. Enter a project name. After the build finishes, select **Save revision**. Change the hole diameter to **12 mm**, select **Rebuild** and save again. Save before switching projects or closing the panel. Rebuilding alone leaves the change in memory.
3. Close the panel, reopen Xel and choose **Calibration → Open**. Pick the project, select **R1** and **Open revision**. Check the diameter, right-hand assignment and PETG. Choose **Restore as new** to create **R3**. R2 stays available.
4. For STEP export choose **Full plate**, **Left section** or **Right section** and select **Download STEP** followed by **Save As**. Use **Reopen STEP** with the unchanged full plate file for the displayed revision. Section downloads are separate solids.

**Controls.** Drag up for a more edge-on view or down for a view from above. Drag horizontally to turn the plate. The arrow keys follow the same directions when the model has focus. **Top** and **Isometric** reset the view. While building, try **Pause**, **Resume** or **Cancel**. A static image cannot demonstrate these controls.

### Calibration layouts

| Model | Editable dimensions | Saved manufacturing data |
|---|---|---|
| One hole | Diameter from 2 to 40 mm | One section on one plate. The load region is the centered cylindrical wall. |
| Two holes | Shared diameter from 2 to 32 mm, centers at X = −20 and +20 mm | Two 40 × 50 × 6 mm sections joined at X = 0. Each has a separate plate, stable identity, material and print transform. Left and right refer to model coordinates. |

These layouts are controlled examples. The plugin records the material and load location without calculating strength, verifying printer fit or optimizing cuts. Open a design and select Prepare for adjustable printer settings.

## Storage and recovery

- Xel keeps temporary build data under `%LOCALAPPDATA%\Xel 3D Studio\Projects\Designs` in folders named `live-<run>`. A new build removes temporary run folders older than 24 hours. Individual mesh previews are limited to 4 MiB and the combined preview budget is 24 MiB per run. Larger stages can show text only. The original STEP and saved revisions use their existing storage rules.

- A local `last-view` marker records project recency. Opening a design does not create a revision. Xel resumes a saved design, so save edits before closing the panel. Existing projects keep their geometry when the plugin updates.

- Xel stores structural reports in `Designs/studies` and result fields in `Designs/assets` under the project store. Keep both when backing up. A report references the project ID, revision, STEP hash and field hash. An old study can be viewed on its original revision. Only the current revision accepts a new solve.

- Xel stores the versioned engine cache under `%LOCALAPPDATA%\Xel 3D Studio\Engines`. Generated revisions retain the recipe, parameters, checks, trial history and a reference to the checked STEP. The engine cache is separate from project backups.

- On Windows, project data normally lives under `%LOCALAPPDATA%\Xel 3D Studio\Projects`. If that environment variable is unavailable, the program uses the user configuration directory. Project names are labels. Paths use generated IDs, file hashes and revision numbers. Back up the entire Projects folder for protection against disk loss.
- Full-size designs use the `Designs` subfolder. Each revision has a checksummed `model.json` containing dimensions, source references, commands and protection marks. Original models and rasterized views are shared by content hash in `Designs/assets`. Back up both the revision folders and the assets together. Views can contain personal photos.
- Each completed calibration revision has a numbered directory with `manifest.json`, `commit.sha256`, `part.step` and, for the pair, `left.step` and `right.step`. The two section files use the same local shape. The manifest assigns distinct assembly positions, IDs and joint references. Print placement is independent of assembly position.
- Xel writes and flushes files in a staging directory and renames the entire directory to publish. Interrupted staging folders are ignored. If a revision fails validation, opening the latest design falls back to the newest intact revision. An explicit request for a damaged version fails. Restoring creates a new revision and preserves the existing history.
- A draft carries the revision it started from. If a second session saves first, Xel refuses the stale save. Reopen the current revision before applying the intended change. A checksum detects accidental damage. This mechanism does not authenticate files or guarantee survival of a disk failure.
- Each full-size design revision can have a local plate job. The plugin publishes checksummed checkpoints using hard links on the local filesystem. Use a project location supporting hard links, such as a local NTFS volume. Reopening verifies geometry identity and placements. A stale panel cannot replace a newer checkpoint. Keep the entire Designs directory when backing up mixed jobs.

## Product roadmap

**Historical roadmap** · [Run 29 results](docs/Trials.md#run-29-results) · [25 requirements](docs/Trials.md#requirements) · [20 acceptance tests](docs/Trials.md#acceptance-tests)

Xel 3D Studio is one interactive plugin for **ChatGPT Desktop on Windows**. The roadmap covers design, mechanical testing and preparation for fabrication. The editor can split a finished part. It can now arrange those sections across multiple plates.

## Product boundaries

- One embedded workspace with **Design**, **Test**, **Prepare** and **Export** controls. Use the same Windows PC for CAD, analysis, fabrication planning and storage. All user-facing design and review controls stay inside ChatGPT Desktop.
- **Zero mandatory additional AI subscription or API costs.** Use the existing ChatGPT allowance for conversation. No API key, metered AI backend, third-party CAD account, paid solver, hosting subscription or plan upgrade may be required. If the allowance runs out, preserve the project and wait.
- Users enter usable build dimensions and choose printing materials without specifying a manufacturer. Support reusable local setups and project-specific changes.
- Preserve the editable full-size design, including its intended dimensions and mating features. Printing on a smaller machine must never silently shrink it.
- Treat physical fit, printability and structural behavior as separate results. Distinguish failures from missing evidence. Estimates do not certify a printed assembly.

## Integration strategy

| Source | Intended role | Boundary |
|---|---|---|
| [ParCAD 0.0.95](https://github.com/ierehon1905/parcad/releases/tag/v0.0.95) | Local parametric modelling and STEP probing | Integrated CLI and geometry worker. No hosted model. |
| [CadQuery 2.7.0](https://pypi.org/project/cadquery/2.7.0/) | Workplane modelling, STEP validation and geometric gauges | Integrated private Python runtime and pinned wheels. |
| [Open3DBuilds](https://github.com/limin112/Open3DBuilds/tree/1086cc4c4dc6f7a3936d0eb2235c5d1f3f8c191e) | Studio and Canvas, selection, measurements, sketches, sections and replay | Integrated locally. Xel retains project storage, CAD checks, printer settings and plate exports. |
| [scikit-fem 12.0.2](https://pypi.org/project/scikit-fem/12.0.2/) and [SciPy 1.17.0](https://pypi.org/project/scipy/1.17.0/) | Local finite elements, sparse factorization and eigenvalue analysis | Pinned wheels with upstream license files. No system solver installation. |
| [python-fcl 0.7.0.11](https://pypi.org/project/python-fcl/0.7.0.11/) | Sample moving surface intersections using FCL | Pinned Windows wheel with upstream license |
| [Shapely 2.1.2](https://pypi.org/project/shapely/2.1.2/) and [GEOS](https://libgeos.org/) | Test gear flanks, intersect moving sections and measure the iris aperture. | Pinned Windows wheel with upstream license notices. |
| [PrusaSlicer 2.8.1](https://github.com/prusa3d/PrusaSlicer/tree/version_2.8.1) | Verify support volumes, material use, bridges and bearing access on generated plates. | Unmodified local command-line slicer downloaded on first comparison. |
| [CLI-CAD](https://github.com/andrewimm/cli-cad/tree/4189adae221d898b20d20b4332011723e11a311f) | Local load cases, static analysis, refinement and diagnostic plots | Adapt the calculations to run locally without requiring a separate installation. Add a separate buckling study. |
| [Aircad plugin](https://github.com/aircadinc/aircad-plugin/tree/ac721455d457fcd2356e557904989e5336487701) | Draft review, repeatable commands and dimensioned drawings | Reimplement the needed operations locally. Its public connector does not include the hosted CAD engine. |

ParCAD, CadQuery, Shapely, python-fcl, scikit-fem and SciPy are runtime dependencies downloaded on first use with their upstream notices. Open3DBuilds interface components ship with the plugin. CLI-CAD and Aircad remain research references. [OpenAI’s plugin documentation](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt) and the [interactive UI specification](https://developers.openai.com/apps-sdk/build/chatgpt-ui) inform Run 0. [Claude 3D Builds](https://support.claude.com/en/articles/19151300-get-started-with-claude-3d-builds) is the workflow benchmark.

## Designing one part across many plates

A **finished part** defines the shape and function the user needs. A **section** is a printable piece of that part. A **joint** describes how sections align, connect or separate. A **plate** groups compatible pieces for one print job. A finished assembly can contain several parts. Each part can have its own split plan.

| User control | Expected behavior |
|---|---|
| Keep whole | Try allowed orientations. If none fit, identify the limiting dimension or exclusion. Preserve the full-size model and offer alternatives. |
| Split automatically | Evaluate cut locations, orientation, joints and packing together. Compare feasible options by seam location, number of joints, plate count, support needs and material use. Explain tradeoffs. |
| Design in sections | Let the user plan seams even when the object fits on one plate. Support a target number of sections, multi-axis grids, named cut planes, unequal sections and locked regions. |
| Edit interactively | Drag or lock cuts, forbid cuts through selected geometry, switch joint style, choose insertion direction and inspect an exploded preview before committing. |
| Arrange plates | Assign sections automatically or move, rotate and lock them by hand. Keep multiple compatible pieces together when they fit. Permit one section per plate when required. Reprint a piece or a plate independently. |

**Assembly and print positions are independent.** Every section has a permanent identity, a position in the finished part and a separate transform on its assigned plate. Repacking changes only print placement. If print orientation changes, rerun affected orientation-dependent checks. Recutting replaces the affected sections and updates their mating partners, labels, studies and instructions.

**Joint design is part of the fit calculation.** Offer straight bonded seams, alignment pins with sockets, keyed or dovetail joints and fastened joints. Account for clearance, remaining wall thickness, engagement, assembly direction, tool access and cumulative tolerance. Include separate connectors in the parts list and plate plan. Apply labels in instructions by default. Physical markings require space and must not interfere with a functional surface.

**No fixed plate count.** Generate and paginate plates as needed. If local resources run out, report the unfinished work and preserve progress. Never omit pieces or report an incomplete job as printable. If protected features prevent a feasible split, show the conflict and request a design choice.

## Reference project for the complete workflow

Use a **600 × 400 × 8 mm panel** on a **220 × 220 × 250 mm** rectangular build volume with a **5 mm margin on each side**. The usable XY footprint is 210 × 210 mm. Keep all sections flat and disable extra support or brim space for the baseline test.

| Design choice | Expected result |
|---|---|
| Lock a 3 × 2 grid with straight seams and no protrusions | Six 200 × 200 × 8 mm sections, six plates, seven shared seam segments. Match each seam to its two neighbors. |
| Lock a 6 × 2 grid with the same outer dimensions | Twelve 100 × 200 × 8 mm sections. With 5 mm spacing, two fit in 205 × 200 mm on each of six plates. Section count and plate count are independent. |
| Extend a 200 mm section by 12 mm along X, with flat, axis-aligned placement locked | A 212 mm span exceeds the 210 mm limit by 2 mm. Flag the problem and propose a recessed connector, separate key or moved seam. Do not silently change a locked seam. |
| Keep the 3 × 2 grid but switch to a 420 × 420 mm bed with the same margins and spacing | Four original sections fit in a 405 × 405 mm footprint. Pack all six on two plates while preserving section identities, seams and assembled size. |
| Reprint only one damaged section | Recreate its geometry, joint interfaces, material and orientation from its saved revision. Keep the remaining sections unchanged and flag incompatible later revisions. |

These are deterministic acceptance fixtures for the stated constraints. They do not predict the optimum for arbitrary parts. Also test a tall part split along Z, an irregular body with protected holes, a circular bed, multiple materials and a plan requiring more than ten plates.

## Run sequence

The runs proceed in order. Each finishes with one integrated demonstration, a short review and a record of what passed, failed or remains unverified. Keep routine checks focused on changed behavior. Run the broader regression set at the complete multi-plate workflow and release milestones.

| Run | Outcome | Depends on |
|---|---|---|
| 0 | Desktop integration and cost feasibility | Existing account and Windows PC |
| 1 | Persistent projects, revisions and geometry exchange | 0 |
| 2 | Parametric design and direct editing | 1 |
| 3 | Printer setup, materials and single-piece fit | 2 |
| 4 | Part segmentation and joint design | 2, 3 |
| 5 | Embedded interface, multi-plate planning and selective reprints | 3, 4 |
| 6 | ParCAD and CadQuery design, inspection and correction | 2, 4, 5 |
| 7 | Open3DBuilds workspace integration | 5, 6 |
| 8 | Mechanical verification and motion | 6, 7 |
| 9 | Stress, displacement and buckling | 6, 8 |
| 10 | Automatic reinforcement, joint fit, packing and print feedback | 6 through 9 |
| 11 | Print-aware geometry, orientation, support reduction and real slicer verification | 6 through 10 |
| 12 | Planetary drives and ring-operated irises | 6 through 11 |
| 13 | Preserve functional geometry and reuse the active workspace | 6 through 12 |
| 14 | Live progress and geometry in one workspace | 13 |
| 15 | Load-aware connectors and joint controls | 8, 11, 14 |
| 16 | Coupled motion and travel verification | 8, 14, 15 |
| 17 | Dimension search for motion targets and steering | 6, 15, 16 |
| Later | Drawings, packaging and physical qualification | 6 through 17 |

### Run 0. Prove the desktop workflow and cost boundary

Demonstrate one private plugin with a local tool connection, an embedded interactive 3D view and file transfer. Start a computation, report progress, cancel or resume it and show the result in the conversation. Confirm that the installation works under the existing account.

**Exit test.** Change the diameter of a hole in a simple plate, inspect the updated solid and reopen a downloaded STEP file. Require no separate AI key, paid credits or external CAD endpoint. If the embedded workflow cannot be demonstrated, record the blocker before proceeding.

### Run 1. Preserve the design and every printable derivative

Define project storage, stable part and section IDs, joint relationships, material assignments, print transforms, plate manifests and versioned results. Use isolated workers with locked dependencies. Stage changes and publish complete revisions atomically. Keep arbitrary scripts from user files outside the execution path.

**Exit test.** Transfer a part with two similar holes between workers. Verify its dimensions and load region, refuse ambiguous selections, interrupt an update, restore the last valid revision and discard a stale result.

### Run 2. Create and edit the full-size model

Implemented in 0.4.0. [Verification and remaining live checks](#verification).

Accept prompts, photos, sketches, STEP, STL, OBJ, 3MF, DXF and SVG. Distinguish imported solids from meshes. Collect missing dimensions using numbered reference views. Support hand sketches, typed dimensions, face selection, circled comments, reusable commands, section views, exploded inspection and revision comparison.

**Exit test.** Build a camera holder from measurements. Change it in chat and by hand, restore a revision and verify both methods edit the same model. Open the full-size panel and mark holes and edges that cuts must avoid.

### Run 3. Define printer space and material behavior

Implemented in 0.5.0. [Windows checks and limitations](#verification).

Enter usable X, Y and Z dimensions or a circular diameter and height. Include optional margins, excluded regions, nozzle, spacing and print allowances. Save reusable setups. Select a material family, custom grade or per-piece assignment. Make unknown properties explicit. Evaluate orientations, walls, overhangs, support space and height.

**Exit test.** Reject a 1 mm height excess, detect a circular-bed corner violation and show why the panel cannot print whole. Change material without altering bed size or model dimensions. Invalidate outdated material-dependent studies.

### Run 4. Split a finished part and design its joints

Implemented in 0.6.0. [Windows checks and limitations](#verification).

Create both automatic and user-controlled section plans. Preserve the original geometry as the dimensional reference. Protect mating faces, holes, threads, visible faces and load paths. Generate matching interfaces and separate connectors. Check final section geometry after every joint operation. Preview assembly order and any trapped connector.

**Exit test.** Produce both reference grids, then split a tall part along Z. Move one seam around a protected feature, add a keyed interface and detect the overlong connector case. Verify that nominal outer dimensions and critical feature positions survive reassembly. Compare intended gaps and added joint geometry separately from unintended voids or interference.

### Run 5. Redesign the editor, pack, revise and reprint across many plates

Implemented in 0.7.0. [Run 5 checks and limits](#run-5).

Pack actual oriented footprints, including connector projections, supports, brims, separation, keep-out zones and height limits. Respect material and process compatibility. Support locked placements, mixed parts, quantities, independent plate numbering and manual rearrangement. If packing fails, return the affected sections to Run 4’s split planner without changing locked constraints. Produce a provisional plate manifest and per-plate 3MF files.

**Exit test.** Demonstrate both six-plate layouts and the two-plate repack. Interrupt and resume a job with more than ten plates. Verify every required instance occurs exactly once across the production manifest, including loose keys. Reprint a single section without duplicating production quantities. Reopen plates and run the multi-plate regression set.

### Run 6. Generate and correct functional solids

Implemented in 0.8.0. [Run 6 tests and limits](#run-6). Generate parts with both upstream tools, inspect the resulting STEP, correct measured errors and preserve the last passing revision.

### Run 7. Integrate the Open3DBuilds workspace

Implemented in 0.9.0. [Run 7 tests and limits](#run-7). Studio and Replay are embedded in the ChatGPT panel and share Xel projects, checked geometry, revisions and exports.

### Run 8. Verify assembly and motion

Implemented in 0.10.0. The revised acceptance case is a self-centering parallel-jaw vise. A separate hub and pin exercise custom assembly checks. See [Run 8 results and limits](#run-8) for the evidence and the remaining physical tests.

### Run 9. Evaluate strength and buckling

Implemented in 0.12.0 for linear component screening. [Run 9 results and limitations](#run-9) cover the mandatory vise and print-in-place rover, reference cases, print direction and joint assumptions. Connection strength stays inconclusive without verified behavior.

### Run 10. Improve designs and incorporate print feedback

Implemented in 0.13.0. [Run 10 verification](#run-10) covers the self-centering vise, print-in-place toy car, failing ribbed bracket, infeasible constraints, seam repair and print observations. Search is bounded by the mechanism templates or explicitly permitted CAD parameter values. It cannot infer arbitrary reinforcement geometry from a mesh or validate a physical print.

### Run 11. Design for additive manufacturing

Implemented in 0.14.0. [Run 11 verification](#run-11) compares support material and total filament for a self-centering vise, a print-in-place car and a flanged column.

### Run 12. Design and test geared drives and manual apertures

Implemented in 0.15.0. [Run 12 verification](#run-12) covers a two-speed planetary winch, a manual camera iris and two alternative builds. The tests request functions and dimensions. Xel selects a feasible train, sizes the components, checks movement and prepares the print plates.

### Run 13. Preserve functional geometry and reuse the workspace

Version 0.16.0 separates printer limits from design intent, makes reshaping optional and resumes local projects. [Run 13 verification](#run-13) distinguishes Windows plugin testing from the remaining live Desktop check.

### Run 14. Follow a build in one workspace

Version 0.17.0 adds local worker progress, draft meshes, checkpoint controls and a build log. [Run 14 verification](#run-14) records what the Windows tests covered.

### Run 15. Choose connections from motion, space and loads

Version 0.19.0 adds parametric snap retainers, direct bores, replaceable hubs, keyed joints, load estimates, fit coupons and the **Test → Joints** controls. [Windows acceptance results](#run-15) include the six assemblies and the cases Xel rejected.

### Run 16. Solve coupled motion

Version 0.20.0 adds measured planar constraints, nested transforms, collision-limited motion and independent sliders in **Test → Motion**. [Windows acceptance](#run-16) uses Coast 130 and a separate unequal linkage.

### Run 17. Fit geometry to a motion goal

Version 0.21.0 adds common-axis and arbitrary angle targets, CAD dimension search and an interactive linkage view. [Windows acceptance](#run-17) includes both steering versions of Coast 130.

### Run 18. Generate layouts and optimize multiple dimensions

Version 0.22.0 adds planar linkage generation from motion goals, simultaneous CAD dimension fitting and an interactive path comparison. [Windows acceptance](#run-18) covers two generated layouts and Coast 130.

### Run 19. Combine gears, spatial links and slides

Version 0.23.0 adds motion-driven gear trees, inclined sliders and ball-jointed links, plus a searchable project gallery. [Windows acceptance](#run-19) covers three assemblies and 12 local projects.

### Run 20. Combine bevel gears, cams and spatial links

Version 0.24.0 adds motion-driven face cams, shared and independent rocker layouts, diagonal shaft checks and refitting for pin clearance. [Windows acceptance](#run-20) covers four motion goals.

### Run 21. Develop and compare industrial designs

Version 0.25.0 adds local CAD concept rendering, visual comparison, part-level materials, editable forms and rechecking after design edits. [Windows acceptance](#run-21).

### Later. Deliver a reproducible build package

Export the editable project, full assembled STEP for solids, individual section files, numbered 3MF plates, printable STL files, a plate map, dimensioned drawings, hardware and material lists, and illustrated assembly steps. Include sequence, mating IDs, fastener access and orientation. Provide 1:1 paper templates and cut lists for suitable non-printed designs. Review what is included before sharing an editable copy or static review sheets.

**Exit test.** Reopen the assembly and every plate in an independent CAD or slicer check. Trace each printed piece to its joint and assembly position. Verify a replacement package, a scale-marked sheet template and an archive that excludes original photos and deleted components.

### Later. Qualify the complete Windows installation

Package the local dependencies, licenses, notices, backup and recovery process. Verify the embedded controls, cancellation, resumption, revision recovery and cost boundary on a clean Windows installation. Audit worker network access with no paid credentials configured. Record actual memory, time and storage requirements. Keep digital checks distinct from physical results.

**Exit test.** Complete the panel, camera mount, moving mechanism and non-printed template workflows end to end. Physically print a mating coupon and a representative multi-plate assembly, measure fit and verify a replacement piece. Report any unavailable physical evidence as outstanding. Release only against the demonstrated scope.
