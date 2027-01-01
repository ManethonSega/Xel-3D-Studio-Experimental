"""Exercise production Xel with test-side briefs. Nothing in this module ships."""

import hashlib
import json
import sys
import os
import zipfile
from playwright.sync_api import expect
from assembly_check import invoke, asset, files, setup, OUT
from reference_briefs import request
from drive_check import WINCH


def key():
    return sys.argv[sys.argv.index("--atelier") + 1]


def brief(s, name):
    if name == "Vise":
        return dict(kind="vise")
    if name == "Winch":
        return WINCH.copy()
    q = request(s, name)
    art = json.loads(q["art"])
    art["fidelity"]["scorecard"] = True
    features = art["concepts"][0]["features"]
    if name == "Lamp":
        for op in features:
            op.pop("section")
            op.update(type="petal")
        # Narrow the lower left curl and keep the upper leaf facing the viewer.
        for row, angle in zip(
            features[0]["sections"], [28, 12, 42, 66, 51, 32, 18, 8, 0]
        ):
            row[5] = angle
        for row, angle in zip(
            features[1]["sections"], [13, -5, -19, -36, -52, -68, -45, -23, -10]
        ):
            row[5] = angle
    if name == "Coast":
        features[0].update(
            type="petal",
            ruled=True,
            sections=[
                [-6, 0, 119, 51, 34, 0],
                [-5, 0, 122, 68, 43, 0],
                [-5, 0, 125, 70, 42, 0],
                [-6, 0, 128, 60, 31, 0],
                [-7, 0, 130, 38, 12, 0],
            ],
        )
        art["concepts"][0]["colors"]["Canopy"] = "#f8bc73"
    if name == "Driver":
        op = next(
            x for x in features if x["part"] == "Grip" and x.get("type") == "spine"
        )
        op.clear()
        op.update(
            type="field",
            part="Grip",
            op="add",
            blend=10,
            balls=[[0, 0, 39, 20], [0, 0, 55, 24], [0, 0, 74, 30]],
        )
    q.update(art=json.dumps(art))
    return q


def start(s):
    setup(s)
    name = key()
    if name == "Vise":
        independent_trials(s)
    q = brief(s, name)
    first = invoke(s, action="correct", studioRender=True, **q)
    m = first["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:680]
    b = m["mechanism"]
    info = b["render"]
    print(name, info, flush=True)
    if os.name == "nt":
        assert info["version"].startswith("4.5.18")
    assert info["parts"] == len(b["components"]) and info["triangles"] > 10
    assert info["engine"] == "Blender Cycles" and info["step"] == m["asset"]
    image = asset(s, info["image"])
    (OUT / f"Atelier-{name}.png").write_bytes(image)
    files(s, m)
    path = OUT / f"Atelier-{name}.zip"
    path.write_bytes(b"".join(asset(s, k) for k in b["archive"]))
    with zipfile.ZipFile(path) as z:
        assert hashlib.sha256(z.read("Assembly.step")).hexdigest() == info["step"]
        assert z.read("Studio.png") == image
        assert json.loads(z.read("Report.json"))["render"] == info
        assert b["spec"]["studioRender"]
    result = s.call(
        "assembly", action="review", project=m["project"], base=m["revision"]
    )
    assert result["structuredContent"]["render"] == info
    assert any(v["type"] == "image" for v in result["content"])
    if "reference" in q:
        fit = b["artwork"]["fidelity"]
        assert fit["engineering"] and not fit["visual"] and not b["accepted"]
        print("Review", fit["state"], b["artwork"]["concepts"][0], flush=True)
        (OUT / f"Atelier-{name}-outline.png").write_bytes(asset(s, fit["image"]))
    if name == "Coast":
        assert b["evaluation"]["coupledPoses"] == 1080 and len(b["connections"]) == 6
        assert b["evaluation"]["independentRoll"] == 864
    elif name == "Lamp":
        assert (
            len(b["components"]) == 2 and sum(x["rays"] for x in b["occlusion"]) == 288
        )
    elif name == "Iris":
        assert b["iris"]["closedMM2"] < 0.01 and b["iris"]["openMM2"] > 615
        assert len(b["iris"]["samples"]) == 121 and b["joints"][-1]["samples"] == 145
    elif name == "Driver":
        assert b["coupling"]["poses"] == 97 and b["coupling"]["blocked"]
    elif name == "Clock":
        assert (
            b["coupling"]["poses"] == 1441 and b["motions"]["Long"]["degrees"] == 4320
        )
    elif name == "Vise":
        assert b["poses"] == 113 and b["midpointError"] < 0.01 and b["radialMin"] > 0.35
    elif name == "Winch":
        assert b["train"]["modes"] == 2 and b["ratchet"]["reverseBlocked"]
    return first


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(90000)
    expect.set_options(timeout=60000)
    page.set_viewport_size({"width": 1460, "height": 990})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    expect(loc("h1")).to_have_text(initial["structuredContent"]["title"])
    btn = loc('[data-act="studioImage"]')
    expect(btn).to_be_visible()
    page.wait_for_timeout(900)
    loc(".page").screenshot(path=OUT / f"Atelier-{key()}-view.png")
    btn.click()
    expect(loc("dialog img")).to_have_count(1)
    assert (
        loc("dialog img").evaluate(
            "async img=>{await img.decode();return img.naturalWidth}"
        )
        == 1000
    )
    loc(".page").screenshot(path=OUT / f"Atelier-{key()}-detail.png")
    page.keyboard.press("Escape")
    print("PASS Studio render and checked package", key(), flush=True)


def independent_trials(s):
    """No fixtures, names, gears or assembly presets. Change the field and check the output."""

    def run(op, enabled=True):
        art = dict(
            brief="Test an unnamed curved envelope",
            aspect=1,
            concepts=[
                dict(name="Study", features=[dict(op, part="Envelope", op="new")])
            ],
        )
        return invoke(
            s, action="correct", kind="form", studioRender=enabled, art=json.dumps(art)
        )["structuredContent"]

    for op in [
        dict(type="field", balls=[[0, 0, 0, 4], [25, 0, 0, 4]]),
        dict(type="field", balls=[[0, 0, 0, -1], [0, 0, 0, 4]]),
        dict(type="petal", sections=[[0, 0, 1, 6, 2, 0], [0, 0, 0, 6, 3, 10]]),
    ]:
        assert not run(op).get("saved")
    op = dict(type="field", balls=[[0, 0, -4, 9], [0, 0, 4, 9]])
    assert not run(op, False).get("saved")
    sizes = []
    for radius in (9, 12):
        op["balls"][1][-1] = radius
        result = run(op)
        assert result.get("saved"), str(result)[:300]
        files(s, result)
        sizes.append(result["mechanism"]["dimensions"]["height"])
    assert sizes[1] > sizes[0] + 2
    print("PASS independent field scale and invalid input checks", sizes)
