"""Client-side design briefs only. No product files ship inside Xel."""

import json
from pathlib import Path


def op(part, mode, body, **opts):
    return dict(part=part, op=mode, program='part = cq.Workplane("XY").' + body, **opts)


def lamp():
    def shade(name, n, rows, color):
        shapes = []
        for mode, dr in [("new", 0), ("cut", 2.2)]:
            sections = [
                [
                    z + (0 if not dr else -0.15 if i == 0 else 0.15 if i == len(rows) - 1 else 0),
                    r - dr,
                    d,
                    a,
                ]
                for i, (z, r, d, a) in enumerate(rows)
            ]
            shapes.append(
                dict(part="Shade", op=mode, type="flute", lobes="pleats", sections=sections)
            )
        return dict(
            name=name,
            parameters=dict(pleats=n),
            features=shapes,
            colors=dict(Foot="#164749", Cuff="#ce8141", Shade=color),
            materials=dict(Shade="Translucent PETG", Cuff="Copper PLA"),
        )

    art = dict(
        brief="A luminous twist rising from a low ink-green base. A narrow copper line catches the waist. Leave space for a removable 40 x 12 mm battery light.",
        aspect=0.73,
        fill=0.75,
        eye=[0.85, -1.7, 0.64],
        parameters=dict(seat=20.6),
        features=[
            op("Foot", "new", "circle(46).extrude(18).edges().fillet(5)"),
            op("Foot", "cut", "circle(seat).extrude(15).translate((0,0,5))"),
            op("Foot", "add", "circle(31).circle(25).extrude(7).translate((0,0,17))"),
            op(
                "Cuff",
                "new",
                "circle(40.9).circle(38.1).extrude(4).edges().fillet(.65).translate((0,0,18))",
            ),
        ],
        gauges=[
            dict(
                part=k,
                mode="empty",
                program='part = cq.Workplane("XY").circle(20).extrude(159).translate((0,0,5.1))',
            )
            for k in ["Foot", "Shade", "Cuff"]
        ],
        instructions=[
            "Dry-fit a 40 x 12 mm battery LED puck in the seat. No mains components.",
            "Centre and bond the trim to the foot. Lower the shade into the trim. Remove to reach the light.",
            "Check thermal suitability with the chosen LED before use.",
        ],
        concepts=[
            shade(
                "Dawn spiral",
                10,
                [
                    (18, 36.7, 0, 0),
                    (24, 36.7, 0.5, 1),
                    (54, 55, 4, 10),
                    (89, 44, 5, 20),
                    (128, 29, 3, 32),
                    (159, 44, 4, 44),
                ],
                "#ffe1ab",
            ),
            shade(
                "Lantern bloom",
                7,
                [
                    (18, 36.7, 0, 0),
                    (24, 36.7, 0.6, -1),
                    (48, 41, 3, -7),
                    (94, 60, 6, -18),
                    (122, 51, 5, -30),
                    (151, 30, 2, -44),
                ],
                "#e4edda",
            ),
        ],
    )
    return dict(title="Luma - sculptural desk lamp", kind="form", art=json.dumps(art))


