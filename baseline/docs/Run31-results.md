# Run 31 results | Editable geometry

[Guide](Run31.md) · [56 trial records](Run31-trials.csv) · [Prior baseline](Run30-results.md) · [Implementation](../native/sculpt.py)

**56 of 56 scripted trials passed across 26 briefs. Zero of five original reconstructions cleared the required visual criteria.** The internal review preferred three directly edited versions and tied two. This release adds useful editing controls but leaves product acceptance open.

![Windows inspection of the driver grip](screenshots/Run31-driver-review.webp)

## What the tests establish

The Windows runner built Xel and submitted the supplied briefs to the packaged local server. The resulting STEP files and print projects were downloaded for further inspection. Windows Edge presented the interface in a simulated host. This leaves signed-in ChatGPT Desktop behaviour, a physical print and independent visual approval unverified.

- **Software trials.** 38 regression trials, 15 controlled comparisons and three transfer cases cover 26 briefs. The regression group includes 20 earlier product conditions, three additional artwork jobs, nine gallery benchmarks and six transfer tests. Duplicate reference jobs, rejection tests, builds and retries do not increase the count.
- **Creative claims.** The five existing product fixtures supply working geometry and mechanisms. [GPT-authored edits](../tests/briefs31.json) are separate from the plugin. The [additional briefs](../tests/new31.json) supply construction inputs including sections, cutting profiles and motion constraints. They test reuse of tools. They cannot establish autonomous invention from plain language.
- **Cost.** The plugin calls no additional AI service. Study, modelling and export run locally after engine provisioning. Existing ChatGPT limits still apply. Windows automation replayed decisions, with no paid model calls. The local offline replay used a separate Linux test process that refused IPv4 and IPv6 socket creation. The preview SHA-256 was `b5452f0c343ba578e20bfbb6b91243a6c95eb23cff754c78a4df94766e92e9bc` twice.

## Reconstruction against the original views

Each entry gives the first and second view overlap percentages. A is the original method, R is the direct editing attempt in Replicate mode. The same artwork, view pose and thresholds were used throughout. The original component, region and visual criteria still apply. An edit that helps one view can hurt another.

| Product | A | R | Required | Result | Masked columns |
| --- | ---: | ---: | ---: | --- | --- |
| Coast | 75.5/59.8 | 75.0/60.1 | 93/55 | Rebuild | [A, R](screenshots/Run31-Coast-exact.webp) |
| Lamp | 94.0/53.8 | 93.9/53.7 | 95/55 | Rebuild | [A, R](screenshots/Run31-Lamp-exact.webp) |
| Iris | 90.8/91.2 | 90.7/91.3 | 95/55 | Rebuild | [A, R](screenshots/Run31-Iris-exact.webp) |
| Driver | 87.9/90.6 | 88.2/89.4 | 95/55 | Rebuild | [R, A](screenshots/Run31-Driver-exact.webp) |
| Clock | 52.4/30.6 | 48.3/28.8 | 90/55 | Rebuild | [A, R](screenshots/Run31-Clock-exact.webp) |

## Blind labels and prior exposure

For each product the assembly was selected before the additional angle was rendered. A separate inspection script imported the Windows STEP, coloured all solids equally, shared the framing across alternatives, randomized columns and withheld the column key until inspection. Rows show the two reference directions and an extra oblique view. Selection uses the same world pose for every candidate. A prior look at the reference artwork and other outputs means the internal GPT review is only partially blind.

The creative comparison uses the strongest earlier variant (both previous ties where applicable), scalar-only S and direct geometry G. B, C and D are the original neutral, directed and opposing briefs. The columns on each image are randomized independently. Similarity to the reference, adherence to the phrase and personal preference answer different questions. No subjective 85/100 or 90/100 approval has been assigned to a product awaiting sign-off.

