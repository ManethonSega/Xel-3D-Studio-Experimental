# E1 experiment history

[Main findings](README.md) · [Test protocol](METHODS.md) · [Result directories](results/)

The experiment has its own Git history. [The import](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/commit/accb0e01ce205c35f352e9186430faa876f4d151) keeps the original commit as the second parent. The preserved tree lives at `baseline/`. Only workflows in the experimental repository root run here.

| Evidence | Outcome | Change or interpretation |
| --- | --- | --- |
| [Import](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53172836686) | Passed | Verified the tree against the pinned source before pushing to the experimental repository. |
| [Adapter build 1](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53173268582) | Failed on both systems | Rust and Blood required explicit types for literal receivers. The Python launcher lacked a Path import. |
| [Adapter build 2](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53173441577) | Passed | Added explicit f64 literals and corrected the launcher. Five smoke tests ran per CPU implementation. |
| [Initial measurements](results/53173911909-1/) | Incomplete | Numerical tests completed. The capacity test rejected a difference of up to 0.004 mm Linux and 0.003 mm Windows in estimated filament for the same vessel. The failed run and its original tolerances remain available. |
| [Numerical regression](e1/audit.py) | Added | Replaced the sequential sum of 16 volumes with the same pairwise operation order as Xel. Added exact checks over the captured inputs, exact profile equality and five negative controls. |
| [Shortlist extension](e1/selection.py) | Added | Timed the complete selection and reimport of five bored-link layouts. Added a NumPy control. Chose separate worker processes with the same spawn method on both systems. |
| [Harness regression](results/53174408166-1/) | Failed | Removing a wildcard import dropped lru_cache, so the benchmark could not start. Restored the explicit import and retained the error logs. |
| [First CUDA compile check](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53174565968) | Linux passed, Windows failed | NVRTC on Windows could not locate its builtins. Selected the standard NVRTC DLL from the wheel and preloaded its packaged DLLs. |
| [CUDA compile check](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53174702699) | Both passed | [Compiler output digests](results/cuda.json) agree for all five entry points. GPU runtime performance remains unmeasured. |
| [Complete paired run](results/53174702687-1/) | Both passed | Repeated 24 shortlist trials and 20 vessel trials per platform, including warmups. All trials retained their selected designs. The revised reduction matched 1,974 Xel inputs exactly. |
| [Independent archive review](results/53174702687-1-review.md) | Passed | [Verification job](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53175962320) checked ancestry, 65 file digests, 8,000 rows, shortlist decisions and saved exports. |

Git normalized the line endings of some initial Windows text files. Original copies from the workflow artifacts are retained beside each run in an original-text ZIP. The verification job compared the original bytes with the archived sums and checked the normalized Git copies against them. Future result files preserve their original line endings.

The source was pinned before a separate upstream workflow change. [That commit](https://github.com/ManethonSega/Xel-3D-Studio/commit/f8a65a8fb34e0f7f4a9a556bea3a3d1379e0aca1) changed Run 35 CI coverage. All E1 comparisons use the initial frozen revision.
