"""Bounded Blender jobs. Only this package's fixed worker can run."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

import cadquery as cq
import numpy as np
from mechanics import require
import live


def invoke(data):
    engine = os.environ.get("XEL_BLENDER")
    require(engine, "Enable studioRender for organic features.")
    Path("task.json").write_text(json.dumps(data, allow_nan=False))
    result = Path("result.json")
    result.unlink(missing_ok=True)
    env = dict(os.environ)
    env.update(
        {
            k: str(Path("settings").absolute())
            for k in (
                "BLENDER_USER_CONFIG",
                "BLENDER_USER_SCRIPTS",
                "BLENDER_USER_EXTENSIONS",
            )
        }
    )
    proc = subprocess.run(
        [
            engine,
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--threads",
            "4",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).with_name("atelier_worker.py").absolute()),
        ],
        capture_output=True,
        timeout=360,
        env=env,
    )
    if proc.returncode or not result.exists():
        msg = (proc.stdout + proc.stderr).decode(errors="replace")
        err = [
            s for s in msg.splitlines() if "Error:" in s and "script failed" not in s
        ]
        raise ValueError(
            "Blender could not finish. "
            + (
                err[-1][:190]
                if err
                else "Check the local installation and feature bounds."
            )
        )
    return json.loads(result.read_text())


def organic(op, p):
    from artwork import scalar

    kind = op["type"]
    rows = op["sections"] if kind == "petal" else op["balls"]
    require(2 <= len(rows) <= 12, "Use 2 to 12 control rows")
    values = np.array([[scalar(x, p) for x in row] for row in rows], float)
    require(
        values.shape == (len(rows), 6 if kind == "petal" else 4)
        and np.max(np.abs(values)) <= 1000,
        "Check control dimensions",
    )
    if kind == "petal":
        from fidelity import guide

        guide(op, values)
        require(
            np.min(values[:, 3:5]) >= 0.15 and np.min(np.diff(values[:, 2])) > 0.05,
            "Use increasing Z and positive section radii",
        )
    else:
        require(np.min(values[:, 3]) >= 0.5, "Invalid sphere radii")
    blend = float(op.get("blend", 2))
    require(0.01 <= blend <= 50, "Blend must be between 0.01 and 50 mm")
    live.emit("Shaping the outer surface in Blender")
    response = invoke(dict(kind=kind, rows=values.tolist(), blend=blend))
    wires = []
    for row in response["sections"]:
        if kind == "petal":
            x, y, z, a, b, rot = row
            require(min(a, b) > 0.1, "Curve pinches closed")
            wire = (
                cq.Workplane("XY")
                .ellipse(a, b)
                .val()
                .rotate((0, 0, 0), (0, 0, 1), rot)
                .translate((x, y, z))
            )
        else:
            wire = cq.Wire.assembleEdges(
                [cq.Edge.makeSpline([cq.Vector(*pt) for pt in row], periodic=True)]
            )
        wires.append(wire)
    # Preserve the shared profile seam. Automatic wire matching can undo twist.
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections

    loft = BRepOffsetAPI_ThruSections(True, bool(op.get("ruled", False)))
    loft.CheckCompatibility(False)
    for wire in wires:
        loft.AddWire(wire.wrapped)
    loft.Build()
    require(loft.IsDone(), "Cannot interpolate these controls")
    solid = cq.Solid(loft.Shape())
    require(solid.isValid() and solid.Volume() > 0, "Revise curve or field sections")
    return solid


def capture(tri, colors, index, art):
    # Keep render input beside the tested candidate, never in the print archive.
    names = list(tri)
    require(sum(len(t) for t in tri.values()) <= 1600000, "Scene too large")
    np.savez(
        "scene%d.npz" % index, *[np.asarray(tri[k], dtype=np.float32) for k in names]
    )
    data = dict(
        kind="render",
        index=index,
        names=names,
        colors=[
            colors.get(
                k, ("#237c76", "#40566c", "#e98736", "#72bcae", "#c5ced4")[i % 5]
            )
            for i, k in enumerate(names)
        ],
        eye=art.get("eye", [1.25, -1.7, 1.05]),
        roll=art.get("roll", 0),
    )
    Path("scene%d.json" % index).write_text(json.dumps(data))


def finish(report):
    if not report.get("passed"):
        return report
    index = report.get("artwork", {}).get("chosen", 0)
    live.emit("Rendering checked surfaces with Cycles")
    job = json.loads(Path("scene%d.json" % index).read_text())
    result = invoke(job)
    image = Path("Studio.png")
    result.update(
        image=hashlib.sha256(image.read_bytes()).hexdigest(),
        step=report["stepHash"],
        engine="Blender Cycles",
    )
    report["render"] = result
    with zipfile.ZipFile("Print.zip") as src, zipfile.ZipFile(
        "rendered.zip", "w", zipfile.ZIP_DEFLATED
    ) as out:
        original = json.loads(src.read("Report.json"))
        original["render"] = result
        original["spec"]["studioRender"] = True
        report["spec"]["studioRender"] = True
        for n in src.namelist():
            if n != "Report.json":
                out.writestr(n, src.read(n))
        out.writestr("Report.json", json.dumps(original, indent=2))
        out.write(image)
    os.replace("rendered.zip", "Print.zip")
    return report
