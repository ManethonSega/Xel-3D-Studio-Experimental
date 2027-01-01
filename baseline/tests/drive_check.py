"""Black-box acceptance. Request functions and dimensions, never supply a gear solution."""

import hashlib, io, json, math, zipfile
import lib3mf
from playwright.sync_api import expect
from assembly_check import invoke, setup, OUT, asset

WINCH = dict(kind="transmission", terminal="drum", ratio=4, direct=True, backstop=True, pull=12)
IRIS = dict(kind="iris", aperture=32, blades=8)


def build(s, brief):
    v = invoke(s, action="correct", **brief)
    m = v["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:310]
    return v


def start(s):
    setup(s)
    return build(s, IRIS)


def check_zip(data, m, case):
    a = m["mechanism"]
    sha = lambda b: hashlib.sha256(b).hexdigest()
    assert a["archiveHash"] == sha(data)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert not z.testzip() and not any(k.endswith(".gcode") for k in z.namelist())
        assert sha(z.read("Assembly.step")) == m["asset"] == a["stepHash"]
        r = json.loads(z.read("Report.json"))
        assert r["spec"] == a["spec"] and r["passed"]
        f = r["fabrication"]
        assert sha(z.read("Xel.ini")) == f["processHash"] and f["filamentMM"] > 0
        names = set(c["name"] for c in r["components"])
        assert set(r["insertion"]) == names and r["insertion"] == r["removal"][::-1]
        assert len(r["pairs"]) == len(names) * (len(names) - 1) // 2 and r["collisionTests"] > 1000
        for n in names:
            assert len(z.read("STEP/" + n + ".step")) > 1000
            assert len(z.read("STL/" + n + ".stl")) > 84
        from assembly_check import project
        b, records=project(z)
        assert len(f["plates"])==len(records)
        for plate in f["plates"]:
            assert plate["layers"]>0 and records[plate["file"]]["modelHash"]==plate["modelHash"]
        count = 0
        model = lib3mf.get_wrapper().CreateModel()
        reader = model.QueryReader("3mf")
        reader.SetStrictModeActive(True)
        reader.ReadFromBuffer(b)
        assert not reader.GetWarningCount()
        it = model.GetMeshObjects()
        while it.MoveNext():
            assert it.GetCurrentMeshObject().IsManifoldAndOriented()
            count += 1
        assert count == len(names) == len(f["orientations"])
        if "iris" in r:
            i = r["iris"]
            assert i["closedMM2"] == 0 and math.isclose(
                i["openMM2"], math.pi * i["diameter"] ** 2 / 4, rel_tol=0.0001
            )
            assert i["stopTests"] == 2 and i["layerGap"] > 2 * r["spec"]["tolerance"]
            assert all(y[2] >= x[2] for x, y in zip(i["samples"], i["samples"][1:]))
            assert len([n for n in names if n.startswith("Leaf")]) == i["leaves"]
            print("IRIS", i["diameter"], i["leaves"], i["ringDegrees"], i["openMM2"])
        else:
            g = r["train"]
            l = r["load"]
            q = r["spec"]
            assert g["candidates"] > 1 and g["ring"] == g["sun"] + 2 * g["planet"]
            assert (g["ring"] + g["sun"]) % g["count"] == 0
            assert g["meshPoses"] >= g["count"] * 96 and g["flankTests"] == g["meshPoses"] * 5
            assert min(g["contactRatios"]) > 1 and g["pitchBacklashBounds"][0] > 2 * q["tolerance"]
            assert math.isclose(g["low"], 1 + g["ring"] / g["sun"]) and math.isclose(
                g["low"], q["ratio"]
            )
            assert g["steps"] >= 97 * g["modes"]
            assert all(
                l[x]["stressMPa"] <= l["limitMPa"] + 0.001 and l[x]["deflectionMM"] <= 0.15
                for x in ("spindle", "base", "face", "pin")
            )
            assert l["guideDeflectionMM"] <= 0.2 and 0 < l["bearingMPa"] < l["limitMPa"]
            if case == "winch":
                assert g["direct"] and g["modes"] == 2 and g["selectorOverlapMM2"] > 0
                assert math.isclose(
                    l["lowInputNmm"] * q["ratio"] * q["efficiency"], q["pull"] * q["radius"]
                )
                assert l["directMeshN"] > l["lowMeshN"] and len(r["corrections"]) >= 3
                p = r["ratchet"]
                assert p["reverseBlocked"] and p["releaseGapMM"] > 0 and max(p["rise"]) < p["strokeMM"]
                assert p["springMPa"] <= l["limitMPa"] and p["noseMPa"] <= l["limitMPa"]
            else:
                assert not r["ratchet"] and "Flange" in names and "Drum" not in names and g["modes"] == 1
            print(
                "TRAIN", case, g["sun"], g["planet"], g["ring"], g["count"], g["module"], g["flankTests"]
            )
    (OUT / ("Motion-" + case + ".zip")).write_bytes(data)
    print(
        "PASS motion",
        case,
        count,
        r["collisionTests"],
        len(f["plates"]),
        f["filamentMM"],
        f["supportMM3"],
        flush=True,
    )


def exercise(page, ui, initial, server, saved):
    expect.set_options(timeout=120000)
    page.set_default_timeout(120000)
    page.set_viewport_size({"width": 1280, "height": 920})

    def loc(q):
        return ui.locator("#studioHost " + q)

    def act(key):
        loc('[data-act="' + key + '"]').click()

    def snap(name):
        page.wait_for_timeout(650)
        loc(".page").screenshot(path=OUT / ("Motion-" + name + ".png"))
        return loc("#world").screenshot()

    def deliver(v, case):
        m = v["structuredContent"]
        saved.unlink(missing_ok=True)
        act("printZip")
        for _ in range(500):
            if saved.exists():
                break
            page.wait_for_timeout(250)
        check_zip(saved.read_bytes(), m, case)
        again = server.call("design_model", action="open", project=m["project"])["structuredContent"]
        assert again["mechanism"]["stepHash"] == m["asset"] == again["asset"]
        page.set_viewport_size({"width": 375, "height": 786})
        assert loc(".page").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        page.set_viewport_size({"width": 1280, "height": 920})

    expect(loc("#apertureNow")).to_contain_text("mm")
    snap("iris")
    act("mechanics:cut")
    snap("blades")
    act("mechanics:cut")
    act("mechanics:shut")
    expect(loc("#apertureNow")).to_contain_text("0.0 mm")
    closed = snap("closed")
    act("mechanics:open")
    expect(loc("#apertureNow")).to_contain_text("32.0 mm")
    assert closed != snap("open")
    act("mechanics:mid")
    box = loc("#world").bounding_box()
    for k in (0.31, 0.34, 0.365, 0.385, 0.29, 0.27, 0.25, 0.23):
        x = box["x"] + box["width"] / 2 + box["height"] * k
        y = box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x, y - 48, steps=6)
        page.mouse.up()
        if "17.7" not in loc("#apertureNow").inner_text():
            break
        act("mechanics:mid")
    assert "17.7" not in loc("#apertureNow").inner_text(), "Drag on outer ring missed"
    print("PASS outer ring drag", loc("#apertureNow").inner_text(), flush=True)
    deliver(initial, "iris")
    v = build(server, WINCH)
    page.evaluate(
        """params=>document.querySelector("iframe").contentWindow.postMessage(
        {jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",
        v,
    )
    expect(loc("#outputNow")).to_have_text("0.00")
    snap("winch")
    loc("#travel").fill("360")
    expect(loc("#outputNow")).to_have_text("0.25")
    act("mechanics:cut")
    low = snap("gears")
    act("mechanics:high")
    loc("#travel").fill("360")
    expect(loc("#outputNow")).to_have_text("1.00")
    assert low != snap("direct")
    act("mechanics:release")
    expect(loc("#pawlNow")).to_have_text("Released")
    act("mechanics:brake")
    act("mechanics:low")
    expect(loc("#pawlNow")).to_have_text("Engaged")
    act("toggle")
    page.wait_for_timeout(1050)
    act("toggle")
    assert float(loc("#crankNow").inner_text()) > 0
    deliver(v, "winch")
    for brief, case in [
        (dict(kind="transmission", terminal="flange", ratio=5, pull=6, diameter=200), "flange"),
        (dict(kind="iris", aperture=28, blades=6), "six"),
    ]:
        other = build(server, brief)["structuredContent"]
        check_zip(b"".join(asset(server, k) for k in other["mechanism"]["archive"]), other, case)
    for args in [
        dict(WINCH, ratio=4.123),
        dict(WINCH, diameter=110),
        dict(WINCH, pull=49),
        dict(IRIS, blades=7),
        dict(IRIS, aperture=2),
    ]:
        bad = invoke(server, action="correct", **args)["structuredContent"]
        assert not bad.get("passed") and not bad.get("saved")
        print("PASS rejected", bad["reason"], flush=True)
    bad = invoke(server, action="build", **dict(WINCH, backlash=0.02))["structuredContent"]
    assert not bad["passed"] and "Backlash" in bad["reason"]
