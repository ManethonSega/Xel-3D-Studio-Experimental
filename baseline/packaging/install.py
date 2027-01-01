"""Install Xel's Linux engines under the current user, without changing system libraries."""
import fcntl
import hashlib
import json
import socket
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

ROOT = Path(os.environ.get("XEL_ENGINE_DIR", Path.home()/".local/share/xel-3d-studio/engines-32"))
GITHUB = "https://github.com/"
PYTHON = ("python", GITHUB+"astral-sh/python-build-standalone/releases/download/20261215/cpython-3.12.16%2B20261215-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz",
          "482ab7e324d42b0701f9ae88a8a86e9591b84a9a89d69e91d760796474609aad")
PACKAGES = [
    ("parcad", GITHUB+"ierehon1905/parcad/releases/download/v0.0.95/parcad-cli-x86_64-unknown-linux-gnu.tar.gz",
     "355561639391a19c12451da64d2e54207fc243d96051f615c8afb3b9b3c252e2"),
    ("squashfs-root", GITHUB+"prusa3d/PrusaSlicer/releases/download/version_2.8.1/PrusaSlicer-2.8.1%2Blinux-x64-newer-distros-GTK3-202409181416.AppImage",
     "565f2f4bd4dbb05904a459d54db1916b6932124709c1d17b5aacfe9f5f2f1b03"),
    ("blender-4.5.18-linux-x64", "https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz",
     "1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad"),
    ("surfacecraft-0.4.0-linux-x86_64", GITHUB+"d0pawlus/SurfaceCraft/releases/download/v0.4.0/surfacecraft-0.4.0-linux-x86_64.tar.gz",
     "4df088976cc0d4efcae6f144e04b281e449432161708cd4bc5e98509da040d97"),
    ("runtime", "https://deb.debian.org/debian/pool/main/g/glibc/libc6_2.44-7_amd64.deb",
     "cc840db481ca03b3f9f124e099248c39ffc77355b81fffc194f9a8333badc0a0")
]

def run(*args, **kw):
    subprocess.run(args, check=True, **kw)

def fix_slicer_launcher(folder):
    # The pinned 2.8.1 shell wrapper splits its own path on spaces via xargs.
    # Patch only the extracted launcher, after checking the AppImage hash.
    launcher = folder/"usr/bin/prusa-slicer"
    old = b'DIR=$(readlink -f "$0" | xargs dirname)'
    new = b'DIR=$(dirname -- "$(readlink -f -- "$0")")'
    script = launcher.read_bytes()
    if old in script:
        launcher.write_bytes(script.replace(old, new, 1))


def unpack(name, url, expected):
    print("Installing", name, flush=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        stage = Path(folder)
        archive = stage/"download"
        try:
            urllib.request.urlretrieve(url, archive)
        except OSError:
            if name != "runtime":
                raise
            urllib.request.urlretrieve("https://snapshot.debian.org/file/a4073da1021b237291f91513e2ad724626cc6859", archive)
        with archive.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError(f"{name} download failed SHA-256 verification")
        if name == "squashfs-root":
            archive.chmod(0o700)
            run(archive, "--appimage-extract", cwd=stage, stdout=subprocess.DEVNULL)
            fix_slicer_launcher(stage/name)
        elif name == "runtime":
            # The upstream SurfaceCraft CLI needs glibc >= 2.43. Only its wrapper uses this loader.
            run("dpkg-deb", "-x", archive, stage/name)
        else:
            with tarfile.open(archive) as f:
                f.extractall(stage, filter="data")
        new = stage/name
        if name == "parcad":
            new, = [p.parent for p in stage.rglob("parcad") if p.is_file()]
            if new == stage:
                raise ValueError("Unexpected ParCAD layout")
        if not new.is_dir():
            raise ValueError(f"Unexpected {name} layout")
        publish(new, name)


def publish(new, name):
    target = ROOT/name
    old = ROOT/("."+name+".previous")
    if old.exists() and not target.exists():
        old.rename(target)
    if old.exists():
        shutil.rmtree(old)
    if target.exists():
        target.rename(old)
    try:
        new.rename(target)
    except BaseException:
        if old.exists():
            old.rename(target)
        raise
    if old.exists():
        shutil.rmtree(old)


def inventory(folder):
    # Skip bytecode and dynamic caches. Detect missing files, changed bytes,
    # broken executable modes and retargeted links on a subsequent launch.
    result = {}
    for base, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in names:
            if name.endswith(".pyc"):
                continue
            path = Path(base, name)
            if path.is_symlink():
                value = os.readlink(path)
            else:
                st = path.stat()
                value = [st.st_size, st.st_mtime_ns, st.st_mode]
            result[str(path.relative_to(folder))] = value
    return result


def ensure(name, pin, install):
    # Separate records mean a damaged slicer never reinstalls the CAD stack.
    record = ROOT/("."+name+".json")
    try:
        info = json.loads(record.read_text())
        if (info["pin"] == pin and info["files"] and info["files"] == inventory(ROOT/name)
                and (name != "py" or os.access(ROOT/"py/bin/python", os.X_OK))):
            return
    except (OSError, ValueError, KeyError, TypeError):
        pass
    install()
    files = inventory(ROOT/name)
    if not files:
        raise RuntimeError("Empty engine installation: "+name)
    tmp = record.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(pin=pin, files=files)))
    tmp.replace(record)


