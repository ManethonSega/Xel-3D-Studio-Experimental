"""Rebuild Coast from independent CAD sources with the packaged Xel tools."""

from pathlib import Path
import hashlib, json, zipfile
from playwright.sync_api import expect
from assembly_check import invoke, setup, asset, files, OUT


def start(server):
    setup(server)
    fixture = json.loads(
        Path(__file__).with_name("fixtures").joinpath("coast130.json").read_text(encoding="utf-8")
    )
    ids = {}
    for k, query in fixture["sources"].items():
        print("Building", k, flush=True)
        data = server.call("cad_part", **query)["structuredContent"]
        assert data.get("saved"), str(data)[:320]
        ids[k] = data["project"]
    q = fixture["assembly"]
    for part in q["components"]:
        part["project"] = ids[part.pop("source")]
    print("Solving coupled assembly", flush=True)
    response = invoke(server, action="correct", **q)
    data = response["structuredContent"]
    assert data.get("saved") and data["passed"], str(data)[:550]
    m = data["mechanism"]
    files(server, data)
    b = b"".join(asset(server, k) for k in m["archive"])
    path = OUT / "Coast-130.zip"
    path.write_bytes(b)
    e = m["evaluation"]
    print(
        "RESULT",
        len(m["components"]),
        len(m["pairs"]),
        len(m["plates"]),
        {k: v for k, v in e.items() if k not in ["controls", "order", "parents"]},
        flush=True,
    )
    with zipfile.ZipFile(path) as z:
        assert json.loads(z.read("Report.json"))["evaluation"] == e
    assert (len(m["components"]), len(m["pairs"]), len(m["plates"])) == (24, 276, 2)
    assert all(c["axialTest"] and c["style"] == "snap" for c in m["connections"])
    assert (
        len(m["connections"]) == 6 and sum(abs(c["travel"]) == 360 for c in m["connections"]) == 4
    )
    assert e["maxLoopError"] < 1e-6 and e["insertionPairSamples"] > 0
    assert [s.get("usable") for s in e["controls"][:4]] == [[-22, 22], [-80, 0], [0, 80], [0, 48]]
    assert e["coupledPoses"] == 1080 and e["independentRoll"] == 864 and e["assemblyExtremes"] >= 81
    assert [e["limits"][s][0] for s in ("0-", "0+", "1-", "2+")] == [-24, 24, -82.5, 82.5]
    assert len(e["controls"][0]["frames"]) == 89
    reopened = server.call("assembly", action="open", project=data["project"])["structuredContent"]
    assert reopened["asset"] == data["asset"] and reopened["mechanism"]["evaluation"] == e
    print("PASS Coast 130", hashlib.sha256(b).hexdigest(), flush=True)
    return response


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(120000)
    expect.set_options(timeout=120000)
    page.set_viewport_size({"width": 1440, "height": 960})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    act = lambda key: loc('[data-act="' + key + '"]').click()
    expect(loc("h1")).to_have_text(initial["structuredContent"]["title"])
    act("tab:try")
    act("trial:coupled")
    expect(loc('[id^="pose-"]')).to_have_count(8)

    def snap(key):
        page.wait_for_timeout(650)
        loc(".page").screenshot(path=OUT / ("Coupled-" + key + ".png"))

    snap("Coast")
    for i, x in enumerate((22, -68, 55, 18, 55, 80, 40, 65)):
        before = loc("#world").screenshot()
        loc("#pose-" + str(i)).fill(str(x))
        expect(loc("#poseValue" + str(i))).to_have_text(str(x) + (" mm" if i == 3 else "°"))
        page.wait_for_timeout(150)
        assert before != loc("#world").screenshot()
    act("home")
    snap("Travel")
    loc("#pose-0").scroll_into_view_if_needed()
    loc("#pose-3").fill("38")
    act("home")
    snap("Lift")
    act("poseReset")
    for i in range(8):
        expect(loc("#pose-" + str(i))).to_have_value("0")
    act("trial:connections")
    expect(loc(".jointBadge")).to_be_visible()
    act("trial:coupled")
    page.set_viewport_size({"width": 805, "height": 880})
    expect(loc("#pose-0")).to_be_attached()
    print(
        "PASS eight motion controls, reset, member transitions, connectors and narrow layout",
        flush=True,
    )
