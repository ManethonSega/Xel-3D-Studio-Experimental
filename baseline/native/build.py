"""Build the Windows and Linux hosts with Go's standard library. Development only."""
import os
from pathlib import Path
import subprocess
import hashlib

root = Path(__file__).resolve().parents[1]
if subprocess.check_output(["go","env","GOVERSION"], text=True).strip() != "go1.26.4":
    raise RuntimeError("Use Go 1.26.4 to reproduce the pinned worker build")
out = root / "build"
out.mkdir(exist_ok=True)
editor = root / "editor"
subprocess.run(["npm.cmd" if os.name=="nt" else "npm","ci","--ignore-scripts","--no-audit","--no-fund"],cwd=editor,check=True)
subprocess.run(["node","build.mjs"],cwd=editor,check=True)
for target in ("windows", "linux"):
    binary = out / ("xel.exe" if target=="windows" else "xel")
    subprocess.run(["go","build","-trimpath","-buildvcs=false","-ldflags=-s -w",
                    "-o", str(binary),"native/main.go","native/web.go","native/exports.go","native/live.go","native/preview.go","native/exchange.go","native/projects.go","native/design.go","native/print.go","native/split.go","native/plates.go","native/engines.go","native/cad.go","native/assembly.go","native/structure.go","native/improve.go"] + (["native/export_windows.go"] if target=="windows" else ["native/export_linux.go"]),check=True,cwd=root,
                   env={**os.environ,"GOOS":target,"GOARCH":"amd64","CGO_ENABLED":"0"})
    print(binary.name,hashlib.sha256(binary.read_bytes()).hexdigest())
