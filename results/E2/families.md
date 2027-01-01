# E2 · Ten design families

See the [helical volume audit](threads.md) for a cross-platform measurement discrepancy, the retained default measurements and the adaptive integration results.

Each size has four full builds and four repeats including one warm-up for each. The repeat writes saved STEP bytes and reopens the file for checks. A separate edit forces a rebuild. The edited time is one observation. All times are in milliseconds. Each linked ZIP contains the original STEP example for that case.

These fixtures test geometric complexity and file exchange. The planetary teeth are simplified, the iris is a static assembly, and the PackDock model is a tray and dock study. These trials do not establish strength, gearing, fit, printability or physical function.

## windows-2025

| STEP | Parameters | Bodies | New | Repeat | Saved | Edited once |
|---|---|---|---|---|---|---|
| [Bracket](53182474347-1/families-windows-2025/bracket-0.zip) | holes 2 | 1 | 34.36 | 15.76 | 54.1% | 35.37 |
| [Bracket](53182474347-1/families-windows-2025/bracket-1.zip) | holes 8 | 1 | 56.17 | 24.85 | 55.8% | 54.63 |
| [Vent panel](53182474347-1/families-windows-2025/vent-0.zip) | holes 100 | 1 | 394.26 | 277.84 | 29.5% | 422.54 |
| [Vent panel](53182474347-1/families-windows-2025/vent-1.zip) | holes 1000 | 1 | 17344.47 | 15910.75 | 8.3% | 17267.49 |
| [Screw and nut](53182474347-1/families-windows-2025/threaded-0.zip) | pitch 3.0, turns 3 | 2 | 524.44 | 99.32 | 81.1% | 531.21 |
| [Screw and nut](53182474347-1/families-windows-2025/threaded-1.zip) | pitch 3.0, turns 8 | 2 | 1116.36 | 169.38 | 84.8% | 1101.32 |
| [Planetary set](53182474347-1/families-windows-2025/gear-0.zip) | planets 3, sun teeth 12 | 5 | 521.65 | 259.62 | 50.2% | 526.35 |
| [Planetary set](53182474347-1/families-windows-2025/gear-1.zip) | planets 5, sun teeth 20 | 7 | 1031.96 | 538.60 | 47.8% | 1034.43 |
| [Iris](53182474347-1/families-windows-2025/iris-0.zip) | leaves 6 | 7 | 87.75 | 45.90 | 47.7% | 86.11 |
| [Iris](53182474347-1/families-windows-2025/iris-1.zip) | leaves 12 | 13 | 146.92 | 83.63 | 43.1% | 145.37 |
| [Flexible element](53182474347-1/families-windows-2025/flex-0.zip) | branches 1 | 1 | 105.00 | 53.79 | 48.8% | 102.92 |
| [Flexible element](53182474347-1/families-windows-2025/flex-1.zip) | branches 3 | 1 | 270.01 | 134.07 | 50.3% | 271.64 |
| [Sculpted lamp body](53182474347-1/families-windows-2025/lamp-0.zip) | sections 5 | 1 | 138.98 | 58.37 | 58.0% | 138.25 |
| [Sculpted lamp body](53182474347-1/families-windows-2025/lamp-1.zip) | sections 10 | 1 | 389.17 | 162.24 | 58.3% | 392.80 |
| [Woven panel](53182474347-1/families-windows-2025/weave-0.zip) | crossings 36, strips 12 | 12 | 2117.49 | 1263.08 | 40.4% | 2064.96 |
| [Woven panel](53182474347-1/families-windows-2025/weave-1.zip) | crossings 100, strips 20 | 20 | 6101.73 | 3658.28 | 40.0% | 6153.06 |
| [Repeated assembly](53182474347-1/families-windows-2025/assembly-0.zip) | components 15 | 15 | 208.52 | 133.52 | 36.0% | 208.32 |
| [Repeated assembly](53182474347-1/families-windows-2025/assembly-1.zip) | components 150 | 150 | 2058.30 | 1298.48 | 36.9% | 2105.00 |
| [PackDock study](53182474347-1/families-windows-2025/packdock-0.zip) | inside width 70, vents 4 | 2 | 106.57 | 52.06 | 51.1% | 106.92 |
| [PackDock study](53182474347-1/families-windows-2025/packdock-1.zip) | inside width 70, vents 12 | 2 | 190.87 | 91.39 | 52.1% | 190.40 |

