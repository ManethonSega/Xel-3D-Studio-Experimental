"""Product-specific data only in tests. Xel selects the dimensions and constructs all solids."""

import hashlib
import json
import math
import zipfile
from pathlib import Path

from assembly_check import OUT, asset, files, invoke, setup
from playwright.sync_api import expect


def start(server):
    setup(server)
    root = Path(__file__).with_name("fixtures")
    f = json.loads((root / "coast130.json").read_text(encoding="utf-8"))
    d = json.loads((root / "concurrence.json").read_text(encoding="utf-8"))
    f["sources"].update(d["sources"])
    q = f["assembly"]
    q["title"] = "Coast 130 · Ackermann"
    q["synthesis"] = d["synthesis"]
    q["kinematics"]["controls"][0].update(range=[-26, 28], required=[-20, 22], margin=1.5)
    ids = {}
    for k, v in f["sources"].items():
        print("CAD", k, flush=True)
        m = server.call("cad_part", **v)["structuredContent"]
        assert m.get("saved"), str(m)[:500]
        ids[k] = m["project"]
    for part in q["components"]:
        part["project"] = ids[part.pop("source")]
    print("Optimizing", flush=True)
    res = invoke(server, action="correct", **q)
    m = res["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:750]
    r = m["mechanism"]
    e = r["evaluation"]
    a = e["design"]
    print(
        "FIT",
        {k: v for k, v in a.items() if k != "curve"},
        a["curve"][0],
        a["curve"][-1],
        e["limits"],
        e["samples"],
        flush=True,
    )
    files(server, m)
    (OUT / "Ackermann.zip").write_bytes(b"".join(asset(server, k) for k in r["archive"]))
    verify(r)
    with zipfile.ZipFile(OUT / "Ackermann.zip") as archive:
        assert json.loads(archive.read("Report.json"))["evaluation"] == e
    assert hashlib.sha256((OUT / "Ackermann.zip").read_bytes()).hexdigest() == r["archiveHash"]
    restored = server.call("assembly", action="open", project=m["project"])["structuredContent"]
    assert restored["asset"] == m["asset"] and restored["mechanism"]["evaluation"] == e
    print("PASS saved synthesis, STEP, plates, graph, controls and source revision", flush=True)
    return res


def verify(r):
    e = r["evaluation"]
    d = e["design"]
    ctrl = e["controls"][d["control"]]
    assert len(r["components"]) == 24 and len(r["pairs"]) == 276 and len(r["plates"]) == 2
    assert len(r["connections"]) == 6 and all(
        c["style"] == "snap" and c["axialTest"] for c in r["connections"]
    )
    assert sum(abs(c["travel"]) == 360 for c in r["connections"]) == 4
    assert [c["usable"] for c in e["controls"][1:4]] == [[-80, 0], [0, 80], [0, 48]]
    assert (
        e["independentRoll"] >= 864
        and e["assemblyExtremes"] >= 189
        and e["coupledPoses"] >= 1000
        and e["maxLoopError"] < 1e-6
    )
    assert d["baseline"] > 1 and d["fitPeak"] < d["baseline"] * 0.05 and d["peak"] <= d["tolerance"]
    assert d["initial"] != d["selected"] and len(d["candidates"]) >= 9 and len(d["members"]) == 3
    assert d["selected"] == min((error, x) for x, error in d["candidates"] if error is not None)[1]
    assert ctrl["usable"][0] <= -20 and ctrl["usable"][1] >= 22
    assert all(k in e["limits"] for k in ("0+", "0-"))
    g, i, l, o = ctrl["parts"]

    def center(a, b):
        return next(
            m["pivot"][:2]
            for m in r["mates"]
            if m["kind"] == "coaxial" and set(m["parts"]) == {a, b}
        )

    pivot, other = center(g, i), center(g, o)
    p1, p2 = center(i, l), center(o, l)
    assert abs(math.dist(p1, p2) - math.dist(pivot, other)) > 1
    sites = {s["member"]: s["origin"][:2] for s in r["spec"]["connections"]["sites"]}
    inside, outside, rear, second = [sites[k] for k in d["axes"]]
    assert rear[0] == second[0] and pivot[0] == inside[0] and other[0] == outside[0]

    def rotate(p, c, deg):
        t = math.radians(deg)
        x, y = p[0] - c[0], p[1] - c[1]
        return c[0] + x * math.cos(t) - y * math.sin(t), c[1] + x * math.sin(t) + y * math.cos(t)

    errors = []
    for (a, b, ideal, err), frame in zip(d["curve"], ctrl["frames"], strict=True):
        assert abs(b - frame[1]) < 1e-7
        assert abs(math.dist(rotate(p1, pivot, a), rotate(p2, other, b)) - math.dist(p1, p2)) < 1e-6
        if not a:
            assert abs(b) < 1e-7
            continue
        # Independent oracle uses the displaced wheel centers and intersects the
        # rotating input axle line with the fixed rear line in world coordinates.
        left = rotate(inside, pivot, a)
        right = rotate(outside, other, b)
        y = left[1] + (left[0] - rear[0]) / math.tan(math.radians(a))
        expected = math.degrees(math.atan((right[0] - rear[0]) / (y - right[1])))
        errors.append(abs(expected - b))
        assert a * b > 0 and ((abs(a) > abs(b)) if a > 0 else (abs(b) > abs(a)))
    assert max(errors) <= d["tolerance"] and len(errors) >= 84
    print(
        "PASS independent displaced-axis check",
        len(errors) + 1,
        "positions, maximum error",
        max(errors),
        flush=True,
    )


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(120000)
    expect.set_options(timeout=120000)
    page.set_viewport_size({"width": 1480, "height": 1020})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    act = lambda key: loc('[data-act="' + key + '"]').click()
    expect(loc("h1")).to_have_text(initial["structuredContent"]["title"])
    act("tab:try")
    act("trial:coupled")
    expect(loc('[id^="pose-"]')).to_have_count(8)
    curve = initial["structuredContent"]["mechanism"]["evaluation"]["design"]["curve"]

    def snap(name):
        page.wait_for_timeout(650)
        loc(".page").screenshot(path=OUT / ("Synthesis-" + name + ".png"))

    def steer(x):
        before = loc("#world").screenshot()
        loc("#pose-0").fill(str(x))
        out = next(row[1] for row in curve if row[0] == x)
        expect(loc("#solvedAngle")).to_have_text(f"{out:.2f}°")
        page.wait_for_timeout(250)
        assert loc("#world").screenshot() != before

    steer(22)
    snap("Coast")
    act("fitLoop")
    steer(-20)
    snap("Linkage")
    act("fitWhole")
    for i, value in enumerate([-70, 65, 32, 75, 90, 55, 35], 1):
        loc("#pose-" + str(i)).fill(str(value))
    act("home")
    loc("#pose-0").scroll_into_view_if_needed()
    steer(18)
    loc('[data-act="trial:coupled"]').scroll_into_view_if_needed()
    snap("Assembly")
    act("poseReset")
    expect(loc("#solvedAngle")).to_have_text("0.00°")
    act("trial:connections")
    expect(loc(".jointBadge")).to_be_visible()
    act("trial:coupled")
    page.set_viewport_size({"width": 850, "height": 900})
    expect(loc("#fitReadout")).to_be_visible()
    assert loc("#fitReadout").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
    print(
        "PASS interactive fit, both locks, isolated linkage, simultaneous controls, reset and narrow panel",
        flush=True,
    )