| Product | Masked columns in order | G vs S | G vs previous | Preference and brief |
| --- | --- | --- | --- | --- |
| Coast | [G, C, S](screenshots/Run31-Coast-creative.webp) | Tie | Tie with C | The roof outline changed slightly. The pillars, opening and blocky lower body still dominate. No convincing improvement to the floating canopy. |
| Lamp | [C, S, B, G](screenshots/Run31-Lamp-creative.webp) | Tie | Tie with B and C | The two tips and negative space read almost identically. The taper is real but too subtle at this scale. The illuminated vein detail is still missing. |
| Iris | [S, B, G, C](screenshots/Run31-Iris-creative.webp) | Prefer G | Prefer G to B and C | The larger diagonal facets read more clearly on the oblique view. The shoulder is narrower and the exposed mechanism still interrupts the smooth lip. |
| Driver | [S, G, B](screenshots/Run31-Driver-creative.webp) | Prefer G | Prefer G to B | The repeated flutes are the clearest expression of the grip. The abrupt transition into the collar still needs work. |
| Clock | [G, S, C](screenshots/Run31-Clock-creative.webp) | Prefer G | Prefer G to C | The slimmer feet make the arch feel lighter and keep the rim fine. The central spine still obscures the gears and the side view remains heavy. |

## Measured sections in mm

These are cuts of the component STEP files using the same measurement code as Run 30. A section is local. For example, an edit to the clock feet can preserve the rim measurement. G and S have the same maximum search allowance. The test requested eight preliminary studies per new trial and allowed up to three distinct finalists. Rejected fits count towards nine attempts. Equal opportunity to search does not ensure the same number of valid fits.

| Inspect STEP geometry | A | B | C | D | R | S | G |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Canopy span](screenshots/Run31-Coast-step.webp) | 63.901 | 64.398 | 50.250 | 82.375 | 68.835 | 52.027 | 51.823 |
| [Leaf thickness](screenshots/Run31-Lamp-step.webp) | 3.719 | 3.216 | 2.355 | 5.580 | 3.719 | 2.355 | 2.355 |
| [Shoulder width](screenshots/Run31-Iris-step.webp) | 143.304 | 146.545 | 147.473 | 135.709 | 142.156 | 147.473 | 144.499 |
| [Grip relief](screenshots/Run31-Driver-step.webp) | 3.786 | 3.097 | 4.723 | 0.780 | 3.645 | 4.424 | 5.538 |
| [Rim width](screenshots/Run31-Clock-step.webp) | 5.647 | 5.763 | 3.000 | 5.750 | 5.631 | 3.000 | 3.000 |

### Controlled driver study

Four local Xel previews of the same original grip cross five and twelve flutes with 4.5% and 9% nominal relief. The number changes the rhythm of the highlights. More depth increases their contrast. These previews were made before the final comparison and are excluded from the trial count. The near-circular relief envelope does not prove a comfortable physical grip.

![Same grip and camera with two counts and two relief depths](screenshots/Run31-driver-study.webp)

## What was checked on the fitted products

| Direct edit | Evidence from the Windows result | Checks still needed |
| --- | --- | --- |
| Coast 130 | 24 parts, 1,080 coupled poses, 864 independent wheel roll samples, steering and door limits plus 2,790 insertion pair samples. | Full retention under load and physical removal of the roof. |
| Ember lamp | Two solids and four groups of 72 occlusion rays. The leaf tips were tapered after the first shape failed. | LED insertion, removal, balance, sliced vein detail, heat and light distribution. |
| Prism iris | Six leaves, 121 sampled positions and a nominal 28 mm aperture. | Prove access to the full vessel mouth, the screw-on lid and the unobstructed floor. The mechanism aperture alone is insufficient. |
| Ratchet driver | 97 positions and 1,987 checks. The simulated reverse direction is blocked. | Drive engagement, selector access and torque capacity on a print. |
| Open clock | 1,441 poses and 43,230 checks with a 12 to 1 ratio. | Bearing play, wear, support footprint and actual timekeeping. |

The stand and flower tests sampled 121 positions each. No motion is claimed for a static model. Slicer verification was performed only where the individual fixture requested it. Reopening a 3MF project is a file test.

## Transfer trials

- [Cove](screenshots/Run31-Cove-step.webp). Liner opening and material through the bottom.
- [Swivel](screenshots/Run31-Swivel-step.webp). Moving pointer, stationary dial and 121 positions over 120 degrees.
- [Ripple](screenshots/Run31-Ripple-step.webp). Cable passage and two measured wall crossings. The wall crossings measured 9.506 and 8.604 mm.

The other image-free studies were Reed, Tide and Cairn. The three earlier prediction tests have these results.

