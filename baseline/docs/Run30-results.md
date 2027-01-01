# Run 30 evidence

[How to use Xel](../README.md) · [Comparison protocol](Run30-protocol.md) · [Source freeze](https://github.com/ManethonSega/Xel-3D-Studio/commit/6cb3f2a808860d8de073f386dfd24b63aee29237) · [First text inputs](https://github.com/ManethonSega/Xel-3D-Studio/commit/4343ecc2850ec4aee0966184910fb6cf79eae6ec)

## What was automated

ChatGPT interpreted the words and authored the test data. These include the starting forms, axes, allowable changes and functional cuts. For the new text briefs this includes cross-section stations, three pen locations, a passage and a card slot. Xel receives ordinary project inputs. It does not get a hidden target for these three and has no branch for any of the test names. The existing artwork tests reuse hand-authored mechanical fixtures. None of these trials shows that an isolated executable understands unrestricted prose or invents an entire mechanism unaided.

The [local search](../native/intent.py) checks controls and generates eight initial studies, then tries two changes per shortlisted candidate. The same seed makes results repeatable. A new finalist needs a different construction ID and at least 1.5% disagreement across the combined masks from three projections of editable parts. This screen can still admit visually similar designs. The fitter checks up to three finalists with the downstream assembly. The study can report fewer than three. Physical feasibility requires more than a successful CAD operation.

A directed score uses 90% target agreement and 10% reference fit when a reference exists. Unspecified style with images uses the existing reference score. Parameter checks measure the construction inputs. A gauge measures a fitted bounding dimension, and a STEP section provides a separate measurement after export. An unreviewed design is never automatically an aesthetic pass.

## Text briefs

| Request | What was supplied | What was checked |
| --- | --- | --- |
| [Reed](screenshots/Run30-Reed-T-workspace.webp) | A windswept pen rest with a fine waist | 40 mm height, clear access for three 10 mm pens on 18 mm centres, supporting floor, waist control 16 mm |
| [Tide](screenshots/Run30-Tide-T-workspace.webp) | A napkin ring with a generous central wave | 28 mm height, clear 38 mm passage, annular material around it, central section control 35 mm |
| [Cairn](screenshots/Run30-Cairn-T-workspace.webp) | Broad, low shoulders on a pebble-shaped card holder | 24 mm height, clearance for a 42 × 1 mm card to at least 7 mm depth, solid floor, shoulder control 23 mm |

These are three GPT-authored, image-free briefs prepared after the production freeze. All use lofts with different functional cuts, so this is a narrow transfer test. Each produced three fitted candidates. Each selected design met its explicit controls and gauges. The values for the section controls are construction parameters, not full outside widths. Pen stability, napkin grip and card retention still need physical testing.

## A revision prompted by the actual model

| Original ruled sections | Continuous loft after critique |
| --- | --- |
| ![Tide with a sharp projecting ridge](screenshots/Run30-Tide-T-studio.webp) | ![Tide with a smoother middle](screenshots/Run30-Tide-revised.webp) |

The first result met the numerical goal, yet its central wave looked like a projecting ridge. GPT reviewed the rendered geometry and proposed a continuous loft. The [Windows replay](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52964628224/job/163985591547) applied this recorded critique to the matching comparison. It rejected a conflicting height requirement, retained the earlier geometry, rebuilt and exported the smooth revision, then requested a new visual review.

The STEP section check sampled 72 directions at heights 13.9, 14 and 14.1 mm. Median change in slope of the outer boundary fell from **34.75° to 0.51°**. Both solids measure 28 mm high and clear the 38 mm passage. OrcaSlicer reopened both projects. This local measurement supports a smoother waist. It cannot certify mathematical continuity across the complete surface. My assessment of the revised render is that the lower edge still looks a little heavy. I would test it in hand before thinning it.

The Windows control test also repeats a study with renamed forms and reordered controls, changes creative freedom, rejects conflicting locks, checks restart with unavailable HTTP proxies and finds the same concept after restart. A separate Linux test disabled IPv4 and IPv6 socket creation for Xel and its children after provisioning. Two independent processes returned the same concept image SHA-256, `7c98bd5263e497489e6fa21626b48c3015b978c37ac649c9dcc8af9c4b27a386`. This offline proof covers local study replay only. ChatGPT requires its normal connection.

## Five controlled comparisons

The four conditions were A, exact reconstruction, B, a neutral reinterpretation, C, the requested wording and D, the opposite wording. The [test inputs](../tests/intent_check.py) make the shape interpretations inspectable. A had a different search procedure. Compare B with C for the influence of the added directions and C with D for the direction of change. All section values are in mm.

| Component | A | B | C | D | Required C minus D | Actual | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Canopy span | 63.901 | 64.398 | 50.250 | 82.375 | ≤ -1 | -32.125 | Pass |
| Leaf thickness | 3.719 | 3.216 | 2.355 | 5.580 | ≤ -0.3 | -3.224 | Pass |
| Jar shoulder width | 143.304 | 146.545 | 147.473 | 135.709 | ≥ +1 | +11.764 | Pass |
| Grip relief | 3.786 | 3.097 | 4.723 | 0.780 | ≥ +0.5 | +3.943 | Pass |
| Dial rim width | 5.647 | 5.763 | 3.000 | 5.750 | ≤ -0.5 | -2.750 | Pass |

| Intended form | Masked review | Directed model | Observation | Next edit |
| --- | --- | --- | --- | --- |
| [Canopy span](screenshots/Run30-Coast-review.webp) | Left (C) | Left | The rounded canopy on the left has a finer edge and reads lighter. The angular roof on the right looks more protective. The pillars still look heavy. | Taper the pillars into the mounts and review the large roof opening. |
| [Leaf thickness](screenshots/Run30-Lamp-review.webp) | Tie (Tie) | Left | Both leaves look almost identical in these views. The central opening reads clearly, but neither side looks visibly slimmer. | Vary several sections together and compare an edge-on view. Check the absent veins separately. |
| [Jar shoulder width](screenshots/Run30-Iris-review.webp) | Tie (Tie) | Left | Both show similar broad diagonal panels. The shoulder difference is too slight to favour either design. | Try deeper folds that taper into the lip and inspect the lid from above. |
| [Grip relief](screenshots/Run30-Driver-review.webp) | Left (B) | Right | Deep repeated flutes run nearly the full grip on the left. The right reads smoother. Neither has strongly defined flats. | Retain the flutes but ease the sharp step into the collar. |
| [Dial rim width](screenshots/Run30-Clock-review.webp) | Left (C) | Left | The outer rim and smaller ring on the left are finer. The base still feels heavy on both. | Reduce the bulk at the feet and check the upright camera alignment. |

The five original exact reconstruction attempts all retained **Rebuild**. The first-view scores and thresholds were Coast 75.5/93, Lamp 94.0/95, Iris 90.8/95, Driver 87.9/95 and Clock 52.4/90, in percent. Repeating the original reference inputs and measuring the exports again reproduced all five A section values within 0.001 mm. This small pilot does not estimate variability across GPT interpretations.

**Visual evaluation.** GPT compared the final assembled STEP geometry with the same neutral colour, pair-specific shared framing and cameras. Left and right were randomized and the labels hidden. The first preview incorrectly overlaid some individual print-oriented STL parts. It was discarded. The replacement comparison uses both complete STEP assemblies. The reviewer had already seen preliminary alternatives for three products. This is a masked internal review with prior exposure, not independent human validation.

**Why the numbers and the eye can disagree.** The driver control increased radial relief, yet the neutral grip had twelve lobes and the directed grip had five. The finer repetition made the neutral version look more fluted. On the jar, widening the shoulder did little for the folds. A better brief would control depth, spacing, edge sharpness and apparent area separately. The car measurement covers a canopy section only. The lamp measurement covers one leaf section. The clock measurement covers a rim. None demonstrates that all pillars, veins, facets, arches or other cues match the artwork.

## Windows trial ledger

Open a trial name for the real Windows workspace. A, B, C and D account for 20 runs. The other three artwork regressions and three new text jobs bring this table to 26. The nine gallery and three earlier geometry briefs below bring the total to 38 trials across 23 briefs. “Review” is an unresolved visual decision. The controls column indicates whether quantified targets passed. B has no additional directed style goals. Attempts include earlier fitting and refinement where applicable. An n/a sweep means no equivalent sweep evidence in this report.

| Trial | Outcome in Xel | Studies / shortlisted / attempts | Controls | Views (%) | Parts / plates | Pair checks | Sweep poses |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [**Coast-A**](screenshots/Run30-Coast-A-workspace.webp) | Rebuild | 18 / 3 / 6 | n/a | 75.5/59.8 | 24 / 2 | 276 | n/a |
| [**Coast-B**](screenshots/Run30-Coast-B-workspace.webp) | Review | 14 / 3 / 3 | True | 75.7/60.0 | 24 / 2 | 276 | n/a |
| [**Coast-C**](screenshots/Run30-Coast-C-workspace.webp) | Review | 14 / 3 / 3 | True | 75.6/59.8 | 24 / 2 | 276 | n/a |
| [**Coast-D**](screenshots/Run30-Coast-D-workspace.webp) | Review | 14 / 3 / 3 | True | 74.4/60.1 | 24 / 2 | 276 | n/a |
| [**Lamp-A**](screenshots/Run30-Lamp-A-workspace.webp) | Rebuild | 18 / 3 / 6 | n/a | 94.0/53.8 | 2 / 1 | 1 | n/a |
| [**Lamp-B**](screenshots/Run30-Lamp-B-workspace.webp) | Review | 14 / 3 / 3 | True | 93.8/54.0 | 2 / 1 | 1 | n/a |
| [**Lamp-C**](screenshots/Run30-Lamp-C-workspace.webp) | Review | 14 / 3 / 3 | True | 93.8/54.0 | 2 / 1 | 1 | n/a |
| [**Lamp-D**](screenshots/Run30-Lamp-D-workspace.webp) | Review | 12 / 2 / 2 | True | 92.8/53.0 | 2 / 1 | 1 | n/a |
| [**Iris-A**](screenshots/Run30-Iris-A-workspace.webp) | Rebuild | 18 / 3 / 6 | n/a | 90.8/91.2 | 13 / 5 | 78 | n/a |
| [**Iris-B**](screenshots/Run30-Iris-B-workspace.webp) | Review | 12 / 2 / 2 | True | 91.2/90.8 | 13 / 5 | 78 | n/a |
| [**Iris-C**](screenshots/Run30-Iris-C-workspace.webp) | Review | 10 / 1 / 1 | True | 91.3/90.7 | 13 / 5 | 78 | n/a |
| [**Iris-D**](screenshots/Run30-Iris-D-workspace.webp) | Review | 10 / 1 / 1 | True | 89.1/90.6 | 13 / 5 | 78 | n/a |
| [**Driver-A**](screenshots/Run30-Driver-A-workspace.webp) | Rebuild | 18 / 3 / 6 | n/a | 87.9/90.6 | 6 / 1 | 15 | n/a |
| [**Driver-B**](screenshots/Run30-Driver-B-workspace.webp) | Review | 14 / 3 / 3 | True | 86.7/90.0 | 6 / 1 | 15 | n/a |
| [**Driver-C**](screenshots/Run30-Driver-C-workspace.webp) | Review | 14 / 3 / 3 | True | 86.0/90.1 | 6 / 1 | 15 | n/a |
| [**Driver-D**](screenshots/Run30-Driver-D-workspace.webp) | Review | 14 / 3 / 3 | True | 87.8/90.3 | 6 / 1 | 15 | n/a |
| [**Clock-A**](screenshots/Run30-Clock-A-workspace.webp) | Rebuild | 18 / 3 / 6 | n/a | 52.4/30.6 | 9 / 2 | 36 | n/a |
| [**Clock-B**](screenshots/Run30-Clock-B-workspace.webp) | Review | 14 / 3 / 3 | True | 52.4/30.6 | 9 / 2 | 36 | n/a |
| [**Clock-C**](screenshots/Run30-Clock-C-workspace.webp) | Review | 12 / 2 / 2 | True | 49.9/30.7 | 9 / 2 | 36 | n/a |
| [**Clock-D**](screenshots/Run30-Clock-D-workspace.webp) | Review | 14 / 3 / 3 | True | 52.5/30.6 | 9 / 2 | 36 | n/a |
| [Sharpener](screenshots/Run30-Sharpener.webp) | Review | 18 / 3 / 6 | n/a | 96.6/97.7 | 2 / 1 | 1 | n/a |
| [Stand](screenshots/Run30-Stand.webp) | Review | 18 / 3 / 6 | n/a | 89.0/99.5 | 3 / 1 | 3 | 121 |
| [Flower](screenshots/Run30-Flower.webp) | Review | 18 / 3 / 6 | n/a | 86.5/99.5 | 7 / 1 | 21 | 121 |
| [**Reed-T**](screenshots/Run30-Reed-T-workspace.webp) | Review | 14 / 3 / 3 | True | no image | 1 / 1 | 0 | n/a |
| [**Tide-T**](screenshots/Run30-Tide-T-workspace.webp) | Review | 14 / 3 / 3 | True | no image | 1 / 1 | 0 | n/a |
| [**Cairn-T**](screenshots/Run30-Cairn-T-workspace.webp) | Review | 14 / 3 / 3 | True | no image | 1 / 1 | 0 | n/a |

[Per-trial STEP and render hashes](Run30-ledger.csv) · [Section measurement script](../tests/sections30.py)

The 26 assembly reports cover 231 exported component solids and 26 whole-model files. Independent CadQuery reads checked body counts and volumes. The Windows tests also checked the combined 3MF object assignments and watertight oriented meshes. OrcaSlicer 2.5.5 on Linux reopened and re-exported each production project. All 231 named build items stayed on the same 50 plates. The comparison removed translation and checked bidirectional nearest vertex distances below 0.01 mm for each item. It does not assert identical project metadata or global build-plate offsets.

**Engineering scope.** The stand and flower performed 121-position sweeps each. The five artwork fixtures use their existing checks. A pair count is not evidence that every moving part was checked across its full range. Full steering and door travel, the lamp's electrical use, full-mouth lid operation, ratchet torque and clock operation remain unqualified by these artwork trials. Motion checks on other mechanism fixtures cannot qualify these specific revisions. No strength or print guarantee is implied.

## Nine ParCAD comparisons

The mesh comparison uses the lowest projected overlap and the 95th percentile surface distance. The separate STEP comparison predicts a withheld configuration given two other configurations. Mean errors are in mm. There is no 3MF requirement for these geometry-only regressions. [Benchmark source](../tests/gallery_check.py)

| Reference | Solids | Min overlap | P95 in mm | Unchanged mean | Predicted mean | Unresolved |
| --- | --- | --- | --- | --- | --- | --- |
| f1-engine | 1315 | 99.3% | 0.3260 | 0.03879 | 0.01983 | 10 |
| wright-j5 | 328 | 97.4% | 0.5261 | 0.04477 | 0.02792 | 9 |
| lighthouse-lens | 196 | 98.0% | 0.5333 | 0.96312 | 0.18563 | 1 |
| armillary-sphere | 8 | 95.7% | 0.4460 | 0.11423 | 0.10814 | 2 |
| ship-screw | 1 | 98.1% | 0.2449 | 0.15917 | 0.10172 | 0 |
| folding-fan | 26 | 96.4% | 0.1964 | 0.41477 | 0.00178 | 0 |
| camera-iris | 22 | 99.5% | 0.1785 | 0.06838 | 0.00210 | 0 |
| pleated-shade | 1 | 99.0% | 0.2523 | 0.30817 | 0.00636 | 0 |
| pendant-lamp | 3 | 99.3% | 0.4289 | 0.03669 | 0.03011 | 0 |

The F-1 prediction contained 1,315 solids versus 1,320 in the target. It is not an exact reconstruction. Each predicted mean improved over unchanged geometry. There are still 22 unresolved body correspondences in four comparisons. These are geometric comparisons against supplied scripts, without assertions about real mechanical operation. The pleated shade again showed a 14.75% discrepancy from default STEP volume integration. At 0.02 mm tessellation, independently integrated volumes were 252,094 and 252,322 mm³, approximately 0.09% apart. Report the discrepancy when using mass properties.

The earlier [three holdouts](../tests/blind29.py) also ran through [Windows](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52962210237). The jig, rest and carriage count as three known regression briefs. Reopening their predicted and target STEP bodies gave matched bounds to within 0.000001 mm across the five configurations checked. These are familiar inputs now.

## Acceptance checklist

**Implemented** means the workflow exists. **Partial** means the listed evidence falls short of a broader claim. Product acceptance, aesthetic approval and physical tests remain separate.

| ID | Implementation | Evidence and limits |
| --- | --- | --- |
| 01 | Editable brief | ChatGPT records the request, keep list, exploration, exclusions, assumptions and sources. Targets, locks and freedom are editable in the panel. Edit prose and switch modes in chat. |
| 02 | Language to relationships | A phrase binds to a control or stays a review question. See the five paired measurements above. The mapping is supplied by GPT. |
| 03 | Bounded parameters | Named units, finite ranges, origins, linked paths and restricted expressions. The [guard test](../tests/guard30.py) rejects bad units, aliases, out-of-range values and unsupported targets. Cyclic aliases are excluded by accepting numeric values only. |
| 04 | Identity and uncertainty, partial | The user and GPT supply cues, locks and assumptions. Visual tags alone cannot guarantee survival of an unmeasured gap or motif. |
| 05 | Modes | Separate image gates, creative targets, image-free briefs and saved results. Reinterpret never upgrades a failed Replicate result. |
| 06 | Freedom and locks | The same seed gives a 30 mm pinned control under low and high freedom. The shoulder control can reach 42 at high freedom and at most 34.1 at low. |
| 07 | Construction choice | Xel can vary mounted sections and ribs or try other explicitly proposed constructions. The report keeps alternatives and rejection reasons. GPT supplies engineering rationale and export caveats. Full automatic selection across all kernels remains unverified. |
| 08 | Distinct alternatives | Three shortlisted and fitted studies per new text brief. Low freedom returns one method. A mask threshold is a geometric filter, not an originality assessment. |
| 09 | Function, partial | Real assembly checks, fit gauges and plate checks run on the supplied data. Checks absent from the model remain unverified. Static contact checks cannot establish steering, force transmission or long-term durability. |
| 10 | Surface quality, partial | The Tide comparison checks the section transition and bore. It does not certify tangent continuity, curvature or minimum wall thickness everywhere on every product. |
| 11 | Visual critique | A critique refers to a revision, render, study image and cue checks. The regression replays the critique from this conversation. No model is called from CI. |
| 12 | Phrase status | Each quantified goal shows target, actual control and tolerance. Section tests are separate. Unscored subjective cues await review. There is no inferred confidence percentage. |
| 13 | Revise and compare | Tide switches the construction, checks the same opening, and requests a fresh review after the change. |
| 14 | Preserve and recover | An incompatible height lock fails without a new saved revision. Earlier reviews remain accessible. Pin the controls and repeat every required fit test when changing the construction. |
| 15 | Local style memory | A new profile starts disabled. The Windows test saves a note, reopens it and resets it. A current instruction takes priority in the ChatGPT workflow. No automatic taste learning. |

## Reproduce the checks

Use the [Windows build](../.github/workflows/run0.yml), [experimental matrix](../.github/workflows/intent.yml), [new briefs](../.github/workflows/unseen.yml) and [revision tests](../.github/workflows/guards.yml). Use an isolated test profile. Keep the downloaded trial ZIPs named by product and condition, for example `Coast-C.zip`. Run `python tests/sections30.py Coast-C.zip Coast-D.zip` with CadQuery and NumPy to measure the exported sections.

The original 0.35.0 test harness referenced a shadowed Python import after creating the manufacturing output. The [test correction](https://github.com/ManethonSega/Xel-3D-Studio/commit/e24ff5cc53e8e8301611156c54fcb2c9e71293c1) left the production code unchanged. The corrected run repeats the affected jobs. Do not count those reruns as new products.
