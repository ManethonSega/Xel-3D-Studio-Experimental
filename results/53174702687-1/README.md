# E1 measurements

Run [53174702687-1](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53174702687) on commit `f3c9fecdf2c04cdaf1568cc93ef4915ba264c7ac`. The two measurement jobs reported **success**.

## ubuntu-24.04

Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz, 4 logical CPUs. No CUDA device reported. GPU timing unavailable.


### Same three outputs, motion, clearance and beam response

| Engine | 10 designs (ms) | 100 (ms) | 1,000 (ms) | Speed vs Xel at 1,000 | Time saved | Peak process tree MiB |
|---|---|---|---|---|---|---|
| xel | 2.9469 | 23.0628 | 232.3009 | 1.00x | 0.0% | 112.2 |
| python | 3.7317 | 36.6401 | 365.7767 | 0.64x | -57.5% | 319.8 |
| go | 0.1129 | 0.6339 | 5.9443 | 39.08x | 97.4% | 318.6 |
| rust | 0.0732 | 0.3140 | 2.8264 | 82.19x | 98.8% | 308.4 |
| blood | 0.0932 | 0.2093 | 1.8018 | 128.93x | 99.2% | 307.2 |

Xel runs its general routines per design. The four E1 paths batch a fixed topology and specialize the beam. The difference includes both algorithm specialization and language effects.

### Same equations in each implementation

| 1,000 designs (ms) | Vertices | Motion | Clearance | Beam | All four | Max motion error (mm) | Max gap error (mm) |
|---|---|---|---|---|---|---|---|
| python | 1.80043 | 80.52653 | 286.47548 | 0.63358 | 370.62377 | 4.26e-14 | 7.11e-15 |
| go | 0.01466 | 0.99936 | 4.23912 | 0.00999 | 5.54936 | 4.26e-14 | 7.11e-15 |
| rust | 0.01201 | 0.54944 | 1.56834 | 0.00895 | 2.14328 | 4.26e-14 | 7.11e-15 |
| blood | 0.01194 | 0.52432 | 0.53531 | 0.01069 | 1.10797 | 4.26e-14 | 7.11e-15 |


### Fixed time, fixed accuracy and two-worker scaling

| Engine | Verified in 50 ms | Pass screen | To 0.01 mm (ms) | 1 process (ms) | 2 processes (ms) | Parallel speedup |
|---|---|---|---|---|---|---|
| python | 130 | 1 | 16.7462 | 368.048 | 205.197 | 1.79x |
| go | 1000 | 20 | 1.0064 | 5.856 | 6.595 | 0.89x |
| rust | 1000 | 20 | 0.9133 | 2.807 | 3.227 | 0.87x |
| blood | 1000 | 20 | 0.9381 | 2.180 | 1.954 | 1.12x |

20 of 1,000 passed the numerical screen. 17 non-dominated. Diverse selection by zero-based ID [535, 567, 863, 377, 428].

### Same 1,000 designs to five selected and reopened STEP layouts

| Engine | Screen (ms) | Review (ms) | CAD (ms) | Total (ms) | Speed vs Xel | Time saved |
|---|---|---|---|---|---|---|
| xel | 222.71 | 4.75 | 464.26 | 695.46 | 1.000x | 0.0% |
| python | 370.18 | 4.37 | 463.40 | 839.01 | 0.829x | -20.6% |
| numpy | 18.17 | 4.22 | 463.44 | 485.31 | 1.433x | 30.2% |
| go | 6.66 | 3.55 | 464.20 | 474.37 | 1.466x | 31.8% |
| rust | 3.37 | 3.44 | 464.63 | 471.44 | 1.475x | 32.2% |
| blood | 2.49 | 3.52 | 461.80 | 467.81 | 1.487x | 32.7% |

[Five STEP layouts](E1-ubuntu-24.04/five-layouts.zip) · [Selected parameters](E1-ubuntu-24.04/selection.json) · [All repetitions](E1-ubuntu-24.04/shortlist.json)
Each column reports its own median. For Xel, the three frozen numerical routines are paired with the NumPy blank geometry control. All paths share the ranking and CAD code.

### Run 35 capacity workflow with the volume integral replaced

| Engine | Median (ms) | Speed vs Xel | Time saved | Individual trials (ms) |
|---|---|---|---|---|
| xel | 16808.5 | 1.000x | 0.00% | 16606.6, 16861.2, 16808.5 |
| python | 16761.6 | 1.003x | 0.28% | 16775.8, 16622.2, 16761.6 |
| go | 16729.4 | 1.005x | 0.47% | 16729.4, 16531.5, 16789.3 |
| rust | 16709.7 | 1.006x | 0.59% | 16709.7, 16730.4, 16630.3 |
| blood | 16797.4 | 1.001x | 0.07% | 16410.3, 16978.0, 16797.4 |

[Full records](E1-ubuntu-24.04/pipeline.json) · [Preview](E1-ubuntu-24.04/capacity.png) · [Checked Xel product](E1-ubuntu-24.04/winning-product.zip)
## windows-2025

