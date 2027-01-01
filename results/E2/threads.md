# E2 · Screw and nut volume audit

The [first cross-platform review](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53183942393) flagged the default three-turn screw and nut volume. Reopening the file on the same host had passed. The original measurements are preserved below and in the family logs.

Each host reopened both original STEP archives. Both hosts also regenerated all four cases, including the two edits, from the same dimensions. Each body was measured using OCCT adaptive volume integration at requested relative precisions of 0.000001 and 0.00000001. The two estimates must differ by less than 0.002 mm³ per body. The tighter estimate is compared between systems separately for screw, nut and total with the original relative tolerance of 0.00001 or absolute tolerance of 0.001 mm³. The new measurements are outside the original timing window.

## Generated on each system

Volumes and absolute differences are in mm³. Links in the adaptive columns contain the regenerated STEP models. A difference in a default numerical volume estimate alone does not establish a dimensional fault.

| Case | Pitch (mm) | Win default | Linux default | Difference | Default | Win adaptive | Linux adaptive | Difference | Adaptive |
|---|---|---|---|---|---|---|---|---|---|
| 3 turns | 3.0 | 3210.4233123 | 3210.4943265 | 0.07101412 | Fail | [3210.3986443](53184324084-1/threads-windows-2025/threaded-0-0.zip) | [3210.3986463](53184324084-1/threads-ubuntu-24.04/threaded-0-0.zip) | 2.032065e-06 | Pass |
| 3 turns | 3.25 | 3418.2066053 | 3418.3420229 | 0.1354176 | Fail | [3418.1811094](53184324084-1/threads-windows-2025/threaded-0-1.zip) | [3418.1811091](53184324084-1/threads-ubuntu-24.04/threaded-0-1.zip) | 2.778961e-07 | Pass |
| 8 turns | 3.0 | 7360.5333604 | 7360.5392561 | 0.005895726 | Pass | [7360.5420263](53184324084-1/threads-windows-2025/threaded-1-0.zip) | [7360.5420263](53184324084-1/threads-ubuntu-24.04/threaded-1-0.zip) | 1.694207e-08 | Pass |
| 8 turns | 3.25 | 7914.6317122 | 7914.6184248 | 0.01328745 | Pass | [7914.6285935](53184324084-1/threads-windows-2025/threaded-1-1.zip) | [7914.6285936](53184324084-1/threads-ubuntu-24.04/threaded-1-1.zip) | 1.300459e-07 | Pass |

## Cross-read of original STEP files

Each row refers to one archived file evaluated by both readers. The elapsed time covers two adaptive integrations of both bodies.

| Source | Turns | Win read (mm³) | Linux read (mm³) | Win (ms) | Linux (ms) |
|---|---|---|---|---|---|
| windows-2025 | 3 | 3210.3986443 | 3210.3986443 | 112.42 | 103.80 |
| windows-2025 | 8 | 7360.5420263 | 7360.5420263 | 187.02 | 192.79 |
| ubuntu-24.04 | 3 | 3210.3986463 | 3210.3986463 | 109.89 | 105.57 |
| ubuntu-24.04 | 8 | 7360.5420263 | 7360.5420263 | 166.85 | 191.58 |

[Source](../../e2/threads.py) · [windows-2025](53184324084-1/threads-windows-2025/threads.json) · [ubuntu-24.04](53184324084-1/threads-ubuntu-24.04/threads.json) · [Summary](summary.md)
