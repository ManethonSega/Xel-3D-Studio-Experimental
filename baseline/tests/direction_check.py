"""Run 26 client. Only declarative briefs enter the Xel process."""

import base64, json, zipfile, sys, io
from playwright.sync_api import expect
from assembly_check import invoke, asset, files, setup, OUT
import outside_check as legacy


def key():
    return sys.argv[sys.argv.index("--direction" if "--direction" in sys.argv else "--fidelity") + 1]


def drawing(s, paths):
    from PIL import Image, ImageDraw

    # Independent dimensioned elevation brief, never extracted from a test result.
    im = Image.new("RGB", (640, 640), "white")
    d = ImageDraw.Draw(im)
    for command, points in paths:
        getattr(d, command)(
            [tuple(320 + 3 * v for v in pair) for pair in points], fill="#216f74"
        )
    f = io.BytesIO()
    im.save(f, format="PNG")
    return s.call("design_asset", blob=base64.b64encode(f.getvalue()).decode())[
        "_meta"
    ]["asset"]


P = "polygon"
B = "rectangle"
E = "ellipse"
FRONT = [0, -1, 0]
TOP = [0, 0, 1]


# Optional views are independent engineering sketches, separate from the five artworks.
def references(s, name, plan, ref):
    if name == "Vise":
        front = drawing(
            s,
            [
                (B, [(-75, 7), (73, 28)]),
                (B, [(-47, -28), (-12, 10)]),
                (B, [(12, -28), (47, 10)]),
                (B, [(-69, -1), (73, 10)]),
                (B, [(73, -14), (84, 18)]),
            ],
        )
        top = drawing(s, [(B, [(-75, -42), (74, 42)]), (B, [(74, -18), (84, 18)])])
        return ["Opposing cheeks", "Clear central slot", "Reachable end wheel"], [
            (front, FRONT, 0, 0.7),
            (top, TOP, 0, 0.8),
        ]
    if name == "Winch":
        front = drawing(
            s,
            [
                (B, [(-72, 24), (72, 32)]),
                (B, [(-60, -18), (60, 14)]),
                (B, [(-4, -30), (40, -16)]),
                (B, [(31, -49), (42, -27)]),
            ],
        )
        top = drawing(s, [(E, [(-72, -72), (72, 72)])])
        return ["Circular base", "Open gears", "Raised crank"], [
            (front, FRONT, 0, 0.6),
            (top, TOP, 0, 0.85),
        ]
    specs = {
        "Lamp": (
            0.90,
            ["Asymmetric curling leaves", "Negative space", "Fine central relief"],
            [
                (B, [(-34, 55), (34, 88)]),
                (
                    P,
                    [
                        (-15, 58),
                        (-50, -18),
                        (-34, -63),
                        (-3, -90),
                        (-29, -33),
                        (-41, -10),
                        (-9, 55),
                    ],
                ),
                (
                    P,
                    [
                        (0, 57),
                        (-20, 25),
                        (53, -18),
                        (21, -69),
                        (60, -22),
                        (49, 5),
                        (21, 54),
                    ],
                ),
            ],
        ),
        "Driver": (
            0.88,
            ["Faceted grip", "Narrow collar around the bit", "Visible slider"],
            [
                (
                    P,
                    [
                        (-20, -53),
                        (-30, -31),
                        (-29, -2),
                        (-21, 24),
                        (-20, 50),
                        (20, 50),
                        (21, 24),
                        (30, -2),
                        (30, -31),
                        (20, -53),
                    ],
                ),
                (B, [(-4, 49), (4, 104)]),
            ],
        ),
        "Coast": (
            0.88,
            ["Curved bonnet", "Four wheels", "Continuous roof", "Open cabin"],
            [
                (B, [(-100, 9), (100, 40)]),
                (E, [(-90, 14), (-42, 62)]),
                (E, [(42, 14), (90, 62)]),
                (E, [(-84, -63), (84, -53)]),
                (P, [(-50, 10), (-49, -60), (-42, -60), (-42, 10)]),
                (P, [(29, 10), (22, -55), (31, -55), (39, 10)]),
            ],
        ),
        "Clock": (
            0.85,
            ["Open dial", "Splayed feet and curved arch", "Two visible hands"],
            [
                (B, [(-79, -3), (79, 3)]),
                (B, [(-25, -20), (26, 4)]),
                (B, [(72, -10), (105, 22)]),
            ],
        ),
        "Iris": (
            0.92,
            ["Faceted cream bowl", "Visible iris leaves", "Flush lid"],
            [
                (
                    P,
                    [
                        (-62, -60),
                        (-74, -27),
                        (-72, 39),
                        (-61, 65),
                        (61, 65),
                        (72, 39),
                        (74, -27),
                        (62, -60),
                    ],
                )
            ],
        ),
    }
    goal, cues, elevation = specs[name]
    return cues, [
        (ref, plan["eye"], plan.get("roll", 0), goal),
        (drawing(s, elevation), FRONT, 0, 0.55),
    ]


