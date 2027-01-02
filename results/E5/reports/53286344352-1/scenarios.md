# Sensitivity checks

[Design-level decisions](scenarios.csv) · [All arm scenarios](arms.csv)

The original design thresholds and scenario counts are unchanged. The new arm correction applies to deflection. Strain remains the E4 beam estimate. A design passes the full test only when all its scenarios meet all margins.

| Brief | Designs | Cases each | E4 pass all | E5 pass all | Changed case decisions |
|---|---|---|---|---|---|
| motion | 9 | 65 | 7 | 7 | 0 |
| arm | 8 | 54 | 6 | 6 | 0 |
| vessel | 8 | 9 | 0 | 0 | 0 |

## Capacity sensitivity

A uniform interior radius bias of ±0.10 mm at the exact design height already takes each vessel outside the 85 to 85.5 mL band. For a profile with volume V and maximum interior radius R, the capacity span between the two extremes is at least 0.4 V / R in mL when R is in mm. This follows by integrating the difference of squared radii and using r² ≤ Rr. The exact signed radius limits below assume zero height error.

| ID | Lower bias mm | Upper bias mm | Minimum span mL |
|---|---|---|---|
| 2871 | -0.0433 | 0.0246 | 1.2188 |
| 3895 | -0.0479 | 0.0275 | 1.2188 |
| 952 | -0.0146 | 0.0368 | 1.8610 |
| 3869 | -0.0157 | 0.0596 | 1.2158 |
| 3213 | -0.0600 | 0.0155 | 1.2200 |
| 2783 | -0.0072 | 0.0624 | 1.2936 |
| 2852 | -0.0117 | 0.0502 | 1.5542 |
| 3833 | -0.0383 | 0.0347 | 1.2180 |

## External coupon check

Each specimen contributes one reading at 2.955 N to determine its own compliance. Compare the remaining loads only. The primary rows retain the original limit of 10 mm. This is a within-specimen check with extra information, separate from the unseen-geometry test. The measurements come from [the E4 source](../../../../e4/source.md).

| Subset | Readings | Fixed modulus | Other specimens | First reading |
|---|---|---|---|---|
| Primary | 30 | 48.898% | 5.986% | 0.362% |
| Extrapolation | 10 | 60.958% | 4.403% | 0.402% |

[All external estimates](coupons.csv). A measurement of the actual specimen is needed before the last method can be used. No new physical results for Xel designs are claimed.
