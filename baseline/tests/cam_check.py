"""Supply only XYZ goals to the packaged server. Audit every returned pose independently."""

from assembly_check import invoke, setup, asset, files, OUT
from playwright.sync_api import expect
import hashlib, json, zipfile, math


def line(o, v, values):
    return [
        [a, *[round(x + d * s, 5) for x, d in zip(o, v)]]
        for a, s in zip(range(-75, 76, 25), values)
    ]


def goal(*paths):
    return dict(
        input=[81, 102, 35],
        axis=[-1, 0, 0],
        envelope=[210, 204, 120],
        error=0.45,
        paths=list(paths),
    )


q1 = goal(line([170, 108, 96], [1, 0.3, 0.22], [-4, -4, -2, 0, 2, 4, 4]))
q2 = goal(
    line([167, 43, 96], [1, -0.2, 0.22], [-3, -3, -1, 0, 2, 3, 3]),
    line([170, 161, 94], [1, 0.2, -0.25], [0, 2, 3, 0, -3, -2, 0]),
)
q3 = goal(
    line([166, 69, 96], [1, 0, 0.2], [-3, -2, -1, 0, 1, 2, 3]),
    line([169, 134, 94], [1, 0, -0.16], [-4.5, -3, -1.5, 0, 1.5, 3, 4.5]),
)


q4 = dict(
    input=[99, 86, 40],
    axis=[0.6, -0.8, 0],
    envelope=[204, 208, 132],
    seed=376,
    error=0.42,
    paths=[
        [
            [a, 95 + 0.35 * t, 170 + t, 97 - 0.28 * t]
            for a, t in [(-70, -4), (-45, -2), (-20, 0), (0, 0), (20, 1.5), (55, 4), (75, 4)]
        ]
    ],
)


def audit(e, q):
    net = e["spatial"]
    c = net["chosen"]
    ctrl = e["controls"][0]
    teeth = c["teeth"]
    groups = c["cam"]["groups"]
    assert (
        c["cam"]["axis"] == q["axis"]
        and 0 < c["cam"]["play"] < 2
        and 0 < c["cam"]["contactError"] <= q["error"]
        and e["contactPairSamples"] > e["pairSamples"]
    )
    assert len(net["meshes"]) == 1 and net["meshes"][0]["checks"] == 75
    assert abs(teeth[0] + teeth[1] * c["rates"][1]) < 1e-8
    assert len(net["alternatives"]) == len(q["paths"]) == len(c["links"])
    assert sorted(i for g in groups for i in g["outputs"]) == list(range(len(q["paths"])))
    assert all(
        0.23 < g["gap"] < 0.42 and g["pressure"] <= 36 and g["curvatureRadius"] > 4.8
        for g in groups
    )
    frames = ctrl["frames"]
    start, end = ctrl["usable"]
    assert len(frames) == e["samples"] == 2 * (end - start) + 1
    assert e["insertionPairSamples"] > 0 and e["pairSamples"] > 0 and e["maxLoopError"] < 1e-6
    peak = 0
    for i, link in enumerate(c["links"]):
        k = link["shaft"]
        for a, x, y, z in q["paths"][i]:
            row = frames[round(2 * (a - start))][i]
            assert math.dist(row[3:6], [x, y, z]) <= q["error"]
        heights = []
        for j, frame in enumerate(frames):
            a = start + j / 2
            row = frame[i]
            A, B = row[:3], row[3:6]
            assert abs(math.dist(A, B) - link["length"]) < 1e-5
            group = groups[k]
            assert i in group["outputs"]
            v = math.radians(group["angles"][j])
            x, y, z = group["pivot"]
            dx, dy, _ = link["arm"]
            assert (
                math.dist(
                    A,
                    [
                        x + dx * math.cos(v) - dy * math.sin(v),
                        y + dx * math.sin(v) + dy * math.cos(v),
                        z,
                    ],
                )
                < 1e-5
            )
            assert (
                math.dist(B, [o + row[6] * u for o, u in zip(link["origin"], link["axis"])]) < 1e-5
            )
            peak = max(peak, abs(row[6] - row[7]))
            heights.append(B[2] - A[2])
        assert max(heights) - min(heights) > 0.8
    assert peak <= q["error"] and abs(peak - c["peak"]) < 1e-5


