"""An analytic target with known intrinsics and exact projections, unrelated to product artwork."""

import itertools, json
from direction_check import drawing, B, TOP, FRONT
from assembly_check import invoke, asset
from outside_check import slot


def check(s):
    def rectangle(x, y):
        return drawing(s, [(B, [(-x / 2, -y / 2), (x / 2, y / 2)])])

    corners = list(itertools.product((-15, 15), (-8, 8), (0, 20)))
    pixels = [
        [320 + 540 * x / (110 - z), 320 - 540 * y / (110 - z)] for x, y, z in corners
    ]
    views = [
        dict(asset=rectangle(w, h), eye=eye, minimum=0.96)
        for w, h, eye in [
            (30, 20, FRONT),
            (16, 20, [1, 0, 0]),
            (30, 16, TOP),
            (60, 32, TOP),
        ]
    ]
    views[-1]["camera"] = dict(xyz=corners, pixels=pixels, focalPx=540)
    views[0]["components"] = [
        dict(name="Front", box=[0.2, 0.3, 0.8, 0.7], parts=["Solid"], minimum=0.98)
    ]
    form = dict(
        name="Mass",
        part="Solid",
        op="new",
        color="#216f74",
        shape=dict(
            program='part = cq.Workplane("XY").rect(width,depth).extrude(20)',
            dimensions=dict(width=26, depth=19),
        ),
    )
    params = [
        dict(
            name=k,
            source="inferred",
            range=limits,
            targets=[["Mass", ["dimensions", k]]],
        )
        for k, limits in [("width", [23, 35]), ("depth", [11, 22])]
    ]
    design = dict(
        scale="20 mm height, origin at centre of lower face",
        count=24,
        variables=params,
        critique=dict(
            reason="Increase width and reduce depth to match the supplied front and side views",
            values=[30, 16],
        ),
    )
    p = dict(
        intent="Four calibrated rectangular views",
        forms=[form],
        bounds=[-20, -13, -1, 20, 13, 22],
        minimum=0.99,
        direction=dict(cues=["Rectangular profile"], views=views, design=design),
    )
    result = invoke(s, action="study", studioRender=True, outside=json.dumps(p))[
        "structuredContent"
    ]
    assert result.get("envelope"), str(result)[:360]
    rows = result["selection"]["cards"]
    assert (
        len(rows) == 30 and rows[0]["values"] == [30, 16] and rows[0]["passed"]
    ), rows[:1]
    art = dict(
        brief=p["intent"],
        aspect=1.5,
        eye=FRONT,
        concepts=[
            dict(name="Control", features=[slot(form)], colors={"Solid": "#216f74"})
        ],
    )
    fitted = invoke(
        s,
        action="correct",
        kind="form",
        studioRender=True,
        art=json.dumps(art),
        decision="Check front, side, top and perspective projections",
        envelope=result["envelope"],
    )["structuredContent"]
    assert fitted.get("saved"), str(fitted)[:320]
    b = fitted["mechanism"]
    d = b["outside"]["direction"]
    assert d["state"] == "Review" and d["views"][-1]["camera"]["rmsPx"] < 0.001
    assert len(d["iterations"]) == 3 and not b["accepted"]
    # This score is a positive control on a known reference, never a product verdict.
    vote = dict(
        render=b["render"]["image"],
        visual=d["visual"],
        scores=dict.fromkeys(
            "silhouette proportions continuity identity negativeSpace detail material coherence judgment".split(),
            10,
        ),
        checks=[dict(match=True, why="Synthetic rectangular test control")],
    )
    result = s.call(
        "assembly",
        action="judge",
        project=fitted["project"],
        base=fitted["revision"],
        judgment=json.dumps(vote),
    )["structuredContent"]
    assert result["mechanism"]["accepted"], d["quality"]
    print(
        "PASS 24 trials, critique, three assembled alternatives, calibrated four-view positive control",
        flush=True,
    )