def propose(s, plan, ref=None, submit=None):
    name = key()
    forms = {f["name"]: f for f in plan["forms"]}

    def cad(body):
        return legacy.block("Tool", body)["shape"]

    variants = []

    def alt(title, **changes):
        variants.append(dict(name=title, replace=changes))

    if name == "Lamp":
        for tag, zs, x, y, twist in [
            (
                "Tall",
                [32.4, 42, 52, 68, 85, 101, 118, 134, 148, 160, 169, 176],
                -34,
                12,
                22,
            ),
            (
                "Low",
                [32.4, 42, 52, 62, 73, 85, 95, 105, 117, 131, 144, 153, 158],
                29,
                -9,
                -18,
            ),
        ]:
            form = forms[tag]
            primary = form["shape"]
            root = primary["sections"][0]
            rows = [
                root,
                [
                    (-18 if tag == "Tall" else 3),
                    y,
                    42,
                    6 if tag == "Tall" else 12,
                    1.7,
                    twist,
                ],
            ]
            for j, z in enumerate(zs[2:]):
                rows.append(
                    [
                        x,
                        y * (1 - j / len(zs)),
                        z,
                        8,
                        1.5 if j < len(zs) - 3 else 0.65,
                        twist * (1 - j / len(zs)),
                    ]
                )
            if tag == "Low":
                # Keep the new leaf upright at the annular seat before it twists.
                rows[1][1], rows[1][5] = -21, 0
                for j, row in enumerate(rows[2:]):
                    row[1], row[5] = -18 * (1 - j / 12), -16 * (1 - j / 12)
            profile = [
                [1, 0],
                [0.8, 0.46],
                [0.36, 0.74],
                [0.1, 0.9],
                [0, 1.48],
                [-0.1, 0.9],
                [-0.36, 0.74],
                [-0.8, 0.46],
                [-1, 0],
                [-0.8, -0.4],
                [-0.36, -0.79],
                [0, -1],
                [0.36, -0.79],
                [0.8, -0.4],
            ]
            f = dict(
                type="silhouette",
                sections=rows,
                anchor=2,
                size=[122, 178],
                origin=[2, 0],
                profile=profile,
                subdivide=0,
            )
            if tag == "Low":
                f.pop("profile")
            form["shape"] = f
            if tag == "Tall":
                alt("Slender sweep", Tall=primary)
            else:
                alt("Folded front leaf", Low=primary)
        plan["bounds"] = [-70, -44, -1, 75, 44, 181]
    elif name == "Coast":
        alt("Short canopy", Board=forms["Board"]["shape"])
        forms["Board"]["shape"] = dict(
            type="skin",
            frame="XY",
            curve="bezier",
            sections=[
                [-5, 0, 119, 63, 38, 0],
                [-4, 0, 122, 89, 50, 0],
                [-3, 0, 128, 88, 45, 0],
                [-4, 0, 130, 51, 17, 0],
            ],
        )
        alt(
            "Flat coach roof",
            Board=cad(
                'box(158,82,9).edges("|Z").fillet(36).edges(">Z").fillet(3).translate((-6,0,123))'
            ),
        )
    elif name == "Iris":
        f = forms["Bowl"]
        alt("Tall facets", Bowl=f["shape"])
        f["shape"] = dict(
            f["shape"],
            sides=16,
            sections=[
                [0, 0, z, r, r, t]
                for z, r, t in [
                    (-110, 64, 0),
                    (-88, 73, 12),
                    (-52, 75, 24),
                    (-26, 73, 35),
                    (-16, 70, 42),
                ]
            ],
        )
        alt("Octagonal", Bowl=dict(f["shape"], sides=8))
    elif name == "Driver":
        f = forms["Palm"]
        plan["bounds"] = [-35, -35, -59, 35, 35, 110]
        plan["roll"] = -68
        alt("Soft grip", Palm=f["shape"])
        rows = [
            [0, 0, z, r, r, a]
            for z, r, a in [
                (21, 20, 0),
                (37, 24, 4),
                (59, 31, 9),
                (79, 32, 14),
                (93, 30, 18),
                (102, 21, 19),
            ]
        ]
        f["shape"] = dict(
            type="spine", sections=rows, section="polygon", sides=10, panels=True
        )
        alt(
            "Fluted",
            Palm=dict(
                type="skin", sections=rows, ribs=8, depth=0.065, frame="XY", subdivide=1
            ),
        )
    elif name == "Clock":
        alt(
            "Angular feet", Arch3=forms["Arch3"]["shape"], Arch4=forms["Arch4"]["shape"]
        )
        for i, k in enumerate((-1, 1)):
            forms[f"Arch{i+3}"]["shape"] = cad(
                f"moveTo(0,{k*74}).threePointArc((67,{k*64}),(106,{k*70})).lineTo(106,{k*90}).threePointArc((48,{k*84}),(0,{k*79})).close().extrude(32).translate((0,0,-25))"
            )
        alt(
            "Reduced bezel",
            Arch0=cad("circle(76).circle(74).extrude(12).translate((0,0,-8))"),
        )
    elif name == "Winch":
        alt("Shallow spool", Cylinder=cad("circle(62).extrude(42)"))
        alt(
            "Waisted drum",
            Cylinder=cad(
                "circle(70).workplane(offset=28).circle(53).workplane(offset=26).circle(70).loft()"
            ),
        )
    elif name == "Vise":
        alt(
            "Round shoulders",
            **{
                f"Cheek{i}": cad(
                    f'box(33,62,43).edges("|X").fillet(14).translate(({x},0,35))'
                )
                for i, x in enumerate((-29, 29))
            },
        )
        alt("Short wheel", Knob=cad("box(13,28,28).translate((78,0,23))"))
    cues, refs = references(s, name, plan, ref)
    return (submit or send)(s, plan, ref, cues, refs, variants)


