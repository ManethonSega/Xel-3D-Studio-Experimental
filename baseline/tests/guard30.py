"""Black box tests for language controls. Isolated user profile, no account edits."""

import copy
import hashlib
import json
import os
import tempfile
from pathlib import Path
from workflow import Server, OUT
from assembly_check import invoke, setup, asset


def profile(label):
    return dict(
        intent="A wide shoulder above a slimmer waist with a level foot",
        bounds=[-48, -36, -1, 48, 36, 51],
        minimum=0.28,
        forms=[
            dict(
                name=label,
                part="Shell",
                op="new",
                shape=dict(
                    type="spine",
                    ruled=True,
                    sections=[
                        [0, 0, 0, 30, 18, 0],
                        [0, 0, 12, 24, 16, 2],
                        [0, 0, 32, 32, 22, 6],
                        [0, 0, 50, 27, 19, 9],
                    ],
                ),
            )
        ],
        direction=dict(
            cues=["Keep the foot", "Widen the shoulder"],
            views=[],
            design=dict(
                scale="mm",
                variables=[
                    dict(
                        name="Foot",
                        source="design",
                        range=[23, 35],
                        targets=[[label, ["sections", 0, 3]]],
                    ),
                    dict(
                        name="Shoulder",
                        source="design",
                        range=[28, 42],
                        targets=[[label, ["sections", 2, 3]]],
                    ),
                ],
                brief=dict(
                    mode="Invent",
                    freedom="high",
                    request="Widen the shoulder",
                    pins={"Foot": 30},
                    goals=[
                        dict(
                            phrase="Wider shoulder",
                            control="Shoulder",
                            direction="increase",
                        )
                    ],
                    reshape=[label],
                ),
            ),
        ),
    )


def test(s):
    def study(p, bad=False):
        a = invoke(s, action="study", outside=json.dumps(p))["structuredContent"]
        if bad:
            assert not a.get("passed") and not a.get("envelope"), str(a)[:280]
            print("REJECT", str(a.get("reason"))[:185], flush=True)
            return
        assert a.get("passed"), str(a)[:390]
        return a

    p = profile("Contour")
    first = study(p)
    before = asset(s, first["envelope"])

    def values(a):
        choices = a["selection"]
        cards = choices["cards"]
        assert all(c["values"][0] == 30 for c in cards)
        return choices["shortlist"][0]["values"]

    assert values(first) == [30, 42]
    for key in ["conflict", "pin", "unit", "range", "unknown", "cycle", "operation"]:
        q = copy.deepcopy(p)
        d = q["direction"]["design"]
        b = d["brief"]
        v = d["variables"][1]
        if key == "conflict":
            b.update(keep=["shoulder"], explore=["shoulder"])
        if key == "pin":
            b["pins"]["Foot"] = 31
        if key == "unit":
            v["unit"] = "inch"
        if key == "range":
            b["goals"][0]["value"] = 45
        if key == "unknown":
            b["goals"][0]["control"] = "unknown"
        if key == "cycle":
            # The restricted language accepts finite numbers, never dependent aliases.
            b["pins"] = {"Foot": "Shoulder", "Shoulder": "Foot"}
        if key == "operation":
            v["targets"][0][1] = ["ruled"]
        study(q, True)
        assert before == asset(s, first["envelope"])
    q = profile("Renamed")
    q["intent"] = "Use a different title"
    q["direction"]["design"]["variables"].reverse()
    renamed = study(q)
    assert renamed["concept"] == first["concept"]
    low = copy.deepcopy(p)
    low["direction"]["design"]["brief"]["freedom"] = "low"
    narrow = study(low)
    assert values(narrow)[1] <= 34.1 + 1e-8
    assert len(narrow["selection"]["shortlist"]) == 1
    assert first["selection"]["shortlist"] == study(p)["selection"]["shortlist"]
    print(
        "PASS locks, rejected revisions, freedom, rename, order and deterministic replay"
    )
    return first["concept"]


