"""Public MIT benchmark sources are fetched only by the tests. No gallery lookup at runtime."""

import hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import urlopen
from workflow import OUT, Server

VERSION = "e68875b8b50f8ae7349236bef009d3776dff6c49"
FIXTURES = {
    "f1-engine": [
        "showcase/f1-engine.js",
        "0eb4bde62f95a00ac75999a3699869c704779ef9",
        ["PUMP_X", 51],
    ],
    "wright-j5": [
        "showcase/wright-j5.js",
        "8f284da181347a4a8577d39e6257693104fec1c0",
        ["CRANK_DEGREES", 15],
    ],
    "lighthouse-lens": [
        "examples/showpieces/lighthouse-lens.js",
        "e3834017308444350c06c69754d6bcfa2afb19ac",
        ["SCALE", 0.104],
    ],
    "armillary-sphere": [
        "showcase/armillary-sphere.js",
        "79f54929945a79f8927de303738d295f397779ab",
        ["TILT", 22],
    ],
    "ship-screw": [
        "examples/showpieces/ship-screw.js",
        "9a86399c383292d5f9a55e99b80d6ec24d010b2e",
        ["R", 103],
    ],
    "folding-fan": [
        "examples/showpieces/folding-fan.js",
        "803fa72ead34f3e74fa50f3a4ff80aa5d2576dec",
        ["OPEN", 0.88],
    ],
    "camera-iris": [
        "examples/showpieces/camera-iris.js",
        "70c7ecbac9b9f1ff060b2b58f29617659d347879",
        ["CLOSED", 18],
    ],
    "pleated-shade": [
        "examples/pleated-shade.js",
        "9c3ca16de5997bd8aaadf894d62adaa35eeb003f",
        ["height", 206],
    ],
    "pendant-lamp": [
        "examples/showpieces/pendant-lamp.js",
        "9ae386afa5ef5609fbe809570d198e417037399d",
        ["MOUTH", -32],
    ],
}


def fetch(relative, digest):
    url = f"https://raw.githubusercontent.com/ierehon1905/parcad/{VERSION}/{relative}"
    for i in range(3):
        try:
            raw = urlopen(url, timeout=60).read()
            assert (
                hashlib.sha1(
                    b"blob " + str(len(raw)).encode() + b"\0" + raw
                ).hexdigest()
                == digest
            )
            return raw
        except Exception:
            if i == 2:
                raise
            time.sleep(2)


def run(s, src, out):
    try:
        subprocess.run(
            [s.cmd, "reconstruct", str(src), str(out)], check=True, timeout=2150
        )
    except Exception:
        if (out / "parcad.log").exists():
            print((out / "parcad.log").read_text(errors="replace")[-800:])
        raise
    return json.loads((out / "Measurements.json").read_text())