- Jig passed 1 variants. The highest 95th percentile of sampled distance was 0.00038 mm.
- Rest passed 1 variants. The highest 95th percentile of sampled distance was 0.01381 mm.
- Carriage passed 3 variants. The highest 95th percentile of sampled distance was 0.00319 mm.

## Gallery checks

The nine Windows benchmarks vary a reference parameter, compare a prediction and test geometric error. These are reconstruction tests with reference inputs. They do not measure invention.

| Gallery case | Solids | Parameter | Minimum overlap | P95 distance (mm) |
| --- | ---: | --- | ---: | ---: |
| armillary-sphere | 8 | TILT | 95.69% | 0.4460 |
| camera-iris | 22 | CLOSED | 99.53% | 0.1785 |
| f1-engine | 1315 | PUMP_X | 99.26% | 0.3260 |
| folding-fan | 26 | OPEN | 96.37% | 0.1964 |
| lighthouse-lens | 196 | SCALE | 98.04% | 0.5333 |
| pendant-lamp | 3 | MOUTH | 99.33% | 0.4289 |
| pleated-shade | 1 | height | 98.98% | 0.2519 |
| ship-screw | 1 | R | 98.14% | 0.2449 |
| wright-j5 | 328 | CRANK_DEGREES | 97.36% | 0.5261 |

## Independent file checks

[Reopen a manufacturing archive](Run31-recheck.py) to repeat the basic STEP, placement, 3MF and hash checks. The independent runs used the same checks and a separate OrcaSlicer export comparison.

For 44 manufacturing archives the verification reopened the assembly STEP and 397 component files with CadQuery and Open CASCADE on Linux. It checked validity, matched solid centroids by minimum total distance and compared volumes. The maximum centre difference was 0.000172 mm. The largest relative volume discrepancy was 0.0004491%. This check cannot prove the identity of every surface.

The same archives supplied 44 all-plate 3MF projects, containing 86 plates. The checks read the 3MF files using lib3mf and re-exported them in Linux OrcaSlicer. Each part remained on the correct plate. The largest symmetric nearest-vertex difference after centring each mesh was 0.0000039 mm. This compares shape, scale and orientation, excluding on-bed translation. No physical prints were made.

## Requirement audit

Each row names the evidence and its limit. A check of the export cannot approve the artistic brief. A recorded input can validate the result of a decision without showing that Xel would make it independently.

| # | Requirement | Available evidence | Remaining gap |
| --- | --- | --- | --- |
| 01 | Read the model | Mounted form map with parent part, ID, bounds, frame, profile, stations, volume and face count. Assembly reports retain joint and clearance information. | No inferred feature tree for arbitrary imports. |
| 02 | Bind design intent | Source, desired effect, target forms, evidence view and uncertainty travel with the transaction. | One rationale per edit group. Hidden surfaces remain assumptions. |
| 03 | Enforce identity and function | Duplicate names, missing targets, stale IDs, changed parent geometry, protected boxes, reserved space and line probes are checked. | Face-level remapping across topology changes and full swept-volume coverage remain incomplete. |
| 04 | Draw profiles | A closed local wire with line, circular arc, Bézier and spline creates a real opening. Crossed and open examples fail. The inspection sheet overlays source and edited sections. | Section overlays show the resulting solid at one plane. |
| 05 | Control surfaces | Curved paths, transported sections, width, tilt and twist plus three sampled STEP section measurements. | No complete station-by-station inversion proof or tolerance check for every rail. |
| 06 | Change construction | Reshape, cut, add or replace mounted geometry. Region checks compare material outside an explicit box. Downstream assembly is rebuilt. | No automatic repair of arbitrary dependent face selections or general patch stitching. |
| 07 | Shape fine detail | Facet, rib, relief, subdivision and loft controls. A controlled grip study separates rib count from depth. | Grazing-light checks and exact curvature certification remain open. |
| 08 | Couple dimensions | A bounded expression graph evaluates units, counts, ratios, dependencies and conflicts before modelling. | Expressions use named inputs. No nonlinear constraint solver. |
| 09 | Reversible edits | A study returns a temporary envelope. Revision checks guard commit. The prior revision remains available. | On an initial study the feature ID and changed-volume region are optional. |
| 10 | Separate pose | Parent corrections check camera and reference identity. Comparisons use the same eye, roll and shared frame. | Recalibration remains a separate baseline. |
| 11 | Diagnose differences | Outline, opening, region and feature checks plus projected owner counts for excess and mismatched edges. | A single angle cannot locate hidden depth. Attribution is provisional. |
| 12 | Distinct alternatives | Candidate filtering compares projected masks of editable geometry. A separate STEP section audit checks the result. | Similar fitted forms can survive. No guarantee of three materially different results. |
| 13 | Inspect assemblies | Xel reopens Assembly.step for four neutral views and a section. Comparison sheets also read the actual STEP. | Mesh sections are estimates. |
| 14 | GPT correction | A saved correction can carry the parent STEP and inspection IDs, the defect, prediction and round. A stale correction is rejected at project update. | The matrix replays supplied input. It did not run three fresh GPT critiques on each product. |
| 15 | Independent evidence | Masked neutral views and individual comparisons. Required controls, reference overlap and judgement remain separate. | Prior exposure and no independent user vote. No final aesthetic approval. |
| 16 | Print quality | CAD validity, sampled wall and opening checks, existing slicing where configured and reopened 3MF projects. | No global wall proof, exhaustive seam, support access or post-slice detail checks across all models. |
| 17 | Verify function | The fitted assembly reruns the fixture's motion and insertion checks. See product evidence. | Coverage differs by fixture. Static fit alone cannot prove use, strength or durability. |
| 18 | Preserve production geometry | Independent STEP solid validity, placement and volume checks. All plates travel in one 3MF with part grouping and centred vertex comparisons after OrcaSlicer export. | Mesh conversion remains approximate. See the table for the exact coverage. |
| 19 | One workspace | Inspect sections, material changes, locks and discrepancies within the existing editor. The existing project history supports rollback. | Edge with a simulated host cannot verify tab behaviour on a signed-in desktop or preservation of every in-progress edit. |
| 20 | No extra inference cost | Existing chat supplies decisions. The local worker replayed a study twice with IPv4 and IPv6 socket creation denied after provisioning. | New GPT decisions need a connected session. This offline experiment ran on Linux. |

