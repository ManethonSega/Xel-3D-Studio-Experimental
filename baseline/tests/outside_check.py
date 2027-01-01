"""Input studies supplied by a client. No finished meshes or new mechanism solvers."""

import base64, hashlib, json, sys, time, zipfile
from pathlib import Path
from playwright.sync_api import expect
from assembly_check import invoke, asset, files, setup, OUT
from atelier_check import brief
from art_briefs import op


def key():
    return sys.argv[sys.argv.index("--outside") + 1]


def block(name, body, color="#376777"):
    return dict(
        name=name, shape=dict(program='part = cq.Workplane("XY").' + body), color=color
    )


def mount(name, tool, color):
    shape = dict(tool)
    part, mode = shape.pop("part"), shape.pop("op")
    return dict(name=name, part=part, op=mode, shape=shape, color=color)


def slot(form):
    return dict(useOutside=form["name"], part=form["part"], op=form["op"])


def choose(s, plan, ref=None):
    args = dict(action="study", outside=json.dumps(plan), studioRender=True)
    if ref:
        args.update(reference=ref)
    r = invoke(s, **args)
    m = r["structuredContent"]
    assert m.get("envelope") and not m["saved"] and "project" not in m, str(m)[:420]
    assert len([c for c in r["content"] if c["type"] == "image"]) == 2
    assert json.loads(asset(s, m["envelope"]))["intent"] == plan["intent"]
    for k in ("study", "concept"):
        (OUT / f"Outside-{key()}-{k}.png").write_bytes(asset(s, m[k]))
    print("EXTERIOR", key(), m["envelope"], flush=True)
    return m["envelope"]