def main(key):
    path, digest, (param, value) = FIXTURES[key]
    folder = OUT / ("Gallery-" + key)
    folder.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["LOCALAPPDATA"] = tmp
        s = Server()
        try:
            for _ in range(50):
                if s.call("cad_setup")["structuredContent"]["ready"]:
                    break
            else:
                raise RuntimeError("Engine provisioning incomplete")
            raw = fetch(path, digest)
            source = Path(tmp) / "benchmark.js"
            source.write_bytes(raw)
            original = Path(tmp) / "original"
            metrics = run(s, source, original)
            assert (
                metrics["stepVolume"] > 0
                and metrics["solids"] >= 1
                and param in metrics["parameters"]
            )
            assert metrics["pairClearance"] == "deferred"
            for name in ("views.png", "Reference.step", "Measurements.json"):
                shutil.copyfile(original / name, folder / name)
            # New process, anonymous STL, no path to the script or expected values.
            surface = Path(tmp) / "scan.stl"
            shutil.copyfile(original / "part.stl", surface)
            neutral = Path(tmp) / "sections"
            fit = run(s, surface, neutral)
            assert 0 < fit["triangles"] and len(fit["overlap"]) == 3
            assert 0 <= fit["p95mm"] < max(b - a for a, b in zip(*fit["bounds"]))
            for name in ("Comparison.png", "Sections.json", "Patterns.json", "Recovered.stl"):
                shutil.copyfile(neutral / name, folder / name)
            sections = json.loads((neutral / "Sections.json").read_text())
            sections["scale"][2] = 1.05
            draft = Path(tmp) / "new.json"
            draft.write_text(json.dumps(sections))
            resized = run(s, draft, Path(tmp) / "parametric")
            assert resized["triangles"] == fit["triangles"]

            def height(b):
                return b[1][2] - b[0][2]

            assert (
                abs(height(resized["bounds"]) / height(fit["recoveredBounds"]) - 1.05)
                < 0.0001
            )
            # The source branch is a separate control, never used to fit the section model.
            code, count = re.subn(
                r"(?m)^(const\s+" + param + r"\s*=\s*)-?\d+(?:\.\d+)?\s*;",
                lambda m: m.group(1) + str(value) + ";",
                raw.decode(),
            )
            assert count == 1
            source.write_text(code, encoding="utf-8")
            variant = Path(tmp) / "variant"
            changed = run(s, source, variant)
            assert (
                changed["parameters"][param] == value
                and value != metrics["parameters"][param]
            )
            assert (original / "part.stl").read_bytes() != (
                variant / "part.stl"
            ).read_bytes()
            shutil.copyfile(variant / "views.png", folder / "Variant.png")
            # Learn body transforms from two STEP files in isolation. Generate the
            # hidden reference only AFTER the prediction has been written.
            pair = Path(tmp) / "inputs"
            pair.mkdir()
            shutil.copyfile(original / "Reference.step", pair / "Start.step")
            shutil.copyfile(variant / "Reference.step", pair / "End.step")
            request = pair / "Pair.json"
            request.write_text(json.dumps(dict(format="xel-pair-1", fraction=0.5)))
            prediction = Path(tmp) / "prediction"
            motion = run(s, request, prediction)
            assert motion["solids"] > 0 and motion["fraction"] == 0.5
            tess = motion["meshing"]
            assert (
                len(tess["triangles"]) == 2
                and max(tess["triangles"]) <= 4000000
                and tess["deflectionMM"] <= 0.1
            )
            for name in ("Predicted.step", "Motion.json"):
                shutil.copyfile(prediction / name, folder / name)
            middle = (metrics["parameters"][param] + value) / 2
            code, count = re.subn(
                r"(?m)^(const\s+" + param + r"\s*=\s*)-?\d+(?:\.\d+)?\s*;",
                lambda m: m.group(1) + str(middle) + ";",
                raw.decode(),
            )
            assert count == 1
            source.write_text(code, encoding="utf-8")
            held = Path(tmp) / "middle"
            target = run(s, source, held)
            assert target["parameters"][param] == middle
            audit = pair / "Audit.json"
            audit.write_text(json.dumps(dict(format="xel-audit-1")))
            for src, dst in [
                (prediction / "Initial.stl", "Start"),
                (held / "part.stl", "Target"),
                (prediction / "Predicted.stl", "Predicted"),
            ]:
                shutil.copyfile(src, pair / (dst + ".stl"))
            check = Path(tmp) / "result"
            measured = run(s, audit, check)
            assert len(measured["overlap"]) == 3 and measured["p95mm"] >= 0
            shutil.copyfile(check / "Comparison.png", folder / "Midpoint.png")
            shutil.copyfile(held / "Reference.step", folder / "Target.step")
            data = dict(
                motion=motion,
                heldOut=measured,
                midpoint=middle,
                path=path,
                revision=VERSION,
                reference=metrics,
                parameter=param,
                edited=changed,
                independent=fit,
                resized=resized,
            )
            (folder / "Benchmark.json").write_text(json.dumps(data, indent=2))
            print("PASS", key, metrics["solids"], param, fit["overlap"], fit["p95mm"])
        finally:
            s.close()


if __name__ == "__main__":
    main(sys.argv[1])
