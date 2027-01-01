"""Run 9 and 10 acceptance. Only Xel creates the CAD, mesh, motion, corrections and result fields."""

import json, tempfile, os, math, zipfile, io, base64, hashlib, struct
from assembly_check import Server, asset, invoke, setup, start as vise, OUT
import lib3mf
from playwright.sync_api import expect

PARAMS = dict(
    material="Custom", E=2000, nu=0.3, layers="Z", ratio=1, allowable=25, layerLimit=12, newtons=10
)


def study(server, case, model=None, **change):
    args = dict(PARAMS, case=case)
    if model:
        args.update(project=model["project"], base=model["revision"])
    args.update(change)
    r = server.call("structural", action="solve", **args)
    while r["structuredContent"].get("ready") is False:
        r = server.call("structural", action="status", job=r["structuredContent"]["job"])
    data = r["structuredContent"]
    a = data.get("structural", data)
    if a["status"] == "screening":
        f = a["fine"]
        assert f["residual"] < 1e-6 and f["elements"] > a["coarse"]["elements"]
        assert f["displacement"] > 0 and f["peak"] >= f["p95"] > 0
        if f["factor"] is not None:
            assert f["eigenResidual"] < 1e-4 and f["factor"] > 0
        print("PASS", case, f["elements"], f["peak"], f["displacement"], f["factor"], flush=True)
        if model:
            assert a["stepHash"] == model["asset"] and a["revision"] == model["revision"]
            field = json.loads(asset(server, a["field"]))
            assert len(base64.b64decode(field["vertices"])) == 4 * f["dofs"]
            assert len(base64.b64decode(field["faces"])) == 3 * len(base64.b64decode(field["stress"]))
            assert len(base64.b64decode(field["mode"])) == 4 * f["dofs"]
            assert len(base64.b64decode(field["amplitude"])) == len(base64.b64decode(field["stress"]))
    return a, r


def cases(s):
    setup(s)
    data = {}
    for name in ("beam", "column", "panel", "joined"):
        data[name] = study(s, name, **({"seamRatio": 0.1} if name == "joined" else {}))[0]
    I = 10 * 8**3 / 12
    beam = data["beam"]["fine"]
    col = data["column"]["fine"]
    close = lambda v, ref, tol: abs(v / ref - 1) < tol
    assert close(beam["loadDisplacement"], 10 * 100**3 / (3 * 2000 * I), 0.06)
    probe = beam["probe"]
    theory = 10 * (100 - probe["x"]) * (probe["z"] - 4) / I
    print("Bending stress probe", probe, "analytical", theory, flush=True)
    assert close(probe["sigmaXX"], theory, 0.08)
    assert close(col["criticalN"], math.pi**2 * 2000 * I / (2 * 100) ** 2, 0.06)
    assert close(col["loadDisplacement"], 10 * 100 / (80 * 2000), 0.02)
    assert data["joined"]["fine"]["displacement"] > 1.1 * data["panel"]["fine"]["displacement"]
    assert data["joined"]["connections"][0]["status"] == "inconclusive"
    assert study(s, "joined")[0]["status"] == "inconclusive"
    for extra in [dict(newtons=0), dict(nu=0.5), dict(ratio=-1), dict(E=0)]:
        assert study(s, "beam", **extra)[0]["status"] == "rejected"
    p = s.call(
        "cad_part",
        action="build",
        engine="cadquery",
        title="Test bar",
        program='part = cq.Workplane("XY").box(50,12,10)',
        checks=[dict(metric="height", target=10)],
    )["structuredContent"]

    def bar(**kw):
        return study(s, "solid", p, **dict(dict(fixed="-X", loaded="+X", direction="-X"), **kw))[0]

    simple = bar()
    double = bar(newtons=20)
    assert close(double["fine"]["displacement"], simple["fine"]["displacement"] * 2, 1e-5)
    assert close(double["fine"]["peak"], simple["fine"]["peak"] * 2, 1e-5)
    assert close(double["fine"]["factor"] * 2, simple["fine"]["factor"], 1e-5)
    weak = bar(layers="X", ratio=0.6, allowable=0.05)
    assert weak["fine"]["displacement"] > simple["fine"]["displacement"] * 1.35
    assert "Assumed stress threshold exceeded." in weak["limits"]
    assert bar(loaded="-X")["status"] == "rejected"
    s.call("structural", action="solve", case="solid", project=p["project"], base=99, bad=True, **PARAMS)
    s.call("structural", action="open", project=p["project"], base=1, study="f" * 64, bad=True)
    s.call("structural", action="status", job="none", bad=True)
    (OUT / "References.json").write_text(json.dumps(data, indent=2))
    print(
        "PASS beam, column, intact and joined panels, force scaling, orientation, limits and rejected inputs",
        flush=True,
    )
    return simple


