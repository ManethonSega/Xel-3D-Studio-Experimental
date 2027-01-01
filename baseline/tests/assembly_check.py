"""Black-box acceptance. All geometry, motion, verification and repair run inside Xel."""

import base64
import hashlib
import io
import json
import os
import tempfile
import zipfile
import lib3mf
from workflow import OUT, Server
from playwright.sync_api import expect


def invoke(s, **kwargs):
    r = s.call("assembly", **kwargs)
    while r["structuredContent"].get("ready") is False:
        r = s.call("assembly", action="status", job=r["structuredContent"]["job"])
    return r


def asset(s, key):
    out = bytearray()
    while True:
        m = s.call("design_asset", asset=key, offset=len(out))["_meta"]
        out.extend(base64.b64decode(m["blob"]))
        if len(out) == m["size"]:
            break
    assert hashlib.sha256(out).hexdigest() == key
    return bytes(out)


def project(z):
    import xml.etree.ElementTree as ET
    report=json.loads(z.read("Report.json"))["printProject"]
    assert [p for p in z.namelist() if p.endswith(".3mf")]==["Plates/Xel.3mf"]
    data=z.read(report["file"])
    assert hashlib.sha256(data).hexdigest()==report["sha256"]
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        groups=ET.fromstring(archive.read("Metadata/model_settings.config")).findall("plate")
        records=json.loads(archive.read("Metadata/xel.json"))["plates"]
        assert len(groups)==len(records)==report["plates"]
        ids=[]
        for group,record in zip(groups,records):
            assigned=[int(node.get("value")) for node in group.findall("model_instance/metadata[@key='object_id']")]
            assert assigned==[o["id"] for o in record["objects"]] and assigned
            ids+=assigned
        assert sorted(ids)==list(range(1,len(ids)+1))
    return data,{p["file"]:p for p in records}


def files(s, m):
    r = m["mechanism"]
    step = asset(s, m["asset"])
    data = b"".join(asset(s, key) for key in r["archive"])
    assert hashlib.sha256(data).hexdigest() == r["archiveHash"]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert not z.testzip() and step == z.read("Assembly.step")
        assert len([p for p in z.namelist() if p.endswith(".step")]) == len(r["components"]) + 1
        report = json.loads(z.read("Report.json"))
        assert report["stepHash"] == m["asset"] and report["spec"] == r["spec"]
        project(z)
        count = 0
        for p in z.namelist():
            if not p.endswith(".3mf"):
                continue
            model = lib3mf.get_wrapper().CreateModel()
            reader = model.QueryReader("3mf")
            reader.SetStrictModeActive(True)
            reader.ReadFromBuffer(z.read(p))
            assert not reader.GetWarningCount()
            itr = model.GetMeshObjects()
            while itr.MoveNext():
                assert itr.GetCurrentMeshObject().IsManifoldAndOriented()
                count += 1
        assert count == len([p for p in z.namelist() if p.endswith(".stl")])
        if r["spec"]["kind"] == "vise":
            assert count == 11 and len(report["sweep"]) == r["poses"]
            (OUT / "Xel-TwinVise.zip").write_bytes(data)
            (OUT / "Xel-TwinVise.step").write_bytes(step)
    print(
        "PASS Xel manufacturing package", count, "meshes, checked STEP and hash", r["stepHash"], flush=True
    )


def setup(s):
    for _ in range(40):
        if s.call("cad_setup")["structuredContent"]["ready"]:
            return
    raise AssertionError("CAD setup did not finish")