CAD = ["cadquery==2.7.0", "cadquery-ocp==7.8.1.1.post1", "numpy==2.3.5",
       "scikit-fem==12.0.2", "scipy==1.17.0", "shapely==2.1.2", "python-fcl==0.7.0.11",
       "opencv-python-headless==4.13.0.92", "scikit-image==0.26.0", "ezdxf==1.4.5", "pillow"]
RECOGNITION = ["quiddity==0.7.7", "mesh2cad==0.44.0", "rtree==1.4.1", "trimesh==5.2.6"]
PIP = ["-I", "-m", "pip", "install", "--only-binary=:all:", "--no-cache-dir",
       "--disable-pip-version-check", "--no-input"]


def python_packages(name, interpreter):
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        new = Path(folder)/name
        if name == "py":
            run(interpreter, "-I", "-m", "venv", new)
            exe = new/"bin/python"
            run(exe, *PIP, *CAD)
            run(exe, "-I", "-B", "-c", "import cadquery, cv2, fcl, skfem")
        else:
            run(ROOT/"py/bin/python", *PIP, "--no-deps", "--target", new, *RECOGNITION)
            run(ROOT/"py/bin/python", "-I", "-B", "-c",
                "import sys; sys.path.insert(0,sys.argv[1]); import quiddity, mesh2cad.cli", new)
        publish(new, name)


def install():
    if sys.platform != "linux" or platform.machine() != "x86_64" or sys.version_info < (3, 11):
        sys.exit("Use Python 3.11 or newer on Linux x86-64.")
    if not ROOT.is_absolute():
        sys.exit("XEL_ENGINE_DIR must be absolute")
    socket.setdefaulttimeout(120)
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (ROOT/".install.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        interpreter = sys.executable
        if sys.version_info[:2] != (3,12) or subprocess.call(
                [interpreter,"-I","-m","ensurepip","--version"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL):
            ensure(PYTHON[0], PYTHON[2], lambda: unpack(*PYTHON))
            interpreter = ROOT/"python/bin/python3.12"
        ensure("py", CAD+[str(interpreter)], lambda: python_packages("py", interpreter))
        ensure("recognition", RECOGNITION, lambda: python_packages("recognition", interpreter))
        for package in PACKAGES:
            pin = package[2] + ("-quoted" if package[0] == "squashfs-root" else "")
            ensure(package[0], pin, lambda: unpack(*package))
        wrapper = Path(__file__).with_name("surface").read_bytes()
        dest = ROOT/"surface"
        if not dest.is_file() or not os.access(dest,os.X_OK) or dest.read_bytes()!=wrapper:
            with tempfile.TemporaryDirectory(dir=ROOT) as folder:
                staged = Path(folder)/"surface"
                staged.write_bytes(wrapper)
                staged.chmod(0o700)
                staged.replace(dest)
        print("Xel engines ready in", ROOT)


if __name__ == "__main__":
    install()