def design(s, name, choose=choose):
    if name == "Vise":
        plan = dict(
            intent="Low rectangular rail with twin raised cheeks, an open centre and an end wheel.",
            bounds=[-78, -44, -1, 88, 44, 59],
            minimum=0.7,
            empty=[[-9, -12, 39, 9, 12, 56]],
            forms=[
                block("Rail", "box(148,82,18).translate((0,0,9))"),
                *[
                    block(
                        f"Cheek{i}", f"box(33,62,43).translate(({x},0,35))", "#28877a"
                    )
                    for i, x in enumerate((-29, 29))
                ],
                block("Knob", "box(13,36,37).translate((78,0,23))", "#db7738"),
            ],
            options=[dict(maximum=56)],
        )
        token = choose(s, plan)
        return dict(
            kind="vise",
            maximum=60,
            envelope=token,
            decision="Fit synchronized travel inside the rail and keep the work opening clear.",
        )
    if name == "Winch":
        plan = dict(
            intent="A round low drum with a clear rim and a raised crank.",
            bounds=[-77, -77, -5, 77, 77, 86],
            minimum=0.6,
            forms=[
                block("Cylinder", "circle(68).extrude(57)"),
                block(
                    "Lever",
                    "box(53,16,12).translate((21,0,63)).rotate((0,0,0),(0,0,1),45)",
                    "#ef8b45",
                ),
            ],
            options=[dict(diameter=150)],
        )
        token = choose(s, plan)
        return dict(
            brief(s, name),
            diameter=110,
            envelope=token,
            decision="Package two ratios under the retained crank with the reverse stop accessible.",
        )
    if name == "Coast":
        ref = s.call(
            "design_asset",
            blob=base64.b64encode(
                Path(__file__)
                .with_name("fixtures")
                .joinpath("ref-Coast.png")
                .read_bytes()
            ).decode(),
        )["_meta"]["asset"]
        roof = mount(
            "Board",
            dict(
                part="Canopy",
                op="add",
                type="petal",
                ruled=True,
                sections=[
                    [-6, 0, 119, 51, 34, 0],
                    [-5, 0, 122, 68, 43, 0],
                    [-5, 0, 125, 70, 42, 0],
                    [-6, 0, 128, 60, 31, 0],
                    [-7, 0, 130, 38, 12, 0],
                ],
            ),
            "#f9ddad",
        )
        nose = mount(
            "Bonnet",
            dict(
                part="Body",
                op="add",
                type="petal",
                ruled=True,
                sections=[
                    [78, 0, 53.8, 25, 53, 0],
                    [77, 0, 59, 25, 52, 0],
                    [75, 0, 65, 23, 47, 0],
                    [72, 0, 70, 19, 39, 0],
                    [67, 0, 74, 13, 24, 0],
                    [65, 0, 75, 8, 15, 0],
                ],
            ),
            "#3ab09f",
        )
        haunches = [
            mount(
                "Rear" + str(i),
                op(
                    "Body",
                    "add",
                    f'ellipse(21,14).workplane(offset=8).ellipse(20,12).workplane(offset=6).ellipse(12,9).loft().edges(">Z").fillet(3).translate((-77,{sign*36},53.9))',
                ),
                "#3ab09f",
            )
            for i, sign in enumerate([-1, 1])
        ]
        plan = dict(
            intent="Rounded mint touring body with a floating surfboard roof and an open cabin.",
            eye=[1.65, 1.05, 0.59],
            bounds=[-106, -67, -1, 108, 67, 133],
            minimum=0.5,
            empty=[[-5, -20, 81, 6, 20, 110]],
            forms=[
                roof,
                nose,
                *haunches,
                block(
                    "Coach",
                    "box(204,98,36).edges().fillet(12).translate((0,0,36))",
                    "#359f92",
                ),
                *[
                    block(
                        f"Wheel{i}",
                        f"box(45,16,45).edges('|Y').fillet(20).translate(({x},{y},24))",
                        "#263641",
                    )
                    for i, (x, y) in enumerate(
                        [(-65, -54), (-65, 54), (65, -54), (65, 54)]
                    )
                ],
                *[
                    block(
                        f"Pillar{i}", f"box(9,8,65).translate(({x},{y},86))", "#f9ddad"
                    )
                    for i, (x, y) in enumerate(
                        [(-42, 34), (-42, -34), (24, 34), (24, -34)]
                    )
                ],
            ],
        )
        token = choose(s, plan, ref)
        q = brief(s, name)
        a = json.loads(q["art"])
        a["zones"]["Body"].extend(
            [[-100, -58, 51, -54, 58, 79], [37, -60, 52, 111, 60, 78]]
        )
        c = a["concepts"][0]
        c["colors"].update(Canopy="#f9ddad", Frame="#508d89", Body="#3ab09f")
        o = c["features"]
        o[0] = slot(roof)
        del o[-2:]
        o.append(slot(nose))
        for sign, rear in zip((-1, 1), haunches):
            o.extend(
                [
                    op("Body", "add", f"sphere(8).translate((95,{sign*31},61))"),
                    slot(rear),
                ]
            )
        o.append(
            op(
                "Body",
                "cut",
                'box(18,36,24).edges("|Z").fillet(4).translate((84,0,65))',
            )
        )
        return dict(
            q,
            art=json.dumps(a),
            envelope=token,
            decision="Leave the centre link slot and vertical access for the roof and body connectors.",
        )
    # These forms are briefs only. No component has been built yet.
    q = brief(s, name)
    a = json.loads(q["art"])
    c = a["concepts"][0]
    o = c["features"]
    plan = dict(
        intent=a["brief"], forms=[], minimum=0.48, eye=a["eye"], roll=a.get("roll", 0)
    )

    def bind(rows, i, label):
        f = mount(label, rows[i], c["colors"][rows[i]["part"]])
        plan["forms"].append(f)
        rows[i] = slot(f)

    if name == "Lamp":
        plan.update(
            bounds=[-68, -39, -1, 76, 39, 179],
            empty=[[-12, -12, 13, 12, 12, 24]],
            minimum=0.75,
        )
        bind(a["features"], 0, "Plinth")
        bind(o, 0, "Tall")
        bind(o, 1, "Low")
        decision = "Cut the LED pocket inside the base and seat both leaves on the removable ring."
    if name == "Driver":
        plan.update(bounds=[-32, -32, -59, 32, 32, 110], minimum=0.72)
        bind(o, 2, "Palm")
        plan["forms"].extend(
            [
                block("Collar", "circle(20).extrude(23)", "#c19753"),
                block("Shaft", "circle(6).extrude(56).translate((0,0,-56))"),
            ]
        )
        decision = (
            "Cut the bore and house the reversing mechanism within the bulbous handle."
        )
    if name == "Iris":
        plan.update(
            bounds=[-76, -76, -112, 76, 76, 30],
            empty=[[-7, -7, -75, 7, 7, -4]],
            minimum=0.8,
        )
        bind(o, 0, "Bowl")
        plan["forms"] += [
            block("Crown", "circle(65).extrude(39).translate((0,0,-15))", "#c68e48")
        ]
        decision = "Hollow the faceted vessel while preserving the mouth, threads and free floor."
    if name == "Clock":
        plan.update(bounds=[-81, -93, -27, 109, 93, 37], minimum=0.6)
        for i in range(len(o)):
            bind(o, i, "Arch" + str(i))
        plan["forms"] += [
            block("Hub", "circle(27).extrude(23)", "#b88b44"),
            block("Train", "circle(24).extrude(19).translate((36,0,1))", "#a57942"),
        ]
        decision = "Keep the dial rim and arched feet while positioning the gear train and hands."
    token = choose(s, plan, q["reference"])
    return dict(q, art=json.dumps(a), envelope=token, decision=decision)