def car(s):
    setup(s)
    reject = invoke(s, action="test", kind="car", clearance=0.05)["structuredContent"]
    assert not reject["passed"] and "clearance" in reject["reason"]
    small = invoke(s, action="test", kind="car", bed=[60, 80, 150])["structuredContent"]
    assert not small["passed"] and "one plate" in small["reason"]
    r = invoke(s, action="correct", kind="car", clearance=0.05)
    m = r["structuredContent"]
    assert m.get("saved"), str(m)[:300]
    a = m["mechanism"]
    assert len(a["components"]) == 3 and len(a["joints"]) == 2 and len(a["pairs"]) == 3
    assert a["radialMin"] == 0.7 and a["axialGap"] == 0.8 and a["printInPlace"]
    assert all(v["degrees"] == 360 for v in a["motions"].values())
    assert len(a["corrections"]) == 1
    data = b"".join(asset(s, key) for key in a["archive"])
    assert hashlib.sha256(data).hexdigest() == a["archiveHash"]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None and z.read("Assembly.step") == asset(s, m["asset"])
        assert len([n for n in z.namelist() if n.endswith(".stl")]) == 1
        model = lib3mf.get_wrapper().CreateModel()
        reader = model.QueryReader("3mf")
        reader.SetStrictModeActive(True)
        reader.ReadFromBuffer(z.read("Plates/Xel.3mf"))
        it = model.GetMeshObjects()
        assert not reader.GetWarningCount() and it.MoveNext()
        obj = it.GetCurrentMeshObject()
        assert obj.IsManifoldAndOriented() and not it.MoveNext()
        triangles = list(struct.iter_unpack("<12fH", z.read("STL/Rover.stl")[84:]))
        parent = {}

        def root(p):
            while parent.setdefault(p, p) != p:
                parent[p] = parent[parent[p]]
                p = parent[p]
            return p

        for t in triangles:
            for j in (6, 9):
                parent[root(t[j : j + 3])] = root(t[3:6])
        shells = {root(p) for p in list(parent)}
        assert len(shells) == 3 and all(
            abs(min(p[2] for p in parent if root(p) == key)) < 1e-4 for key in shells
        )
    (OUT / "Xel-Rover.zip").write_bytes(data)
    print(
        "PASS two captive axles, clearance correction, bed rejection, grouped 3MF and three grounded STL shells",
        flush=True,
    )
    return r


def example(s, case):
    m = (vise(s) if case == "jaw" else car(s))["structuredContent"]
    a, r = study(
        s,
        case,
        m,
        material="PETG",
        newtons=100 if case == "jaw" else 20,
        layers="X" if case == "jaw" else "Z",
        ratio=0.7,
    )
    assert (
        a["status"] == "screening"
        and a["fine"]["factor"]
        and a["strength"] == "inconclusive"
        and a["connections"]
    ), str(a)[:350]
    assert len(a["fine"]["supportCenters"]) == (2 if case == "roof" else 1)
    assert a["initial"]["elements"] < a["coarse"]["elements"]
    assert a["fine"]["factor"] > a["stressThresholdMultiplier"]
    assert any("stress threshold precedes" in msg for msg in a["limits"])
    (OUT / (case + ".json")).write_text(json.dumps(a, indent=2))
    (OUT / (case + "-field.json")).write_bytes(asset(s, a["field"]))
    return r


