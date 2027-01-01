# E1 measurements

Run [53173911909-1](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53173911909) on commit `b41f2ed0f5c6cb4e0a00fe2ce952166dbb63bf30`. The two measurement jobs reported **failure**.

## ubuntu-24.04

AMD EPYC 7763 64-Core Processor, 4 logical CPUs. No CUDA device reported. GPU timing unavailable.


### Same three outputs, motion, clearance and beam response

| Engine | 10 designs (ms) | 100 (ms) | 1,000 (ms) | Speed vs Xel at 1,000 | Time saved | Peak process tree MiB |
|---|---|---|---|---|---|---|
| xel | 3.6470 | 37.1853 | 284.1657 | 1.00x | 0.0% | 115.6 |
| python | 3.9450 | 39.3230 | 390.6652 | 0.73x | -37.5% | 268.8 |
| go | 0.1535 | 0.8792 | 8.0790 | 35.17x | 97.2% | 270.5 |
| rust | 0.1418 | 0.3605 | 3.0472 | 93.25x | 98.9% | 266.3 |
| blood | 0.1373 | 0.2456 | 1.8754 | 151.52x | 99.3% | 117.7 |

Xel runs its general routines per design. The four E1 paths batch a fixed topology and specialize the beam. The difference includes both algorithm specialization and language effects.

### Same equations in each implementation

| 1,000 designs (ms) | Vertices | Motion | Clearance | Beam | All four | Max motion error (mm) | Max gap error (mm) |
|---|---|---|---|---|---|---|---|
| python | 1.86041 | 89.15294 | 299.22673 | 0.72888 | 393.60996 | 4.26e-14 | 7.11e-15 |
| go | 0.01755 | 1.20965 | 6.12566 | 0.01245 | 7.41539 | 4.26e-14 | 7.11e-15 |
| rust | 0.01262 | 0.70132 | 1.62318 | 0.01010 | 2.36906 | 4.26e-14 | 7.11e-15 |
| blood | 0.01268 | 0.69413 | 0.47177 | 0.01023 | 1.17327 | 4.26e-14 | 7.11e-15 |


### Fixed time, fixed accuracy and two-worker scaling

| Engine | Verified in 50 ms | Pass screen | To 0.01 mm (ms) | 1 process (ms) | 2 processes (ms) | Parallel speedup |
|---|---|---|---|---|---|---|
| python | 120 | 1 | 18.4605 | 396.745 | 219.439 | 1.81x |
| go | 1000 | 20 | 1.2014 | 8.001 | 5.974 | 1.34x |
| rust | 1000 | 20 | 1.3954 | 2.982 | 2.389 | 1.25x |
| blood | 1000 | 20 | 1.5486 | 1.790 | 1.401 | 1.28x |

20 of 1,000 passed the numerical screen. 17 non-dominated. Diverse selection by zero-based ID [535, 567, 863, 377, 428].

## Incomplete run

See the job logs and retained partial results.

~~~
Traceback (most recent call last):
  File "/home/runner/work/Xel-3D-Studio-Experimental/Xel-3D-Studio-Experimental/e1/report.py", line 52, in <module>
    assert len(vals)==3
           ^^^^^^^^^^^^
AssertionError

~~~
