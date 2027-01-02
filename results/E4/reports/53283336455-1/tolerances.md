# Which E3 designs held up?

All 25 met their original nominal checks. Each design below is counted once, even when both selectors chose it. A pass requires every signed margin to be at least negative 0.0000001. The scenarios are deterministic sensitivity checks. Their frequencies do not estimate manufacturing yield.

All six implementations on each system returned the same decisions. The downloadable rows use the numerical reference, with each implementation’s own arrays preserved in the raw archives.

## Linkage

[All 585 cases](motion.csv)

| ID | Selector | Passed | Failed criteria |
|---|---|---|---|
| 1878 | fixed | 65/65 | None |
| 3417 | fixed | 65/65 | None |
| 3815 | fixed | 65/65 | None |
| 3295 | fixed | 65/65 | None |
| 2510 | fixed, mixed | 65/65 | None |
| 2776 | mixed | 65/65 | None |
| 3681 | mixed | 57/65 | deflection |
| 2003 | mixed | 37/65 | travel |
| 1237 | mixed | 65/65 | None |


## Arm

[All 432 cases](arm.csv)

| ID | Selector | Passed | Failed criteria |
|---|---|---|---|
| 3197 | fixed | 32/54 | vertical, lateral, strain |
| 3084 | fixed | 54/54 | None |
| 1232 | fixed | 54/54 | None |
| 1670 | fixed, mixed | 54/54 | None |
| 1493 | fixed, mixed | 54/54 | None |
| 1194 | mixed | 50/54 | strain |
| 1204 | mixed | 54/54 | None |
| 1146 | mixed | 54/54 | None |


## Vessel

[All 72 cases](vessel.csv)

| ID | Selector | Passed | Failed criteria |
|---|---|---|---|
| 2871 | fixed | 3/9 | low fill, high fill |
| 3895 | fixed | 2/9 | low fill, high fill |
| 952 | fixed, mixed | 3/9 | low fill, high fill |
| 3869 | fixed | 2/9 | low fill, high fill |
| 3213 | fixed, mixed | 2/9 | low fill, high fill |
| 2783 | mixed | 2/9 | low fill, high fill |
| 2852 | mixed | 2/9 | low fill, high fill |
| 3833 | mixed | 3/9 | low fill, high fill |

### How sensitive is the fill target?

Uniform interior radius error changes capacity even if the height is exact. The last two columns give the radius changes that would take an otherwise exact part to 85 or 85.5 mL. They are calculated by integrating the four conical segments at the fixed designed height. They are specific to capacity, with no allowance for height error.

| ID | Nominal mL | At -0.10 mm | At +0.10 mm | Lower bias mm | Upper bias mm |
|---|---|---|---|---|---|
| 2871 | 85.3186 | 84.5835 | 86.0569 | -0.0433 | 0.0246 |
| 3895 | 85.3177 | 84.6558 | 85.9821 | -0.0479 | 0.0275 |
| 952 | 85.1422 | 84.1736 | 86.1163 | -0.0146 | 0.0368 |
| 3869 | 85.1042 | 84.4425 | 85.7686 | -0.0157 | 0.0596 |
| 3213 | 85.3973 | 84.7355 | 86.0618 | -0.0600 | 0.0155 |
| 2783 | 85.0519 | 84.3367 | 85.7701 | -0.0072 | 0.0624 |
| 2852 | 85.0948 | 84.2897 | 85.9037 | -0.0117 | 0.0502 |
| 3833 | 85.2621 | 84.5790 | 85.9480 | -0.0383 | 0.0347 |

The full 0.5 mL band is narrower than the capacity shift across the tested radial biases for every vessel. Recentring the nominal fill alone cannot cover that spread. Test the printer’s actual dimensional bias and scatter before treating the capacity as achieved.