[Raw results](53182474347-1/families-windows-2025/families.json)

## ubuntu-24.04

| STEP | Parameters | Bodies | New | Repeat | Saved | Edited once |
|---|---|---|---|---|---|---|
| [Bracket](53182474347-1/families-ubuntu-24.04/bracket-0.zip) | holes 2 | 1 | 28.70 | 12.55 | 56.3% | 28.46 |
| [Bracket](53182474347-1/families-ubuntu-24.04/bracket-1.zip) | holes 8 | 1 | 55.52 | 22.25 | 59.9% | 54.42 |
| [Vent panel](53182474347-1/families-ubuntu-24.04/vent-0.zip) | holes 100 | 1 | 487.69 | 281.66 | 42.2% | 477.14 |
| [Vent panel](53182474347-1/families-ubuntu-24.04/vent-1.zip) | holes 1000 | 1 | 16176.37 | 13073.47 | 19.2% | 15891.13 |
| [Screw and nut](53182474347-1/families-ubuntu-24.04/threaded-0.zip) | pitch 3.0, turns 3 | 2 | 948.75 | 166.44 | 82.5% | 972.64 |
| [Screw and nut](53182474347-1/families-ubuntu-24.04/threaded-1.zip) | pitch 3.0, turns 8 | 2 | 2115.16 | 303.81 | 85.6% | 2113.52 |
| [Planetary set](53182474347-1/families-ubuntu-24.04/gear-0.zip) | planets 3, sun teeth 12 | 5 | 428.83 | 221.23 | 48.4% | 426.68 |
| [Planetary set](53182474347-1/families-ubuntu-24.04/gear-1.zip) | planets 5, sun teeth 20 | 7 | 886.78 | 460.19 | 48.1% | 912.27 |
| [Iris](53182474347-1/families-ubuntu-24.04/iris-0.zip) | leaves 6 | 7 | 85.19 | 47.21 | 44.6% | 90.19 |
| [Iris](53182474347-1/families-ubuntu-24.04/iris-1.zip) | leaves 12 | 13 | 146.17 | 86.75 | 40.6% | 147.09 |
| [Flexible element](53182474347-1/families-ubuntu-24.04/flex-0.zip) | branches 1 | 1 | 84.30 | 43.19 | 48.8% | 84.16 |
| [Flexible element](53182474347-1/families-ubuntu-24.04/flex-1.zip) | branches 3 | 1 | 220.66 | 109.62 | 50.3% | 223.68 |
| [Sculpted lamp body](53182474347-1/families-ubuntu-24.04/lamp-0.zip) | sections 5 | 1 | 270.62 | 124.12 | 54.1% | 270.80 |
| [Sculpted lamp body](53182474347-1/families-ubuntu-24.04/lamp-1.zip) | sections 10 | 1 | 824.36 | 383.84 | 53.4% | 819.30 |
| [Woven panel](53182474347-1/families-ubuntu-24.04/weave-0.zip) | crossings 36, strips 12 | 12 | 1810.03 | 1097.65 | 39.4% | 1764.53 |
| [Woven panel](53182474347-1/families-ubuntu-24.04/weave-1.zip) | crossings 100, strips 20 | 20 | 5180.39 | 3217.57 | 37.9% | 5179.43 |
| [Repeated assembly](53182474347-1/families-ubuntu-24.04/assembly-0.zip) | components 15 | 15 | 183.06 | 120.27 | 34.3% | 194.33 |
| [Repeated assembly](53182474347-1/families-ubuntu-24.04/assembly-1.zip) | components 150 | 150 | 1923.23 | 1250.54 | 35.0% | 1935.05 |
| [PackDock study](53182474347-1/families-ubuntu-24.04/packdock-0.zip) | inside width 70, vents 4 | 2 | 91.42 | 41.90 | 54.2% | 91.51 |
| [PackDock study](53182474347-1/families-ubuntu-24.04/packdock-1.zip) | inside width 70, vents 12 | 2 | 172.98 | 74.56 | 56.9% | 172.40 |

[Raw results](53182474347-1/families-ubuntu-24.04/families.json)