def send(s, plan, ref, cues, refs, variants, tune=None):
    views = [
        dict(
            asset=a,
            eye=e,
            roll=r,
            minimum=m,
            regions=[
                dict(box=[0.18, 0.16, 0.82, 0.59], name="Upper centre", limit=0.3),
                dict(box=[0.2, 0.65, 0.8, 0.93], name="Lower edge", limit=0.32),
            ],
        )
        for a, e, r, m in refs
    ]
    plan["direction"] = dict(cues=cues, views=views, alternatives=variants)
    # The shallow alternative fails the side envelope after packaging the two trains.
    if key() == "Winch":
        plan["direction"]["select"] = 1
    if tune:
        plan["direction"]["tune"] = tune
    args = dict(action="study", outside=json.dumps(plan), studioRender=True)
    if ref:
        args.update(reference=ref)
    r = invoke(s, **args)
    m = r["structuredContent"]
    assert m.get("envelope") and not m["saved"], str(m)[:490]
    assert len([a for a in r["content"] if a["type"] == "image"]) == 3
    print(
        "CANDIDATES",
        m["selection"]["index"],
        [(t.get("rank"), t.get("error")) for t in m["selection"]["cards"]],
        flush=True,
    )
    assert sum("rank" in c for c in m["selection"]["cards"]) >= 2
    for field in ("study", "concept"):
        (OUT / f"Direction-{key()}-{field}.png").write_bytes(asset(s, m[field]))
    (OUT / f"Direction-{key()}-choices.png").write_bytes(
        asset(s, m["selection"]["choices"])
    )
    return m["envelope"]


