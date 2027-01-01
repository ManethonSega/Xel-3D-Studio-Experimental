# Search quality and shortlist quality

A preference profile assigns weights to four engineering objectives. A win means the best available option scored better for that profile. A tie means the two scores agreed to ten decimal places. The same 64 profiles were applied to three seeds and three briefs. These are paired comparisons, not 576 independent product tests.

## Adaptive versus uniform random sampling

Both methods start with the same 1,024 candidates and reach 4,096 unique candidates per search. Adaptive search spends most of its remaining budget on descendants of feasible, non-dominated designs. Random sampling continues without that feedback. The first three result columns use every non-dominated option. The last three allow just the five fixed-priority choices.

| Brief | All wins | Ties | Losses | Five wins | Ties | Losses |
|---|---|---|---|---|---|---|
| Linkage | 192 | 0 | 0 | 168 | 0 | 24 |
| Arm | 192 | 0 | 0 | 165 | 0 | 27 |
| Vessel | 171 | 13 | 8 | 145 | 14 | 33 |
| Total | 555 | 13 | 8 | 478 | 14 | 84 |


| Brief | Seed | Feasible random | Feasible adaptive | Front random | Front adaptive | All wins | Ties | Losses | Five wins | Ties | Losses |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Linkage | 3101 | 122 | 1968 | 68 | 812 | 64 | 0 | 0 | 49 | 0 | 15 |
| Linkage | 3102 | 93 | 1862 | 50 | 781 | 64 | 0 | 0 | 62 | 0 | 2 |
| Linkage | 3103 | 116 | 1843 | 58 | 648 | 64 | 0 | 0 | 57 | 0 | 7 |
| Arm | 3101 | 3824 | 3952 | 276 | 1338 | 64 | 0 | 0 | 55 | 0 | 9 |
| Arm | 3102 | 3832 | 3935 | 289 | 1248 | 64 | 0 | 0 | 50 | 0 | 14 |
| Arm | 3103 | 3842 | 3929 | 286 | 1298 | 64 | 0 | 0 | 60 | 0 | 4 |
| Vessel | 3101 | 2149 | 2806 | 214 | 335 | 59 | 5 | 0 | 52 | 7 | 5 |
| Vessel | 3102 | 2127 | 2848 | 194 | 345 | 56 | 8 | 0 | 45 | 7 | 12 |
| Vessel | 3103 | 2104 | 2835 | 207 | 343 | 56 | 0 | 8 | 48 | 0 | 16 |

## Follow-up with a new test set

The first results motivated a second selection method. It keeps the balanced choice, then adds four designs to minimise the average difference from the best score available on the full frontier. It uses 256 training profiles. A fresh panel of 256 profiles tests both selectors on the same saved candidates. Each panel mixes broad preferences with more concentrated priorities.

The gap is the mean extra weighted score incurred by showing five options. A smaller gap is better. The percentages below describe the reduction in that gap, not an increase in strength or a reduction in print time.

| Adaptive designs | Fixed gap | Mixed gap | Gap reduction | Mixed wins | Ties | Losses |
|---|---|---|---|---|---|---|
| Linkage | 0.022749 | 0.008694 | 61.8% | 423 | 173 | 172 |
| Arm | 0.004433 | 0.002296 | 48.2% | 297 | 371 | 100 |
| Vessel | 0.003404 | 0.001407 | 58.7% | 165 | 546 | 57 |
| All | 0.010196 | 0.004132 | 59.5% | 885 | 1090 | 329 |

### Equal search budgets on the new panel

Here both search methods use the same selector within each row. Neither the 64-profile panel nor the fresh 256-profile panel participated in breeding. Both operating systems are counted once together because they agreed on the choices.

| Adaptive versus random | Wins | Ties | Losses |
|---|---|---|---|
| Fixed priorities | 1824 | 84 | 396 |
| Mixed priorities | 1948 | 93 | 263 |

The rankings cover bounded parametric design spaces. Winning a comparison does not imply a global optimum. Closely related priorities can select very similar designs. The coverage follow-up is exploratory and has not been tested on new product briefs.

[Methods](../../e3/README.md) · [Finalists](finalists.md) · [Overview](summary.md)
