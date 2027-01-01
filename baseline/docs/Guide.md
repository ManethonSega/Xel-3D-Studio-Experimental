# Xel 3D Studio | Illustrated guide

[Overview](../README.md) · [Build and tools](Tools.md) · [Editing walkthrough](Run31.md) · [Test evidence](Run31-results.md)

[Projects](#projects-and-setup) · [Parts](#parts-and-imports) · [Shape](#shape-and-reference-review) · [Motion](#assemblies-and-motion) · [Loads](#loads-and-improvements) · [Printing](#print-preparation) · [Export](#files-and-reprints)

Use [ChatGPT Desktop](Run33.md) on Windows or Linux, or open [standalone or ChatGPT web](Run32.md). In ChatGPT, describe the design intent and constraints. Use the workspace to inspect, measure, save and export. Examples below use millimetres. Screenshots come from Windows test workspaces across several versions. Older controls may appear in a different place.

## Projects and setup

| [Browse projects](screenshots/Workspace-gallery.png) | [Check local engines](screenshots/Run29-engines.png) |
| :---: | :---: |
| ![Local project cards and search](screenshots/Workspace-gallery.png) | ![Engine status dialog](screenshots/Run29-engines.png) |

1. Launch Xel and leave the host running. Open **Projects** to start a new design, import a file, search by name or ID, sort by name or recency, or resume a design on this PC.
2. Select the engine status or open **About**. Xel checks mesh readers, CAD, vision, analysis, PrusaSlicer, Blender, Quiddity, mesh2cad and SurfaceCraft. For an interrupted installation, restore the connection, close busy jobs and use **Check again** or **Retry repair**. Allow about 899 MB of downloads on a clean Windows installation, plus extraction space. Linux also repairs missing engines automatically. Check [prerequisites and repair](Run33.md#linux-prerequisites) if the check fails.
3. Watch [live build progress](screenshots/Live-chassis.png). Pause, resume or cancel the current run. Large stages may show text only. **Replay** steps through saved construction snapshots, which can include temporary cutting tools.
4. Save useful versions. **Preview** leaves the saved revision untouched. **Refresh** picks up a change made in chat. Under **Compare and restore**, compare dimensions and use **Restore as new** to keep both versions. If another session saved first, reopen its version and reconcile the change.

**Backup.** Close active jobs and copy the entire [project directory for your operating system](Run32.md#storage-and-recovery), including assets, studies and plate checkpoints. References may include photos. The separate `Engines` cache can be provisioned again. If a revision fails validation, opening the latest can fall back to an earlier intact copy. [Storage and recovery details](../CHANGELOG.md#storage-and-recovery)

## Parts and imports

Start from a camera holder, four-hole panel, box or closed profile. For a custom solid, describe the dimensions, where other parts touch it and which areas must stay empty. Ask for a preview before saving.

> Make a 60 × 30 × 6 mm guide plate. Round the four vertical edges to a 2 mm radius. An 8 mm shaft needs 0.2 mm radial clearance. Check the centre bore through the full thickness.

The expected bore is **8.4 mm**. Specify the axis, centre, required wall and span for stepped holes. Xel can check overall dimensions, volume, circular bores, keep-out boxes and required material. It can adjust named parameters within bounds and reopen the STEP for inspection. A nominal bore still needs a printed fit test.

| In the workspace | What you can do |
| --- | --- |
| **Open Studio** | Orbit, zoom, right-drag to pan, select faces, measure two points, show dimensions, isolate bodies, explode an assembly or move a section plane. Display cuts leave the export intact. |
| **Numbered views, photos and sketches** | Capture a view or mark up PNG, JPEG or WebP references. Circle details, pin a missing measurement, then supply the view number and value. Give at least one real dimension for scale. |
| **Pin and pencil tools** | Attach a point note and radius. On generated single solids, add circle, rectangle or polygon sketches on XY, XZ or YZ and rebuild. For a new profile draw one closed stroke and select **Extrude last stroke**. |
| **Reusable commands** | Save a named dimension set and apply it again to the same design. Protect selected faces, panel edges or holes under **Avoid cuts** before splitting. |

### Import a file

Use **Design → File → Import model**. Check size first. Scaling an imported mesh changes its holes, and stretching one axis can turn a circle into an ellipse.

| Input | What survives import | What to check |
| --- | --- | --- |
| STEP / STP | Original file, display triangles and available face groups | **Recognise features** reads the original. Check bore axis, position and depth. A cylinder could also be a shaft. |
| STL / OBJ | Mesh geometry, unitless coordinates interpreted as mm | Check scale and closure. OBJ textures and external materials are omitted. Only eligible STLs support fitting a solid. |
| 3MF | Core meshes, units, instances and build transforms in one model XML | Multi-file assemblies, textures and printer settings do not round-trip. |
| SVG / DXF | Simple closed outlines extruded to a solid | Check units, loops, SVG view box and extrusion depth. DXF supports straight closed polylines, connected lines and circles. |

Model imports have an 8 MiB limit, up to 250,000 triangles and 1,024 bodies. The editor needs nonzero 3D extents. A host may impose smaller limits. Import cannot recover the original feature tree.

### Recover a bore from an STL

1. Save a closed single-body STL. Choose **Compare solid fits** and inspect the errors, rejected candidates and face counts.
2. If the fit exposes a verified dimension, try a change within 10% using **Rebuild edited copy**. This is the allowed trial range. Set the manufacturing tolerance separately.
3. Open the recovered STEP as a separate design. Measure the bore again. Preserve the source if recovery fails.

| [Compare fits](screenshots/Run29-fit.png) | [Change 8 to 8.5 mm](screenshots/Run29-edit.png) | [Verify the STEP](screenshots/Run29-features.png) |
| :---: | :---: | :---: |
| ![Candidate solids](screenshots/Run29-fit.png) | ![Changing the sleeve bore](screenshots/Run29-edit.png) | ![Recognised geometry of the rebuilt sleeve](screenshots/Run29-features.png) |

**Calibration.** Request an 80 × 50 × 6 mm plate with one central bore (2 to 40 mm) or two equal bores (2 to 32 mm) at X = ±20 mm. Specify the loaded side for a pair. The mark identifies the chosen wall. Save a revision, export the full plate or either half, and use **Reopen STEP** on the unchanged full plate to check the round trip. [Calibration details](../CHANGELOG.md#calibration-plates-and-step-export)

## Shape and reference review

Choose **Replicate** to follow measured references, **Reinterpret** for a deliberate departure, or **Invent** for a text-only design. For multiple views, provide two to four consistent images, known dimensions, viewing directions and critical features. Explicitly identify guesses. Ask to remember a style preference locally only if you want to reuse it. You can inspect or clear it later.

> Wrap two leaves around a removable 40 × 12 mm LED puck. Preserve the opening between the tips. Compare three shapes after fitting the base and show me the weakest match.

![Three leaf studies with different tip, waist and surface choices](screenshots/Direction-Lamp-choices.png)

| Question | Where to look |
| --- | --- |
| Which idea should I keep? | **Alternatives** highlights the initial choice in green and other finalists in amber. Compare the fitted results. Assembly constraints can change the ranking. [Compare designs](screenshots/Art-Coast-compare.png) |
| Where does it miss the drawing? | Blend views in **Overlay**. **Show differences** marks unmatched detail in purple, including possible lighting effects. **Compare views** uses teal for shared area, orange for missing material and blue for excess. Check landmarks and **Exterior fit** separately. [Example heatmap](screenshots/Fidelity-Lamp-heatmap.png) |
| Can I control the curve? | Ask for lofted sections, a curved centreline, two radii, twist, wall inset or a blended field of spheres. Keep bearing faces and mating cuts precise. [Measured sleeve](screenshots/Direction-Formula-Fit.png) |
| Can I change only the grip? | In **Edit brief**, lock interfaces and link dimensions with bounds and units. Ask for a local profile, cut, addition, replacement or change in section spacing. A closed profile can mix lines, arcs, Béziers and splines. [Editing recipe](Run31.md) |
| Did the change reach the file? | In **Inspect sections**, compare the original outline in orange and edited outline in teal. Gold highlights protected boxes. Check the right-hand section from the reopened assembly STEP for adjacent parts and final cuts. |
| How does the finish look? | Request a **Studio render** of the saved pose. Blender Cycles produces a still. Inspect geometry in the interactive view. [Rendered study](screenshots/Run30-Tide-T-studio.webp) |

![The Index grip viewed from several angles with original, revised and assembled sections](screenshots/Run31-driver-review.webp)

Ask for a critique of the actual result, a specific defect and a predicted improvement. Rebuild and compare the same view. **Review** leaves judgement open. **Rebuild** signals a missed requirement. Replication requires 90/100 plus mandatory checks. Creative review uses 85/100 plus required targets and cues. A high overlap alone can hide a missing opening. [See the measured misses](Run31-results.md#reconstruction-against-the-original-views)

## Assemblies and motion

Start with the fixed component. Name each moving part, its axis and travel, and how it goes into the assembly. For custom mechanisms, use checked solid revisions. Supply placement, rotation, insertion direction and order. Test the assembly before saving a correction.

| [Self-centering vise](screenshots/Joint-vise.png) | [Planetary winch](screenshots/Motion-winch.png) | [Ring-operated iris](screenshots/Motion-iris.png) |
| :---: | :---: | :---: |
| ![Vise with two opposing jaws](screenshots/Joint-vise.png) | ![Planet gears around a central shaft](screenshots/Motion-winch.png) | ![Ring and moving leaves](screenshots/Motion-iris.png) |

| Design | What to specify and inspect |
| --- | --- |
| **Vise** | Set jaw opening and screw lead. Play the motion, check both threads, inspect replaceable pads and follow the assembly order. [Worked example](../CHANGELOG.md#build-and-test-a-self-centering-vise) |
| **Planetary drive** | Choose drum or flange, reduction from 3 to 7, optional 1:1 direct drive and pawl backstop. Check gear engagement, [direct drive](screenshots/Motion-direct.png) and [ratchet](screenshots/Motion-ratchet.png). |
| **Iris** | Choose 6, 8 or 10 leaves and a clear aperture of 26 to 44 mm. Try closed, midway and open positions. Inspect the blades, projected opening and axial gaps. [See the leaves](screenshots/Motion-blades.png) |
| **Vehicles** | Keep the captive axles of the print-in-place car together. For separate wheels use individual sites and check independent rotation. Test steering, doors or a lift where present. [Exploded wheels](screenshots/Joint-exploded.png) · [Coupled lift](screenshots/Coupled-Lift.png) |
| **Custom joints** | Describe rotation, sliding, retention, pull, shear and torque. Compare direct bearings, sleeves, removable split snaps, solid pins and keyed connections where applicable. Check access, wall stock and withdrawal space. Request a fit coupon. |

![Coast vehicle in the Windows assembly workspace with section and inspection views](screenshots/Run31-Coast-workspace.png)

### Design from a motion target

> A handle turns through 90°. The slider should stay still for the first 20°, rise 12 mm by 70° and dwell until 90°. Show the requested and measured travel, then flag any interference.

| Available input | What Xel can try |
| --- | --- |
| A known linkage | Couple hinges, sliders and four-bar loops. Fit one or several bounded dimensions to angle pairs or a common steering centre. Inspect travel stops, singularities and collisions. [Steering](screenshots/Coupled-Coast.png) |
| A planar path | Supply input angles and XY targets, mounting area, envelope and error tolerance. Compare candidate layouts, residual errors and rejected options. [Straight-line guide](screenshots/Invent-Plan.png) |
| One or two straight paths in space | Supply angle and XYZ samples. Inspect a geared transmission with ball links and inclined slides. [Spatial transfer](screenshots/Spatial-Transfer.png) |
| A right-angle drive or timed lift | Request a bevel pair, cam, follower and return. Check dwell, rise and return on the graph. [Cam motion](screenshots/Cam-Dwell.png) · [Return](screenshots/Cam-Return.png) |

Use **Test** to play or scrub motion. A slider changes the preview pose. Verify the saved pose before export. Checks sample motion and insertion paths. They can miss collisions between samples, backlash, friction or weak retention. **Push** and **Drop** use simplified bodies for illustration.

## Loads and improvements

1. Choose a checked solid or assembly component, a vise jaw or the car roof. Specify supports, loaded faces, direction and force in newtons. Supply material properties, layer direction and allowable stresses. Record any assumptions.
2. Run the study and examine stress, deflection, reactions, mesh refinement and the ideal buckling factor. Download the report. Reopen it with the original project, revision and study ID. Use the current revision for a new solve.
3. Under **Automatic reinforcement**, compare stiffness, peak stress, buckling or least added material. Set a minimum improvement, added-volume budget and any deflection limit. For a custom solid, identify a parameter and allowed values. Search compares options. Apply saves a feasible winner.
4. After a test print, record a note, signed deviation in mm and optional PNG against the printed revision. Review the history before changing the next fit.

[Choose a component](screenshots/Structure-component-menu.png) · [Load cases and assumptions](../CHANGELOG.md#run-a-structural-study) · [Reinforcement example](../CHANGELOG.md#improve-a-design-with-xel)

These estimates depend on your material data, supports and mesh. They cannot establish a safe working load, fatigue life or impact resistance.

## Print preparation

### Fit and split

1. In **Prepare → Printer & material**, choose a rectangular bed or a circular diameter, usable height, edge margin and exclusions. Set nozzle, spacing, brim, support reserve and raft. Save a named preset. Select a material family, grade, density, shrinkage, overhang and bridge limits where known. Override individual pieces as needed.
2. Try **As designed**, **Flat** or **All six axis orders**. **Check whole part** evaluates oriented envelopes. A rejected box can still fit diagonally. Inspect thin walls and overhang warnings separately.
3. Protect holes, mating faces and keep-out regions. Choose **Suggest a split**, a grid or manual planes. Lock important cuts. Choose a straight seam, integral key, pin, loose key or bolt. Set engagement, clearance per side, wall reserve and insertion direction.
4. **Check sections**. Inspect isolated pieces, exploded view and reassembly order. Include projecting connectors and loose keys in the fit check. Save the plan, then check it again after changing the parent dimensions.

> Keep a 600 × 400 × 8 mm panel full size. Protect the four 8 mm holes inset 20 mm. Use a 220 × 220 × 250 mm printer with a 5 mm edge margin. Show the largest section including its joint.

That leaves **210 × 210 mm** of XY space before any additional reserves. A 212 mm piece exceeds it by 2 mm. Try a separate key or move the seam. [Printer settings](screenshots/Workspace-printer.png) · [Split walkthrough](../CHANGELOG.md#split-a-full-size-part)

### Reduce supports

| [Trial settings](screenshots/DfAM-defaults.png) | [Trial result](screenshots/DfAM-car.png) |
| :---: | :---: |
| ![Car and print comparison settings](screenshots/DfAM-defaults.png) | ![Car after the support comparison](screenshots/DfAM-car.png) |

For a supported solid, car or vise, request a design-for-additive-manufacturing comparison. Xel runs local PrusaSlicer trials. Compare support volume, filament length, orientation, changed features, bridge spans and access to bearings. Check the original functional holes remain round.

For eligible parts, protect threads, joints and visible surfaces. Edit the neck, spacing and positions of [breakaway fins](screenshots/Match-Clock-fins.png). Inspect the [plate with fins](screenshots/Match-Clock-plate.png) layer by layer. Print a sample with the same material, nozzle and layer height before recording a clean release.

## Files and reprints

Under **Export**, set the quantity, add compatible saved designs and choose **Arrange plates**. Inspect spacing and exclusions. Lock pieces before repacking. Pause and resume a job or reopen its saved revision. Keep captive groups together. A successful arrangement covers placement only.

| Choose | What you get |
| --- | --- |
| **Checked STEP** | A generated solid or assembly in its saved pose, where available. Imported display meshes need a successful solid recovery for this route. |
| **STL** | Full-size geometry or individual pieces. Assembly coordinates can differ from print orientation. |
| **Plate 3MF** | The selected plate in the layout editor. |
| **All plates 3MF** | One multi-plate project. Open it **as a project** in OrcaSlicer and retain the layout, scale and groups. Verify printer and filament assignments before slicing. |
| **All plates ZIP** | The layout editor’s combined `Xel.3mf` and manifest. |
| **Manufacturing ZIP** | Assembly and part files, `Plates/Xel.3mf` and the report, plus applicable instructions, references, comparison sheets and renders. Modeled fins stay in the print project. STEP and individual STLs stay clean. |
| **Reprint** | Only the selected instance. For a replacement from an older revision, use **Open for reprint** and confirm the mating geometry still matches. |

In a browser, choose **Download** or **Download via ChatGPT**, then confirm the file in Downloads. In ChatGPT Desktop on Windows or Linux choose **Save As**. Wait for write and read-back verification before choosing **Open folder**. Retry a cancelled or failed export. Saving the project and writing a file are separate actions. Older archives keep their original layout until rebuilt.

| [Review six plates](screenshots/Export-six.png) | [Choose a file](screenshots/Export-ready.png) | [Verify the write](screenshots/Export-verified.png) |
| :---: | :---: | :---: |
| ![Plate layout and selection](screenshots/Export-six.png) | ![Export ready to save](screenshots/Export-ready.png) | ![Saved and verified confirmation](screenshots/Export-verified.png) |

[Back to overview](../README.md) · [Local tools and file formats](Tools.md) · [Results and limitations](Run31-results.md)
