"""Read the exported STEP only. Pass the original outer archive renamed Product-C.zip, etc.
For the seam test, pass Run30-Tide-T.zip and Run30-Tide-revised.zip individually.
"""

from pathlib import Path
import numpy as np
from zipfile import ZipFile
from io import BytesIO
import tempfile
import cadquery as cq
import sys

CASES = {
    "Coast": ("Canopy", 127.6),
    "Lamp": ("Shade", 101.0),
    "Iris": ("Vessel", -87.9),
    "Clock": ("Dial", -4.9),
    "Driver": ("Grip", 59.0),
}


def measure(p, name):
    part, z = CASES[name]
    a = ZipFile(p)
    if "Envelope.json" not in a.namelist():
        a = ZipFile(
            BytesIO(a.read(next(k for k in a.namelist() if k.endswith(".zip"))))
        )
    with tempfile.TemporaryDirectory() as work:
        file = a.extract("STEP/" + part + ".step", work)
        obj = cq.importers.importStep(file)
        wires = obj.section(z).val().Wires()
        pts = [
            np.array([v.toTuple()[:2] for v in w.positions(np.arange(512) / 512)])
            for w in wires
        ]
        if name == "Lamp":
            left = min(pts, key=lambda p: p[:, 0].mean())
            # Minor section extent via projection on the short principal axis.
            vals, vec = np.linalg.eigh(np.cov(left.T))
            return np.ptp(left @ vec[:, 0])
        body = max(pts, key=lambda p: np.ptp(p[:, 0]))
        if name == "Coast":
            return np.ptp(body[:, 1])
        radial = np.linalg.norm(body, axis=1)
        if name == "Driver":
            return np.percentile(radial, 97) - np.percentile(radial, 3)
        if name == "Iris":
            return np.ptp(body[:, 0])
        if name == "Clock":
            return np.percentile(radial[body[:, 0] < -50], 50) - 74


def verify(p):
    z = ZipFile(p)
    if "Assembly.step" not in z.namelist():
        z = ZipFile(
            BytesIO(z.read(next(a for a in z.namelist() if a.endswith(".zip"))))
        )
    with tempfile.TemporaryDirectory() as t:
        obj = cq.importers.importStep(z.extract("Assembly.step", t))
        assert obj.solids().size() == 1 and obj.val().isValid()
        b = obj.val().BoundingBox()
        assert abs(b.zlen - 28) < 0.001
        print(p, "height", b.zlen)
        assert (
            obj.intersect(cq.Workplane("XY").circle(19).extrude(28)).solids().size()
            == 0
        )
        print("pass bore")
        angles = np.arange(72) * np.pi / 36
        directions = np.stack([np.cos(angles), np.sin(angles)])

        def section(z):
            pts = [
                np.array([v.toTuple()[:2] for v in w.positions(np.arange(512) / 512)])
                for w in obj.section(z).val().Wires()
            ]
            outer = max(pts, key=lambda v: np.ptp(v[:, 0]))
            inner = min(pts, key=lambda v: np.ptp(v[:, 0]))
            assert np.max(np.abs(np.linalg.norm(inner, axis=1) - 19.5)) < 0.002
            return np.max(outer @ directions, axis=0)

        step = 0.10
        a, m, b = [section(14 + i * step) for i in [-1, 0, 1]]
        change = np.abs(
            np.degrees(np.arctan((m - a) / step) - np.arctan((b - m) / step))
        )
        print("angle change median max", np.median(change), change.max())


if __name__ == "__main__":
    for p in sys.argv[1:]:
        name = Path(p).stem.replace("Run30-", "").split("-")[0]
        if name == "Tide":
            verify(p)
        else:
            print(Path(p).stem, measure(p, name), flush=True)
