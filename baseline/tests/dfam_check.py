"""Run 11. All designs, STEP exchange, transformations and slicing go through Xel."""

import io
import json
import hashlib
import zipfile
import os

import lib3mf
from playwright.sync_api import expect
from menu_check import check_menus
from assembly_check import invoke, asset, OUT, setup


def start(server):
    setup(server)
    result = invoke(server, action="correct", kind="car")["structuredContent"]
    assert result.get("saved"), str(result)[:260]
    return server.call("open_studio",project=result["project"],revision=result["revision"])


def verify(data, case, src):
    sha = lambda b: hashlib.sha256(b).hexdigest()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert not z.testzip() and not any(n.endswith(".gcode") for n in z.namelist())
        report = json.loads(z.read("Report.json"))
        d = report["dfam"]
        assert d["engine"] == "PrusaSlicer 2.8.1"
        assert sha(z.read("Xel.ini")) == d["processHash"]
        assert b"support_material = 1" in z.read("Xel.ini")
        assert b"elefant_foot_compensation = 0.15" in z.read("Xel.ini")
        assert (
            sha(z.read("input.step" if case == "part" else "Assembly.step")) == report["stepHash"] == src
        )
        a, b = d["after"], d["before"]
        print(
            "SLICE",
            case,
            b["supportMM3"],
            a["supportMM3"],
            d["reduction"],
            d.get("thread"),
            d.get("selected"),
            d["warnings"],
            flush=True,
        )
        assert a["filamentMM"] > 0 and b["filamentMM"] > 0 and a["supportMM3"] < b["supportMM3"]
        from assembly_check import project
        buf, records=project(z)
        assert len(a["plates"])==len(records)
        for plate in a["plates"]:
            assert plate["layers"]>0 and records[plate["file"]]["modelHash"]==plate["modelHash"]
        count = 0
        model = lib3mf.get_wrapper().CreateModel()
        reader = model.QueryReader("3mf")
        reader.SetStrictModeActive(True)
        reader.ReadFromBuffer(buf)
        assert not reader.GetWarningCount()
        it = model.GetMeshObjects()
        while it.MoveNext():
            assert it.GetCurrentMeshObject().IsManifoldAndOriented()
            count += 1
        if case == "car":
            assert (
                report["printInPlace"] and report["rotation"] == 360 and len(report["components"]) == 3
            )
            assert report["radialMin"] >= 0.7 and report["axialGap"] >= 0.8 and count == 1
            assert d["bridgeSpan"] <= 22 and a["bearingHits"] == 0 and d["holes"] == "round" and d["wheelOpenings"]=="round"
        elif case == "vise":
            assert count == 11 and len(report["pairs"]) == 36 and report["poses"] == 113
            assert report["radialMin"] > 0.3 and report["endMargin"] > 3
            assert d["thread"]["depth"] < 1.8 and d["thread"]["percentile99"] <= 45
            assert len(d["orientations"]["Bed"]) >= 2
        else:
            assert count == 2 and len(d["trials"]) >= 3 and d["selected"].startswith("Bond")
    (OUT / ("DfAM-" + case + ".zip")).write_bytes(data)
    print("PASS DfAM", case, flush=True)


def part(s):
    v = s.call(
        "cad_part",
        action="build",
        engine="cadquery",
        title="Flanged column",
        program="""core=cq.Workplane("XY").circle(6).extrude(28)
disk=cq.Workplane("XY").circle(19).extrude(3)
part=core.union(disk).union(disk.translate((0,0,25)))""",
        checks=[dict(metric="height", target=28)],
    )["structuredContent"]
    assert v["saved"]
    result = invoke(s, action="prepare", project=v["project"], base=1, segment=True)["structuredContent"]
    assert result.get("passed") and not result["saved"], str(result)[:260]
    verify(b"".join(asset(s, key) for key in result["archive"]), "part", v["asset"])
    assert (
        s.call("design_model", action="open", project=v["project"])["structuredContent"]["revision"] == 1
    )
    program = """wall=cq.Workplane("XY").box(70,6,36).translate((0,0,18))
a=printHole("teardrop",4,10).translate((-23,-5,20))
b=printHole("diamond",4,10).translate((23,-5,20))
c=printArch(20,10,10,6,45).translate((-10,-5,-1))
rib=printGusset(8,10,4,45).translate((34,-2,6))
part=wall.cut(a).cut(b).cut(c).union(rib)"""
    q = s.call(
        "cad_part",
        action="build",
        engine="cadquery",
        title="Printable details",
        program=program,
        checks=[
            dict(metric="width", target=77),
            dict(metric="height", target=36),
            dict(metric="empty", corner=[-2, -3, 10], size=[4, 6, 3], target=0),
        ],
    )["structuredContent"]
    assert q.get("saved"), str(q)[:300]
    (OUT / "Printable-details.step").write_bytes(asset(s, q["asset"]))
    print("PASS bore profiles, bounded lintel, sloped gusset", flush=True)