def start(s):
    setup(s)
    name = key()
    if name == "Driver":
        challenge(s)
    q = design(s, name)
    return check(s, name, q, "Outside")


def check(s, name, q, prefix):
    first = invoke(s, action="correct", studioRender=True, **q)
    m = first["structuredContent"]
    assert m.get("saved") and m["passed"], str(m)[:650]
    b = m["mechanism"]
    fit = b["outside"]
    print("FIT", name, fit["views"], flush=True)
    assert fit["step"] == b["render"]["step"] == m["asset"]
    assert fit["envelope"] == q["envelope"] and len(fit["views"]) == 3
    assert min(fit["views"].values()) >= fit["minimum"]
    if name in ("Vise", "Winch"):
        assert len(fit["rejected"]) == 1 and fit["changes"]
    else:
        assert fit["retained"] and not b["accepted"]
    files(s, m)
    path = OUT / f"{prefix}-{name}.zip"
    path.write_bytes(b"".join(asset(s, k) for k in b["archive"]))
    with zipfile.ZipFile(path) as z:
        assert json.loads(z.read("Report.json"))["outside"] == fit
        for file, k in [
            ("Envelope.json", "envelope"),
            ("Study.png", "study"),
            ("Fit.png", "image"),
        ]:
            assert hashlib.sha256(z.read(file)).hexdigest() == fit[k]
        (OUT / f"{prefix}-{name}.png").write_bytes(z.read("Studio.png"))
        (OUT / f"{prefix}-{name}-fit.png").write_bytes(z.read("Fit.png"))
        if "concept1.png" in z.namelist():
            (OUT / f"{prefix}-{name}-outline.png").write_bytes(z.read("concept1.png"))
    result = s.call(
        "assembly", action="review", project=m["project"], base=m["revision"]
    )
    assert result["structuredContent"]["outside"] == fit

    if name == "Coast":
        assert b["evaluation"]["coupledPoses"] == 1080 and len(b["connections"]) == 6
        assert b["evaluation"]["independentRoll"] == 864
    elif name == "Lamp":
        assert (
            len(b["components"]) == 2 and sum(x["rays"] for x in b["occlusion"]) == 288
        )
    elif name == "Iris":
        assert b["iris"]["closedMM2"] < 0.01 and b["iris"]["openMM2"] > 615
        assert len(b["iris"]["samples"]) == 121 and b["joints"][-1]["samples"] == 145
    elif name == "Driver":
        assert b["coupling"]["poses"] == 97 and b["coupling"]["blocked"]
    elif name == "Clock":
        # The open sector above the hands must be clearer than the lower train.
        import numpy as np
        from PIL import Image

        frame = np.asarray(
            Image.open(OUT / f"{prefix}-{name}.png").convert("RGB"), float
        )
        silhouette = np.linalg.norm(frame - frame[0, 0], axis=2) > 45
        assert silhouette[405:625, 400:600].sum() > silhouette[175:395, 400:600].sum()
        assert (
            b["coupling"]["poses"] == 1441 and b["motions"]["Long"]["degrees"] == 4320
        )
    elif name == "Vise":
        assert b["poses"] == 113 and b["midpointError"] < 0.01 and b["radialMin"] > 0.35
    elif name == "Winch":
        assert b["train"]["modes"] == 2 and b["ratchet"]["reverseBlocked"]
    return first


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(120000)
    expect.set_options(timeout=90000)
    page.set_viewport_size({"width": 1460, "height": 990})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    expect(loc("h1")).to_have_text(initial["structuredContent"]["title"])
    btn = loc('[data-act="outsideImage"]')
    expect(btn).to_be_visible()
    page.wait_for_timeout(900)
    loc(".page").screenshot(path=OUT / f"Outside-{key()}-view.png")
    btn.click()
    expect(loc("dialog img")).to_have_count(1)
    assert (
        loc("dialog img").evaluate(
            "async img=>{await img.decode();return img.naturalWidth}"
        )
        == 960
    )
    loc(".page").screenshot(path=OUT / f"Outside-{key()}-detail.png")
    page.keyboard.press("Escape")
    print("PASS exterior, fit and review", key(), flush=True)


