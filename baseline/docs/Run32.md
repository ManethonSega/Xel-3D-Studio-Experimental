# Run 32 | Xel in a browser

[Home](../README.md) · [Packages and test runs](https://github.com/ManethonSega/Xel-3D-Studio/actions/workflows/run32.yml) · [Illustrated guide](Guide.md) · [19 tools](Tools.md#tool-map)

The native host runs the design engine and owns the files. A web browser can show the full editor on Windows x64 or Linux x86-64. For [Run 33 desktop integration](Run33.md) on either platform, open a local ChatGPT Desktop thread. Skip the tunnel instructions.

![Linux browser showing a saved parametric bracket after reopening its STEP geometry.](screenshots/Run32-Linux.png)

*Standalone Chromium on Linux. The bracket reopened at 48 × 30 × 32.5 mm. The panel shows six checks and the three editable parameters.*

## Download

Sign in to GitHub. Open the latest successful [desktop and browser workflow](https://github.com/ManethonSega/Xel-3D-Studio/actions/workflows/run32.yml) and scroll to **Artifacts**. Extract the outer Actions ZIP, then extract the archive inside it. Keep all files together. These are unsigned builds from source. Check the source revision before running them.

| Host | Artifact | Inside |
| --- | --- | --- |
| Windows x64 | Xel-browser-Windows-x64 | Xel-Windows-x64.zip |
| Linux x86-64 | Xel-browser-Linux-x64 | Xel-Linux-x64.tar.gz |

The downloaded ZIP or tarball includes the executable, workspace, both geometry readers, notices, plugin metadata and the optional tunnel launcher. Large third-party engines install separately on first setup. Use [source builds](Tools.md#build-from-source) if an artifact expires.

## Windows

1. Extract the inner ZIP. Open **Xel** and double-click **Start Xel.cmd**. Alternatively, open PowerShell in that folder and run `.\xel.exe web`.
2. Leave the console open. Xel opens your default browser. If that fails, use the private link printed in the console.
3. Open **About** and let all six groups finish. A fresh Windows profile downloads roughly 899 MB. Retry interrupted engine checks from the same panel.
4. To keep using the private Desktop plugin, open Xel from the ChatGPT Desktop picker as before. The separate browser launcher is optional.

## Linux

The automated install targets Ubuntu 24.04 x86-64 with Python 3.12. Xel also runs with compatible engines on Debian. This is native Linux execution. A Windows PC, Wine and a desktop ChatGPT client are unnecessary.

On Ubuntu, install any missing distribution prerequisites once. The desktop needs a modern browser. The following commands assume the inner tarball is in your current directory.

```bash
sudo apt-get update
sudo apt-get install python3.12 python3.12-venv dpkg xdg-utils libglu1-mesa libgtk-3-0t64 libgl1 libxrender1 libxkbcommon0 libwebkit2gtk-4.1-0
tar xzf Xel-Linux-x64.tar.gz
cd Xel
./xel web
```

Run 33 starts the installer automatically when the workspace opens. For older Run 32 packages, run `python3.12 install.py` as your own user before the first launch. Allow several GB of disk space. It creates a private Python environment, installs CAD, analysis and recognition libraries, verifies the downloaded native archives and extracts Blender, ParCAD, PrusaSlicer and SurfaceCraft. Only SurfaceCraft runs with the bundled private loader. System libraries remain unchanged. The installer uses PyPI for wheels and upstream releases for external tools. Python dependencies include transitive packages resolved at install time.

Start subsequent sessions with `./xel web`. Check **About** for six ready groups. Use **Retry repair** on Run 33. To run the installer manually, close Xel, rerun `python3.12 install.py`, reopen Xel and check again. A repair downloads packages. The installer uses `~/.local/share/xel-3d-studio/engines-32`. To relocate it, set an absolute `XEL_ENGINE_DIR` before both installation and launch. Administrators can override individual paths with `XEL_PYTHON`, `XEL_PARCAD`, `XEL_SLICER`, `XEL_BLENDER`, `XEL_RECOGNITION` (library directory) and `XEL_SURFACE`.

## Start without ChatGPT

From **Projects**, choose **New design** or **Import model**. Use **Design** to change dimensions, **Prepare** for print layout and **Export** for files. Standalone runs the editor and local operations. Natural-language design and visual review require a connected assistant. Opening the page does not start a second AI service.

To check the whole loop, choose **Calibration**, let the first plate finish, enter a 12 mm through-hole and choose **Rebuild**. Select **Export STEP**, **Download** and **Close**. Choose **Reopen STEP** and select that download. Xel should report that the file matches the build. **Save revision** stores an editable local project separately.

The launch address is private. Xel binds only to 127.0.0.1 and removes the launch secret from the address bar after opening. A tab can refresh. For a new browser session, use the current console link. Use `web --no-open` to print the link without opening a tab, or `web --port 8765` to choose a local port. Stop with Ctrl+C after saving. Avoid sharing links or logging them.

## Connect ChatGPT web

This route requires a compatible ChatGPT account with permission to add a custom MCP server and access to a private [OpenAI Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels). It is a separate connection from the Desktop plugin. Installing the plugin alone cannot make a local executable reachable from ChatGPT web.

1. Complete local setup above. In [Platform tunnel settings](https://platform.openai.com/settings/organization/tunnels), create or select a dedicated private tunnel associated with your ChatGPT workspace. Keep it restricted to your own account. The server uses one local project library and has no separate per-user identities.
2. Install the official [tunnel-client](https://github.com/openai/tunnel-client/releases/latest) on the same host and add it to PATH. Check `tunnel-client help quickstart`. The launcher uses Python 3.12. Install Python on Windows for this optional route.
3. Use a runtime credential with **Tunnels Read + Use**. Creating a tunnel requires **Manage**. Keep the key out of chat and source control. The launcher prompts locally or accepts `CONTROL_PLANE_TUNNEL_ID` and `CONTROL_PLANE_API_KEY` from your environment. Xel itself does not call a model API.
4. In the extracted Xel folder, run `python connect.py --doctor` on Windows or `python3.12 connect.py --doctor` on Linux. Resolve any errors, then run the same command without `--doctor`. Leave it running. The launcher starts a dedicated loopback MCP listener and supplies a temporary bearer credential to the tunnel client. No public port or inbound firewall rule is needed.
5. In [ChatGPT Plugins](https://chatgpt.com/plugins), choose **Add custom MCP server**. Name it **Xel 3D Studio Web**, choose **Tunnel**, and select the same private tunnel. The launcher authenticates the local hop. Use the no-OAuth option only on your private tunnel if workspace policy permits. If you need per-user OAuth, do not share this listener. Follow [OpenAI's connection guide](https://developers.openai.com/plugins/deploy/connect-chatgpt).
6. In a new browser chat select the connection and ask **Open Xel 3D Studio, check the engines and create a calibration plate with a 12 mm hole.** Confirm the workspace opens, adjust the hole and download the result. A successful local diagnostic alone cannot confirm account access or widget rendering. After an update refresh the tool list in ChatGPT.

A ChatGPT call can send prompts, selected geometry, previews, tool results and project information through the connection. For entirely local work after installation use standalone. ChatGPT downloads depend on host permissions. If unavailable, open the saved project with **Projects** in standalone on the same host. In Run 33, ChatGPT Desktop offers **Save As** on Windows and Linux. Browser downloads use the browser's destination and do not attest to a filesystem path.

## Storage and recovery

| Platform | Default project directory |
| --- | --- |
| Windows | `%LOCALAPPDATA%\Xel 3D Studio\Projects` |
| Linux | `$XDG_CONFIG_HOME/Xel 3D Studio/Projects` or `~/.config/Xel 3D Studio/Projects` |

Save before switching hosts. Under the same OS user, open a saved revision in another session or reload it if a concurrent edit is rejected. Running jobs belong to their original process. Separate computers have separate storage. Close Xel and back up the entire Projects folder before moving it. Engine caches can be rebuilt separately.

## Integration and tests

[Run 53015646842](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53015646842) passed both jobs on 31 December 2026 at source revision `c479d7f`. Both installed all six engine groups, corrected two parts, reopened a saved STEP and downloaded and reimported a calibration plate.

| Browser | Job log | Screenshot | Executable SHA-256 inside the package |
| --- | --- | --- | --- |
| Edge on Windows | [Passed](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53015646842/job/164156037481) | [Bracket](screenshots/Run32-Windows.png) | `318be2d98178c4a237e01882e031b77b4e6011382eaded90de6397c814099f00` |
| Chrome on Ubuntu 24.04 | [Passed](https://github.com/ManethonSega/Xel-3D-Studio/actions/runs/53015646842/job/164156037101) | [Local Chromium capture](screenshots/Run32-Linux.png) | `593000a268bf2de402b489703facf53329c9fe2b038946cab7e9ad86bb4a7d38` |

The Windows executable built on Linux has SHA-256 `6e8202fa9b3e265dd800fdbf7d93b39122396ca4367f782cb155de40f8b6013d`. Its two embedded gzip OS marker bytes and Go build ID differ from the Windows runner build. The decompressed readers and remaining executable bytes match.

The bare executable speaks stdio. The `mcp-http` mode implements single-user Streamable HTTP with JSON responses to POST, 202 for notifications and 405 for unsupported streams. The default `/mcp` route expects a bearer token. The console also prints a private capability URL for direct local clients. Anyone with that URL can use the tools. Prefer the bundled launcher and avoid putting secrets into proxy or shell logs. Do not forward this service to a public network.

[Browser tests](../tests/browser32.py) exercise the packaged host, access controls, all 19 tool registrations, engine startup, ParCAD and CadQuery corrections, saved geometry after reload, and a real browser download and reimport. [MCP SDK tests](../tests/mcp32.py) use a separate client for protocol negotiation, discovery, widget retrieval and tool execution. [Windows regression tests](../.github/workflows/run0.yml) cover the existing plugin. These tests run without signing into ChatGPT.
