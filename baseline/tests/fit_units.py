"""Run with Xel's installed Python on Windows, or the development CAD environment."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "native"))
sys.argv.append("unused")
import numpy as np
from itertools import product
import artfit, surfaces


def refuses(f):
    try:
        f()
    except ValueError:
        return
    raise AssertionError("Expected refusal")


xyz = np.array(list(product([-2, 2], repeat=3)), float)
uv = 150 * xyz[:, :2] / (xyz[:, 2:] + 10) + 100
data = dict(xyz=xyz, pixels=uv, focalPx=150)
cal = artfit.calibrate(dict(camera=data), (200, 200))
assert cal["rmsPx"] < 0.001
assert np.max(abs(artfit.project(xyz[None], cal)[0, :, :2] + 100 - uv)) < 1e-4
uv[0, 0] += 45
refuses(lambda: artfit.calibrate(dict(camera=data), (200, 200)))
controls = np.array([[0, 0, z, 12, 11, 0] for z in range(0, 35, 5)], float)
samples = surfaces.sections(controls, "bezierC2")
assert np.allclose(samples[:, 2], np.linspace(0, 30, 13))
controls[5, 3] += 1
refuses(lambda: surfaces.sections(controls, "bezierC2"))
op = dict(
    type="skin",
    sections=controls.tolist(),
    curve="bspline",
    frame="XY",
    walls=[1.6, 1.8, 2, 2.4, 2, 1.6, 1.5],
)
shell = surfaces.skin(op, {})
for h in (0.45, -0.4):
    variant = surfaces.skin(
        dict(
            op,
            cage=[[1, 3, 2, 0.8, 0.2]],
            relief=[dict(height=h, width=0.24, repeat=4, turns=0.12)],
        ),
        {},
    )
    assert variant.isValid() and (variant.Volume() - shell.Volume()) * h > 0
refuses(
    lambda: surfaces.skin(dict(op, relief=[dict(height=-4, width=0.22, repeat=6)]), {})
)
print(
    "PASS calibrated projection, bad correspondences, C2 joins, B-spline shell, cage, relief and engraving"
)


def check_reconstruction():
    import cadquery as cq
    import reconstruct as rc
    import os, tempfile
    from PIL import Image, ImageDraw
    from types import SimpleNamespace
    from manufacture import mesh_of

    old = os.getcwd()
    with tempfile.TemporaryDirectory() as work:
        try:
            os.chdir(work)
            image = Image.new("RGB", (300, 300), "white")
            ImageDraw.Draw(image).ellipse((20, 60, 280, 240), "black")
            image.save("target0.png")
            ring = cq.Workplane("XY").circle(42).circle(33).extrude(6).val()
            stem = (
                cq.Workplane("XY")
                .ellipse(18, 9)
                .workplane(offset=15)
                .ellipse(22, 12)
                .workplane(offset=17)
                .ellipse(12, 9)
                .loft()
                .val()
            )
            for item, hole in [(ring, True), (stem, False)]:
                tri = mesh_of(item)
                data = SimpleNamespace(
                    plan=dict(
                        forms=[dict(name="Tool", shape={})],
                        direction=dict(views=[dict(eye=[0, -1, 0.4])]),
                    ),
                    mesh={"Tool": tri},
                    tools={"Tool": (None, None, item)},
                    fitted_mesh={"Tool": tri},
                )
                for mode in rc.MODES:
                    forms, notes = rc.propose(data, mode, dict(forms=["Tool"]))
                    assert "volumeRatio" in notes["Tool"], notes
                    rebuilt = rc.build(forms[0]["shape"])
                    assert rebuilt.isValid()
                    assert (
                        abs(
                            notes["Tool"]["volumeRatio"]
                            - rebuilt.Volume() / item.Volume()
                        )
                        < 1.0e-6
                    )
                    if hole:
                        assert notes["Tool"]["construction"] == "revolution"
                        assert (
                            rebuilt.intersect(
                                cq.Workplane("XY").circle(32.999).extrude(6).val()
                            ).Volume()
                            < 0.0001
                        )
                        assert any(
                            abs(e.radius() - 33) < 0.00001
                            for e in rebuilt.Edges()
                            if e.geomType() == "CIRCLE"
                        )
                refuses(
                    lambda: rc.verify_locks(
                        item, rebuilt, dict(locks=[[-50, -50, -1, 50, 50, 50]])
                    )
                )
                rc.verify_locks(item, rebuilt, dict(locks=[[48, 48, 1, 49, 49, 2]]))
        finally:
            os.chdir(old)
    print("PASS resection, repeatable profiles, exact bore and locked volume")


check_reconstruction()