AMD64 Family 25 Model 1 Stepping 1, AuthenticAMD, 4 logical CPUs. No CUDA device reported. GPU timing unavailable.


### Same three outputs, motion, clearance and beam response

| Engine | 10 designs (ms) | 100 (ms) | 1,000 (ms) | Speed vs Xel at 1,000 | Time saved | Peak process tree MiB |
|---|---|---|---|---|---|---|
| xel | 2.5756 | 26.5291 | 263.3630 | 1.00x | 0.0% | 89.5 |
| python | 3.3846 | 32.6608 | 344.2948 | 0.76x | -30.7% | 246.9 |
| go | 0.1717 | 0.9019 | 9.2785 | 28.38x | 96.5% | 250.4 |
| rust | 0.0879 | 0.3634 | 3.8234 | 68.88x | 98.5% | 245.3 |
| blood | 0.0774 | 0.2388 | 2.7564 | 95.55x | 99.0% | 242.8 |

Xel runs its general routines per design. The four E1 paths batch a fixed topology and specialize the beam. The difference includes both algorithm specialization and language effects.

### Same equations in each implementation

| 1,000 designs (ms) | Vertices | Motion | Clearance | Beam | All four | Max motion error (mm) | Max gap error (mm) |
|---|---|---|---|---|---|---|---|
| python | 1.94756 | 87.88040 | 252.72130 | 0.69384 | 343.45460 | 4.26e-14 | 7.11e-15 |
| go | 0.01677 | 1.22523 | 6.22750 | 0.01222 | 7.59880 | 4.26e-14 | 7.11e-15 |
| rust | 0.01182 | 0.71099 | 1.55573 | 0.00919 | 2.28092 | 4.26e-14 | 7.11e-15 |
| blood | 0.01234 | 0.70189 | 0.47836 | 0.00950 | 1.20938 | 4.26e-14 | 7.11e-15 |


### Fixed time, fixed accuracy and two-worker scaling

| Engine | Verified in 50 ms | Pass screen | To 0.01 mm (ms) | 1 process (ms) | 2 processes (ms) | Parallel speedup |
|---|---|---|---|---|---|---|
| python | 120 | 1 | 19.2121 | 340.796 | 203.687 | 1.67x |
| go | 1000 | 20 | 1.1999 | 8.857 | 6.483 | 1.37x |
| rust | 1000 | 20 | 0.9888 | 3.138 | 2.230 | 1.41x |
| blood | 1000 | 20 | 0.9911 | 1.985 | 2.825 | 0.70x |

20 of 1,000 passed the numerical screen. 17 non-dominated. Diverse selection by zero-based ID [535, 567, 863, 377, 428].

### Same 1,000 designs to five selected and reopened STEP layouts

| Engine | Screen (ms) | Review (ms) | CAD (ms) | Total (ms) | Speed vs Xel | Time saved |
|---|---|---|---|---|---|---|
| xel | 277.29 | 3.64 | 492.63 | 775.02 | 1.000x | 0.0% |
| python | 345.57 | 6.05 | 479.31 | 845.51 | 0.917x | -9.1% |
| numpy | 11.56 | 4.31 | 485.50 | 500.82 | 1.548x | 35.4% |
| go | 9.22 | 3.64 | 477.67 | 490.30 | 1.581x | 36.7% |
| rust | 3.67 | 3.55 | 480.39 | 487.59 | 1.589x | 37.1% |
| blood | 2.86 | 3.88 | 478.87 | 485.36 | 1.597x | 37.4% |

[Five STEP layouts](E1-windows-2025/five-layouts.zip) · [Selected parameters](E1-windows-2025/selection.json) · [All repetitions](E1-windows-2025/shortlist.json)
Each column reports its own median. For Xel, the three frozen numerical routines are paired with the NumPy blank geometry control. All paths share the ranking and CAD code.

### Run 35 capacity workflow with the volume integral replaced

| Engine | Median (ms) | Speed vs Xel | Time saved | Individual trials (ms) |
|---|---|---|---|---|
| xel | 20307.2 | 1.000x | 0.00% | 19829.8, 20307.2, 20671.8 |
| python | 19886.3 | 1.021x | 2.07% | 19886.3, 20855.4, 19653.1 |
| go | 19732.4 | 1.029x | 2.83% | 19732.4, 19699.6, 19845.5 |
| rust | 19822.6 | 1.024x | 2.39% | 19822.6, 19824.3, 19770.8 |
| blood | 19799.2 | 1.026x | 2.50% | 19776.9, 19817.6, 19799.2 |

[Full records](E1-windows-2025/pipeline.json) · [Preview](E1-windows-2025/capacity.png) · [Checked Xel product](E1-windows-2025/winning-product.zip)

## Cross-platform checks passed

Matching inputs, feasibility decisions, Pareto frontier, selected IDs, accuracy refinement level and capacity design choice. All three reopened products agree within 0.001 mm in dimensions, 0.01 mm³ in volume and 0.001 mL in capacity.
