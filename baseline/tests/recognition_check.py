"""Packaged recognition in an embedded workspace. Source model contains no program."""

import json, tempfile, struct, math, base64, os
from pathlib import Path
from workflow import OUT
from playwright.sync_api import expect


def sleeve(n=72):
    # Test fixture only. Two rings, triangulated walls and caps.
    def at(i, r, z):
        a = math.tau * i / n
        if r == 9:
            r *= math.cos(math.pi / 6) / math.cos(a % (math.pi / 3) - math.pi / 6)
        return r * math.cos(a), r * math.sin(a), z

    triangles = []
    for i in range(n):

        def loop(k):
            return [at(k, 9, 0), at(k, 9, 12), at(k, 4, 12), at(k, 4, 0)]

        a, b = loop(i), loop((i + 1) % n)
        for j in range(4):
            h = (j + 1) % 4
            triangles.extend([(a[j], b[j], b[h]), (a[j], b[h], a[h])])
    return struct.pack("<80sI", b"Xel", len(triangles)) + b"".join(
        struct.pack("<12fH", 0, 0, 0, *a, *b, *c, 0) for a, b, c in triangles
    )


def start(s):
    for _ in range(65):
        info = s.call("cad_setup")["structuredContent"]
        if info["ready"]:
            break
    assert info["ready"] and {"Quiddity", "mesh2cad", "SurfaceCraft"} <= set(
        info["engines"]
    )
    blob = base64.b64encode(sleeve()).decode()
    key = s.call("design_asset", blob=blob)["_meta"]["asset"]
    from gallery_check import run

    with tempfile.TemporaryDirectory() as test:
        source = Path(test)
        (source / "Input.stl").write_bytes(sleeve())
        spec = source / "Fit.json"
        spec.write_text(json.dumps(dict(format="xel-recover-1", seconds=1)))
        report = run(s, spec, source / "short")
        assert any(
            "exceeded" in r.get("reason", "") or "timed out" in r.get("reason", "")
            for r in report["attempts"]
        )
        print("PASS bounded recovery", flush=True)
    return s.call(
        "design_model",
        action="create",
        title="Bore study",
        format="stl",
        kind="mesh",
        asset=key,
        dimensions=dict(width=18, depth=15.58846, height=12),
    )


def exercise(page, ui, initial, server, saved):
    page.set_viewport_size(dict(width=1400, height=1030))
    button = ui.locator("#recognise")
    expect(button).to_be_visible(timeout=50000)
    button.click()
    keep = ui.locator("#keepRecovered")
    expect(keep).to_be_visible(timeout=480000)
    summary = ui.locator("#recognitionResult")
    print("FIT", summary.inner_text(), flush=True)
    expect(summary).to_contain_text("Selected Script")
    expect(summary).to_contain_text("Surface")
    ui.locator("#root").screenshot(path=OUT / "Recognition-fit.png")
    field = ui.locator("#fitSize")
    expect(field).to_have_value("8")
    field.fill("8.5")
    ui.locator("#fitChange").click()
    expect(summary).to_contain_text("8 → 8.5 mm", timeout=120000)
    first = initial["structuredContent"]
    result = server.call(
        "design_model",
        action="recognise",
        project=first["project"],
        base=first["base"],
        parameter="hole_1_d",
        measurement=55,
    )["structuredContent"]
    assert "asset" not in result and result["status"] == "Review"
    ui.locator("#root").screenshot(path=OUT / "Recognition-edit.png")
    keep.click()
    expect(button).to_have_text("Recognise features", timeout=90000)
    button.click()
    expect(summary).to_contain_text("8.5 mm · Cylinder confirmed", timeout=150000)
    print("FEATURES", summary.inner_text(), flush=True)
    ui.locator("#root").screenshot(path=OUT / "Recognition-features.png")
    assert (
        len(server.call("design_model", action="list")["structuredContent"]["designs"])
        == 2
    )