def exercise(page, ui, initial, server, saved):
    expect.set_options(timeout=120000)
    page.set_default_timeout(120000)
    page.set_viewport_size({"width": 1280, "height": 920})

    def loc(q):
        return ui.locator("#studioHost " + q)

    def act(key):
        loc('[data-act="' + key + '"]').click()

    def run(v, case):
        m = v["structuredContent"]
        assert m.get("mechanism", {}).get("passed"), str(m)[:550]
        expect(loc("#version")).to_have_text("R1")
        act("tab:try")
        if case == "car":
            act("trial:stress")
            check_menus(page, ui)
        act("trial:dfam")
        expect(loc("#dfSpan")).to_have_value("30")
        expect(loc("#dfAdapt")).not_to_be_checked()
        if case=="car":
            expect(loc("#dfHole")).to_have_value("round")
            expect(loc("#dfAngle")).to_have_value("45")
            page.wait_for_timeout(600)
            loc(".page").screenshot(path=OUT/"DfAM-defaults.png")
        loc("#dfAdapt").check()
        if case == "car":
            loc("#dfSpan").fill("12")
            act("sliceCheck")
            expect(loc("#sliceProgress")).to_contain_text("at least 18", timeout=350000)
            expect(loc("#version")).to_have_text("R1")
            loc("#dfSpan").fill("22")
        act("sliceCheck")
        for i in range(220):
            page.wait_for_timeout(3000)
            if loc("#printEvidence").count():
                break
            if loc("#sliceProgress").count():
                msg = loc("#sliceProgress").inner_text()
                if msg and not msg.startswith(("Preparing", "Checking")):
                    raise AssertionError(msg)
        expect(loc("#version")).to_have_text("R2")
        expect(loc("#printEvidence")).to_contain_text("PrusaSlicer")
        page.wait_for_timeout(1200)
        loc(".page").screenshot(path=OUT / ("DfAM-" + case + ".png"))
        page.set_viewport_size({"width": 375, "height": 765})
        assert loc(".page").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        page.set_viewport_size({"width": 1280, "height": 920})
        saved.unlink(missing_ok=True)
        act("printZip")
        for i in range(250):
            if saved.exists():
                break
            page.wait_for_timeout(300)
        new = server.call("design_model", action="open", project=m["project"])["structuredContent"]
        assert new["revision"] == 2 and new["asset"] != m["asset"]
        assert (
            server.call("design_model", action="open", project=m["project"], revision=1)[
                "structuredContent"
            ]["asset"]
            == m["asset"]
        )
        assert hashlib.sha256(saved.read_bytes()).hexdigest() == new["mechanism"]["archiveHash"]
        verify(saved.read_bytes(), case, new["asset"])
        act("trial:drive")
        loc("#travel").fill("360" if case == "car" else "56")
        expect(loc("#angle")).to_contain_text("360" if case == "car" else "56")
        server.call("assembly", action="prepare", project=m["project"], base=1, bad=True)

    run(initial, "car")
    if os.getenv("XEL_CAR_ONLY") == "1":
        return
    v = invoke(server, action="correct", kind="vise")
    page.evaluate(
        """params=>document.querySelector("iframe").contentWindow.postMessage(
        {jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",
        v,
    )
    run(v, "vise")
    part(server)
