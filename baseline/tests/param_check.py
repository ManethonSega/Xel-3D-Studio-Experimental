"""An analytic drawing independent of Xel's model and a deliberately poor first fit."""

import json, tempfile, os, math
from direction_check import drawing, FRONT, legacy
from assembly_check import invoke, asset, files, setup, OUT, Server


def check(s):
    setup(s)
    pts = [(11 + 5 * math.sin(math.pi * i / 60), 30 - i) for i in range(61)]
    ref = drawing(s, [("polygon", pts + [(-x, y) for x, y in reversed(pts)])])
    outer = dict(
        name="Sleeve",
        part="Body",
        op="new",
        shape=dict(
            type="equation",
            samples=9,
            frame="XY",
            parameters=dict(
                height=dict(value=60, range=[60, 60], unit="mm", source="given"),
                rim=dict(value=11, range=[11, 11], unit="mm", source="measured"),
                bulge=dict(value=1, range=[0, 7], unit="mm", source="inferred"),
            ),
            law=dict(
                x=0,
                y=0,
                z="height*t",
                rx="rim+bulge*sin(180*t)",
                ry="rim+bulge*sin(180*t)",
                twist=0,
                wall="2+t",
            ),
        ),
    )
    plan = dict(
        intent="An open sleeve with thicker material at the upper rim",
        bounds=[-20, -20, -1, 20, 20, 61],
        minimum=0.91,
        forms=[outer],
        direction=dict(
            cues=["Curved flanks"],
            views=[
                dict(
                    asset=ref,
                    eye=FRONT,
                    minimum=0.90,
                    landmarks=[
                        dict(name="Belly", axis="horizontal", at=0.50, tolerance=0.02),
                        dict(
                            name="Shoulder", axis="horizontal", at=0.25, tolerance=0.02
                        ),
                    ],
                )
            ],
            tune=dict(name="Sleeve", parameter="bulge", steps=[4, 5, -2]),
        ),
    )

    def study():
        return invoke(s, action="study", outside=json.dumps(plan), studioRender=True)[
            "structuredContent"
        ]

    result = study()
    print("Study", str(result.get("reason"))[:330], flush=True)
    selection = result["selection"]
    cards = selection["cards"]
    print("Candidates", [(c.get("rank"), c.get("error")) for c in cards], flush=True)
    assert selection["index"] == 2 and cards[1]["dimensions"]["Sleeve"]["bulge"] == 5
    assert not cards[0]["views"][0]["landmarks"][0]["passed"]
    assert cards[1]["views"][0]["passed"] and "Out of bounds" in cards[2]["error"]
    (OUT / "Direction-Formula-Choices.png").write_bytes(asset(s, selection["choices"]))
    art = dict(
        brief=plan["intent"],
        aspect=0.53,
        eye=FRONT,
        concepts=[
            dict(
                name="Sleeve", features=[legacy.slot(outer)], colors={"Body": "#477774"}
            )
        ],
    )
    r = invoke(
        s,
        action="correct",
        kind="form",
        art=json.dumps(art),
        studioRender=True,
        envelope=result["envelope"],
        decision="Retain the shoulder curvature and open core.",
    )["structuredContent"]
    assert r.get("saved"), str(r)[:300]
    files(s, r)
    d = r["mechanism"]["outside"]["direction"]
    print("Final", d["views"], flush=True)
    assert d["views"][0]["passed"]
    (OUT / "Direction-Formula-Fit.png").write_bytes(asset(s, d["visual"]))
    plan["direction"].pop("tune")
    for bad in ["height.__class__", "open('test')", "1/(t-t)", "1e999", "height**9999"]:
        outer["shape"]["law"]["z"] = bad
        reject = study()
        assert not reject.get("passed") and "envelope" not in reject
    print("PASS equation, bounds, landmarks, correction and rejection", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Xel equations ") as folder:
        os.environ["LOCALAPPDATA"] = folder
        s = Server()
        try:
            check(s)
        finally:
            s.close()
