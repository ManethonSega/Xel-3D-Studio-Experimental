# E6 | Can Xel improve its own designs?

**Yes for matching a specified outline or restoring requested symmetry.** The controller improved all 16 revision tasks and left five clean controls alone. Mean contour error across two unseen camera views fell from 4.807 to 0.153 pixels, a 96.8% reduction. This is a geometric measure. A 96.8% reduction in contour error does not imply a corresponding increase in aesthetic quality.

[Full report and six timings](53289677711-1/summary.md) · [Critiques and edits](53289677711-1/critiques.md) · [All models](53289677711-1/models/) · [Method](../../e6/README.md)

**Try the preference test before looking at the results.** Choose A, B or a tie for each pair based on the appearance alone. [Pairs 1 to 8](53289677711-1/blind-1.png) · [Pairs 9 to 16](53289677711-1/blind-2.png) · [Answer key](53289677711-1/key.json) · [Assistant review](visual-review.md)

The assistant preferred the revision in 14 of 16 unlabelled pairs. The exceptions were DM2 and V2. The [preference record](visual-review.md) explains why.

All six scoring implementations made the same decisions. Repeating the same geometry six times would overstate the evidence. Across the 16 distinct comparisons, directed search beat the seeded random search 14 times and tied twice at the same proposal budget. The 12 image briefs were generated within the same three families used for the search. The other four revisions optimised left-right symmetry. An important follow-up would be a human preference test on unfamiliar products.

## Reproducible evidence

| Windows attempt | Outcome | Archived data |
|---|---|---|
| [First search](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53288887147) | Failed on an out-of-range vessel proposal. Both strategies now cap the neck at +9, retaining the slope limit. | [Diagnostics](53288887147-1/) |
| [Six implementations](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53289157376) | Passed. 120 probes, 252 traces, 1,816 distinct masks and 24 timed passes. | [Raw results](53289157376-1/) · [Generated source](53289157376-1/generated/) · [Times](53289157376-1/timings.json) |
| [First geometry checks](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53289192415) | Failed because the check used a semicircle's edge centroid. The corrected test uses its circle centre at unchanged tolerance. | [Diagnostics](53289192415-1/) |
| [Geometry checks](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53289398195) | Six extreme models passed. Six mismatched descriptions and an invalid neck were rejected. | [Evidence](53289398195-1/guards.json) |
| [Replay, models and comparison](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53289677711) | All traces replayed with independent pixel counts. STEP models reopened before secondary rendering. | [Archive](53289677711-1/) · [View scores](53289677711-1/assessment.json) · [Integrity manifest](53289677711-1/SHA256SUMS) |

## Visual comparisons

The first two columns of renders show initial and revised geometry. The third shows the brief or a reflection. The last column highlights the residual difference in the original search view.

![Clock faces](53289677711-1/Dial.png)

![Vent covers](53289677711-1/Vent.png)

![Vessels](53289677711-1/Vessel.png)
