# E6 | Autonomous visual criticism on Windows

[Results and galleries](../results/E6/summary.md) · [Initial parameters and briefs](designs.py) · [Search](search6.py) · [CAD checks](models6.py) · [Replay](review6.py)

## What the experiment tests

Can Xel detect a visible discrepancy, propose its own edits and reduce the discrepancy in other views while preserving the specified interfaces? E6 also compares unlabelled original and revised renders to see where visual preference diverges from measured fit.

E6 tests a shared experimental controller with six implementations of the pixel comparison. The Xel control uses the frozen mask expressions from [direction.compare](../baseline/native/direction.py), with its actual normalize and rank functions. The other five use scalar Python, NumPy, Go, Rust or Blood for the per-pixel intersection, union and disagreement. [core6.py](core6.py) registers the operation with the E1 generator and uses common regional reductions and ranking. Xel works on Boolean arrays directly. The five adapters include conversion to the E1 numeric interface. Performance here applies to those interfaces. None of the languages independently invents an object or decides what counts as good taste.

## Design tasks

| Family | Editable features | Preserved features |
|---|---|---|
| Clock face | Marker offset in two axes, alternating radius and scale | Outline, thickness, central bore |
| Vent cover | Bank offset in two axes, taper and alternating slot lengths | Outline, thickness, mounting holes, slot widths |
| Hollow vessel | Exterior radii at four heights | Base, opening, height and cylindrical cavity |

Each family has four image briefs and a fifth already matching the target. The two flat families each add two reflection tasks without a reference and one balanced control. That gives 12 reference revisions, four balance revisions and five controls. Deliberate asymmetry in a brief is valid. The fixed, synthetic examples cover three parameterised families. Reference pictures and previews use the same drawing process. The controller receives an image or the balance objective, never the desired parameter values.

1. Draw a 540 square orthographic preview. Crop and normalise it to a 180 square binary mask. Compare it with the brief or its own horizontal reflection.
2. Measure intersection over union and mismatch in each of 16 equal tiles. Round these to five decimals, subtract a quarter of the worst tile mismatch from overlap, then round the score to six decimals. Report where the largest error occurs and whether material is missing, extra or displaced.
3. Try increasing and decreasing each of four parameters. Combine the independently best changes as a ninth proposal. Keep the highest score, retaining the existing design on a tie. Use steps of 7, 5, 3, 2 and 1 parameter units. The tile diagnosis explains the score. The controller tests all four axes each round.
4. Compare with nine uniformly sampled proposals per round and the same acceptance rule. The random seed is 61000 plus the zero-based case index. Both searches have 45 proposal slots plus the start. Repeated settings reuse the score within that search, so the numbers of distinct evaluations can differ. This is one random sequence per case.
5. Check every proposal against geometric bounds. Export initial, selected, random and reference geometries where applicable, sharing files for identical shapes. Reopen STEP, inspect each solid and compare volume against the analytic value. Check the STL volume within 1% of the solid. Also exercise six extremes, mismatched model descriptions and an invalid neck in [guards6.py](guards6.py).
6. Render the reopened geometry with the frozen [Xel rasteriser](../baseline/native/artwork.py) at two oblique angles. Compare all silhouette boundaries, including holes, with the corresponding brief or reflection. Average nearest-edge distance in both directions, then over both 420 square views. Lower is better. The statistic in the report is the change in group means, excluding controls. Distances are image pixels under automatic framing, not physical manufacturing tolerances.

The extra views test whether a change survives CAD export and a change of camera. They still measure the same design objective. The visual preference check is separate. Neither validation covers real-world use, structural loads, airflow, print quality or human aesthetic preference.

## Timing and reproduction

Use the Windows Server 2025 workflows on the experimental repository. The measurement jobs check the frozen baseline and E1 to E5 trees. The archive jobs save the outputs under a fresh run ID and attempt number on main, including diagnostics on failures.

1. Dispatch [search](../.github/workflows/e6-search6.yml) and [boundary checks](../.github/workflows/e6-guards6.yml). Wait for both archive commits. Compilation, 20 probes per implementation, trace capture and warm-up precede four timed passes in seeded shuffled order. Timings sum the 21 searches, including preview generation, scoring, localisation and decisions. They exclude setup, target preparation, CAD export, high-resolution views and report generation.
2. To replay the published inputs, dispatch [review](../.github/workflows/e6-review6.yml) unchanged. To review a fresh run, update the two archived folder IDs in review6.py together after successful archive commits. A change to that file starts review. Use the same search source versions as the archived run.
3. Replay checks stored digests, recomputes overlap from foreground counts and absolute differences, and runs the same controller with that independent scorer. It compares all decisions, masks, timed trace references and control outcomes. It then builds the solids and publishes the tables, galleries and randomised A/B sheets. The key is specific to that review attempt.

In the search archive, map.json associates case, method and implementation with a JSON member in traces.zip. Each mask digest refers to a row-major, most-significant-bit-first packed array in masks.zip. In the review archive, links.json maps each case and role to a directory in models. Each directory contains STEP, STL, two colour views and two binary silhouettes. SHA256SUMS covers each attempt except the manifest itself. Keep binary and text evidence byte-for-byte unchanged.
