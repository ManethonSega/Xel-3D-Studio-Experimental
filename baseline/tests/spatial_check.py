"""Supply only XYZ goals to the packaged server. Audit every returned pose independently."""

from assembly_check import invoke, setup, asset, files, OUT
from playwright.sync_api import expect
import hashlib, json, zipfile, math

q1 = dict(
    input=[32, 76],
    envelope=[198, 152, 55],
    error=1.1,
    paths=[
        [
            [-60, 136, 76, 34],
            [-30, 140, 76, 35],
            [0, 146, 76, 36.5],
            [30, 152, 76, 38],
            [60, 156, 76, 39],
        ]
    ],
)
q2 = dict(
    input=[105, 87],
    envelope=[210, 180, 60],
    error=1.2,
    paths=[
        [
            [-48, 23, 125, 34],
            [-24, 27, 125, 35],
            [0, 33, 125, 36.5],
            [24, 39, 125, 38],
            [48, 43, 125, 39],
        ],
        [
            [-48, 185, 46, 34],
            [-24, 182, 46, 34.6],
            [0, 177, 46, 35.6],
            [24, 172, 46, 36.6],
            [48, 169, 46, 37.2],
        ],
    ],
)


q3 = dict(
    input=[46, 62],
    envelope=[190, 156, 56],
    error=0.05,
    maxGears=2,
    paths=[[[-40, 130, 92, 37], [0, 138, 88, 36], [40, 146, 84, 35]]],
)


def audit(e, q):
    net = e["spatial"]
    c = net["chosen"]
    ctrl = e["controls"][0]
    teeth = c["teeth"]
    assert len(net["meshes"]) == len(teeth) - 1 == len(c["tree"])
    assert len(net["alternatives"]) >= (1 if q.get("maxGears") == 2 else 2) and len(
        c["links"]
    ) == len(q["paths"])
    assert c["rates"][0] == 1
    for m in net["meshes"]:
        a, b = m["driver"], m["driven"]
        assert abs(teeth[a] * c["rates"][a] + teeth[b] * c["rates"][b]) < 1e-8
        assert m["contactRatio"] > 1.15 and m["pitchSamples"] >= 40
        assert (
            abs(
                math.dist(c["centers"][a], c["centers"][b])
                - net["module"] * (teeth[a] + teeth[b]) / 2
            )
            < 1e-7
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
            v = math.radians(a * c["rates"][k]) + link["phase"]
            x, y, _ = c["centers"][k]
            assert (
                math.dist(
                    A[:2], [x + link["radius"] * math.cos(v), y + link["radius"] * math.sin(v)]
                )
                < 1e-5
            )
            assert (
                math.dist(B, [o + row[6] * u for o, u in zip(link["origin"], link["axis"])]) < 1e-5
            )
            peak = max(peak, abs(row[6] - row[7]))
            heights.append(B[2] - A[2])
        assert max(heights) - min(heights) > 1.8
    assert peak <= q["error"] and abs(peak - c["peak"]) < 1e-5


def make(server, i):
    q = [q1, q2, q3][i]
    title = ["Inclined transfer", "Twin lift", "Oblique travel"][i]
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
        c["tree"],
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
    assert len(a["pairs"]) == math.comb(len(a["components"]), 2)
    assert all(v["overlap"] < 1e-5 for v in a["pairs"])
    assert len([j for j in a["joints"] if j["kind"] == "spherical"]) == 2 * len(q["paths"])
    files(server, m)
    path = OUT / ("Spatial-" + ["Transfer", "Twin", "Oblique"][i] + ".zip")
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
        loc(".page").screenshot(path=OUT / ("Spatial-" + name + ".png"))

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
        return e["spatial"]["chosen"]["tree"]

    first = test(initial)
    loc("#pose-0").fill("-30")
    snap("Transfer")
    act("sideView")
    snap("Profile")
    second = make(server, 1)
    page.evaluate(
        """params=>document.querySelector("iframe").contentWindow.postMessage({jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",
        second,
    )
    assert first != test(second)
    loc("#pose-0").fill("32")
    snap("Twin")
    act("planView")
    page.set_viewport_size({"width": 850, "height": 900})
    expect(loc("#outputs")).to_be_visible()
    assert loc("#outputs").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
    oblique = make(server, 2)
    assert all(
        abs(v) > 0.01
        for v in oblique["structuredContent"]["mechanism"]["evaluation"]["spatial"]["chosen"][
            "links"
        ][0]["axis"]
    )
    failed = invoke(
        server,
        action="correct",
        kind="invent",
        goal=dict(q1, paths=[[[a, x, 60 + a * a / 200, z] for a, x, y, z in q1["paths"][0]]]),
        title="Impossible",
    )
    assert not failed["structuredContent"].get("saved")
    print(
        "PASS spatial motion, distinct transmission graphs, rejected path, STEP, plates, project recovery, output displays, both locks and narrow layout",
        flush=True,
    )
