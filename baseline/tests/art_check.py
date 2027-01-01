"""Client-level Run 21 exercises through the packaged stdio plugin and its own panel."""

import base64, hashlib, io, json, zipfile, math
from playwright.sync_api import expect
from assembly_check import invoke, setup, asset, files, OUT
import art_briefs as briefs


def reference(s):
    # A user-like thumbnail from outside the modelling process.
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (310, 430), "white")
    side = [
        (112, 18),
        (75, 64),
        (66, 129),
        (94, 190),
        (139, 258),
        (141, 299),
        (117, 342),
        (99, 361),
        (111, 365),
        (111, 407),
    ]
    ImageDraw.Draw(im).polygon(
        [(155 + x, y) for x, y in side] + [(155 - x, y) for x, y in side[::-1]], fill="#885e38"
    )
    stream = io.BytesIO()
    im.save(stream, "PNG")
    return s.call("design_asset", blob=base64.b64encode(stream.getvalue()).decode())["_meta"][
        "asset"
    ]


def audit(s, r, name):
    m = r["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:400]
    b = m["mechanism"]
    a = b["artwork"]
    print(
        name,
        [(c["name"], c.get("reason") or c.get("deviation")) for c in a["concepts"]],
        "chosen",
        a["chosen"],
        flush=True,
    )
    assert len({c.get("image") for c in a["concepts"] if c.get("image")}) == 2
    assert a["concepts"][1]["closest"] < 0.998
    v = s.call("assembly", action="review", project=m["project"], base=m["revision"])
    assert v["structuredContent"]["artwork"] == a
    for response in [r, v]:
        assert [
            hashlib.sha256(base64.b64decode(c["data"])).hexdigest()
            for c in response["content"]
            if c["type"] == "image"
        ] == [c["image"] for c in a["concepts"]]
    files(s, m)
    path = OUT / ("Art-" + name + ".zip")
    path.write_bytes(b"".join(asset(s, k) for k in b["archive"]))
    with zipfile.ZipFile(path) as z:
        assert json.loads(z.read("Design.json")) == json.loads(b["spec"]["art"])
        assert json.loads(z.read("Materials.json")) == b["materials"]
        for c in a["concepts"]:
            assert z.read("concept%d.png" % c["index"]) == asset(s, c["image"])
        for k in z.namelist():
            if k.endswith(".3mf"):
                with zipfile.ZipFile(io.BytesIO(z.read(k))) as plate:
                    xml = plate.read("3D/3dmodel.model")
                    assert 0 < xml.count(b"displaycolor=") == xml.count(b"<object ")
    reopened = s.call("assembly", action="open", project=m["project"])["structuredContent"]
    assert reopened["asset"] == m["asset"] and reopened["mechanism"]["artwork"] == a
    if name == "Coast":
        e = b["evaluation"]
        assert len(b["components"]) == 24 and len(b["connections"]) == 6 and len(b["pairs"]) == 276
        assert all(c["axialTest"] and c["style"] == "snap" for c in b["connections"])
        assert (
            e["coupledPoses"] == 1080
            and e["independentRoll"] == 864
            and e["insertionPairSamples"] > 0
        )
        assert e["maxLoopError"] < 1e-6 and [c["usable"] for c in e["controls"][:4]] == [
            [-22, 22],
            [-80, 0],
            [0, 80],
            [0, 48],
        ]
    if name == "Iris":
        i = b["iris"]
        assert (
            i["closedMM2"] < 0.01
            and i["openMM2"] >= math.pi * 14**2 - 0.1
            and len(i["samples"]) == 121
        )
        assert (
            b["joints"][-1]["samples"] == 145
            and b["collisionTests"] > 0
            and b["orient"]["Collar"] == "-Z"
        )
        print("Iris", i["openMM2"], b["fabrication"].get("warnings"), flush=True)
    return r


def start(s):
    setup(s)
    print("Creating lamp", flush=True)
    q = briefs.lamp()
    q["reference"] = reference(s)
    r = invoke(s, action="correct", **q)
    return audit(s, r, "Lamp")


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(160000)
    expect.set_options(timeout=90000)
    page.set_viewport_size({"width": 1460, "height": 995})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    act = lambda key: loc('[data-act="' + key + '"]').first.click()

    def snap(name):
        page.wait_for_timeout(650)
        loc(".page").screenshot(path=OUT / ("Art-" + name + ".png"))

    def inspect(r, name):
        m = r["structuredContent"]
        expect(loc("h1")).to_have_text(m["title"])
        expect(loc("#concepts img")).to_have_count(2)
        assert loc("#concepts img").evaluate_all(
            "async els=>{await Promise.all(els.map(e=>e.decode()));return els.every(e=>e.naturalWidth===960)}"
        )
        snap(name)
        act("compareArt")
        expect(loc("dialog .artGrid img")).to_have_count(3 if name == "Lamp" else 2)
        snap(name + "-compare")
        act("close")
        print("PASS Studio", name, flush=True)

    inspect(initial, "Lamp")
    m = initial["structuredContent"]
    a = m["mechanism"]["artwork"]
    assert a["automatic"] and a["chosen"] == 1 and a["concepts"][0]["referenceOverlap"] > 0.65
    act("editArt")
    loc('input[data-param="pleats"]').fill("9")
    loc("#artNote").fill("Open up the spacing of the ribs to soften the flared rim.")
    loc("#artPart").select_option(label="Cuff")
    loc("#artColor").fill("#af642f")
    act("saveArt")
    expect(loc("#version")).to_contain_text("R2", timeout=450000)
    act("compareArt")
    act("priorArt")
    expect(loc("dialog h2")).to_have_text("R1 and R2")
    snap("History")
    act("close")
    now = server.call("assembly", action="open", project=m["project"])["structuredContent"]
    assert now["revision"] == 2 and now["asset"] != m["asset"]
    b = now["mechanism"]
    assert b["colors"]["Cuff"] == "#af642f" and not b["artwork"]["automatic"]
    assert json.loads(b["spec"]["art"])["concepts"][0]["parameters"]["pleats"] == 9
    assert (
        server.call("assembly", action="review", project=m["project"], base=1)["structuredContent"][
            "artwork"
        ]
        == a
    )
    files(server, now)
    (OUT / "Art-Lamp-R2.zip").write_bytes(b"".join(asset(server, k) for k in b["archive"]))
    print("PASS parametric revision, materials, history", flush=True)

    for name, get in [("Iris", briefs.iris), ("Coast", lambda: briefs.coast(server))]:
        print("Creating", name, flush=True)
        r = audit(server, invoke(server, action="correct", **get()), name)
        page.evaluate(
            """params=>document.querySelector("iframe").contentWindow.postMessage({jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",
            r,
        )
        inspect(r, name)
        act("tab:try")
        if name == "Coast":
            act("trial:coupled")
            loc("#pose-0").fill("21")
            loc("#pose-1").fill("-60")
            expect(loc("#poseValue0")).to_have_text("21°")
            expect(loc("#poseValue1")).to_have_text("-60°")
        else:
            act("trial:drive")
            loc("#travel").fill("0")
            expect(loc("#apertureNow")).to_have_text("Ø 0.0 mm")
            loc("#travel").press("End")
            expect(loc("#apertureNow")).to_have_text("Ø 28.0 mm")
        snap(name + "-motion")
        act("tab:design")
    page.set_viewport_size({"width": 850, "height": 900})
    assert loc("#concepts").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
    negative(server)


def negative(s):
    good = dict(name="Low", features=[briefs.op("Core", "new", "circle(20).extrude(10)")])
    bad = dict(name="Too thin", features=[briefs.op("Core", "new", "circle(10).extrude(10)")])
    art = dict(
        brief="Keep the solid core intact",
        aspect=4,
        concepts=[bad, good, dict(good, name="Palette only", colors={"Core": "#886655"})],
        gauges=[
            dict(
                part="Core", mode="solid", program='part = cq.Workplane("XY").circle(15).extrude(8)'
            )
        ],
    )
    job = s.call("open_studio", mode="live", brief="Review a protected core")["structuredContent"][
        "run"
    ]
    reply = s.call("assembly", action="correct", kind="form", art=json.dumps(art), run=job)
    while not reply["structuredContent"].get("ready"):
        reply = s.call("live_build", action="status", run=job)
    assert sum(c["type"] == "image" for c in reply["content"]) == 1, str(
        reply["structuredContent"]
    )[:220]
    r = reply["structuredContent"]
    b = r["mechanism"]["artwork"]
    assert (
        b["chosen"] == 2
        and "Protected" in b["concepts"][0]["reason"]
        and "Duplicate" in b["concepts"][2]["reason"]
    )
    fail = invoke(s, action="correct", project=r["project"], base=1, pick=1)["structuredContent"]
    assert not fail["saved"] and not fail["passed"]
    assert (
        s.call("assembly", action="open", project=r["project"])["structuredContent"]["revision"]
        == 1
    )
    print("PASS rejected duplicate, failed gauge, preserved revision", flush=True)
