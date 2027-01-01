"""Acceptance fixtures only. Feed ordinary checked solids, mount locations and loads to Xel."""

import hashlib, io, os, json, zipfile
from playwright.sync_api import expect
from assembly_check import invoke, setup, asset, OUT


def part(server, name, program, height):
    data = server.call(
        "cad_part",
        action="build",
        engine="cadquery",
        title=name,
        program=program,
        checks=[dict(metric="height", target=height)],
    )["structuredContent"]
    assert data.get("saved"), str(data)[:260]
    return dict(name=name, project=data["project"], revision=1)


def car(server):
    body = part(
        server,
        "Roadster",
        """deck = cq.Workplane("XY").box(105,60,8).edges("|Z").fillet(10).translate((0,0,14))
rails = cq.Workplane("XY").pushPoints([(0,20),(0,-20)]).box(95,20,22).edges("|Z").fillet(3)
cabin = cq.Workplane("XZ").polyline([(-26,17),(-17,32),(6,32),(24,17)]).close().extrude(22,both=True).edges("|Y").fillet(2)
part = deck.union(rails).union(cabin)""",
        43,
    )
    wheel = part(
        server,
        "Rim",
        """rim = cq.Workplane("XZ").circle(16).extrude(10).edges("%Circle").fillet(1.2)
part = rim.cut(cq.Workplane("XZ").polarArray(12,0,360,6).circle(1.95).extrude(12))""",
        32,
    )
    sites = []
    pieces = [body]
    for i, (x, side) in enumerate([(-29, 1), (29, 1), (-29, -1), (29, -1)]):
        name = "Rim" + str(i + 1)
        pieces.append(dict(wheel, name=name, offset=[x, 40.6 if side == 1 else -30.6, 0]))
        sites.append(
            dict(
                base=body["name"],
                member=name,
                origin=[x, 40.6 * side, 0],
                axis="-Y" if side == 1 else "+Y",
                grip=[10, 0.6, 20],
                travel=360 * side,
                shear=1,
            )
        )
    return dict(
        title="Roadster • Independent wheels",
        kind="custom",
        components=pieces,
        connections=dict(sites=sites, material="PETG", coupon=True),
    )


def door(server):
    frame = part(
        server,
        "Post",
        """mount = cq.Workplane("XY").circle(13).extrude(22)
part = mount.union(cq.Workplane("XY").box(26,12,17).translate((-18,0,8.5)))""",
        22,
    )
    panel = part(
        server,
        "Door",
        """lug = cq.Workplane("XY").circle(13).extrude(8)
plate = cq.Workplane("XY").box(46,6,26).edges("|Y").fillet(2).translate((33,0,13))
part = lug.union(plate)""",
        26,
    )
    panel.update(offset=[0, 0, 22.6])
    site = dict(
        base="Post",
        member="Door",
        origin=[0, 0, 30.6],
        axis="-Z",
        grip=[8, 0.6, 22],
        travel=90,
        shear=1,
    )
    return dict(
        title="Removable door",
        kind="custom",
        components=[frame, panel],
        connections=dict(sites=[site], material="PETG"),
    )


def bracket(server):
    foot = part(
        server,
        "Foot",
        'part = cq.Workplane("XY").box(50,32,12).edges("|Z").fillet(3).translate((0,0,6))',
        12,
    )
    upright = part(
        server,
        "Mount",
        """pad = cq.Workplane("XY").box(48,30,8).translate((0,0,4))
part = pad.union(cq.Workplane("XY").box(6,30,32).translate((-21,0,16)))""",
        32,
    )
    upright.update(offset=[0, 0, 12.6])
    site = dict(
        base="Foot",
        member="Mount",
        origin=[4, 0, 20.6],
        axis="-Z",
        grip=[8, 0.6, 12],
        travel=0,
        shear=9,
        pull=2,
    )
    return dict(
        title="Right angle mount",
        kind="custom",
        components=[foot, upright],
        connections=dict(material="PLA", sites=[site]),
    )


