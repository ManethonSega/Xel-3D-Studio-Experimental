"""Run 28 black box client. Only ordinary JSON and images go to the plugin."""

import json, zipfile, sys
from playwright.sync_api import expect
from assembly_check import invoke, asset, setup, OUT
import direction_check as prior
import outside_check as legacy
from direction_check import key


def control(title, lo, hi, *targets):
    return dict(name=title, source="inferred", range=[lo, hi], targets=targets)


def submit(s, plan, ref, cues, refs, variables, parts):
    views = [
        dict(
            asset=a,
            eye=e,
            roll=r,
            minimum=m,
            regions=[
                dict(box=[0.18, 0.16, 0.82, 0.59], name="Upper centre", limit=0.30),
                dict(box=[0.2, 0.65, 0.8, 0.93], name="Lower edge", limit=0.32),
            ],
        )
        for a, e, r, m in refs
    ]
    views[0]["components"] = [
        dict(name=p, parts=[p], box=box, minimum=minimum) for p, box, minimum in parts
    ]
    plan["direction"] = dict(
        cues=cues,
        views=views,
        design=dict(
            scale=plan["intent"] + " Dimensions in mm, outer limits in bounds.",
            variables=variables,
            reconstruct=dict(
                forms=sorted(
                    {target[0] for var in variables for target in var["targets"]}
                    | {
                        f["name"]
                        for f in plan["forms"]
                        if "part" in f
                        and f["shape"].get("type")
                        in ("skin", "petal", "spine", "silhouette")
                    }
                ),
                rounds=3,
            ),
        ),
    )
    if "--intent" in sys.argv:
        import intent_check

        intent_check.configure(plan, *intent_check.trial())
    args = dict(action="study", outside=json.dumps(plan), studioRender=True)
    if ref:
        args["reference"] = ref
    r = invoke(s, **args)["structuredContent"]
    assert r.get("envelope"), str(r)[:500]
    cards = r["selection"]["cards"]
    print("CANDIDATES", len(cards), r["selection"]["shortlist"], flush=True)
    if "--intent" in sys.argv and sys.argv[sys.argv.index("--intent") + 2] not in ("A","R"):
        assert 8 <= len(cards) <= 14 and 1 <= len(r["selection"]["shortlist"]) <= 3
        return r["envelope"]
    assert len(cards) == (8 if plan.get("sculpt") else 18) and len(r["selection"]["shortlist"]) == 3
    return r["envelope"]


def return_brief(s, plan, ref, cues, refs, variants):
    name = key()
    forms = {f["name"]: f["shape"] for f in plan["forms"]}

    def radius(tag, i, lo, hi):
        return control(
            tag + str(i), lo, hi, *[(tag, ["sections", i, k]) for k in (3, 4)]
        )

    if name == "Lamp":
        for tag in ("Tall", "Low"):
            forms[tag].update(tilt=-0.17, size=[126, 182.29], origin=[1.6, -5.78])
        variables = [
            control(
                "Spread", 121, 130, *[(tag, ["size", 0]) for tag in ("Tall", "Low")]
            ),
            control(
                "Foreshortening",
                -0.23,
                -0.12,
                *[(tag, ["tilt"]) for tag in ("Tall", "Low")],
            ),
        ]
        parts = [
            ("Shade", [0.2, 0.12, 0.8, 0.70], 0.45),
            ("Base", [0.36, 0.85, 0.64, 0.96], 0.35),
        ]
    if name == "Coast":
        # Keep the mounting station and the opening around the steering input fixed.
        forms["Board"].clear()
        forms["Board"].update(variants[0]["replace"]["Board"])
        variables = [
            control("Canopy", 64, 70, ("Board", ["sections", 2, 3])),
            control("Shoulder", 30, 39, ("Board", ["sections", 3, 4])),
        ]
        parts = [
            ("Body", [0.15, 0.53, 0.85, 0.75], 0.14),
            ("Canopy", [0.20, 0.12, 0.8, 0.34], 0.20),
        ]
    if name == "Iris":
        variables = [radius("Bowl", 1, 69, 75), radius("Bowl", 3, 69, 75)]
        parts = [("Vessel", [0.14, 0.4, 0.86, 0.86], 0.6)]
    if name == "Driver":
        forms["Palm"].update(variants[-1]["replace"]["Palm"])
        variables = [radius("Palm", 2, 26, 32), radius("Palm", 4, 27, 32)]
        parts = [("Grip", [0.48, 0.2, 0.9, 0.72], 0.3)]
    if name == "Clock":
        variables = []
        for i, k in enumerate(("Arch0", "Arch1")):
            r = 79 if i == 0 else 35
            f = forms[k]
            f.update(
                dimensions={"rim": r},
                program=f["program"].replace("circle(" + str(r) + ")", "circle(rim)"),
            )
            variables.append(control(k, r - 2, r + 1, (k, ["dimensions", "rim"])))
        parts = [("Dial", [0.05, 0.14, 0.95, 0.91], 0.18)]
    goal = {"Lamp": 0.95, "Iris": 0.95, "Driver": 0.95, "Clock": 0.90, "Coast": 0.93}
    refs[0] = (*refs[0][:3], goal[name])
    return submit(s, plan, ref, cues, refs, variables, parts)


