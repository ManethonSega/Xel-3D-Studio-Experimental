"""Packaged plugin client. Replay human-readable chat reviews without a model/API in CI."""

import sys, json, hashlib, base64, zipfile, math
from pathlib import Path
from playwright.sync_api import expect
from assembly_check import invoke, setup, asset, files, OUT
import creative_briefs as briefs


def audit(s, r, key, stage):
    m = r["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:410]
    b = m["mechanism"]
    a = b["artwork"]
    info = a["studio"]
    cards = a["concepts"]
    print(key, stage, info["state"], [(c["name"], c["deviation"]) for c in cards], flush=True)
    assert len(info["studies"]) == 9 and len(set(info["selected"])) == len(cards) == 3
    assert len(info["history"]) == info["round"] == stage - 1
    assert info["provisional"] == (stage < 3)
    assert max(info["similarities"]) <= info["threshold"] + 0.00001
    assert len(set(c["image"] for c in cards)) == 3
    read = s.call("assembly", action="review", project=m["project"], base=m["revision"])
    assert read["structuredContent"]["artwork"] == a
    for res in (r, read):
        assert [
            hashlib.sha256(base64.b64decode(c["data"])).hexdigest()
            for c in res["content"]
            if c["type"] == "image"
        ] == [info["sheet"]] + [c["image"] for c in cards]
    files(s, m)
    path = OUT / f"Review-{key}-R{stage}.zip"
    path.write_bytes(b"".join(asset(s, k) for k in b["archive"]))
    with zipfile.ZipFile(path) as z:
        assert json.loads(z.read("Design.json")) == json.loads(b["spec"]["art"])
        assert json.loads(z.read("Report.json"))["artwork"] == a
        assert z.read("Studies.png") == asset(s, info["sheet"])
        for c in cards:
            assert z.read(f"concept{c['index']}.png") == asset(s, c["image"])
    if key == "Coast":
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
    elif key == "Iris":
        i = b["iris"]
        assert (
            i["closedMM2"] < 0.01
            and i["openMM2"] >= math.pi * 14**2 - 0.1
            and len(i["samples"]) == 121
        )
        assert b["joints"][-1]["samples"] == 145 and b["collisionTests"] > 0 and b["fabrication"]
    elif key == "Lamp":
        assert len(b["components"]) == 3 and sum(x["rays"] for x in b["occlusion"]) == 288
        assert any(0 < x["intercepted"] < 72 for x in b["occlusion"])
    elif key == "Driver":
        t = b["coupling"]
        assert t["blocked"] and t["poses"] == 97 and 0 < t["shaftMPa"] < 8 and 0 < t["shearMPa"] < 8
        frames = b["motions"]["Slider"]["frames"]
        assert frames[-1][2] == 0 and max(f[2] for f in frames) > 1
    elif key == "Clock":
        assert (
            b["coupling"]["poses"] == 1441
            and b["motions"]["Long"]["degrees"] == 4320
            and b["motions"]["Short"]["degrees"] == 360
        )
    else:
        raise AssertionError(key)
    return m


def product():
    return sys.argv[sys.argv.index("--creative") + 1]


def start(s):
    setup(s)
    key = product()
    q = briefs.coast(s) if key == "Coast" else getattr(briefs, key.lower())()
    reviews = json.loads(
        Path(__file__).with_name("fixtures").joinpath("review-" + key.lower() + ".json").read_text()
    )
    r = invoke(s, action="correct", **q)
    m = audit(s, r, key, 1)
    if key == "Lamp":
        bad = json.loads(q["art"])
        bad["concepts"] = [dict(bad["concepts"][0], name=str(i)) for i in range(3)]
        reject = invoke(s, action="test", kind="form", art=json.dumps(bad))["structuredContent"]
        assert not reject["passed"] and "distinct" in reject["reason"], reject
    old = m["mechanism"]["artwork"]["concepts"]
    assert reviews[0].pop("compared") == [c["name"] for c in old]
    for i, review in enumerate(reviews, 2):
        a = m["mechanism"]["artwork"]
        review["images"] = [c["image"] for c in a["concepts"]]

        def submit(data):
            return invoke(
                s,
                action="correct",
                project=m["project"],
                base=m["revision"],
                appraisal=json.dumps(data),
            )

        if key == "Lamp" and i == 2:
            for change in (
                dict(images=[]),
                dict(pairs=[]),
                dict(parameters={"height": -1}),
                dict(parameters={"height": 144}),
            ):
                invalid = submit(dict(review, **change))["structuredContent"]
                assert not invalid["passed"] and not invalid.get("saved"), str(invalid)[:300]
        r = submit(review)
        updated = audit(s, r, key, i)
        assert m["asset"] != updated["asset"] and updated["revision"] == m["revision"] + 1
        after = updated["mechanism"]["artwork"]
        assert (
            after["studio"]["history"][-1]["before"] == a["concepts"][after["chosen"] - 1]["image"]
        )
        assert after["concepts"][after["chosen"] - 1]["image"] not in review["images"]
        m = updated
    assert after["studio"]["state"] == "Reviewed" and len(after["studio"]["pairs"]) == 3
    print(
        "PASS baseline rank vs reviewed",
        min(old, key=lambda c: c["deviation"])["name"],
        after["concepts"][after["chosen"] - 1]["name"],
        flush=True,
    )
    return r


def exercise(page, ui, initial, server, saved):
    key = product()
    page.set_default_timeout(120000)
    expect.set_options(timeout=60000)
    page.set_viewport_size({"width": 1460, "height": 990})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    act = lambda key: loc('[data-act="' + key + '"]').first.click()

    def snap(suffix):
        page.wait_for_timeout(650)
        loc(".page").screenshot(path=OUT / f"Review-{key}{suffix}.png")

    expect(loc("h1")).to_have_text(initial["structuredContent"]["title"])
    expect(loc(".reviewBadge")).to_contain_text("Reviewed")
    snap("")
    for action, suffix, count in [
        ("compareArt", "-compare", 3),
        ("historyArt", "-history", 3),
        ("studiesArt", "-studies", 1),
    ]:
        act(action)
        imgs = loc("dialog img")
        expect(imgs).to_have_count(count)
        assert imgs.evaluate_all(
            "async els=>{await Promise.all(els.map(e=>e.decode()));return els.every(e=>e.naturalWidth>600)}"
        )
        snap(suffix)
        act("close")
    if key in ("Coast", "Iris"):
        act("tab:try")
        if key == "Coast":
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
        snap("-motion")
    elif key in ("Clock", "Driver"):
        value = "640" if key == "Clock" else "15"
        loc("#travel").fill(value)
        expect(loc("#travel")).to_have_value(value)
        snap("-motion")
    elif key == "Lamp":
        directions(server, page, loc, act)
    print("PASS Studio", key, flush=True)


def directions(server, page, loc, act):
    shapes = [
        "rect(28,16).extrude(t)",
        "polygon(3,34).extrude(t)",
        "circle(12).circle(6).extrude(t)",
    ]
    art = dict(
        brief="Study a small badge",
        aspect=1.5,
        creative=dict(count=8, preference="restrained"),
        concepts=[
            dict(
                name="Profile " + str(i),
                features=[briefs.op("Badge", "new", shape)],
                ranges=dict(t=[6, 20]),
            )
            for i, shape in enumerate(shapes)
        ],
    )
    for n in (7, 13, 12, 8):
        art["creative"]["count"] = n
        reply = invoke(
            server, action="correct", title="Profile test", kind="form", art=json.dumps(art)
        )
        m = reply["structuredContent"]
        if n in (7, 13):
            assert not m.get("saved") and "8 to 12" in m["reason"]
        else:
            assert m.get("saved"), str(m)[:230]
            studio = m["mechanism"]["artwork"]["studio"]
            assert len(studio["studies"]) == n and studio["provisional"]
    page.evaluate(
        """params=>document.querySelector("iframe").contentWindow.postMessage({jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",
        reply,
    )
    expect(loc("#artMood")).to_have_value("restrained")
    loc("#artMood").select_option("expressive")
    act("resampleArt")
    expect(loc("#version")).to_contain_text("R2", timeout=300000)
    new = server.call("assembly", action="open", project=m["project"])["structuredContent"]
    info = new["mechanism"]["artwork"]["studio"]
    assert (
        info["preference"] == "expressive"
        and new["revision"] == 2
        and info["selected"] != studio["selected"]
    )
    assert new["dimensions"]["height"] > m["dimensions"]["height"]
    files(server, new)
    print(
        "PASS 8 and 12 studies, bad counts rejected and UI preference changes geometry", flush=True
    )