def checks(server, q, label):
    print("BUILD", label, flush=True)
    response = invoke(server, action="correct", **q)
    data = response["structuredContent"]
    assert data.get("saved") and data["passed"], str(data)[:500]
    m = data["mechanism"]
    rows = m["connections"]
    assert rows and all(c["axialTest"] for c in rows)
    n = len(m["components"])
    assert len(m["pairs"]) == n * (n - 1) // 2
    b = b"".join(asset(server, k) for k in m["archive"])
    assert hashlib.sha256(b).hexdigest() == m["archiveHash"]
    with zipfile.ZipFile(io.BytesIO(b)) as archive:
        assert archive.testzip() is None
        assert hashlib.sha256(archive.read("Assembly.step")).hexdigest() == data["asset"]
        assert json.loads(archive.read("Report.json"))["connections"] == rows
        assert archive.read("Assembly.txt")
        assert any(k.endswith(".3mf") for k in archive.namelist())
        for component in m["components"]:
            assert len(archive.read("STEP/" + component["name"] + ".step")) > 500
    again = server.call("design_model", action="open", project=data["project"])["structuredContent"]
    assert again["mechanism"]["connections"] == rows
    (OUT / ("Joint-" + label + ".zip")).write_bytes(b)
    print(
        "PASS",
        label,
        len(m["components"]),
        len(rows),
        rows[0]["retention"],
        len(m["plates"]),
        flush=True,
    )
    return response


def start(server):
    setup(server)
    return checks(server, car(server), "car")


