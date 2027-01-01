# E3 · Finding five alternatives worth comparing

[How the searches compare](quality.md) · [Six implementation timings](speed.md) · [Designs and downloads](finalists.md) · [Verification and runs](verification.md) · [Methods](../../e3/README.md)

**Adaptive search found better trade-offs on these three briefs.** Each method evaluated 4,096 unique candidates per brief and seed. All six implementations agreed on the candidate order, feasibility, non-dominated alternatives and selected IDs on Windows and Linux. Each system completed 108 measured searches, across two strategies and three seeds.

With every non-dominated design available, adaptive search beat uniform random sampling in 555 of 576 paired preference comparisons, tied 13 and lost 8. Showing only five fixed-priority choices reduced the result to 478 wins, 14 ties and 84 losses.

**The selection method matters.** A follow-up kept the balanced design, then added four choices to cover different needs. It reduced the average score gap from the complete adaptive frontier by 59.5% on a new panel. It improved 885 comparisons, tied 1,090 and worsened 329. With both search methods using that selector, adaptive search won 1,948 of 2,304 comparisons, tied 93 and lost 263. The two panels differ. Their counts cannot be combined.

![Mixed-priority finalists](cover.svg)

## Speed at identical output

Median elapsed milliseconds for all three briefs together, using the original five fixed priorities per brief. Each trial searches 12,288 designs and returns 15 reopened STEP results. E2 optimisations are common to every row, including the Xel control. The workers are already running. Slicing and the separate coverage follow-up are excluded.

| Numerical implementation | Windows (ms) | Linux (ms) |
|---|---|---|
| Xel control | 1592.21 | 1190.90 |
| Python | 1706.44 | 1434.66 |
| NumPy | 609.58 | 410.74 |
| Go | 596.82 | 372.41 |
| Rust | 563.89 | 362.38 |
| Blood | 563.38 | 360.89 |

These are medians of three timed rounds per system. Small differences between compiled implementations fall within the observed timing variability. The [full table](speed.md) separates numerical work, search, warm reissue and one-model edits.

## What was validated

The two sets of five per brief produced 30 plate evaluations per host covering 25 distinct brief and candidate pairs. The audit checked 60 retained plate packages across both hosts. 10 of 30 paired 3MF model XML entries were byte-identical. Estimated print times differed by up to 349 seconds between systems. Both estimates and the [identical-input retests](verification.md) are retained.

The design spaces are a three-moving-link mechanism, five cross-section types for a cantilever and an 85 mL vessel with variable radii. Results concern constrained parametric exploration. These are engineering screening models. No physical load test, print, leakage test or production deployment took place.

[Finalist data as CSV](finalists.csv) · [All code](../../e3/) · [Raw archives](./)
