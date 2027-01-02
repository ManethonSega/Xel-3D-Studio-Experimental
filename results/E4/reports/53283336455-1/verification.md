# Cross-platform verification

The two immutable measurement directories include the numerical trial matrices, generated sources, compiler and package records, execution logs, host data, STEP bytes, solver inputs and outputs, and manifests. The stored SHA-256 lists were recomputed from all files before this report was generated.

| Run | Archive | Hashed files | Manifest | Windows | Linux |
|---|---|---|---|---|---|
| experiment | [53282551259-1](../../53282551259-1/) | 187 | [SHA256](../../53282551259-1/SHA256SUMS) | [Windows](../../53282551259-1/experiment-windows-2025/) | [Linux](../../53282551259-1/experiment-ubuntu-24.04/) |
| elastic | [53282716034-1](../../53282716034-1/) | 63 | [SHA256](../../53282716034-1/SHA256SUMS) | [Windows](../../53282716034-1/elastic-windows-2025/) | [Linux](../../53282716034-1/elastic-ubuntu-24.04/) |


| Host | STEP results | Distinct STEP files reopened | Maximum numerical difference |
|---|---|---|---|
| Windows | 1080 | 429 | 7.28e-11 |
| Linux | 1080 | 427 | 7.28e-11 |

The count includes warm-up and intentionally reused files. Search was replayed against the pinned E3 finalists, with separate all-pairs dominance checks. Each of 144 numerical trial records was verified against its reference, including genes, objectives, margins, frontier and selections. Every model hash was matched to its input, phase and inspection results. Each distinct STEP file was reopened from the stored bytes. Repeats had to reuse all five exact files. Edits had to reuse four and change the first one.

The elastic solver passed five pure-bending controls per platform. All 24 arm meshes per system were checked for equilibrium and virtual work. Displacements were compared across the platforms and pose grids were checked against the 257-pose implementation results. The observation importer rejected seven invalid test cases.

Checks cover these numerical fixtures and the files listed here. They do not certify manufacturing accuracy, product safety or the production application.