## Test history and reproduction

The first production snapshot was [a86be60](https://github.com/ManethonSega/Xel-3D-Studio/commit/a86be60c5ab987437a36ba18fd6c1f8ad65c99a1). The three new briefs were added after that commit. The first swivel input omitted the stationary dial in its comparison envelope. Restoring it allowed a fair check of the full assembly. The first product matrix had 13 dialog-sequencing failures and two invalid lamp studies. The revised test closes the inspection dialog before selecting another. An aggressive lamp ridge caused disconnected solids. The replacement input tapers the existing leaves. No minimum overlap was reduced.

The [final production snapshot](https://github.com/ManethonSega/Xel-3D-Studio/commit/4b7edd58ca4cfd4c708a4c009e949fef2720b5d6) adds dimension expressions, comparison checks and section evidence. New briefs were known by then. Subsequent changes were tests and documentation only. The Windows builds used Go 1.26.4. The trial CSV links to individual jobs.

| Windows workflow | What to inspect |
| --- | --- |
| [Study, revision and offline guards](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52986520658) | Replay, stale IDs, invalid wire, protected region, dimension errors, renaming, reordered forms, changed camera and Tide correction |
| [Five product comparisons and artwork regressions](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52986520541) | 35 controlled jobs plus three counted and five duplicate reference jobs |
| [Windows package and gallery](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52986520599) | Nine comparison cases, packaging, editor, manufacturing, motion, structure and recovery checks |
| [Previous transfer cases](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52986520657) | Jig, Rest, Carriage, Tide, Cairn and Reed |
| [Additional transfers](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52986520668) | Cove, Swivel and Ripple |
| [Additional rejection controls](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52988094441) | Missing evidence and recolouring rejected. Added stop detected at pose 61. Impossible wall probe rejected. No extra trials counted. |

Use the workflow commands from a checkout. For a single comparison on a provisioned Windows test profile run `python native/build.py` and then `python -u tests/view.py --intent Driver G`. The latter requires the Python test packages listed in [the workflow](../.github/workflows/intent.yml). Change the name and condition using the trial ledger. A manufacturing archive includes the envelope, source report, STEP and one multi-plate print project. The G, R and S trials also include Geometry.png. Use [the existing section test](../tests/sections30.py) on the matching archive to check the measured cross-section.