def make(server, i):
    q = [q1, q2, q3, q4][i]
    title = ["Dwell and lift", "Independent return", "Proportional slides", "Oblique input"][i]
    r = invoke(server, action="correct", kind="invent", goal=q, title=title)
    m = r["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:680]
    a = m["mechanism"]
    e = a["evaluation"]
    c = e["spatial"]["chosen"]
    print(
        "FIT",
        title,
        c["teeth"],
        c["cam"]["play"],
        c["ports"],
        c["peak"],
        e["samples"],
        e["pairSamples"],
        e["insertionPairSamples"],
        len(a["components"]),
        len(a["plates"]),
        flush=True,
    )
    audit(e, q)
    if i == 2:
        assert c["cam"]["beforeContactError"] > q["error"] and e["spatial"]["rejected"]
    assert len(a["pairs"]) == math.comb(len(a["components"]), 2)
    assert all(v["overlap"] < 1e-5 for v in a["pairs"])
    assert len([j for j in a["joints"] if j["kind"] == "spherical"]) == 2 * len(q["paths"])
    assert any(
        set(mate["parts"]) == {"Tower", "Pinion"}
        and abs(mate["gap"] - 0.32) < 0.001
        and abs(mate["engagement"] - 12) < 0.001
        and abs(sum(a * b for a, b in zip(mate["axis"], q["axis"]))) > 0.99999
        for mate in a["mates"]
    )
    files(server, m)
    path = OUT / ("Cam-" + ["Dwell", "Return", "Shared", "Oblique"][i] + ".zip")
    path.write_bytes(b"".join(asset(server, k) for k in a["archive"]))
    assert hashlib.sha256(path.read_bytes()).hexdigest() == a["archiveHash"]
    with zipfile.ZipFile(path) as z:
        assert json.loads(z.read("Report.json"))["evaluation"] == e
    restored = server.call("assembly", action="open", project=m["project"])["structuredContent"]
    assert restored["mechanism"]["evaluation"] == e and restored["asset"] == m["asset"]
    return r


def start(server):
    setup(server)
    return make(server, 0)


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(90000)
    expect.set_options(timeout=60000)
    page.set_viewport_size({"width": 1460, "height": 995})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    act = lambda key: loc('[data-act="' + key + '"]').click()

    def snap(name):
        page.wait_for_timeout(650)
        loc(".page").screenshot(path=OUT / ("Cam-" + name + ".png"))

    def test(result):
        m = result["structuredContent"]
        expect(loc("h1")).to_have_text(m["title"])
        act("tab:try")
        act("trial:coupled")
        expect(loc("#outputs")).to_be_visible()
        e = m["mechanism"]["evaluation"]
        c = e["controls"][0]
        for j in [0, -1]:
            before = loc("#world").screenshot()
            loc("#pose-0").fill(str(c["usable"][j]))
            for k, row in enumerate(c["frames"][j]):
                expect(loc("#slidePos" + str(k))).to_have_text(f"{row[6]:.2f} mm")
            page.wait_for_timeout(350)
            assert loc("#world").screenshot() != before
        act("poseReset")
        expect(loc("#poseValue0")).to_have_text("0°")
        return e["spatial"]["chosen"]["ports"]

    first = test(initial)
    loc("#pose-0").fill("-30")
    snap("Dwell")
    act("sideView")
    snap("Profile")
    second = make(server, 1)
    page.evaluate(
        """params=>document.querySelector("iframe").contentWindow.postMessage({jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",
        second,
    )
    assert first == [0] and test(second) == [0, 1]
    loc("#pose-0").fill("32")
    snap("Return")
    shared = make(server, 2)
    page.evaluate(
        """params=>document.querySelector("iframe").contentWindow.postMessage({jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",
        shared,
    )
    assert test(shared) == [0, 0]
    loc("#pose-0").fill("65")
    snap("Shared")
    oblique = make(server, 3)
    page.evaluate(
        """params=>document.querySelector("iframe").contentWindow.postMessage({jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",
        oblique,
    )
    assert test(oblique) == [0]
    loc("#pose-0").fill("45")
    snap("Oblique")
    act("planView")
    page.set_viewport_size({"width": 850, "height": 900})
    expect(loc("#outputs")).to_be_visible()
    assert loc("#outputs").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
    failed = invoke(
        server,
        action="correct",
        kind="invent",
        goal=dict(q1, paths=[[[a, x, 60 + a * a / 200, z] for a, x, y, z in q1["paths"][0]]]),
        title="Impossible",
    )
    assert not failed["structuredContent"].get("saved")
    print(
        "PASS bevel mesh, profile motion, shared and independent rocker graphs, rejected path, STEP, plates, project recovery, output displays, both locks and narrow layout",
        flush=True,
    )
