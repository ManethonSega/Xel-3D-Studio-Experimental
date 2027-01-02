# E5 evidence and checks

The review verified every archive manifest and the source revisions. It replayed the search and both selectors. An independent all-pairs check confirmed the Pareto frontier. Every numerical array was matched to its trial and reference. Every distinct STEP file was reopened and checked, including the repeat and single-edit tests.

| Lane | Attempt | Status | Files hashed | Manifest | Source |
|---|---|---|---|---|---|
| holdout | [53284601837-1](../../53284601837-1/) | success | 103 | [Checksums](../../53284601837-1/SHA256SUMS) | 1594cdbf91 |
| bench | [53285004814-1](../../53285004814-1/) | failure | 23 | [Checksums](../../53285004814-1/SHA256SUMS) | 49e063e070 |
| refine | [53285134780-1](../../53285134780-1/) | success | 71 | [Checksums](../../53285134780-1/SHA256SUMS) | 8d8cd0ca0d |
| bench | [53285189333-1](../../53285189333-1/) | success | 75 | [Checksums](../../53285189333-1/SHA256SUMS) | be202c4d62 |


| Host | STEP records | Distinct files reopened | NPZ objects | Largest numeric difference | Full vs quarter relative difference |
|---|---|---|---|---|---|
| Windows | 1620 | 1296 | 10 | 7.28e-11 | 2.4e-10 |
| Linux | 1620 | 1296 | 10 | 7.28e-11 | 2.4e-10 |

The first timing attempt loaded a different module with the same name and stopped before timing. Its logs are retained. The successful run selected the E5 module explicitly. Only successful inputs identified in verification.json enter the results.

The reviewer checked the fixed root, equilibrium residuals, tip reconstruction and nested mesh response. Full-domain and symmetry-reduced models had to agree at the common resolution within a relative tolerance of 0.0000001. Both systems were checked against one another.