def refine(s):
    """Replay the actual review of the initial ring. Never score a different study."""
    from fresh30 import text_trial
    from assembly_check import files

    m = text_trial(s, "Tide")["structuredContent"]
    b = m["mechanism"]
    d = b["outside"]["direction"]
    # A previous Windows run produced the review image. Compare the deterministic
    # study + fit projection before applying the human-readable regression data.
    assert d["visual"] in {
        "502bcc798447bfb4053f5a363aead46776361d6e65dace7ed3f0c6753e62873b",  # Windows
        "f9c1b780ab5753fb53f3cdb285e5169e2536b9401b9c2d29a030d480c8c44bbd",  # Linux
    }
    project = m["project"]
    vote = dict(
        render=b["render"]["image"],
        visual=d["visual"],
        scores=dict(
            silhouette=6,
            proportions=8,
            continuity=4,
            identity=5,
            negativeSpace=9,
            detail=6,
            material=8,
            coherence=6,
        ),
        checks=[
            dict(
                match=False,
                why="The wave on Shell reads as a projecting ridge. Replace the ruled sections with a continuous loft, preserving the bore.",
            ),
            dict(
                match=True, why="The opening is visible and the required gauge cleared."
            ),
        ],
    )
    rejected = s.call(
        "assembly",
        action="judge",
        project=project,
        base=m["revision"],
        judgment=json.dumps(vote),
    )["structuredContent"]
    assert rejected["saved"] and rejected["revision"] == m["revision"] + 1
    base = rejected["revision"]
    lookup = lambda n: s.call("assembly", action="review", project=project, base=n)[
        "structuredContent"
    ]["outside"]["direction"]
    assert lookup(base)["state"] == "Rebuild"
    parent = b["spec"]["envelope"]
    p = json.loads(asset(s, parent))
    p["forms"] = p.pop("sourceForms")
    for key in ["selection", "study", "concept"]:
        p.pop(key)
    p["parent"] = parent
    br = p["direction"]["design"]["brief"]
    br.pop("resolved")
    for form in p["forms"]:
        form["shape"]["ruled"] = False
    br["reshape"] = []  # Keep the new smooth loft while preserving section targets.
    # An impossible 2 mm taller height lock must fail without modifying the project.
    for bad in [True, False]:
        candidate = copy.deepcopy(p)
        if bad:
            candidate["direction"]["design"]["brief"]["gauges"][0].update(
                min=30, max=31
            )
        env = invoke(s, action="study", outside=json.dumps(candidate))[
            "structuredContent"
        ]
        assert env["passed"]
        result = invoke(
            s,
            action="correct",
            project=project,
            base=base,
            envelope=env["envelope"],
            studioRender=True,
        )["structuredContent"]
        if bad:
            print("REJECT fitted gauge", result.get("reason"))
            assert not result.get("saved") and not result.get("passed")
            assert lookup(base)["state"] == "Rebuild"
            continue
        assert result["saved"] and result["passed"] and result["revision"] == base + 1
        files(s, result)
        after = result["mechanism"]
        new = after["outside"]["direction"]
        assert new["evaluation"]["targetsMet"] and new["state"] == "Review"
        assert (
            b["stepHash"] != after["stepHash"]
            and lookup(m["revision"])["state"] == "Review"
        )
        (OUT / "Run30-Tide-revised.png").write_bytes(asset(s, after["render"]["image"]))
        (OUT / "Run30-Tide-revised.zip").write_bytes(
            b"".join(asset(s, key) for key in after["archive"])
        )
        print(
            "PASS critique replay, rejected height change, new geometry, pending fresh review"
        )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        os.environ["LOCALAPPDATA"] = root
        s = Server()
        try:
            setup(s)
            print("Build", hashlib.sha256(Path(s.cmd).read_bytes()).hexdigest())
            image = test(s)
            refine(s)
        finally:
            s.close()
        # The second process must not need downloads.
        os.environ["HTTP_PROXY"] = os.environ["HTTPS_PROXY"] = "http://127.0.0.1:1"
        s = Server()
        try:
            out = invoke(s, action="study", outside=json.dumps(profile("Contour")))[
                "structuredContent"
            ]
            assert out["concept"] == image
            (OUT / "Restored.png").write_bytes(asset(s, image))
            print(
                "PASS restarted with unavailable HTTP proxies and identical geometry view"
            )
        finally:
            s.close()