def exercise(page, ui, initial, server, saved):
    from copy import deepcopy

    page.set_default_timeout(120000)
    expect.set_options(timeout=120000)
    page.set_viewport_size({"width": 1360, "height": 920})
    loc = lambda selector: ui.locator("#studioHost " + selector)
    act = lambda key: loc('[data-act="' + key + '"]').click()

    def view(label, response):
        if response is not initial:
            page.evaluate(
                """params=>document.querySelector("iframe").contentWindow.postMessage(
            {jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",
                response,
            )
        model = response["structuredContent"]
        expect(loc("h1")).to_have_text(model["title"])
        act("tab:try")
        act("trial:connections")
        m = model["mechanism"]
        expect(loc(".jointBadge")).to_have_text(m["connections"][0]["retention"])
        page.wait_for_timeout(500)
        loc(".page").screenshot(path=OUT / ("Joint-" + label + ".png"))
        return m

    m = view("car", initial)
    assert m["simultaneousPoses"] == 25
    assert len(m["connections"]) == 4 and len(m["components"]) == 13 and len(m["coupons"]) == 4
    assert all(
        j["style"] == "snap"
        and j["poses"] == 25
        and j["printUp"] in ("+Z", "-Z")
        and j["deflection"] > 0
        for j in m["connections"]
    )
    loc("#jointIndex").select_option("2")
    act("soloJoint")
    loc("#travel").fill("60")
    expect(loc("#angle")).to_contain_text("60")
    page.set_viewport_size({"width": 375, "height": 800})
    assert loc(".page").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
    page.set_viewport_size({"width": 1360, "height": 920})
    act("soloJoint")
    act("tab:design")
    act("tool:explode")
    loc("#explode").fill("52")
    page.wait_for_timeout(450)
    loc(".page").screenshot(path=OUT / "Joint-exploded.png")
    act("explodeClose")
    d = door(server)

    def trial(options):
        q = deepcopy(d)
        q["connections"]["sites"][0].update(options)
        result = invoke(server, action="correct", **q)["structuredContent"]
        assert not result.get("saved") and not result["passed"], str(result)[:300]
        print("EXPECTED", result["reason"], flush=True)
        return result

    choice = trial(dict(preference="ask"))
    assert choice["choiceRequired"] and {t["style"] for t in choice["options"]} == {"snap", "solid"}
    assert "torque" in trial(dict(torque=50))["reason"]
    assert "stock" in trial(dict(origin=[7, 0, 30.6]))["reason"]
    assert "No viable" in trial(dict(pull=4000))["reason"]
    compact = deepcopy(d)
    rotor = part(server, "Roller", 'part = cq.Workplane("XY").circle(7).extrude(8)', 8)
    compact["components"][1] = dict(rotor, offset=[0, 0, 22.6])
    compact["connections"]["sites"][0].update(member="Roller", travel=360)
    compact["connections"]["coupon"] = True
    compact["title"] = "Compact bearing"
    res = invoke(server, action="correct", **compact)["structuredContent"]
    assert res.get("saved"), str(res)[:400]
    small = res["mechanism"]
    assert small["connections"][0]["bearing"] == "direct" and len(small["components"]) == 3
    assert len(small["coupons"]) == 3 and small["connections"][0]["poses"] == 25
    print("PASS small bearing selected direct bore and included a matching coupon", flush=True)
    blocked = deepcopy(compact)
    blocked["components"].append(dict(rotor, name="Cover", offset=[0, 0, 45]))
    denied = invoke(server, action="correct", **blocked)["structuredContent"]
    assert not denied.get("saved") and "Blocked head approach" in denied["reason"], str(denied)[
        :400
    ]
    print("PASS obstructed access rejected", flush=True)
    locked = deepcopy(d)
    locked["connections"]["sites"][0].update(travel=0, torque=20, shear=22)
    result = invoke(server, action="correct", **locked)["structuredContent"]
    assert result.get("saved"), str(result)[:400]
    lock = result["mechanism"]["connections"][0]
    assert (
        lock["kind"] == "drive"
        and lock["style"] == "solid"
        and lock["diameter"] == 9
        and lock["attempts"][0]["rejected"]
    )
    print("PASS same mounting faces converted to torque drive, pin grew to 9 mm", flush=True)
    resp = checks(server, d, "door")
    m = view("door", resp)
    assert m["connections"][0]["stopTests"] == 2
    loc("#travel").fill("90")
    expect(loc("#angle")).to_contain_text("90")
    loc("#jointStyle").select_option("solid")
    loc("#jointBearing").select_option("direct")
    act("jointRebuild")
    expect(loc("#version")).to_have_text("R2")
    edited = server.call(
        "design_model", action="open", project=resp["structuredContent"]["project"]
    )["structuredContent"]
    assert edited["mechanism"]["connections"][0]["style"] == "solid"
    assert edited["mechanism"]["connections"][0]["bearing"] == "direct"
    print("PASS preference, UI recheck, new revision and independent wheel selection", flush=True)
    m = view("bracket", checks(server, bracket(server), "bracket"))
    row = m["connections"][0]
    assert row["kind"] == "fixed" and row["style"] == "solid" and row["attempts"][0]["rejected"]
    if os.name == "nt":
        g = dict(
            kind="transmission",
            terminal="flange",
            ratio=4,
            pull=4,
            direct=True,
            backstop=False,
            connections=dict(material="PETG"),
        )
        m = view("gearbox", checks(server, g, "gearbox"))
        assert (
            m["connections"][0]["torsionMPa"] > 0
            and m["collisionTests"]
            and m["fabrication"]["plates"]
        )
        act("trial:drive")
        loc("#travel").fill("360")
        expect(loc("#outputNow")).to_have_text("0.25")
        act("mechanics:high")
        loc("#travel").fill("360")
        expect(loc("#outputNow")).to_have_text("1.00")
        iris = dict(
            kind="iris",
            blades=8,
            aperture=32,
            connections=dict(material="PETG", pull=0.3, shear=0.2),
        )
        m = view("iris", checks(server, iris, "iris"))
        assert len(m["connections"]) == 8 and m["collisionTests"] and m["iris"]["closedMM2"] < 0.01
        act("trial:drive")
        act("mechanics:open")
        expect(loc("#apertureNow")).to_contain_text("32.0 mm")
        act("mechanics:shut")
        expect(loc("#apertureNow")).to_contain_text("0.0 mm")
    m = view("vise", checks(server, dict(kind="vise", connections=dict(torque=200)), "vise"))
    assert (
        m["poses"] == 113 and len(m["components"]) == 10 and m["connections"][0]["style"] == "solid"
    )
    assert len(page.context.pages) == 1 and len(page.frames) == 2
    print("PASS connection acceptance in one workspace", flush=True)
