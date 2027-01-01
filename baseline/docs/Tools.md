# Build and tool reference

[Overview](../README.md) · [Illustrated guide](Guide.md) · [Run 31 evidence](Run31-results.md) · [Historical trials](Trials.md)

## Browser packages

The [Run 32 guide](Run32.md) covers local browser launchers, Linux engine setup, storage and private ChatGPT connections. Use [the browser workflow](https://github.com/ManethonSega/Xel-3D-Studio/actions/workflows/run32.yml) for Windows and Linux packages.

## Desktop package

[Run 33](Run33.md) uses one plugin archive for Windows x64 and Linux x86-64. Sign in to GitHub, open a successful [desktop and browser build](https://github.com/ManethonSega/Xel-3D-Studio/actions/workflows/run32.yml), and download either platform artifact. Both include `xel-3d-studio.zip` beside the standalone package. Private plugin access requires the correct ChatGPT account.

### Previous Windows build

For the tested 0.36.0 build, sign in to GitHub and open [Windows plugin and project recovery](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/52986520599). Under **Artifacts**, choose **Xel-3D-Studio-0.36.0** while retained. The outer archive contains `xel-3d-studio.zip`. GitHub lists the artifact expiry as 31 March 2027. Use the build instructions below if it is unavailable.

The following SHA-256 identifies the **outer Actions download** for that specific run.

```text
aac6ee110b0da069740f6c70a013c890ede3a92ef3a9e4b2dd7c2e6154126b5d
```

Check it before extracting with `Get-FileHash .\Xel-3D-Studio-0.36.0.zip -Algorithm SHA256` in PowerShell. A local rebuild or the inner plugin ZIP has a different identity.

### Build from source

Use a Windows x64 or Linux x86-64 checkout with Python 3.12, **Go 1.26.4** and Node.js with npm on PATH. The [build script](../native/build.py) enforces the Go version and runs npm ci against the [editor lockfile](../editor/package-lock.json). Use a clean test profile for packaged tests. From the repository root, run each command after the previous one succeeds.

```powershell
python native/build.py
python tests/workflow.py
python packaging/package.py
```

The first command bundles the editor, mesh readers, notices and both native executables. The second packages and exercises the server over standard input and output. Find the resulting plugin archive at `build/xel-3d-studio.zip`. Keep its files together. The [server configuration](../xel-3d-studio/mcp.json) uses `./xel` for the local stdio server. Keep both `xel.exe` and the executable Linux file `xel` in the plugin root.

For further checks use the dependencies and commands in [the Windows workflow](../.github/workflows/run0.yml). [Discovery](../tests/loader.py) uses a temporary local marketplace. [Editor tests](../tests/view.py) exercise a simulated host in Edge. The third command creates the standalone archive for the build host, either `build/Xel-Windows-x64.zip` or `build/Xel-Linux-x64.tar.gz`. Linux packages name the native binary `xel` and use a matching stdio manifest.

## Tool map

The [server registry](../native/main.go) defines 19 MCP tools. Only `open_studio` displays the workspace. Reuse its context for follow-up operations. For a live build, supply the run to one design operation and query `live_build` for progress. Use project and revision IDs to avoid applying changes to stale geometry.

| Tool | Purpose and actions |
| --- | --- |
| `cad_setup` | Check readers, runtime and portable applications. Poll while provisioning, retry failed repairs. |
| `open_studio` | Resume the last design or open home, studio, design, timeline, live build or a calibration job. |
| `present_design` | Show a saved project, revision or study in the existing workspace. |
| `live_build` | Start, check status, pause, resume or cancel one run. |
| `design_model` | List, create, open, preview, edit or restore full-size designs. Manage printer setups, check fit and recognise imported features. |
| `cad_part` | Preview, build, inspect or correct a single solid. Use named parameters and independent dimensional or clearance checks. |
| `assembly` | Study a concept, build, test, correct, prepare for printing, check status or open an assembly. Review variants, judge a rendered result and manage opt-in local preferences with `taste`. |
| `structural` | Solve a load case, query status or open a saved study. Cases include jaw, roof, solid, beam, column, panel and joined panels. |
| `improve` | Search candidate reinforcements, apply one, check status, record print feedback or retrieve history. |
| `show_plate` | Start a single or paired calibration plate. |
| `plate_job` | Advance, check status, pause, resume or cancel the calibration build. |
| `project_list` | List local calibration projects or their revisions. |
| `open_revision` | Load a calibration revision as a job. By default use the newest valid one. |
| `save_revision` | Save a completed calibration job or restore an older one as a new revision. |
| `reopen_plate` | Compare the reopened calibration STEP with the build. |
| `workspace_event` | App only. Connect, receive, acknowledge, request preview frames and close the workspace connection. |
| `design_asset` | App only. Transfer model, reference and plan data between the local server and panel. |
| `plate_file` | App only. Return the full, left or right calibration STEP. |
| `export_file` | Windows and Linux desktop apps. Browser hosts use the download control. Begin, transfer chunks, save, query status, open the destination folder or abandon a file transfer. |

[Design schema](../native/design.go) · [CAD](../native/cad.go) · [Assembly](../native/assembly.go) · [Load cases](../native/structure.go) · [Improvements](../native/improve.go) · [Geometry edits](Run31.md)

## Local commands

Run these from a writable test directory with the packaged executable available. In PowerShell, use `.\xel.exe` for the local program. On Linux, replace `xel.exe` with `./xel`. Use a fresh destination for each reconstruction after engine setup. Only run scripts you trust.

| Command | Result |
| --- | --- |
| `xel.exe preview 8` | Create a calibration plate with an 8 mm bore, write a PNG and STEP into a new folder and print the inspection record. |
| `xel.exe reconstruct Part.step Measures` | Inspect STEP faces, features, relations and continuity. |
| `xel.exe reconstruct Part.stl Sections` | Sample contours and patterns, rebuild a mesh and compare it with the original. |
| `xel.exe reconstruct Sections/Sections.json Edited` | Rebuild edited contours, scale or twist. |
| `xel.exe reconstruct Recover.json Solid` | Fit a solid to a neighbouring `Input.stl`. Use the recovery format and inspect accepted dimensions before editing. |
| `xel.exe reconstruct Pair.json Estimate` | Estimate intermediate geometry from `Start.step` and `End.step`. Ordered bodies and corresponding features matter. |
| `xel.exe reconstruct Motion.json Pose` | Reuse a fitted motion model at another fraction. |
| `xel.exe reconstruct Audit.json Check` | Compare predicted and unchanged meshes with a target. |
| `xel.exe reconstruct Source.js Example` | Run trusted ParCAD input locally and export a reference, views and measurements. |

See the [reconstruction input tables](Trials.md#how-xel-chooses-a-construction) for `xel-features-1`, `xel-recover-1`, `xel-pair-1`, `xel-multi-1` and `xel-audit-1`. Recovered shapes and interpolated positions are estimates. Check thin walls and moving bodies individually.

## Runtime and evidence

- [Pinned engine packages](../native/engines.json), [recognition packages](../native/recognition.json) and [portable applications](../native/engines.go) account for 899,116,866 bytes of downloads before extraction on a clean setup. The plugin checks package sizes and digests, then verifies installed files and runs startup probes.
- [Windows test evidence](Run31-results.md) separates software tests from appearance, physical performance and host behaviour. [The ledger](Run31-trials.csv) lists each brief, trial and result.
- [Editing controls](../tests/guard31.py), [transfer cases](../tests/new31.py), [product comparisons](../tests/intent_check.py) and [prediction checks](../tests/blind29.py) exercise different parts of the design process.
- [Dependency notes](../CHANGELOG.md#integration-strategy) and [third-party notices](../editor/open3d/THIRD_PARTY_NOTICES.md) describe the components and their attribution.