def start(s):
    setup(s)
    name = key()
    if name == "Driver":
        challenge(s)
        load_control(s)
    q = holdout(s) if name == "Guide" else legacy.design(s, name, propose)
    if name == "Driver":
        a = json.loads(q["art"])
        a["roll"] = -68
        a["concepts"][0]["features"].pop()
        q["art"] = json.dumps(a)
    first = legacy.check(s, name, q, "Direction")
    m = first["structuredContent"]
    b = m["mechanism"]
    d = b["outside"]["direction"]
    assert d["state"] in ("Review", "Rebuild") and not b["accepted"]
    with zipfile.ZipFile(OUT / f"Direction-{name}.zip") as z:
        assert json.loads(z.read("Report.json"))["outside"]["direction"] == d
        assert len(d["views"]) >= 2
        for i, v in enumerate(d["views"]):
            assert 0 <= v["overlap"] <= 1 and v["regions"]
            assert z.read(f"References/target{i}.png")
        assert z.read("Visual.png") == asset(s, d["visual"])
        assert z.read("Choices.png") == asset(s, d["selection"]["choices"])
        (OUT / f"Direction-{name}-visual.png").write_bytes(z.read("Visual.png"))
    print("VISUAL", d["state"], [v["overlap"] for v in d["views"]], flush=True)
    return first


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(120000)
    expect.set_options(timeout=90000)
    page.set_viewport_size({"width": 1460, "height": 990})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    expect(loc("h1")).to_have_text(initial["structuredContent"]["title"])
    btn = loc('[data-act="matchViews"]').first
    expect(btn).to_be_visible()
    page.wait_for_timeout(1200)
    loc(".page").screenshot(path=OUT / f"Direction-{key()}-view.png")
    for action, suffix in [("matchViews", "detail"), ("viewConcepts", "gallery")]:
        loc(f'[data-act="{action}"]').first.click()
        expect(loc("dialog img")).to_have_count(1)
        assert (
            loc("dialog img").evaluate(
                "async img=>{await img.decode();return img.naturalWidth}"
            )
            == 960
        )
        loc(".page").screenshot(path=OUT / f"Direction-{key()}-{suffix}.png")
        page.keyboard.press("Escape")
    print("PASS design review", key(), flush=True)


