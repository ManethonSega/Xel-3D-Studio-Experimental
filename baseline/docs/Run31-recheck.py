"""Reopen one or more manufacturing archives from the Run 31 Windows workflow.

Usage: python docs/Run31-recheck.py path/to/archive.zip [more.zip ...]
Development dependencies: CadQuery, lib3mf, NumPy and SciPy.
This does not invoke a slicer. Re-exporting the 3MF is a separate check.
"""

import hashlib
import io
import json
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

import cadquery as cq
import lib3mf
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def check(path):
    archive = ZipFile(path)
    if "Assembly.step" not in archive.namelist():
        nested = next(n for n in archive.namelist() if n.endswith(".zip"))
        archive = ZipFile(io.BytesIO(archive.read(nested)))
    assert archive.testzip() is None
    report = json.loads(archive.read("Report.json"))

    def digest(name):
        return hashlib.sha256(archive.read(name)).hexdigest()

    assert report["passed"]
    assert report["stepHash"] == report["render"]["step"] == digest("Assembly.step")
    assert report["render"]["image"] == digest("Studio.png")
    assert report["printProject"]["sha256"] == digest("Plates/Xel.3mf")
    direction = report["outside"]["direction"]
    assert direction["fitted"] == json.loads(archive.read("Fitted.json"))["winner"]
    if "geometry" in direction:
        geo = direction["geometry"]
        assert geo["step"] == report["stepHash"]
        assert geo["image"] == digest("Geometry.png")
        assert len(geo["samples"]) == 3 and geo["sectionSegments"] > 0
    with tempfile.TemporaryDirectory() as work:
        def solids(member):
            target = Path(work, "model.step")
            target.write_bytes(archive.read(member))
            items = cq.importers.importStep(str(target)).solids().vals()
            assert items and all(item.isValid() for item in items)
            return items

        assembly = solids("Assembly.step")
        pieces = [s for n in archive.namelist()
                  if n.startswith("STEP/") and n.endswith(".step") for s in solids(n)]
        assert len(assembly) == len(pieces)
        positions = cdist([s.Center().toTuple() for s in assembly],
                          [s.Center().toTuple() for s in pieces])
        error = float(positions[linear_sum_assignment(positions)].max())
        volume = sum(s.Volume() for s in assembly)
        delta = abs(sum(s.Volume() for s in pieces) - volume) / volume
        assert error < .01 and delta < .0005
        project = Path(work, "project.3mf")
        project.write_bytes(archive.read("Plates/Xel.3mf"))
        wrapper = lib3mf.get_wrapper()
        model = wrapper.CreateModel()
        model.QueryReader("3mf").ReadFromFile(str(project))
        count = model.GetBuildItems().Count()
        assert count > 0
        print(path, len(assembly), "solids,", count, "build items,",
              error, "mm centre difference,", delta, "relative volume error")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for filename in sys.argv[1:]:
        check(Path(filename))
