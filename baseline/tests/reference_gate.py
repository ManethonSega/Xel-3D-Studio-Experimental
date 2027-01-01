"""Cross-platform acceptance of the packaged reference gate using a synthetic outline."""

import os, base64, io, json, tempfile
from PIL import Image, ImageDraw
from assembly_check import invoke, setup, files, Server
from art_briefs import op


def exercise(s):
    setup(s)
    im = Image.new("RGBA", (120, 140), (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon(
        [(10, 125), (10, 95), (20, 15), (100, 15), (110, 95), (110, 125)],
        fill="#348c8a",
    )
    raw = io.BytesIO()
    im.save(raw, "PNG")
    ref = s.call("design_asset", blob=base64.b64encode(raw.getvalue()).decode())[
        "_meta"
    ]["asset"]
    settings = dict(
        brief="A tapered test shell",
        aspect=0.9,
        eye=[0, -1, 0],
        fidelity=dict(scorecard=True, features=["Tapered top", "Flat foot"]),
        concepts=[
            dict(name="Rejected", features=[op("Body", "new", "rect(55,8).extrude(6)")])
        ],
    )
    trial = dict(kind="form", art=json.dumps(settings))

    def call(**kw):
        return invoke(s, action="correct", **kw)["structuredContent"]

    missing = call(**trial)
    assert not missing.get("saved") and "reference" in missing["reason"], missing
    bad = call(**trial, reference=ref)

    def gate(m):
        assert m.get("saved"), str(m)[:350]
        return m["mechanism"]["artwork"]["fidelity"]

    def head(m):
        return dict(project=m["project"], base=m["revision"])

    assert gate(bad)["state"] == "Rebuild"
    assert not call(**head(bad), art=trial["art"]).get("saved")
    settings["rebuilds"] = [
        dict(
            name="Measured",
            features=[
                dict(
                    part="Body",
                    op="new",
                    type="trace",
                    width=36,
                    height=38,
                    depth=8,
                    count=6,
                    ruled=True,
                )
            ],
        )
    ]
    match = call(**head(bad), art=json.dumps(settings))
    f = gate(match)
    assert f["state"] == "Review" and f["history"][0]["state"] == "Rebuild", f
    files(s, match)
    review = dict(
        image="outdated",
        checks=[
            dict(match=True, why="Upper section narrows."),
            dict(match=True, why="Foot ends on a level plane."),
        ],
    )
    assert not call(**head(match), appraisal=json.dumps(review)).get("saved")
    review["image"] = f["image"]
    assert not call(**head(match), appraisal=json.dumps(review)).get("saved")
    review["scores"] = dict.fromkeys(
        "silhouette proportions continuity identity negativeSpace detail material coherence".split(),
        8,
    )
    checked = call(**head(match), appraisal=json.dumps(review))
    assert (
        gate(checked)["score"] == 80
        and gate(checked)["visual"]
        and checked["mechanism"]["accepted"]
    )
    files(s, checked)
    review["checks"][0].update(
        match=False, why="The upper radius needs another construction."
    )
    rejected = call(**head(checked), appraisal=json.dumps(review))
    assert (
        gate(rejected)["state"] == "Rebuild" and not rejected["mechanism"]["accepted"]
    )
    print(
        "PASS image attachment, rejection, replacement, tracing, revision, review and stale protection"
    )
    # Explicit manual placements and keep-outs use the centre of the printed part.
    cfg = dict(
        printer="Lab",
        material="PLA",
        nozzle=0.4,
        layer=0.2,
        parts={"Shelf": dict(positions=[[6, 0]])},
    )
    cfg["calibration"] = [
        dict(printer=t, material="PLA", nozzle=0.4, layer=0.2, neck=n, clean=True)
        for t, n in [("Lab", 0.5), ("Other", 0.7)]
    ]
    art = dict(
        brief="Removable support trial",
        aspect=1,
        breakaway=cfg,
        concepts=[
            dict(
                name="Test",
                features=[
                    op("Shelf", "new", "rect(5,16).extrude(21).translate((-10,0,0))"),
                    op("Shelf", "add", "rect(25,16).extrude(3).translate((0,0,20))"),
                ],
            )
        ],
    )

    def test():
        return call(kind="form", art=json.dumps(art))

    m = test()
    assert m.get("saved"), str(m)[:400]
    b = m["mechanism"]["breakaway"]
    assert (
        b["count"] == 1
        and b["profile"]["neck"] == 0.5
        and b["profile"]["calibrated"]
        and b["trials"][0]["modeled"]["supportLayers"] == 0
    )
    files(s, m)
    cfg["parts"]["Shelf"]["avoid"] = [[4, -1, 7, 1]]
    assert not test().get("saved")
    cfg["parts"]["Shelf"] = dict(positions=[[-10, 0]])
    assert not test().get("saved")
    print("PASS calibrated manual contact, exclusion and blocked placement")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as td:
        os.environ["LOCALAPPDATA"] = td
        server = Server()
        try:
            exercise(server)
        finally:
            server.close()
