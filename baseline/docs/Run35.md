# Run 35 · Invent from a goal

[Home](../README.md) · [Solver](../native/invent.py) · [Acceptance tests](../tests/run35.py) · [Windows and Linux results](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53170525939)

Give Xel a measurable effect. It chooses the geometry, searches for feasible candidates, checks the exports, ranks the survivors and saves its first choice in Projects. No template, pivot locations, CAD file or intermediate choice is required. Each successful study keeps one to three alternatives including the winner.

## Try a flexible grip

In a local ChatGPT Desktop thread with Xel selected, try this request.

> I want two spring pads to grip opposite faces of a 32 mm book. Aim for 4 N per side. Choose the shape and save the best candidate. Tell me the assumed stiffness and how to check the force on a prototype.

In the standalone browser, open **Projects → Explore a product → Invent from a goal**. Enter the following line and select **Invent and save**.

```text
Grip a book 32 mm thick with 4 N per side
```

![Generated gripping designs and the load control in the editor](screenshots/run35/Editor-grip.png)

1. Read the assumptions in the diagram. Drag the load slider from rest to full load to see how far the spring pads open. The drawing shows predicted centerlines. The STEP is the unloaded shape.
2. Select another concept to inspect it. **Open saved design** opens the winner. **Save as new design** keeps a different option as its own project. Neither choice replaces the first design.
3. Save the **Study ID** to return to the comparison. Paste it into **Explore a product** and select **Reopen**. The project alone contains the STEP, while the study retains the simulation and exports.
4. Choose **Download STEP, STL and 3MF**. The ZIP includes the assembled STEP, one STL per part, arranged 3MF plates, `Checks.json` and `Instructions.txt`. Slice for your own material and printer before printing.
5. For a different target, edit the goal and run again. For sockets, guides and pins with locked interfaces, use [Explore fittings](Run34.md).

## Supported goals

ChatGPT can translate a conversational request into the single goal used by the local engine. The standalone input uses the forms below. Item names are labels. A “gate” names the moving point, it does not add a gate panel, a guide or a load requirement. Keep additional requirements visible when discussing more complex products.

| Goal | Example input | What Xel chooses and checks |
| --- | --- | --- |
| Planar travel | `Move a shuttle 23 mm right in 38 degrees within 2 mm` | Selects pivots, a linkage graph, bar lengths, stack and base. Checks the path, assembly sequence and sampled mesh clearance. [Diagram](screenshots/run35/Editor-motion.png) |
| Spring travel | `Flex a key 1.8 mm under 1.4 N using 2150 MPa` | Searches spans and curved branches, then changes beam thickness to reach the displacement. [Diagram](screenshots/run35/Editor-elastic.png) |
| Opposed pads | `Clamp a tile 12 mm with 1.5 N per side using 1400 MPa` | Calculates the free gap, optimizes a spring for each side and joins both at the mounting end. [Diagram](screenshots/run35/Editor-grip.png) |
| Open cavity | `Store 440 mL with a 72 mm opening below 130 mm` | Varies the radial profile, corrects the volume, checks wall slope and measures the cavity in the reopened STEP. [Diagram](screenshots/run35/Editor-capacity.png) |

### Limits and assumptions

- **Travel** accepts 8 to 50 mm. Direction defaults to right. Left, up and down lie in the same XY plane. Input sweep is 12 to 80 whole degrees. When omitted it is 1.4 times the numeric travel, rounded and clamped to 20 through 48 degrees. Maximum permitted point error ranges from 0.05 mm to the lesser of 5 mm and 15% of travel. The default is the lesser of 2 mm and 8%. A point follows an approximate straight path. There is no payload, torque or fixed output orientation guarantee.
- **Spring travel** accepts 0.5 to 10 mm and 0.2 to 20 N. The left block is fixed. Load is applied in positive Y at the center of the right pad. **Grip** accepts parallel stock 6 to 80 mm thick and 0.2 to 15 N per side. The predicted force assumes symmetrical contact at both pad centers.
- **Material** defaults to an elastic modulus of 1800 MPa. Supply 400 to 6000 MPa using a measured value for the print orientation where possible. The linear beam model screens for strain up to 1.2%. This is a search criterion. Layer adhesion, local stress concentrations, creep, fatigue and actual contact pressure need prototype testing. Never infer a load rating from these results.
- **Capacity** accepts 20 to 2500 mL, opening diameters of 12 to 165 mm and maximum heights of 24 to 350 mm. Omitting the opening lets Xel estimate it from volume. The default height limit is 200 mm. Bed dimensions may reduce these limits. Capacity is measured to the rim of a rotationally symmetric open body. Check headroom, leaks and stability separately.
- **Search** has a finite budget. A valid input can still fail to yield a printable design. No successful study or project is reported for an unsolved goal. A result only covers the stated effect. Use the other [assembly, sculpting and analysis workflows](Guide.md) for combined tasks and verify the assembled product separately.

## Ten new trials

Each link opens the three CAD designs from the Ubuntu run. The two systems chose the same winner for every brief. Values below describe the selected design. Filament is the slicer estimate across its plates. The score balances the functional objective with material use, so the winner need not have the smallest error.

