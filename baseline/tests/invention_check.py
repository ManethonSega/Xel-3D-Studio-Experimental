"""Black box tests. Supply targets only and check the returned geometry independently."""

import hashlib, math, zipfile, json
from assembly_check import invoke, setup, asset, files, OUT
from playwright.sync_api import expect

goals = [
    dict(
        input=[35, 42],
        envelope=[170, 125, 48],
        path=[[-25, 89, 80], [0, 110, 80], [25, 131, 80]],
        error=0.5,
    ),
    dict(
        input=[44, 39],
        envelope=[180, 145, 48],
        path=[[-24, 102, 70], [-12, 110, 73], [0, 120, 80], [12, 129, 91], [24, 135, 105]],
        error=1.0,
    ),
]


def make(server, i):
    q = goals[i]
    label = ["Guide", "Rise"][i]
    z = invoke(
        server,
        action="correct",
        kind="invent",
        goal=q,
        title=["Straight-line guide", "Rising transfer"][i],
    )
    m = z["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:550]
    files(server, m)
    r = m["mechanism"]
    b = b"".join(asset(server, k) for k in r["archive"])
    path = OUT / f"Invent-{label}.zip"
    path.write_bytes(b)
    e = r["evaluation"]
    assert hashlib.sha256(b).hexdigest() == r["archiveHash"]
    with zipfile.ZipFile(path) as a:
        assert json.loads(a.read("Report.json"))["evaluation"] == e
    assert (
        server.call("assembly", action="open", project=m["project"])["structuredContent"][
            "mechanism"
        ]["evaluation"]
        == e
    )
    n = e["network"]
    c = n["chosen"]
    h = n["home"]
    g = c["anchors"]
    frames = e["controls"][0]["frames"]
    start, end = q["path"][0][0], q["path"][-1][0]
    print(
        "FIT",
        label,
        c["id"],
        g,
        c["bars"],
        c["peak"],
        c["rms"],
        len(c["parameters"]),
        len(frames),
        len(r["components"]),
        e["pairSamples"],
        e["insertionPairSamples"],
        len(n["alternatives"]),
        flush=True,
    )
    assert e["samples"] == len(frames) == len(n["target"]) == 4 * (end - start) + 1
    assert e["insertionPairSamples"] > 0 and e["pairSamples"] > 0 and e["maxLoopError"] < 1e-5
    assert (
        len(c["parameters"]) >= 4
        and sum(abs(x - y) > 1e-5 for x, y in zip(c["initial"], c["parameters"])) >= 2
    )
    assert len(n["alternatives"]) > 20 and any(a.get("reason") for a in n["alternatives"])
    assert n["mobility"] == 2 * (len(h) - g) - len(c["bars"]) == 1
    assert h[0] == q["input"]
    for t, x, y in q["path"]:
        j = 4 * (t - start)
        assert (
            math.dist(n["target"][j], [x, y]) < 1e-6
            and math.dist(frames[j][-1], [x, y]) <= q["error"]
        )

    def angle(p):
        return math.atan2(p[g][1] - p[0][1], p[g][0] - p[0][0])

    errors = []
    for j, p in enumerate(frames):
        assert all(math.dist(a, b) < 1e-6 for a, b in zip(p[:g], h[:g]))
        assert abs(math.remainder(math.degrees(angle(p) - angle(h)) - start - j / 4, 360)) < 1e-5
        for a, b in c["bars"]:
            assert abs(math.dist(h[a], h[b]) - math.dist(p[a], p[b])) < 1e-5
        errors.append(math.dist(p[-1], n["target"][j]))
    assert abs(max(errors) - c["peak"]) < 1e-5 and max(errors) <= q["error"]
    return z


def start(server):
    setup(server)
    return make(server, 0)


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(120000)
    expect.set_options(timeout=30000)
    page.set_viewport_size({"width": 1460, "height": 980})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    act = lambda key: loc('[data-act="' + key + '"]').click()

    def snap(name):
        page.wait_for_timeout(650)
        loc(".page").screenshot(path=OUT / ("Invent-" + name + ".png"))

    def test(result, degree):
        m = result["structuredContent"]
        expect(loc("h1")).to_have_text(m["title"])
        act("tab:try")
        act("trial:coupled")
        expect(loc("#routeXY")).to_be_visible()
        before = loc("#world").screenshot()
        loc("#pose-0").fill(str(degree))
        e = m["mechanism"]["evaluation"]
        c = e["controls"][0]
        xy = c["frames"][4 * (degree - c["usable"][0])][-1]
        expect(loc("#routeXY")).to_have_text(f"{xy[0]:.2f} / {xy[1]:.2f} mm")
        page.wait_for_timeout(300)
        assert loc("#world").screenshot() != before
        return e["network"]["chosen"]["bars"]

    first = test(initial, 20)
    snap("Guide")
    act("planView")
    loc("#pose-0").fill("-25")
    snap("Plan")
    act("poseReset")
    expect(loc("#poseValue0")).to_have_text("0°")
    loc('[aria-label="Isometric"]').click()
    second = make(server, 1)
    page.evaluate(
        """params=>document.querySelector("iframe").contentWindow.postMessage({jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",
        second,
    )
    assert first != test(second, -18)
    snap("Rise")
    page.set_viewport_size({"width": 850, "height": 900})
    expect(loc("#routeView")).to_be_visible()
    assert loc("#routeView").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
    failed = invoke(
        server, action="correct", kind="invent", goal=dict(goals[0], maxBars=1), title="Impossible"
    )
    assert not failed["structuredContent"].get("saved")
    print(
        "PASS two distinct synthesized graphs, STEP, plates, replay, both directions, reset, narrow layout and no solution",
        flush=True,
    )
    multi(server)


def multi(server):
    from pathlib import Path

    root = Path(__file__).with_name("fixtures")
    f = json.loads((root / "coast130.json").read_text(encoding="utf-8"))
    d = json.loads((root / "concurrence.json").read_text(encoding="utf-8"))
    f["sources"].update(d["sources"])
    for k in d["sources"]:
        f["sources"][k]["parameters"]["armLen"] = 18.5
    f["sources"]["Link"]["program"] += ".translate((armLen-19,0,0))"
    q = f["assembly"]
    q["title"] = "Coast 130 · Two dimensions"
    q["synthesis"] = dict(
        control=0,
        tolerance=0.12,
        concurrent=d["synthesis"]["concurrent"],
        variables=[
            dict(parameter="spread", bounds=[-8, 8], precision=0.25),
            dict(parameter="armLen", bounds=[18, 20], precision=0.25),
        ],
    )
    q["kinematics"]["controls"][0].update(range=[-20, 22], required=[-20, 22], margin=0)
    ids = {}
    for k, v in f["sources"].items():
        m = server.call("cad_part", **v)["structuredContent"]
        assert m.get("saved"), str(m)[:500]
        ids[k] = m["project"]
    for part in q["components"]:
        part["project"] = ids[part.pop("source")]
    print("Optimizing two dimensions", flush=True)
    res = invoke(server, action="correct", **q)
    m = res["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:700]
    r = m["mechanism"]
    a = r["evaluation"]["design"]
    print(
        "FIT Coast",
        a["initial"],
        a["selected"],
        a["baseline"],
        a["peak"],
        len(a["candidates"]),
        flush=True,
    )
    assert a["baseline"] > 1 and a["peak"] <= 0.12 and len(a["candidates"]) <= 54
    assert all(x != y for x, y in zip(a["initial"], a["selected"]))
    assert a["fitPeak"] == min(v for _, v in a["candidates"] if v is not None)
    files(server, m)
    (OUT / "Invent-Coast.zip").write_bytes(b"".join(asset(server, k) for k in r["archive"]))
