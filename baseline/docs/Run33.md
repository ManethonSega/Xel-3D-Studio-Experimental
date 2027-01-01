# Run 33 | Xel in ChatGPT Desktop

[Home](../README.md) · [All 19 tools](Tools.md#tool-map) · [Browser instructions](Run32.md) · [Test run](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53027928147)

## Open the plugin

1. Install ChatGPT Desktop on the computer that will run Xel. On Linux, follow [OpenAI’s Linux preview instructions](https://learn.chatgpt.com/docs/linux/linux-app) and use the x64 build. See the [Linux prerequisites](#linux-prerequisites) below.
2. Sign in with an account that has access to the private **Xel 3D Studio** plugin. Install or update it from the desktop app. Start a [local thread](https://developers.openai.com/plugins/deploy/desktop-only) and select Xel. The GitHub archive supplies the software. Access to the private plugin is managed separately.
3. Ask **“Open Xel 3D Studio and show the local engine status.”** In **About**, let all six groups finish. The first run downloads engines. Keep the computer online and allow several GB of free space.
4. Ask **“Make an 80 × 50 × 6 mm calibration plate with a centred 12 mm through hole. Show the model and save a revision.”** Confirm the dimensions, export STEP with **Save As**, and reopen it in **Calibration** to check the file.

The desktop app launches the packaged server over standard input and output. It runs locally on Windows x64 or Linux x86-64. No web server, port forwarding, tunnel, API key or separate Xel launcher is required for this route. ChatGPT itself still needs an account and connectivity. Information you provide in a conversation can reach ChatGPT.

## Linux prerequisites

The reference host is Ubuntu 24.04 x86-64. Install missing desktop libraries as an administrator once. Run Xel as your normal user.

```bash
sudo apt-get update
sudo apt-get install python3 python3-venv python3-tk dpkg xdg-utils libglu1-mesa libgtk-3-0t64 libgl1 libxrender1 libxkbcommon0 libwebkit2gtk-4.1-0
```

Xel needs Python 3.11 or newer to start setup. It uses Python 3.12 with venv when available and can fetch a private 3.12 runtime otherwise. Save As uses Zenity, KDialog or the Tk file picker in a graphical session. **Open folder** uses xdg-open. Other Linux distributions and ARM64 have separate compatibility requirements and are outside this test matrix.

## Where files go

| Action | Result |
| --- | --- |
| Save revision | Write a project to the [local project directory](Run32.md#storage-and-recovery). The standalone interface can reopen it under the same OS user and profile. |
| Desktop Save As | Choose a destination in the OS dialog. Xel checks the file contents after writing and offers **Open folder**. Cancelling leaves the revision intact. |
| Browser Download | The browser handles the destination. Reopen the downloaded STEP to verify it. |
| Change computers | Back up and transfer the Projects directory with Xel closed. A ChatGPT login does not sync local geometry. |

## If setup stalls

- **Plugin missing**. Check the account, workspace, desktop version and local thread. If the private plugin is unavailable, you can still use the standalone editor.
- **An engine needs repair**. Close active jobs, restore connectivity and select **Retry repair** in **About**. Linux stages replacements separately, checking each group against its saved file inventory. The first upgrade from Run 32 can refresh packages that have no inventory. The installer checks downloaded native archives against pinned SHA-256 values. Python wheels include dependencies resolved by pip at install time.
- **Managed Linux computer**. Reserve a dedicated absolute path for `XEL_ENGINE_DIR` if changing the default `~/.local/share/xel-3d-studio/engines-32`. Xel manages and replaces engine subdirectories there. Set `XEL_AUTO_INSTALL=0` for check-only operation. [Individual engine overrides](Run32.md#linux) also disable automatic Linux installation. Set variables in the environment of the desktop app before launching it.
- **No file picker**. Check the desktop session and picker dependencies. If the host offers **Download via ChatGPT**, check the downloaded file yourself. A browser download cannot report the verified local path.

## What the tests cover

Both [Run 33 jobs](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53027928147) passed on 31 December 2026 at revision [7ca3c26](https://github.com/ManethonSega/Xel-3D-Studio/commit/7ca3c2636b495f33292fb1ff936357b25556c152). Sign in to GitHub to download an artifact while retained. Extract its outer ZIP and use the standalone archive for your platform. Both downloads include the universal plugin ZIP.

| Host | Test log | Download | Standalone capture |
| --- | --- | --- | --- |
| Windows x64 | [Passed](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53027928147/job/164196941206) | [Windows package](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53027928147/artifacts/18357256553) | [Edge](screenshots/Run33-Windows.png) |
| Ubuntu 24.04 x64 | [Passed](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53027928147/job/164196941766) | [Linux package](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53027928147/artifacts/18357286530) | [Chrome](screenshots/Run33-Linux.png) |

The [native loader check](../tests/loader.py) installs the packaged plugin in a disposable local marketplace and checks the 19 registrations and workspace resource. The [desktop tests](../tests/desktop33.py) exercise cancellation, writing and reading back STEP, automatic setup, and repair after removing one library from an isolated profile. The [browser tests](../tests/browser32.py) exercise the independent browser and optional HTTP integration, geometry correction and STEP round trips.

The [Windows Edge export suite](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53024532855/job/164185649636) verified ZIP, STEP and STL output through the native picker, folder opening, retry and cleanup.

On Linux, the runtime bundled with ChatGPT Desktop 26.1218.102019 installed the retrieved private release from an isolated local marketplace and read its interactive workspace. A separate upgrade test created a 9.375 mm two-hole design with 0.37.0, reopened it in 0.38.0, and saved an 11 mm revision. The standalone package read both revisions. The original STEP bytes and all 19 input schemas matched.

The tests cover the local integration. A signed-in ChatGPT conversation and the desktop rendering of the panel still require a connected session. The screenshots show the standalone editor.

![Xel 0.38.0 in Chrome after reopening a STEP bracket with all six geometric checks passed](screenshots/Run33-Linux.png)
