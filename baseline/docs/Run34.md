# Run 34 · Explore a product

[Home](../README.md) · [Test cases](../tests/run34_cases.json) · [Visual critiques](../tests/run34_reviews.json) · [Windows and Linux results](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53151041732)

Start with what the part needs to fit. Xel searches arrangements, connects the contact areas and builds three one-piece alternatives. Compare the actual geometry in perspective and plan. Select a concept to refine, export or save as a new STEP project.

![The standalone editor comparing three ink stations](screenshots/run34/Explore.png)

## Try the ink station

In a local ChatGPT Desktop thread with Xel selected, try this request.

> I need a mixing station for one 34 mm ink pot and two 9 mm pipettes. Seat the pot 10 mm deep and the pipettes 18 mm deep. Use 0.35 mm clearance per side. Compare three layouts, inspect the connections and revise one without moving its sockets.

In standalone mode, open **Projects → Explore a product**. Enter these two lines.

```text
hold 1 ink pot 34 mm 10 mm deep
hold 2 pipettes 9 mm 18 mm deep
```

1. Choose **Generate three concepts**. First use may install the engines. The initial selection uses the least solid volume. Compare the dimensions below each image because each view is scaled to its panel.
2. Select a concept. Choose a change, describe the issue visible in the preview and click **Refine selection**. The selected operation drives the geometry. The text records the design reason. A single revised concept is numbered 1. **Previous study** retrieves its parent.
3. Save the **Study ID** to return on this computer using **Reopen**. This ID refers to a local record. **Download STEP, STL and 3MF** exports a ZIP with the checked solid, print mesh, plate and checks. **Save as new design** imports the selected STEP into a new project and leaves existing projects alone.

## Supported requirements

Use one line per group. Start with a verb, the number of items and a short alphabetic item name. Give a diameter or a rectangular width x depth, then the engagement length. Add `on 30 mm centers` to constrain an equally spaced horizontal row. The count across all groups must be 2 to 12.

| Example | What gets built |
| --- | --- |
| `hold 2 tools 16 mm 12 mm deep` | Blind sockets above a 3.2 mm floor |
| `drain 2 tools 18 mm 15 mm deep` | Sockets with bottom outlets that need free space below |
| `pass 4 ribbons 9 x 3 mm 6 mm through on 19 mm centers` | Through guides with specified total height and pitch |
| `locate 2 bores 8 mm 10 mm high` | Upright pins sized to fit the mating holes |

The allowance is 0.35 mm per side. A nominal 8 mm bore gets a 7.3 mm locating pin. An 8 mm rod gets an 8.7 mm opening. Socket rims are 2.4 mm thick. Item sizes range from 3 to 140 mm, with a 9 mm minimum for drainage. Engagement ranges from 4 to 90 mm. Bed size defaults to 220 × 220 × 250 mm with a 5 mm border. A printer, filament or process may require another fit. Print a coupon before relying on it.

