"""Replay chat briefs through the release MCP executable and the Studio webview."""

import base64, json, sys, hashlib, zipfile
from pathlib import Path
from playwright.sync_api import expect
from assembly_check import invoke, asset, files, setup, OUT
from reference_briefs import request


def key():
    return sys.argv[sys.argv.index("--reference") + 1]


def start(s):
    setup(s)
    name = key()
    q = request(s, name)
    first = invoke(s, action="correct", **q)
    m = first["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:400]
    b = m["mechanism"]
    a = b["artwork"]
    fit = a["fidelity"]
    card = a["concepts"][0]
    assert fit["engineering"] and not fit["visual"] and not b["accepted"]
    assert fit["reference"] == q["reference"] and fit["image"] == card["image"]
    assert all(
        0 <= card[k] <= 1 for k in ("referenceOverlap", "exteriorOverlap", "voidError")
    )
    print(name, fit["state"], card, flush=True)
    assert fit["outline"] and fit["state"] == "Review", fit
    (OUT / f"Match-{name}-outline.png").write_bytes(asset(s, fit["image"]))
    if name == "Coast":
        e = b["evaluation"]
        assert len(b["connections"]) == 6 and all(
            c["axialTest"] for c in b["connections"]
        )
        assert (
            e["coupledPoses"] == 1080
            and e["independentRoll"] == 864
            and e["maxLoopError"] < 1e-6
        )
    elif name == "Lamp":
        assert (
            len(b["components"]) == 2 and sum(x["rays"] for x in b["occlusion"]) == 288
        )
    elif name == "Iris":
        assert (
            b["iris"]["closedMM2"] < 0.01
            and b["iris"]["openMM2"] > 615
            and len(b["iris"]["samples"]) == 121
            and b["joints"][-1]["samples"] == 145
        )
    elif name == "Clock":
        assert (
            b["coupling"]["poses"] == 1441
            and b["motions"]["Long"]["degrees"] == 4320
            and b["motions"]["Short"]["degrees"] == 360
        )
    elif name == "Driver":
        assert (
            b["coupling"]["poses"] == 97
            and b["coupling"]["blocked"]
            and max(v[2] for v in b["motions"]["Slider"]["frames"]) > 1
        )
    else:
        raise ValueError(name)
    files(s, m)
    path = OUT / f"Match-{name}.zip"
    path.write_bytes(b"".join(asset(s, k) for k in b["archive"]))
    with zipfile.ZipFile(path) as z:
        assert hashlib.sha256(z.read("Reference.png")).hexdigest() == q["reference"]
        assert json.loads(z.read("Report.json"))["artwork"] == a
        assert z.read("concept1.png") == asset(s, fit["image"])
        fins = b.get("breakaway", {})
        from assembly_check import project
        _, records=project(z)
        assert bool(fins.get("count"))==any(p["assisted"] for p in records.values())
        for trial in fins.get("trials", []):
            record=records[trial["modeled"]["file"]]
            assert record["assisted"] and record["modelHash"]==trial["modeled"]["modelHash"]
            clean=z.read("Checks/Clean-%s.xml"%record["number"])
            assert hashlib.sha256(clean).hexdigest()==trial["automatic"]["modelHash"]
            assert min(trial[k]["layers"] for k in ("automatic","modeled"))>0
        assert all(c["withdraw"] == "-Z" for c in fins.get("contacts", []))
    result = s.call(
        "assembly", action="review", project=m["project"], base=m["revision"]
    )
    assert result["structuredContent"]["artwork"] == a
    return first


def exercise(page, ui, initial, server, saved):
    name = key()
    page.set_default_timeout(120000)
    expect.set_options(timeout=60000)
    page.set_viewport_size({"width": 1460, "height": 990})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    expect(loc("h1")).to_have_text(initial["structuredContent"]["title"])
    expect(loc(".reviewBadge")).to_contain_text("Geometry checked")
    page.wait_for_timeout(900)
    loc(".page").screenshot(path=OUT / f"Match-{name}.png")
    loc('[data-act="compareArt"]').first.click()
    expect(loc("dialog img")).to_have_count(1)
    page.wait_for_timeout(450)
    loc(".page").screenshot(path=OUT / f"Match-{name}-compare.png")
    page.keyboard.press("Escape")
    if name == "Clock":
        loc('[data-act="finEdit"]').click()
        expect(loc("#finNeck")).to_have_value("0.4")
        assert loc("textarea[data-fin]").first.input_value()
        loc(".page").screenshot(path=OUT / f"Match-{name}-fins.png")
    print("PASS Windows-compatible reference workflow and CAD checks", name, flush=True)