def reopen(s, a):
    r = s.call("structural", action="open", project=a["project"], base=a["revision"], study=a["id"])[
        "structuredContent"
    ]
    assert r["structural"] == a
    print("PASS checked study recovered after restart", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Xel structure ") as d:
        os.environ["LOCALAPPDATA"] = d
        s = Server()
        try:
            a = cases(s)
        finally:
            s.close()
        s = Server()
        try:
            reopen(s, a)
        finally:
            s.close()


def start(s):
    return example(s, "roof")


def exercise(page, ui, initial, server, saved):
    expect.set_options(timeout=30000)
    page.set_default_timeout(120000)
    page.set_viewport_size({"width": 1240, "height": 920})

    def loc(q):
        return ui.locator("#studioHost " + q)

    def act(key):
        loc('[data-act="' + key + '"]').click()

    def snap(label):
        page.wait_for_timeout(600)
        loc(".page").screenshot(path=OUT / (label + ".png"))
        return loc("#world").screenshot()

    def plots(label):
        expect(loc("#feaNumbers")).to_contain_text("Peak von Mises")
        expect(loc("#feaNumbers")).to_contain_text("Buckling factor")
        stress = snap(label + "-stress")
        act("plot:travel")
        loc("#mag").fill("25")
        expect(loc("#magValue")).to_have_text("×25")
        travel = snap(label + "-travel")
        act("plot:mode")
        expect(loc(".page")).to_contain_text("Normalized mode")
        mode = snap(label + "-mode")
        assert stress != travel and mode != travel and mode != stress

    def improve_case(case, baseline):
        source = baseline["project"]
        old = baseline["stepHash"]
        server.call("improve", action="apply", project=source, base=42, study=baseline["id"], bad=True)
        reject = server.call(
            "improve", action="apply", project=source, base=1, study=baseline["id"], maxAddedPercent=0
        )["structuredContent"]
        assert reject["saved"] == False
        act("trial:stress")
        loc("#optPriority").select_option("stiffness")
        act("optimize:apply")
        for _ in range(135):
            page.wait_for_timeout(5000)
            if loc("#improvementReport").count():
                break
            if loc("#optProgress").count():
                message = loc("#optProgress").inner_text()
                print("Search", case, message, flush=True)
                if not message.startswith(("Checking", "Checks")):
                    raise AssertionError(message)
        expect(loc("#improvementReport")).to_contain_text("Reprint", timeout=30000)
        expect(loc("#feaSource")).to_contain_text("R2")
        snap(case + "-comparison")
        model = server.call("design_model", action="open", project=source)["structuredContent"]
        im = model["improvement"]
        assert im["sourceHash"] == old and im["sourceRevision"] == 1 and model["revision"] == 2
        assert model["asset"] != old and im["winner"]["stepHash"] == model["asset"]
        assert (
            im["winner"]["displacement"] < im["before"]["displacement"] * 0.95
            and im["winner"]["coarseGainPercent"] > 0
        )
        assert (
            im["winner"]["peak"] < im["before"]["peak"] and im["winner"]["factor"] > im["before"]["factor"]
        )
        assert len(im["candidates"]) == 2 and im["candidates"][0] == im["winner"]
        assert (
            server.call("design_model", action="open", project=source, revision=1)["structuredContent"][
                "asset"
            ]
            == old
        )
        a = server.call("structural", action="open", project=source, base=2, study=im["study"])[
            "structuredContent"
        ]["structural"]
        assert a["stepHash"] == model["asset"]
        for k in [
            "newtons",
            "E",
            "nu",
            "layers",
            "ratio",
            "allowable",
            "layerLimit",
            "material",
            "case",
            "fixed",
            "loaded",
            "direction",
        ]:
            assert a["assumptions"][k] == baseline["assumptions"][k]
        for k in ("loadArea", "fixedArea"):
            assert abs(a["fine"][k] - baseline["fine"][k]) < 0.001
        mech = model["mechanism"]
        assert (
            mech["passed"]
            and len(mech["plates"]) == 1
            and mech["spec"]["reinforcement"] == im["winner"]["value"]
        )
        if case == "jaw":
            assert (
                len(mech["pairs"]) == 36
                and mech["poses"] == 113
                and mech["radialMin"] > 0.35
                and len(im["reprint"]) == 2
            )
        else:
            assert (
                mech["rotation"] == 360
                and mech["printInPlace"]
                and len(im["reprint"]) == 3
                and mech["spec"]["style"] == "speedster"
            )
        data = b"".join(asset(server, k) for k in mech["archive"])
        assert hashlib.sha256(data).hexdigest() == mech["archiveHash"]
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            assert (
                z.testzip() is None
                and hashlib.sha256(z.read("Assembly.step")).hexdigest() == model["asset"]
            )
            for name in z.namelist():
                if name.endswith(".3mf"):
                    m = lib3mf.get_wrapper().CreateModel()
                    reader = m.QueryReader("3mf")
                    reader.SetStrictModeActive(True)
                    reader.ReadFromBuffer(z.read(name))
                    it = m.GetMeshObjects()
                    count = 0
                    while it.MoveNext():
                        assert it.GetCurrentMeshObject().IsManifoldAndOriented()
                        count += 1
                    assert count == (11 if case == "jaw" else 1) and not reader.GetWarningCount()
        (OUT / (case + "-print.zip")).write_bytes(data)
        (OUT / (case + "-before.json")).write_text(json.dumps(baseline, indent=2))
        (OUT / (case + "-after.json")).write_text(json.dumps(a, indent=2))
        (OUT / (case + "-comparison.json")).write_text(json.dumps(im, indent=2))
        (OUT / (case + "-after-field.json")).write_bytes(asset(server, a["field"]))
        act("trial:drive")
        loc("#travel").fill("56" if case == "jaw" else "150")
        expect(loc("#angle")).to_contain_text("56" if case == "jaw" else "150")
        snap(case + "-improved")
        saved.unlink(missing_ok=True)
        act("capture")
        for _ in range(120):
            if saved.exists():
                break
            page.wait_for_timeout(250)
        assert saved.read_bytes().startswith(b"\x89PNG")
        (OUT / (case + "-view.png")).write_bytes(saved.read_bytes())
        print(
            "PASS automatic reinforcement",
            case,
            "gain",
            im["winner"]["gainPercent"],
            "added",
            im["winner"]["addedPercent"],
            "peak",
            a["fine"]["peak"],
            "deflection",
            a["fine"]["displacement"],
            "factor",
            a["fine"]["factor"],
            flush=True,
        )

    expect(loc("#feaSource")).to_contain_text("Chassis", timeout=120000)
    plots("roof")
    act("trial:drive")
    expect(loc(".page")).to_contain_text("Wheel rotation")
    loc("#travel").fill("90")
    expect(loc("#angle")).to_contain_text("90")
    snap("Rover")
    act("trial:stress")
    loc("#fea-newtons").fill("40")
    act("solve")
    expect(loc("#feaSource")).to_contain_text("40 N", timeout=170000)
    saved.unlink(missing_ok=True)
    act("studyFile")
    for i in range(120):
        if saved.exists():
            break
        page.wait_for_timeout(250)
    result = json.loads(saved.read_bytes())
    original = initial["structuredContent"]["structural"]
    assert abs(result["fine"]["peak"] / original["fine"]["peak"] - 2) < 1e-4
    page.set_viewport_size({"width": 375, "height": 750})
    assert loc(".page").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
    page.set_viewport_size({"width": 1240, "height": 920})
    print(
        "PASS interactive rover rotation, 3 result maps, load change, narrow layout and report", flush=True
    )
    improve_case("roof", result)
    jaw = example(server, "jaw")
    page.evaluate(
        """params=>document.querySelector("iframe").contentWindow.postMessage(
            {jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",
        jaw,
    )
    expect(loc("#feaSource")).to_contain_text("RightJaw", timeout=120000)
    plots("jaw")
    act("trial:drive")
    expect(loc(".page")).to_contain_text("Jaw opening")
    loc("#travel").fill("56")
    expect(loc("#angle")).to_have_text("56 mm")
    print("PASS vise stress, displacement and buckling maps and return to motion", flush=True)

    improve_case("jaw", jaw["structuredContent"]["structural"])