| Goal | Choice | Checked result | Filament |
| --- | ---: | --- | ---: |
| [Move a shuttle 23 mm right in 38 degrees within 2 mm](screenshots/run35/01.png) | 1 | 5 bars, 0.534 mm peak error across 153 poses | 6.52 m |
| [Move an indicator 16 mm up in 30 degrees within 2 mm](screenshots/run35/02.png) | 2 | 3 bars, 0.982 mm peak error across 121 poses | 2.71 m |
| [Shift a gate 30 mm left in 42 degrees within 2 mm](screenshots/run35/03.png) | 3 | 3 bars, 1.398 mm peak error across 169 poses | 3.70 m |
| [Flex a key 1.8 mm under 1.4 N using 2150 MPa](screenshots/run35/04.png) | 1 | 1.798 mm predicted travel, 0.26% peak strain | 1.03 m |
| [Bend a feeler 4.5 mm under 3.2 N](screenshots/run35/05.png) | 1 | 4.503 mm predicted travel, 0.74% peak strain | 0.86 m |
| [Grip a book 32 mm thick with 4 N per side](screenshots/run35/06.png) | 1 | 28.48 mm free gap, 4.002 N predicted per pad | 2.65 m |
| [Clamp a tile 12 mm with 1.5 N per side using 1400 MPa](screenshots/run35/07.png) | 1 | 10.68 mm free gap, 1.502 N predicted per pad | 1.35 m |
| [Contain 85 mL with a 32 mm mouth under 95 mm](screenshots/run35/08.png) | 1 | 85.00 mL to rim, 50.38 mm high | 9.15 m |
| [Store 440 mL with a 72 mm opening below 130 mm](screenshots/run35/09.png) | 1 | 440.00 mL to rim, 76.67 mm high | 24.62 m |
| [Hold 960 mL with a 94 mm mouth under 180 mm](screenshots/run35/10.png) | 1 | 960.00 mL to rim, 84.32 mm high | 41.93 m |

Editor screenshots come from the Windows run for motion and grip, and the Linux run for spring travel and capacity. Study IDs shown in screenshots only work in the profile that created them.

## How the tests work

The [production change](https://github.com/ManethonSega/Xel-3D-Studio/commit/cd487f45b5b04adc27f7204439c810db2c7ec47e) preceded the [test inputs](https://github.com/ManethonSega/Xel-3D-Studio/commit/00c0af07588e1ac0e60eb852805e3f9eb531df4d). The native server receives only the goal text. There are no product fixtures in the solver. These tests exercise the supported goal language. They do not assess unrestricted language understanding or patent novelty.

- Motion tests recompute the peak error over all quarter-degree poses, fix the anchor coordinates and check bar lengths. The interactive preview shows up to 25 poses. The ZIP preserves the full set.
- Spring tests calculate displacement again using the unit-load method, independently of the solver's stiffness matrix. Both calculations assume ideal linear beams. Grip tests also probe the open gap on the exported mesh.
- Capacity tests integrate the inner rings from the STL and compare the rim diameter and height with the brief.
- Every candidate goes through STEP reimport and printer checks with a 0.4 mm nozzle and 0.2 mm layers. The tests verify archive hashes, compare mesh and solid volumes, and inspect 3MF part counts and mesh orientation using lib3mf. The browser test creates another design, reopens studies, exercises all four diagrams, downloads a ZIP and opens the stored STEP.
- Negative cases cover an extra durability constraint, an invalid tolerance, an infeasible volume and an injected product kind. The test checks that none creates a project.

## Release verification

[The Windows and Ubuntu jobs](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53170525939) each passed 10 functional briefs with 30 verified designs, followed by project recovery and browser tests. Both used the same pair of release binaries. [The previous fitting trials](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53168125161) and [desktop loader and browser checks](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53168125147) also passed on both systems.

The initial capacity test mistook the center of the mesh bounding box for the axis of rotation. A second issue included elevations that appeared only on the outer wall. The test now [fits the base circle](https://github.com/ManethonSega/Xel-3D-Studio/commit/60f9c5245f5b2e5b4372195368c7ce75a756b3f2) and [selects inward-facing triangles](https://github.com/ManethonSega/Xel-3D-Studio/commit/295c167dc594d8bac549ba8a53df56b6260b939b). The model files, requested goals and tolerances stayed unchanged.

| Version 0.40.0 | SHA-256 |
| --- | --- |
| Windows x64 | `842c00f5d5b36087a6145cf7d1afd01bc3af58137bd47b2b6f66d81a4ed4c61e` |
| Linux x86-64 | `4c3378e1cfb4f82b8d929f28ee9fee240d9d29fd8d10322f2a07527bc27e6714` |

These are automated software checks. Signed-in ChatGPT Desktop sessions, physical prints and long-term performance remain unverified.

To rerun the tests use the [workflow](../.github/workflows/run35.yml) for the exact dependencies. After building and packaging, run `python -u tests/run35.py` from the repository root. Allow network access for the first engine setup. On Linux set `XEL_TEST_CHROMIUM` to the browser executable. Results and images go to `build/Run35/`.
