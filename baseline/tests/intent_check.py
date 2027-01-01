"""Experimental briefs. The compiler only sees public Xel requests."""

import json, sys, zipfile, copy
from playwright.sync_api import expect
from assembly_check import setup, OUT, invoke, files, asset
import fidelity_check as old
import outside_check as legacy


def trial():
    i = sys.argv.index("--intent")
    return sys.argv[i + 1 : i + 3]


# C, D, sign for C. The same models, geometry bounds and views go to B/C/D.
directions = {
    "Coast": (
        "Floating, light canopy with a narrow shoulder and a slim edge",
        "Protective, heavy canopy with a broad shoulder and a thick edge",
        -1,
    ),
    "Lamp": (
        "Slender leaves with a narrow side profile",
        "Broad leaves with a wide side profile",
        -1,
    ),
    "Iris": (
        "Sculpted facets with a pronounced shoulder",
        "Subtle folds with a quiet shoulder",
        1,
    ),
    "Driver": ("Strongly fluted and faceted grip", "Soft, almost round grip", 1),
    "Clock": ("Airy arch with fine rims", "Substantial arch with thick rims", -1),
}


def configure(plan, name, condition):
    if condition in ("R","S","G"):
        import refine31
        configure(plan,name,"A" if condition=="R" else "C")
        return refine31.prepare(plan,name,condition)
    spec = plan["direction"]
    d = spec["design"]
    c, o, sign = directions[name]
    brief = dict(
        mode="Replicate",
        request=plan["intent"],
        keep=spec["cues"],
        explore=[],
        assumptions=["Infer hidden sections from the supplied engineering envelope."],
        freedom="high",
    )
    d["brief"] = brief
    if condition == "A":
        return
    d.pop("reconstruct")
    brief.update(mode="Reinterpret", keep=spec["cues"][:1], explore=spec["cues"][1:])
    f = {v["name"]: v["shape"] for v in plan["forms"]}
    v = d["variables"]
    if name == "Coast":
        v[:] = [
            v[1],
            old.control("Edge crown", 126.8, 129, ("Board", ["sections", 3, 2])),
        ]
        brief["reshape"] = ["Board"]
    elif name == "Lamp":
        v[:] = [
            old.control("Leaf depth", 0.95, 2.25, ("Tall", ["sections", 5, 4])),
            v[0],
        ]
        brief["reshape"] = ["Tall", "Low"]
    elif name == "Iris":
        brief["alternatives"] = [
            dict(
                reason="Angular fold spacing " + str(k),
                replace={"Bowl": dict(f["Bowl"], sides=k)},
            )
            for k in (12, 20)
        ]
    elif name == "Driver":
        v[:] = [
            dict(old.control("Relief", 0.015, 0.09, ("Palm", ["depth"])), unit="ratio"),
            v[0],
        ]
        brief["alternatives"] = [
            dict(
                reason="Change transverse lobes to " + str(k),
                replace={"Palm": dict(f["Palm"], ribs=k)},
            )
            for k in (5, 12)
        ]
    else:
        brief["alternatives"] = []
        for r in (0.7, 1.3):
            repl = {
                tag: dict(
                    f[tag], program=f[tag]["program"] + f".edges('>Z').fillet({r})"
                )
                for tag in ("Arch0", "Arch1")
            }
            brief["alternatives"].append(
                dict(reason=f"Rolled edge radius {r} mm", replace=repl)
            )
    if condition != "B":
        phrase = c if condition == "C" else o
        brief.update(
            request=phrase,
            goals=[
                dict(
                    phrase=phrase,
                    control=t["name"],
                    direction=(
                        "increase"
                        if (sign if condition == "C" else -sign) > 0
                        else "decrease"
                    ),
                )
                for t in v[: 1 if name in ("Lamp", "Driver") else 2]
            ],
        )


def start(s):
    name, condition = trial()
    if condition == "T":
        from fresh30 import text_trial

        return text_trial(s, name)
    assert condition in ("A", "B", "C", "D","R","S","G")
    sys.argv.extend(["--fidelity", name])
    return old.start(s)


def record(s, result, name, condition):
    m = result["structuredContent"]
    b = m["mechanism"]
    d = b["outside"]["direction"]
    print("FIT RESULT", str(d["fitted"])[:500], flush=True)
    label = f"Run30-{name}-{condition}"
    src = OUT / f"Fidelity-{name}.zip"
    if condition in ("R","S","G"):
        import refine31
        refine31.verify(s,m,name,condition)
    src.rename(OUT / (label + ".zip"))
    (OUT / (label + ".json")).write_text(
        json.dumps(
            dict(
                step=m["asset"],
                passed=m["passed"],
                decision=d["state"],
                controls=d.get("evaluation"),
                fitted=d["fitted"],
                attempts=d["iterations"],
                shortlist=[c["index"] for c in d["selection"]["shortlist"]],
                views=[v["overlap"] for v in d["views"]],
            ),
            indent=2,
        )
    )
    for k, i in (
        ("compare", d["visual"]),
        ("options", d["selection"]["choices"]),
        ("studio", b["render"]["image"]),
    ):
        (OUT / f"{label}-{k}.png").write_bytes(asset(s, i))
    return result


def exercise(page, ui, initial, server, saved):
    name, condition = trial()
    page.set_default_timeout(60000)
    page.set_viewport_size(dict(width=1480, height=1020))
    loc = lambda selector: ui.locator("#studioHost " + selector)
    expect(loc("h1")).to_have_text(initial["structuredContent"]["title"], timeout=60000)
    if condition not in ("A","R"):
        expect(loc("#designBrief")).to_be_visible(timeout=60000)
    if condition in ("R","S","G"):
        expect(loc("#geometryCard")).to_be_visible(timeout=60000)
        loc('[data-act="inspectShape"]').first.click()
        expect(loc('img[alt="Assembled STEP inspection"]')).to_be_visible()
        loc(".page").screenshot(path=OUT / f"Run31-{name}-{condition}-review.png")
        page.keyboard.press("Escape")
    loc(".page").screenshot(path=OUT / f"Run30-{name}-{condition}-workspace.png")
    loc('[data-act="viewConcepts"]').first.click()
    expect(loc('img[alt="Compared designs"]')).to_be_visible()
    loc(".page").screenshot(path=OUT / f"Run30-{name}-{condition}-choices.png")
    page.keyboard.press("Escape")
    if condition == "T" and name == "Cairn":
        import fresh30

        fresh30.exercise(page, ui, server, initial)
