"""Text-only requests and ChatGPT's editable, test-side interpretations.
Generated after solver freeze. No meshes, reference images or target solids.
"""

import json
from assembly_check import invoke, asset, files, setup, OUT
from outside_check import slot, block
from intent_check import record

FROZEN = "6cb3f2a808860d8de073f386dfd24b63aee29237"
# Data only: station constraints and functional negatives are the assistant input.
# The same client mounts each brief and Xel generates/examines the alternatives.
inputs = {
    "Reed": dict(
        request="A windswept desk rest with a fine waist. Hold three 10 mm pens upright, 18 mm apart, at least 30 mm deep. Make the body 40 mm high.",
        stations=[
            [0, 0, 0, 41, 21, 0],
            [1, 1, 7, 40, 20, 1],
            [3, 0, 22, 37, 18, 3],
            [2, 0, 40, 39, 20, 5],
        ],
        control=[2, 4, 15, 20, 16],
        phrase="Narrow waist across the short axis",
        cuts=[f"circle(5.5).extrude(39).translate(({x},0,6))" for x in (-18, 0, 18)],
        empty=[f"circle(5).extrude(33).translate(({x},0,7))" for x in (-18, 0, 18)],
        solid=["box(45,8,4).translate((0,0,3))"],
        color="#237672",
    ),
    "Tide": dict(
        request="A sculpted napkin ring. Give it a generous wave at the middle and a clear 38 mm passage. Keep the height at 28 mm.",
        stations=[
            [0, 0, 0, 29, 27, 0],
            [0, 0, 6, 30, 29, 10],
            [2, 0, 14, 32, 28, 21],
            [0, 0, 22, 30, 29, 32],
            [0, 0, 28, 29, 27, 40],
        ],
        control=[2, 3, 29, 36, 35],
        phrase="Amplify the central wave",
        cuts=["circle(19.5).extrude(32).translate((0,0,-2))"],
        empty=["circle(19).extrude(32).translate((0,0,-2))"],
        solid=["circle(21).circle(20).extrude(26).translate((0,0,1))"],
        color="#bb7043",
    ),
    "Cairn": dict(
        request="A pebble-shaped place card holder with broad low shoulders. Stand a 1 mm card in a 42 mm long slot at least 7 mm deep. Overall height 24 mm.",
        stations=[
            [0, 0, 0, 37, 17, 0],
            [0, 0, 6, 38, 19, 0],
            [0, 0, 14, 35, 18, 2],
            [0, 0, 24, 29, 12, 2],
        ],
        control=[1, 4, 16, 24, 23],
        phrase="Spread the low shoulder",
        cuts=["box(44,1.5,12).translate((0,0,21))"],
        empty=["box(42,1,8).translate((0,0,20))"],
        solid=["box(42,6,9).translate((0,0,7))"],
        color="#446087",
    ),
}


def text_trial(s, name):
    setup(s)
    r = inputs[name]
    rows = r["stations"]
    z = rows[-1][2]
    i, k, lo, hi, goal = r["control"]
    v = dict(
        name="Section",
        source="design",
        range=[lo, hi],
        targets=[["Contour", ["sections", i, k]]],
        unit="mm",
    )
    field = dict(
        mode="Invent",
        freedom="high",
        request=r["request"],
        keep=["Measured opening and height"],
        explore=[r["phrase"]],
        assumptions=["Print flat on the XY plane"],
        reshape=["Contour"],
        goals=[
            dict(
                control="Section",
                phrase=r["phrase"],
                direction="target",
                value=goal,
                tolerance=0.2,
            )
        ],
        gauges=[dict(part="Shell", axis="Z", min=z - 0.01, max=z + 0.01)],
    )
    outer = dict(
        name="Contour",
        part="Shell",
        op="new",
        color=r["color"],
        retain=0.35,
        shape=dict(type="spine", sections=rows, ruled=True),
    )
    plan = dict(
        intent=r["request"],
        eye=[1, -1.7, 1.3],
        bounds=[-52, -45, -1, 52, 45, z + 2],
        minimum=0.48,
        forms=[outer],
        direction=dict(
            cues=[r["phrase"], "Unobstructed access"],
            views=[],
            design=dict(
                scale="Millimetres in XY, rising along Z", variables=[v], brief=field
            ),
        ),
    )

    def study(p, **args):
        return invoke(s, action="study", outside=json.dumps(p), **args)[
            "structuredContent"
        ]

    first = study(plan)
    print("Invent", name, first.get("reason"), flush=True)
    assert first["passed"] and first["envelope"], str(first)[:420]
    print(
        "Finalists",
        [(x["index"], x["construction"]) for x in first["selection"]["shortlist"]],
        flush=True,
    )
    shape = lambda x: block("Gauge", x)["shape"]
    art = dict(
        brief=r["request"],
        eye=plan["eye"],
        aspect=rows[0][3] * 2 / z,
        gauges=[
            dict(shape(x), part="Shell", mode=m)
            for m in ("empty", "solid")
            for x in r[m]
        ],
        instructions=[
            "Print base down. Clear the opening and verify the fit on a sample."
        ],
        concepts=[
            dict(
                name="Study",
                features=[slot(outer)]
                + [dict(shape(x), part="Shell", op="cut") for x in r["cuts"]],
                colors={"Shell": r["color"]},
            )
        ],
    )
    result = invoke(
        s,
        action="correct",
        kind="form",
        title=name,
        studioRender=True,
        art=json.dumps(art),
        envelope=first["envelope"],
        decision="Keep the dimensioned aperture clear through the checked access depth.",
    )
    m = result["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:650]
    files(s, m)
    b = m["mechanism"]
    (OUT / f"Fidelity-{name}.zip").write_bytes(
        b"".join(asset(s, k) for k in b["archive"])
    )
    record(s, result, name, "T")
    d = b["outside"]["direction"]
    assert not d["views"] and d["evaluation"]["targetsMet"] and not b["accepted"]
    assert len(d["selection"]["shortlist"]) == 3
    return result


def exercise(page, ui, server, initial):
    from playwright.sync_api import expect

    loc = lambda selector: ui.locator("#studioHost " + selector)
    # The runner has its own empty local profile. No real preferences are changed.
    pref = lambda **kw: server.call("assembly", action="taste", **kw)[
        "structuredContent"
    ]
    assert not pref()["enabled"]
    loc('[data-act="taste"]').click()
    loc("#tasteNote").fill("Retain soft creases")
    loc('[data-act="saveTaste"]').click()
    expect(loc("#tasteNote")).not_to_be_visible()
    assert pref()["preferenceNote"] == "Retain soft creases"
    loc('[data-act="taste"]').click()
    expect(loc("#tasteNote")).to_have_value("Retain soft creases")
    loc('[data-act="resetTaste"]').click()
    expect(loc("#tasteNote")).not_to_be_visible()
    assert not pref()["enabled"]
    loc('[data-act="editIntent"]').click()
    loc("#pin0").check()
    loc("#freedom").select_option("low")
    loc(".page").screenshot(path=OUT / "Run30-pin.png")
    loc('[data-act="applyIntent"]').click()
    expect(loc("#designBrief")).to_contain_text("Locked", timeout=350000)
    m = initial["structuredContent"]

    def get(n):
        return server.call("assembly", action="review", project=m["project"], base=n)[
            "structuredContent"
        ]["outside"]["direction"]["evaluation"]["controls"][0]

    prev = get(m["revision"])
    latest = get(m["revision"] + 1)
    assert (
        latest["pinned"] and not prev["pinned"] and prev["actual"] == latest["actual"]
    )
    print("PASS rechecked locked revision and local preference lifecycle", flush=True)