def challenge(s):
    f = dict(
        block("Core", "box(16,12,10).translate((0,0,5))"),
        part="Shell",
        op="new",
        retain=0.7,
    )
    plan = dict(
        intent="Hollow pin guide",
        bounds=[-9, -7, -1, 9, 7, 11],
        minimum=0.65,
        forms=[f],
        empty=[[-2, -2, 1, 2, 2, 9]],
    )
    s.call("assembly", bad=True, action="study", kind="form", outside=json.dumps(plan))
    initial = s.call("open_studio", mode="live", brief="Assess clearances")[
        "structuredContent"
    ]
    run = initial["run"]
    assert (
        s.call("assembly", action="study", run=run, outside=json.dumps(plan))[
            "structuredContent"
        ]["ready"]
        is False
    )
    for _ in range(600):
        reply = s.call("live_build", action="status", run=run)
        status = reply["structuredContent"]
        if status["ready"]:
            break
        time.sleep(0.25)
    assert (
        status["state"] == "review" and status["workspace"] == initial["workspace"]
    ), str(status)[:380]
    assert len([x for x in reply["content"] if x["type"] == "image"]) == 2
    env = status["envelope"]

    def fit(rows, reason=None, **args):
        data = dict(
            brief="Guide with vertical clearance",
            aspect=1.6,
            concepts=[dict(name="Guide", features=rows)],
        )
        m = invoke(s, action="correct", kind="form", art=json.dumps(data), **args)[
            "structuredContent"
        ]
        if reason:
            assert not m.get("saved") and reason in m.get("reason", ""), str(m)[:380]
        else:
            assert m.get("saved") and m["mechanism"]["outside"]["envelope"] == env, str(
                m
            )[:380]
        return m

    q = dict(envelope=env, decision="Leave a clear path for the vertical pin.")
    fit([slot(f)], "Reserved space", **q)
    fit(
        [slot(f), op("Shell", "cut", "circle(5.2).extrude(12)")],
        "Too much removed",
        **q,
    )
    cut = op("Shell", "cut", "circle(3.2).extrude(12)")
    rows = [slot(f), cut]
    fit(
        [slot(f), op("Shell", "add", "box(25,4,4).translate((0,0,5))"), cut],
        "Outside X",
        **q,
    )
    first = fit(rows, **q)
    saved = dict(project=first["project"], base=first["revision"])
    s.call("assembly", bad=True, action="correct", envelope="0" * 64, **saved)
    fit([dict(slot(f), part="Other")], "Exterior mount changed", **saved)
    fit(rows, **saved)
    plan.update(forms=[block("Side", "box(5,6,6).translate((-5,0,5))")], empty=[])
    q["envelope"] = invoke(s, action="study", outside=json.dumps(plan))[
        "structuredContent"
    ]["envelope"]
    fit(
        [op("Shell", "new", "box(5,6,6).translate((5,0,5))")],
        "Outline outside brief",
        **q,
    )
    print("PASS independent exterior constraints and revision lock", flush=True)