def challenge(s):
    # Synthetic protocol probes, never supply invented review scores for a product.
    box = drawing(s, [(B, [(-40, -40), (40, 40)])])
    outer = dict(
        name="Core",
        part="Body",
        op="new",
        shape=dict(
            type="skin",
            curve="cubic",
            frame="XY",
            subdivide=1,
            sections=[[0, 0, z, 12, 12, 0] for z in [0, 7, 17, 24]],
            walls=[4, 3, 2, 3],
        ),
    )
    direction = dict(
        views=[dict(asset=box, eye=FRONT, minimum=0.91)],
        cues=["Open core"],
        alternatives=[
            dict(
                name="Fork",
                replace=dict(
                    Core=dict(
                        type="grove",
                        branches=[
                            dict(
                                balls=[[0, 0, 0, 5], [0, 0, 9, 4]],
                                rotation=[0, 1, 0, a],
                                offset=[a / 16, 0, 0],
                            )
                            for a in [-36, 36]
                        ],
                    )
                ),
            ),
            dict(
                name="Curve",
                replace=dict(
                    Core=dict(
                        type="skin",
                        curve="bezier",
                        continuity=1,
                        sections=[
                            [0, 0, 0, 6, 6, 0],
                            [0, 0, 6, 7, 6, 10],
                            [3, 0, 13, 7, 5, 20],
                            [9, 0, 20, 6, 4, 30],
                        ],
                    )
                ),
            ),
        ],
        tune=dict(name="Core", row=2, column=3, step=2),
        select=1,
    )
    plan = dict(
        intent="Abstract surface assessment",
        bounds=[-25, -25, -10, 25, 25, 30],
        minimum=0.9,
        forms=[outer],
        direction=direction,
    )

    def study():
        return invoke(s, action="study", outside=json.dumps(plan), studioRender=True)[
            "structuredContent"
        ]

    study0 = study()
    print("PROBE", str(study0.get("reason")), flush=True)
    cards = study0["selection"]["cards"]
    print("PROBE controls", [c.get("error", c.get("rank")) for c in cards], flush=True)
    assert len(cards) == 6 and all("rank" in c for c in cards[:3])
    art = dict(
        brief=plan["intent"],
        aspect=1,
        eye=FRONT,
        concepts=[
            dict(
                name="Uniform",
                features=[legacy.slot(outer)],
                colors={"Body": "#477774"},
            )
        ],
    )
    r = invoke(
        s,
        action="correct",
        kind="form",
        art=json.dumps(art),
        studioRender=True,
        envelope=study0["envelope"],
        decision="Keep the core unobstructed.",
    )["structuredContent"]
    assert r.get("saved"), str(r)[:300]
    b = r["mechanism"]
    vote = dict(
        render=b["render"]["image"],
        visual=b["outside"]["direction"]["visual"],
        checks=[dict(match=False, why="Test rejection of a failed cue")],
        scores=dict.fromkeys(
            "silhouette proportions continuity identity negativeSpace detail material coherence".split(),
            9,
        ),
    )

    def judge(m, v, bad=False):
        return s.call(
            "assembly",
            action="judge",
            project=m["project"],
            base=m["revision"],
            judgment=json.dumps(v),
            bad=bad,
        ).get("structuredContent")

    judge(r, dict(vote, render="0" * 64), True)
    judge(r, dict(vote, study="f" * 64), True)
    neg = judge(r, vote)
    assert not neg["mechanism"]["accepted"]
    vote["checks"][0]["match"] = True
    vote["checks"][0]["why"] = "Positive synthetic control"
    judge(r, vote, True)
    approved = judge(neg, vote)
    b = approved["mechanism"]
    assert approved["asset"] == r["asset"] and approved["revision"] == r["revision"] + 2
    assert b["accepted"] and b["outside"]["direction"]["critique"]["score"] == 90
    files(s, approved)
    with zipfile.ZipFile(io.BytesIO(b"".join(asset(s, k) for k in b["archive"]))) as z:
        assert json.loads(z.read("Report.json"))["accepted"]
    print("PASS isolated review controls", flush=True)