def iris():
    def jar(name, outer, n, r, colors):
        pts = [
            (0, -110),
            *outer,
            (30, -16),
            (19, -16),
            (19, -0.6),
            (14, -0.6),
            (14, -18),
            (59, -65),
            (59, -106),
            (0, -106),
        ]
        return dict(
            name=name,
            colors=dict(zip(["Vessel", "Control", "Bezel", "Body", "Collar"], colors)),
            features=[
                dict(
                    part="Vessel",
                    op="new",
                    program=f'part = cq.Workplane("XZ").polyline({pts}).close().revolve()',
                ),
                dict(
                    part="Vessel",
                    op="add",
                    type="helix",
                    radius=19,
                    height=9,
                    pitch=6,
                    depth=1.5,
                    z=-12.6,
                    slack=0,
                ),
                op(
                    "Vessel",
                    "cut",
                    f"circle(3).extrude(46).edges().fillet(2.6).translate(({r},0,-102))",
                    repeat=n,
                ),
            ],
        )

    art = dict(
        brief="Pocket observatory. A continuous silhouette with a finely grooved grip and brass dial around an unobstructed opening.",
        aspect=0.99,
        fill=0.91,
        clearDepth=106,
        eye=[1, -1.6, 1.21],
        features=[
            dict(
                part="Collar",
                op="new",
                program='part = cq.Workplane("XZ").polyline([(19.45,0),(65,0),(66,-1),(66,-13),(64,-15),(62,-15),(62,-3),(25,-3),(25,-15),(19.45,-15)]).close().revolve()',
            ),
            dict(
                part="Collar",
                op="cut",
                type="helix",
                radius=19,
                height=15.4,
                pitch=6,
                depth=1.5,
                z=-18.6,
                slack=0.42,
            ),
        ],
        gauges=[
            dict(
                part="Vessel",
                mode="empty",
                program='part = cq.Workplane("XY").circle(58.98).extrude(40).translate((0,0,-106))',
            )
        ],
        orient=dict(Collar="-Z"),
        screws=[dict(parts=["Vessel", "Collar"], pitch=6, turns=3)],
        instructions=[
            "Bond the threaded collar concentrically beneath the body with its entry slot down. Keep adhesive out of the thread.",
            "Thread the assembly onto the vessel. Hold the fixed body while turning the iris.",
        ],
        concepts=[
            jar(
                "Reeded porcelain",
                [(61, -110), (67, -104), (67, -22), (64, -16), (62, -16), (62, -61), (22, -19)],
                24,
                68.6,
                ["#f6dcc0", "#c77c36", "#20514e", "#234442", "#234442"],
            ),
            jar(
                "Tidal chalice",
                [
                    (58, -110),
                    (64, -104),
                    (64, -54),
                    (54, -39),
                    (64, -26),
                    (66, -23),
                    (66, -16),
                    (62, -16),
                    (50, -39),
                    (37, -39),
                ],
                16,
                65.6,
                ["#215657", "#d69e58", "#f4e3c2", "#143636", "#143636"],
            ),
        ],
    )
    return dict(title="Iris jar V6", kind="iris", aperture=28, blades=6, art=json.dumps(art))


def coast(s):
    f = json.loads(Path(__file__).with_name("fixtures").joinpath("coast130.json").read_text())
    ids = {}
    for k, query in f["sources"].items():
        data = s.call("cad_part", **query)["structuredContent"]
        assert data.get("saved"), str(data)[:320]
        ids[k] = data["project"]
    q = f["assembly"]
    for part in q["components"]:
        part["project"] = ids[part.pop("source")]
    q["title"] = "Coast 130 V2"

    def option(name, body, roof, pod, top):
        return dict(
            name=name,
            colors=dict(
                Body=body,
                Canopy=roof,
                Port=body,
                Starboard=body,
                FrontL="#162a34",
                FrontR="#162a34",
                RearL="#162a34",
                RearR="#162a34",
            ),
            features=[op("Body", "add", pod + f".translate((65,{y},53.8))") for y in [-33, 33]]
            + [op("Canopy", "add", top + ".translate((-13,0,89.7))")]
            + [
                dict(
                    part=k,
                    op="add",
                    program=f'part = cq.Workplane("XZ").moveTo(-9,33).circle(7.5).circle(5.8).extrude(2.4,both=True).translate((0,{y},0))',
                )
                for k, y in [("Port", 47), ("Starboard", -47)]
            ],
        )

    q["art"] = json.dumps(
        dict(
            brief="A small seaside grand tourer. Twin sculpted wheel brows carry the roof curve forward. Leave the steering slot, hinges and door swing free.",
            aspect=2.05,
            fill=0.68,
            eye=[1.25, -1.8, 0.99],
            zones=dict(
                Port=[[-18, 44, 25, 0, 50, 41]],
                Starboard=[[-18, -50, 25, 0, -44, 41]],
                Body=[[36, y - 10, 53.6, 95, y + 10, 68] for y in [-33, 33]],
                Canopy=[[-52, -40, 89, 26, 40, 118]],
            ),
            concepts=[
                option(
                    "Saltwater coupe",
                    "#18807d",
                    "#ffdfab",
                    'ellipse(27,8).workplane(offset=8).ellipse(19,5).loft().edges(">Z").fillet(1.7)',
                    'rect(72,75).extrude(11).edges("|Z").fillet(23).edges(">Z").fillet(9)',
                ),
                option(
                    "Dune scout",
                    "#d65d30",
                    "#263c4b",
                    'rect(54,16).extrude(10).edges("|Z").fillet(7).edges(">Z").fillet(4)',
                    "ellipse(35,35).workplane(offset=9).ellipse(32,32).workplane(offset=9).ellipse(15,15).loft()",
                ),
            ],
        )
    )
    return q
