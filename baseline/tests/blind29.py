"""First blind benchmark. Test-only fixture builder runs outside the solver.
All dimensions in mm. Compare with the untouched endpoint, P95 <= 0.1 mm,
at least 0.01 mm improvement, worst sample <= 0.2 mm, stable body count.
"""

from pathlib import Path
import sys, os, json, shutil, tempfile, subprocess, hashlib

FROZEN = "29aa5a210dffa454f3875a1f77552a841fba5c3f"


def fixture(key, x, y, dest):
    import cadquery as cq

    def grip():
        return (
            cq.Workplane("XY")
            .ellipse(18, 10)
            .workplane(offset=6)
            .center(2, 1)
            .ellipse(20, 11)
            .workplane(offset=7)
            .center(-3, 1)
            .ellipse(14, 8)
            .workplane(offset=3)
            .center(-2, 0)
            .ellipse(7, 4)
            .loft()
            .val()
        )

    if key == "Jig":
        # A family of short drill guides of changing stock thickness.
        parts = [
            cq.Workplane("XY")
            .box(70, 24, 8 + x * 1.5, centered=(True, True, False))
            .faces(">Z")
            .workplane()
            .pushPoints([(-21, 0), (0, 0), (21, 0)])
            .hole(6)
            .val()
        ]
    elif key == "Rest":
        parts = [grip().scale(1 + x * 0.15)]
    else:
        rail = cq.Workplane("XY").box(90, 60, 6).val()
        base = cq.Workplane("XY").box(46, 45, 5).val().translate((12 * x, 0, 5.5))
        top = grip().translate((12 * x, 8 * y, 8))
        parts = [rail, base, top]
        if x == 1:
            parts.reverse()
    shape = cq.Compound.makeCompound(parts)
    assert shape.isValid()
    shape.exportStep(str(dest) + ".step")
    assert shape.exportStl(
        str(dest) + ".stl", 0.035, 0.12, relative=False, parallel=False
    )


def test(key):
    from gallery_check import run
    from workflow import Server, OUT

    root = OUT / ("Unseen-" + key)
    root.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["LOCALAPPDATA"] = tmp
        server = Server()
        try:
            for i in range(65):
                if server.call("cad_setup")["structuredContent"]["ready"]:
                    break
            else:
                raise RuntimeError("Engine check incomplete")
            exe = (
                next(Path(tmp).glob("**/Engines/*/py/python.exe"))
                if os.name == "nt"
                else sys.executable
            )

            def prepare(x, y, name):
                subprocess.run(
                    [exe, __file__, key, str(x), str(y), str(root / name)], check=True
                )

            prepare(0, 0, "Start")
            prepare(1, 0, "End")
            trials = [(0.4, 0)]
            if key == "Carriage":
                prepare(0, 1, "Other")
                trials += [(0, 0.65), (0.4, 0.65)]
            src = root / "Pair.json"
            results = []
            for i, (x, y) in enumerate(trials):
                src.write_text(
                    json.dumps(
                        dict(format="xel-multi-1", fractions=[x, y])
                        if key == "Carriage"
                        else dict(format="xel-pair-1", fraction=x)
                    )
                )
                stage = root / f"Trial{i}"
                pred = run(server, src, stage)
                digest = hashlib.sha256(
                    (stage / "Predicted.step").read_bytes()
                ).hexdigest()
                print("Frozen prediction", digest, flush=True)
                prepare(x, y, f"Trial{i}/Target")
                shutil.copyfile(stage / "Initial.stl", stage / "Start.stl")
                audit = stage / "Audit.json"
                audit.write_text(json.dumps(dict(format="xel-audit-1")))
                score = run(server, audit, stage / "check")
                assert (
                    digest
                    == hashlib.sha256(
                        (stage / "Predicted.step").read_bytes()
                    ).hexdigest()
                )
                passed = (
                    score["p95mm"] <= 0.1
                    and score["baseline95"] - score["p95mm"] >= 0.01
                    and score["worstSampleMM"] <= 0.2
                    and pred["unresolved"] == pred["unmatchedTargets"] == 0
                    and pred["solids"] == (3 if key == "Carriage" else 1)
                )
                results.append(
                    dict(
                        settings=[x, y],
                        prediction=digest,
                        metrics=score,
                        model=pred,
                        passed=passed,
                    )
                )
                (root / "Scores.json").write_text(
                    json.dumps(
                        dict(
                            firstBuild=FROZEN,
                            build=os.getenv("GITHUB_SHA", "development"),
                            retest=True,
                            trials=results,
                        ),
                        indent=2,
                    )
                )
                print("Assessment", key, x, y, passed, score["p95mm"], flush=True)
            assert all(t["passed"] for t in results), results
            if key == "Carriage":
                # Numerical noise should be tolerated, finite rotation still rejected.
                recipe = json.loads((stage / "Motion.json").read_text())
                idx = next(
                    i
                    for i, op in enumerate(recipe["controls"][1])
                    if op["mode"] == "fitted"
                )
                recipe["controls"][1][idx]["rotation"] = [0.0, 0.0, 0.1]
                invalid = root / "Check.json"
                invalid.write_text(json.dumps(recipe))
                err = subprocess.run(
                    [server.cmd, "reconstruct", str(invalid), str(root / "Invalid")],
                    capture_output=True,
                    timeout=100,
                )
                assert (
                    err.returncode != 0
                    and b"Shared non-linear dependency" in err.stderr
                )
                assert not (root / "Invalid" / "Predicted.step").exists()
            features = root / "Feature.json"
            features.write_text(json.dumps(dict(format="xel-features-1")))
            evidence = run(server, features, root / "Features")
            if key == "Jig":
                assert (
                    sum(
                        h["matched"] and abs(h["diameter"] - 6) < 0.01
                        for h in evidence["bores"]
                    )
                    == 3
                ), evidence
            if key in ("Rest", "Jig"):
                # Separate curved and mixed mesh trials using only the triangles.
                shutil.copyfile(root / "Start.stl", root / "Input.stl")
                spec = root / "Fit.json"
                spec.write_text(json.dumps(dict(format="xel-recover-1", seconds=300)))
                report = run(server, spec, root / "SurfaceFit")
                assert (
                    len(report["attempts"]) == 2
                    and report["attempts"][1]["method"] == "Surface"
                )
            print("Trials complete", flush=True)
        finally:
            server.close()


if __name__ == "__main__":
    if len(sys.argv) == 5:
        fixture(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), Path(sys.argv[4]))
    else:
        test(sys.argv[1])