def start(s):
    setup(s)
    r = invoke(s, action="correct", kind="vise")
    m = r["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:400]
    a = m["mechanism"]
    assert (len(a["components"]), len(a["pairs"]), a["poses"], a["samples"]) == (9, 36, 113, 15621120)
    assert a["radialMin"] > 0.35 and a["midpointError"] < 0.01 and a["endMargin"] > 3
    assert len(a["sequence"]) == 6 and len(a["motions"]) == 6
    assert {x["kind"] for x in a["joints"]} == {"prismatic", "helical", "revolute", "dovetail", "keyed"}
    assert a["leads"][0] > 5.99 and a["leads"][1] < -5.99
    assert a["corrections"][0]["measurement"] > 177 and a["spec"]["relief"] == 4.5
    print("PASS native vise", a["poses"], a["leads"], a["radialMin"], a["corrections"], flush=True)
    files(s, m)
    return r


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(100000)
    page.set_viewport_size({"width": 1240, "height": 920})
    m = initial["structuredContent"]

    def loc(q):
        return ui.locator("#studioHost " + q)

    def act(a):
        loc('[data-act="' + a + '"]').click()

    expect(loc("#version")).to_have_text("R1", timeout=120000)
    expect(loc('[data-act^="select:"]')).to_have_count(9)
    expect(loc(".page")).to_contain_text("RightJaw")
    expect(loc("#angle")).to_have_text("24 mm")
    act("tab:try")
    expect(loc(".page")).to_contain_text("Minimum radial gap")
    expect(loc(".page")).to_contain_text("helical")
    expect(loc(".page")).to_contain_text("Automatic corrections")
    loc("#travel").fill("0")
    expect(loc("#angle")).to_have_text("0 mm")
    page.wait_for_timeout(350)
    closed = loc("canvas").first.screenshot()
    loc("#travel").fill("56")
    expect(loc("#angle")).to_have_text("56 mm")
    expect(loc("#driveDetail")).to_contain_text("±28 mm")
    page.wait_for_timeout(350)
    assert closed != loc("canvas").first.screenshot()
    act("zero")
    expect(loc("#angle")).to_have_text("24 mm")
    act("toggle")
    expect(loc("#angle")).not_to_have_text("24 mm", timeout=15000)
    act("toggle")
    act("tab:design")
    act("select:P1")
    act("isolate")
    act("all")
    act("tool:explode")
    loc("#explode").fill("60")
    expect(loc("#explodeValue")).to_have_text("60%")
    page.set_viewport_size({"width": 375, "height": 750})
    act("explodeClose")
    assert loc(".page").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
    page.set_viewport_size({"width": 1240, "height": 920})
    loc("#download").click()
    ui.locator("#exportStep").click()
    expect(ui.locator("#note")).to_contain_text("STEP download accepted")
    assert hashlib.sha256(saved.read_bytes()).hexdigest() == m["asset"]
    ui.locator("#assemblyZip").click()
    expect(ui.locator("#note")).to_contain_text("ZIP download accepted", timeout=120000)
    assert hashlib.sha256(saved.read_bytes()).hexdigest() == m["mechanism"]["archiveHash"]
    print(
        "PASS Studio, nine names, motion, endpoints, reset, isolation, explosion, narrow layout and verified downloads"
    )


def more(s):
    setup(s)

    def run(action="test", **q):
        return invoke(s, action=action, **q)["structuredContent"]

    def reject(expected, **q):
        r = run(**q)
        assert not r["saved"] and not r["passed"] and expected in r["reason"], str(r)[:300]
        print("REJECT", r["reason"], flush=True)

    order = ["stops", "thread", "slide", "index", "pads", "wheel"]
    reject("order", sequence=order)
    reject("Tolerance", tolerance=0.2)
    reject("Handwheel", relief=0)
    reject("thread range", maximum=59)
    reject("midpoint", indexError=6)
    reject("Invalid vise", clearance=-0.1)
    assert not s.call("design_model", action="list")["structuredContent"]["designs"]
    m = run(
        "correct",
        kind="vise",
        sequence=order,
        indexError=6,
        clearance=0.05,
        maximum=42,
        lead=5.5,
        bed=[180, 180, 200],
    )
    assert m.get("saved"), str(m)[:320]
    r = m["mechanism"]
    assert r["poses"] == 85 and r["spec"]["indexError"] == 0 and len(r["plates"]) >= 2
    assert {v["field"] for v in r["corrections"]} == {"sequence", "indexError", "relief", "clearance"}
    assert next(t for t in r["corrections"] if t["field"] == "indexError")["measurement"] == 3
    assert abs(r["leads"][0] - 5.5) < 0.002
    print(
        "PASS one-turn indexing correction, tolerance, order, changed lead and multiple plates", flush=True
    )
    project = m["project"]
    reject("Tolerance", action="correct", project=project, base=1, tolerance=0.3)
    s.call("assembly", action="correct", project=project, base=99, bad=True)
    s.call("design_model", action="edit", project=project, base=1, dimensions={"width": 100}, bad=True)
    assert s.call("assembly", action="open", project=project)["structuredContent"]["asset"] == m["asset"]

    def part(name, body, height):
        model = s.call(
            "cad_part",
            action="build",
            engine="cadquery",
            title=name,
            program='part = cq.Workplane("XY").' + body,
            checks=[dict(metric="height", target=height)],
        )["structuredContent"]
        assert model["saved"]
        return dict(project=model["project"], revision=1, name=name)

    hub = part("Hub", "circle(10).circle(4.4).extrude(10)", 10)
    pin = part("Pin", "circle(4).extrude(20)", 20)
    pin["offset"] = [1, 0, -5]
    reject("overlaps", kind="custom", components=[hub, pin])
    pin["offset"] = [0, 0, -5]
    pin["insert"] = "+X"
    reject("straight insertion", kind="custom", components=[hub, pin])
    pin.update(offset=[1, 0, -5], insert="+Z")
    custom = run("correct", kind="custom", components=[hub, pin])
    assert custom.get("saved"), str(custom)[:250]
    a = custom["mechanism"]
    assert a["corrections"][0]["after"] == [0, 0, -5] and a["motions"]["Pin"]["degrees"] == 360
    assert a["joints"][0]["kind"] == "revolute" and abs(a["joints"][0]["clearance"] - 0.4) < 1e-6
    files(s, custom)
    print("PASS independent hub and pin, automatic coaxial correction and straight insertion", flush=True)
    rev = run("build", project=custom["project"], base=1, bed=[160, 160, 200])
    assert rev["saved"] and rev["revision"] == 2
    return project, m["asset"]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Xel mechanism test ") as folder:
        os.environ["LOCALAPPDATA"] = folder
        s = Server()
        try:
            project, digest = more(s)
        finally:
            s.close()
        s = Server()
        try:
            restored = s.call("assembly", action="open", project=project)["structuredContent"]
            assert restored["asset"] == digest and restored["revision"] == 1
            print("PASS reopened checked mechanism after restart", flush=True)
        finally:
            s.close()