def holdout(s):
    # A desk cable exit, introduced after the new operations and review tests.
    # Elevations in the design brief are independent of CAD pixels.
    front = drawing(
        s,
        [
            (
                P,
                [
                    (-68, 93),
                    (-68, 74),
                    (-45, 56),
                    (-39, 25),
                    (-39, 3),
                    (-33, -27),
                    (-14, -53),
                    (16, -73),
                    (39, -81),
                    (94, -81),
                    (94, -19),
                    (42, -19),
                    (26, -10),
                    (21, 4),
                    (21, 45),
                    (26, 60),
                    (46, 76),
                    (46, 93),
                ],
            )
        ],
    )
    top = drawing(s, [(E, [(-67, -56), (45, 56)]), (B, [(-12, -34), (94, 34)])])
    path = [
        (0, 0, 17),
        (0, 4, 16),
        (0, 11, 11),
        (0, 17, 10),
        (0, 23, 10),
        (2, 32, 10),
        (7, 39, 10),
        (14, 44, 10),
        (23, 46, 10),
        (29, 46, 10),
        (35, 46, 10),
    ]

    def body(radii, **k):
        return dict(
            type="skin",
            frame="normal",
            across=[0, 1, 0],
            sections=[[x, 0, z, r, r, 0] for (x, z, _), r in zip(path, radii)],
            walls=[r - 6 for r in radii],
            **k,
        )

    outer = dict(
        name="Sleeve",
        part="Guide",
        op="new",
        shape=body([r for _, _, r in path]),
        color="#22716c",
        retain=0.95,
    )
    plan = dict(
        intent="A curved cable exit with a flared foot, open throat and an uninterrupted bend",
        bounds=[-22, -22, -2, 40, 22, 62],
        minimum=0.90,
        forms=[outer],
        empty=[[-3, -3, 0, 3, 3, 15], [24, -3, 43, 35, 3, 49]],
    )
    variants = [
        dict(
            name="Reeded cuff",
            replace=dict(
                Sleeve=body(
                    [16, 15, 12, 10, 10, 10, 10, 10, 10, 11, 12], ribs=6, depth=0.05
                )
            ),
        ),
        dict(
            name="Slim sweep",
            replace=dict(Sleeve=body([14, 13, 10, 9, 9, 9, 9, 9, 9, 9, 9])),
        ),
    ]
    token = send(
        s,
        plan,
        None,
        ["Softly flared foot", "Quarter turn", "Open outlet"],
        [(front, FRONT, 0, 0.85), (top, TOP, 0, 0.80)],
        variants,
    )
    gauges = [
        dict(
            legacy.block("Ball", f"sphere(4.9).translate(({x},0,{z}))")["shape"],
            part="Guide",
            mode="empty",
        )
        for x, z, _ in path
    ]
    art = dict(
        brief=plan["intent"],
        aspect=0.94,
        eye=[1.6, -2, 0.9],
        gauges=gauges,
        concepts=[
            dict(
                name="Radius",
                features=[legacy.slot(outer)],
                colors={"Guide": outer["color"]},
            )
        ],
    )
    return dict(
        kind="form",
        art=json.dumps(art),
        envelope=token,
        decision="Keep the cable path open and preserve material under the flared foot.",
    )


def load_control(s):
    """An overloaded abstract cube must fail even with maximum visual scores."""
    from structural_check import study

    ref = drawing(s, [(B, [(-40, -40), (40, 40)])])
    outer = dict(
        name="Core",
        part="Body",
        op="new",
        shape=legacy.block("Blank", "box(22,22,22)")["shape"],
    )
    direction = dict(
        views=[dict(asset=ref, eye=FRONT, minimum=0.91)],
        cues=["Control"],
        loadRequired=True,
    )
    plan = dict(
        intent="Abstract assessment",
        bounds=[-25, -25, -25, 25, 25, 25],
        minimum=0.9,
        forms=[outer],
        direction=direction,
    )
    study0 = invoke(s, action="study", outside=json.dumps(plan), studioRender=True)[
        "structuredContent"
    ]
    art = dict(
        brief=plan["intent"],
        aspect=1,
        eye=FRONT,
        concepts=[
            dict(
                name="Uniform",
                features=[legacy.slot(outer)],
                colors={"Body": "#477774"},
            )
        ],
    )
    r = invoke(
        s,
        action="correct",
        kind="form",
        art=json.dumps(art),
        studioRender=True,
        envelope=study0["envelope"],
        decision="Bench verification of load gates.",
    )["structuredContent"]
    b = r["mechanism"]
    vote = dict(
        render=b["render"]["image"],
        visual=b["outside"]["direction"]["visual"],
        checks=[dict(match=True, why="All sides in the control")],
        scores=dict.fromkeys(
            "silhouette proportions continuity identity negativeSpace detail material coherence".split(),
            10,
        ),
    )

    def rate(m, bad):
        return s.call(
            "assembly",
            action="judge",
            project=m["project"],
            base=m["revision"],
            judgment=json.dumps(vote),
            bad=bad,
        ).get("structuredContent")

    rate(r, True)
    a, _ = study(
        s,
        "solid",
        r,
        fixed="-Z",
        loaded="+Z",
        direction="-Z",
        component="Body",
        allowable=0.01,
        newtons=1500,
    )
    vote["study"] = a["id"]
    result = rate(r, False)
    assert (
        not result["mechanism"]["accepted"]
        and not result["mechanism"]["outside"]["direction"]["screen"][
            "withinThresholds"
        ]
    )
    rate(result, True)
    print("PASS mandatory, overloaded and stale structural evidence")