**Scope.** The new search covers rigid, top-access products. ChatGPT translates the purpose into confirmed fit requirements. The standalone parser understands the explicit syntax above. It cannot infer body clearances outside the supplied interfaces, a suspension point from an unknown load, or a mechanism from an arbitrary sentence. Use the existing [assembly](Guide.md#assemblies-and-motion) and [surface](Guide.md#shape-and-reference-review) workflows for moving or sculpted designs.

## What was tested

[Windows](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53151041732/job/164590045680) and [Ubuntu 24.04](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53151041732/job/164590046026) each passed **10 of 10 briefs**, including 30 initial and 10 revised designs, browser download, project creation and restart. These runs built locally on each OS. The [release workflow](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53151887426) checks both target binaries from one build against the same SHA-256 manifest.

The [generator commit](https://github.com/ManethonSega/Xel-3D-Studio/commit/3ded6570bc977ba3f06caeb0bfe132eaf9a0ef84) precedes the [ten test briefs](https://github.com/ManethonSega/Xel-3D-Studio/commit/8a970424530f048c18dce5611eb31f636c1d0113). These are developer-selected cases within one design family. Each records an ordinary request and its functional translation. Only the latter reaches the generator. No product template, solution sketch, supplied body, contact coordinates or saved project is an input. Nominal mating dimensions and required pitch are inputs.

- **Generation.** The solver samples 90 layouts per brief, moves overlapping contact groups apart, connects the contact islands, varies brace widths and outline blending, and compares feasible footprints. Three different feasible results are required. The search can reject a brief without creating a project.
- **Inspection.** Xel reimports the STEP, checks for a single valid solid, compares volume and checks insertion sweeps, rim heights, floors, openings and the unloaded center of mass against the base. It checks mesh orientation and manifold edges, packs the plate and slices with PrusaSlicer 2.8.1 using a 0.4 mm nozzle and 0.2 mm layers. These cases require positive extrusion and zero generated support volume.
- **Refinement.** The actual Linux views below were inspected in this development session. The recorded critiques guide one revision per brief. Each locks every mating position and size. Wider braces add material. Smoothing targets outline compactness. Neither metric measures stiffness or beauty. Automated reruns replay those decisions and do not call a model.
- **Independent file checks.** The [acceptance test](../tests/run34.py) uses the packaged server. Separate gauges measure the exported STL with vertical rays around the mating surfaces and compare pitch, height, size, volume and seating or drainage with expected values. A strict lib3mf reader checks orientation and manifold structure. The tests verify artifact hashes, revisions, invalid requests, mismatched previews, browser ZIP download and recovery after restart.

This is software verification. No signed-in ChatGPT Desktop session, outside design jury, physical prints, loaded stability tests or calibrated strength measurements are represented by these results.

## Release verification

All 184 GitHub Actions jobs passed across the implementation and follow-up checks. This includes repeat builds. The operating systems have different legacy coverage. Both ran the entire new product suite.

| Workflow | Passed jobs |
| --- | ---: |
| [Windows plugin and recovery](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53150396131) and [repeat after the interface fix](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53151041643) | 61 + 61 |
| [Desktop and browser](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53150396110) and [repeat](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53151041691) | 2 + 2 |
| [Existing product designs](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53150396055) | 43 |
| [Prediction](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53150396043), [geometry](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53150396046) and [design guards](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53150396189) | 6 + 3 + 1 |
| [Run 34 native builds](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53151041732) and [shared release build with both OS tests](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53151887426) | 2 + 3 |

The standalone downloads were built on their respective platforms. The private 0.39.0 package uses one Linux cross-build. The [Windows runner](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53151887426/job/164594330333) and [Linux runner](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53151887426/job/164594330413) verified both hashes and ran the suite on their native executable.

| Private release binary | SHA-256 |
| --- | --- |
| `xel.exe` | `17cd9cf6ca99287257b3dc62999c5693bfdd014531d6f6ff7ab6f9c69fa1cf5f` |
| `xel` | `9c0719e2437e8e13ee9a8f672ecc145013adceb1fb9c6c00dc02c3502a3d015e` |

After publication, all 31 files retrieved from the private release matched the staged package byte for byte. The retrieved copy passed native loader discovery and all ten product cases on Linux.

## Ten design reviews

Open a row to compare the original three designs with the revision. The volume is solid geometry. Filament length comes from the slicer, which also accounts for walls and infill.

<details>
<summary>1. Bookbinding jig · concept 2 · Less material</summary>

Guide three 4 mm awls through 8 mm at 32 mm spacing and register two 6 mm holes 48 mm apart with 7 mm engagement.

![Three initial bookbinding jig concepts, perspective and plan](screenshots/run34/01.png)

**Visual critique.** The broad plate between the awl row and the two locating pins looks excessive. Reduce the central web.

![Rebuilt bookbinding jig with unchanged mating interfaces](screenshots/run34/01R.png)

**After review.** Both rows survive the cutout. The reduced section below the left locator needs a flex test before punching.

Solid volume changed from 11.78 to 5.26 mL. The revised slice uses 1.58 m of 1.75 mm filament.

</details>

<details>
<summary>2. Ink mixing station · concept 2 · Wider braces</summary>

Keep a 34 mm ink pot seated 10 mm deep and two 9 mm pipettes seated 18 mm deep.

![Three initial ink mixing station concepts, perspective and plan](screenshots/run34/02.png)

**Visual critique.** The two slender necks linking the pipette sleeves to the large pot look fragile. Widen them.

![Rebuilt ink mixing station with unchanged mating interfaces](screenshots/run34/02R.png)

**After review.** The sleeves remain easy to see. The wider necks leave more material around the pipettes. Check tipping with a full pot.

Solid volume changed from 12.08 to 13.51 mL. The revised slice uses 4.21 m of 1.75 mm filament.

</details>

<details>
<summary>3. Suspended rinse rack · concept 3 · Wider braces</summary>

Drain three 15 mm brush handles from 14 mm sockets while two 5 mm suspension cords pass through 7 mm.

![Three initial suspended rinse rack concepts, perspective and plan](screenshots/run34/03.png)

**Visual critique.** The long arm to the right cord narrows sharply near the last sleeve. Widen that connection.

![Rebuilt suspended rinse rack with unchanged mating interfaces](screenshots/run34/03R.png)

**After review.** The outer connection is broader. The two cord holes are still off center. Balance the rack under load and leave clearance below the drains.

Solid volume changed from 12.27 to 18.55 mL. The revised slice uses 5.41 m of 1.75 mm filament.

</details>

<details>
<summary>4. Weaving reed · concept 2 · Less material</summary>

Guide four 9 x 3 mm ribbons at 19 mm pitch through 6 mm and guide a 7 mm cord through 10 mm.

![Three initial weaving reed concepts, perspective and plan](screenshots/run34/04.png)

**Visual critique.** The triangular sheet behind the four ribbon passages is large compared with the circular cord eye. Trim it.

![Rebuilt weaving reed with unchanged mating interfaces](screenshots/run34/04R.png)

**After review.** The cord eye sits apart from the ribbon row. Check for rubbing at the slot edges with the actual ribbon.

Solid volume changed from 8.73 to 4.27 mL. The revised slice uses 1.52 m of 1.75 mm filament.

</details>

<details>
<summary>5. Gasket alignment tool · concept 1 · Smoother outline</summary>

Register two 8 mm bores 52 mm apart with 10 mm engagement and one 12 x 6 mm keyway with 5 mm engagement.

![Three initial gasket alignment tool concepts, perspective and plan](screenshots/run34/05.png)

**Visual critique.** Ease the two waists between the center key and the round pin ends without changing the bore spacing.

![Rebuilt gasket alignment tool with unchanged mating interfaces](screenshots/run34/05R.png)

**After review.** The shallow waist reads as a continuous strip. The compactness score improved from 0.41 to 0.46. Measure actual pin fit on a coupon.

Solid volume changed from 3.62 to 3.81 mL. The revised slice uses 1.17 m of 1.75 mm filament.

</details>

<details>
<summary>6. Mosaic sample display · concept 2 · Less material</summary>

Display three 24 x 5 mm tile edges seated 8 mm deep and a 32 x 3 mm label seated 5 mm deep.

![Three initial mosaic sample display concepts, perspective and plan](screenshots/run34/06.png)

**Visual critique.** There is unused flat material behind the label. Retain the staggered tile arrangement with less webbing.

![Rebuilt mosaic sample display with unchanged mating interfaces](screenshots/run34/06R.png)

**After review.** The staggered layout is preserved. The left arm is less rigid in appearance. Check visibility and tipping with the sample tiles in place.

Solid volume changed from 18.43 to 12.37 mL. The revised slice uses 3.90 m of 1.75 mm filament.

</details>

<details>
<summary>7. Hose sizing gauge · concept 2 · Wider braces</summary>

Pass 10, 14, 18 and 22 mm hoses through separate 5 mm gauges with the standard running allowance.

![Three initial hose sizing gauge concepts, perspective and plan](screenshots/run34/07.png)

**Visual critique.** The graduated sequence reads clearly but the links between the narrow gauges are very thin. Widen them.

![Rebuilt hose sizing gauge with unchanged mating interfaces](screenshots/run34/07R.png)

**After review.** The bores increase in order along the strip. This checks nominal fit with clearance. It is unsuitable as a calibrated metrology gauge.

Solid volume changed from 4.09 to 5.12 mL. The revised slice uses 1.71 m of 1.75 mm filament.

</details>

<details>
<summary>8. Drying dock for stamps · concept 1 · Wider braces</summary>

Drain two 22 x 16 mm stamp bodies in 9 mm recesses and park a 13 mm stylus in a 16 mm blind seat.

![Three initial drying dock for stamps concepts, perspective and plan](screenshots/run34/08.png)

**Visual critique.** The stylus socket is barely joined to the rectangular stamp seats. Grow the web toward that end.

![Rebuilt drying dock for stamps with unchanged mating interfaces](screenshots/run34/08R.png)

**After review.** The new outline unifies the two rectangular seats and the stylus socket. Keep both outlets open underneath.

Solid volume changed from 11.25 to 16.03 mL. The revised slice uses 4.73 m of 1.75 mm filament.

</details>

<details>
<summary>9. Coil winding form · concept 2 · Less material</summary>

Wrap thread around three pins fitting 10 mm bores on 29 mm centers with 14 mm engagement and feed two 3 mm tails through 6 mm.

![Three initial coil winding form concepts, perspective and plan](screenshots/run34/09.png)

**Visual critique.** The triangular panel between the three pegs and two thread holes dominates the silhouette. Remove excess area.

![Rebuilt coil winding form with unchanged mating interfaces](screenshots/run34/09R.png)

**After review.** The solid triangle becomes a T with two thread guides. Test the pins at the intended thread tension.

Solid volume changed from 15.01 to 7.94 mL. The revised slice uses 2.55 m of 1.75 mm filament.

</details>

<details>
<summary>10. Optics bench fixture · concept 3 · Wider braces</summary>

Locate two 7 mm mounting holes 42 mm apart at 6 mm height, seat a 38 x 6 mm filter 9 mm deep and guide an 8 mm probe through 12 mm.

![Three initial optics bench fixture concepts, perspective and plan](screenshots/run34/10.png)

**Visual critique.** The long arm between the filter recess and central probe guide is very narrow. Add web width.

![Rebuilt optics bench fixture with unchanged mating interfaces](screenshots/run34/10R.png)

**After review.** The open arms become a broad plate. The central guide has more backing, at a substantial material cost. Check sight lines and instrument alignment separately.

Solid volume changed from 8.30 to 14.75 mL. The revised slice uses 3.98 m of 1.75 mm filament.

</details>

## Developer interface

The existing `assembly` tool accepts four additional actions after `cad_setup`. For any pending operation, call `status` with its `job` until it completes. Check `passed` before using a result.

| Action | Input |
| --- | --- |
| `explore` | Functional `brief`, optionally `bed` as three numbers in mm |
| `recall` | The local `proposal` ID |
| `refine` | Parent `proposal`, `image` equal to its `concept` hash, zero-based `pick`, `critique` and `change` set to `lighter`, `softer` or `stronger` |
| `adopt` | Matching `proposal`, `image`, zero-based `pick` and optional `title` |

For each candidate, retrieve the ordered `archive` chunks through `design_asset` and verify their concatenated SHA-256 against `archiveHash`. The concept image shows the actual tessellated geometry. A study remains separate from the project history until adoption.

To reproduce, [build the package](Tools.md#build-from-source), use the [workflow dependencies](../.github/workflows/run34.yml) and run `python -u tests/run34.py`. The workflow keeps the render pairs and measurements for each operating system in its Actions artifacts.