def start(s):
    setup(s)
    name = key()
    if name == "Sharpener":
        import calibration_check

        calibration_check.check(s)
        import os, subprocess
        from pathlib import Path

        exe = (
            next(Path(os.environ["LOCALAPPDATA"]).glob("**/Engines/*/py/python.exe"))
            if os.name == "nt"
            else sys.executable
        )
        subprocess.run([exe, Path(__file__).with_name("fit_units.py")], check=True)
    if name in ("Lamp", "Coast", "Iris", "Clock", "Driver"):
        q = legacy.design(
            s, name, lambda s, p, r=None: prior.propose(s, p, r, return_brief)
        )
        if name == "Driver":
            a = json.loads(q["art"])
            a["roll"] = -68
            a["concepts"][0]["features"].pop()
            # The first render lost the collar and reduced the shaft to a thin line.
            o = a["concepts"][0]["features"]
            o.extend(
                [
                    dict(
                        legacy.block(
                            "Band",
                            "circle(8).extrude(4).edges().fillet(0.65).translate((0,0,-39))",
                        )["shape"],
                        part="Gauge",
                        op="add",
                    ),
                    dict(
                        legacy.block(
                            "GripEdge", "circle(.86).extrude(2.8).translate((20,0,6.1))"
                        )["shape"],
                        part="Plate",
                        op="add",
                        repeat=28,
                    ),
                ]
            )
            q["art"] = json.dumps(a)
        if name == "Clock":
            a = json.loads(q["art"])
            c = a["concepts"][0]
            c["colors"].update(Hour="#c59142", Relay="#a67537", Dial="#d8b484")
            # Open up both gear webs, preserving the pitch profile and centre bores.
            for f in c["features"] + a["features"]:
                if f["part"] in ("Hour", "Relay") and f.get("repeat") == 6:
                    f["program"] = f["program"].replace("circle(6.7)", "circle(7.35)")
                if f["part"] == "Long" and f["op"] == "add":
                    f["program"] = f["program"].replace(",135)", ",127)")
            q["art"] = json.dumps(a)
    else:
        from new_briefs import unseen

        q = unseen(s, name, submit, control)
    first = legacy.check(s, name, q, "Fidelity")
    m = first["structuredContent"]
    b = m["mechanism"]
    d = b["outside"]["direction"]
    assert not b["accepted"] and d["iterations"]
    if "--intent" not in sys.argv:
        assert len(d["iterations"]) >= 3
    if "--intent" in sys.argv:
        import intent_check

        return intent_check.record(s, first, *intent_check.trial())
    study = d["reconstruction"]
    print("RECONSTRUCTION", json.dumps(study), flush=True)
    assert len(study["attempts"]) == 3 and study["selected"] == d["fitted"]["index"]
    assert any("rank" in x for x in study["attempts"]), study
    assert d["fitted"]["rank"] >= study["baseline"]["rank"] or d["fitted"]["passed"]
    if name in ("Stand", "Flower"):
        sweep = b["sweepCheck"]
        assert sweep["poses"] == 121 and sweep["pairChecks"] >= 121
        end = sweep["frames"][-1]
        if name == "Flower":
            assert end["Ring"] == 17 and all(end[f"Leaf{i}"] > 45 for i in range(5))
        else:
            assert end["Arm"] == 89
    path = OUT / f"Fidelity-{name}.zip"
    with zipfile.ZipFile(path) as z:
        assert json.loads(z.read("Fitted.json"))["winner"] == d["fitted"]
        for file, k in [("Overlay", "overlay"), ("Visual", "visual")]:
            raw = z.read(file + ".png")
            assert asset(s, d[k]) == raw
            (OUT / f"Fidelity-{name}-{file}.png").write_bytes(raw)
        assert all("landmarks" in v["reference"] and "quality" in v for v in d["views"])
    print(
        "ASSEMBLED",
        d["state"],
        [v["overlap"] for v in d["views"]],
        d["quality"],
        flush=True,
    )
    if name == "Clock":
        scores = dict.fromkeys(
            "silhouette proportions continuity identity negativeSpace detail material coherence judgment".split(),
            10,
        )
        vote = dict(
            render=b["render"]["image"],
            visual=d["visual"],
            scores=scores,
            checks=[
                dict(match=True, why="Artificial maximum rating for rejection test")
                for cue in d["cues"]
            ],
        )
        test = s.call(
            "assembly",
            action="judge",
            project=m["project"],
            base=m["revision"],
            judgment=json.dumps(vote),
        )["structuredContent"]
        assert not test["mechanism"]["accepted"]
        assert test["mechanism"]["outside"]["direction"]["critique"]["score"] < 100
    return first


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(90000)
    expect.set_options(timeout=60000)
    page.set_viewport_size({"width": 1460, "height": 990})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    expect(loc("h1")).to_have_text(initial["structuredContent"]["title"])
    loc('[data-act="rebuildLog"]').first.click()
    expect(ui.locator("#rebuildTable tbody tr")).to_have_count(3)
    loc(".page").screenshot(path=OUT / f"Fidelity-{key()}-rebuild.png")
    page.keyboard.press("Escape")
    loc('[data-act="fitOverlay"]').first.click()
    loc("#fitAlpha").fill("34")
    expect(loc("#fitCad")).to_have_css("opacity", "0.34")
    assert (
        loc("#fitArt").evaluate(
            "async e=>{let i=new Image();i.src=e.style.backgroundImage.slice(5,-2);await i.decode();return i.naturalWidth}"
        )
        == 540
    )
    loc("#fitView").select_option("1")
    expect(loc("#fitCad")).to_have_css("background-position-y", "100%")
    loc("#fitView").select_option("0")
    loc("#fitHeat").check()
    expect(loc("#fitDelta")).to_be_visible()
    loc(".page").screenshot(path=OUT / f"Fidelity-{key()}-heatmap.png")
    page.keyboard.press("Escape")
    page.wait_for_timeout(800)
    loc(".page").screenshot(path=OUT / f"Fidelity-{key()}-studio.png")
    print("PASS fitted overlay", key(), flush=True)
