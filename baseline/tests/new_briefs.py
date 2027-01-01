"""Unseen briefs supplied by a client after the fitting engine was frozen."""

import json, math
from direction_check import drawing, B, E, P, FRONT, TOP
from outside_check import block, slot


def unseen(s, name, submit, control):
    forms = []
    cuts = []
    colors = {}
    art = {}
    teal = "#267273"
    brass = "#e0a757"
    cream = "#eadcc7"

    def shape(body):
        return block("Tool", body)["shape"] if isinstance(body, str) else body

    def new(part, body, color):
        forms.append(
            dict(name=part, part=part, op="new", shape=shape(body), color=color)
        )
        colors[part] = color

    def op(part, mode, body, **opts):
        cuts.append(dict(shape(body), part=part, op=mode, **opts))

    if name == "Sharpener":
        intent = "Palm sized seed pod with a replaceable top cartridge, generous shavings chamber and fluted sides"
        bounds = [-28, -25, -1, 28, 25, 48]
        cues = ["Tapered pebble silhouette", "Top cartridge", "Indented ridges"]
        front = [
            (
                P,
                [
                    (-17, -23),
                    (17, -23),
                    (25, -4),
                    (24, 10),
                    (19, 23),
                    (-19, 23),
                    (-24, 10),
                    (-25, -4),
                ],
            )
        ]
        top = [(E, [(-25, -22), (25, 22)])]
        new(
            "Pod",
            dict(
                type="skin",
                curve="bspline",
                frame="XY",
                sections=[
                    [0, 0, z, x, y, a]
                    for z, x, y, a in [
                        (0, 18, 16, 0),
                        (6, 24, 20, 7),
                        (22, 26, 23, 11),
                        (36, 24, 21, 17),
                        (46, 18, 16, 19),
                    ]
                ],
                relief=[dict(repeat=8, height=-0.65, width=0.19, turns=0.045)],
                cage=[[3, 1, 1, -1, 0.4], [0, 2, 2, 1, -0.4]],
            ),
            teal,
        )
        op("Pod", "cut", "circle(13).extrude(35).translate((0,0,3))")
        op("Pod", "cut", "box(16.6,13,16).translate((0,0,39))")
        op("Pod", "cut", "box(19,15,4.2).translate((0,0,46))")
        new("Insert", "box(16,12.4,10).translate((0,0,39))", brass)
        op("Insert", "add", "box(18.5,14.5,2).translate((0,0,44.9))")
        op(
            "Insert",
            "cut",
            "circle(1.3).workplane(offset=14).circle(4.9).loft().translate((0,0,33))",
        )
        art["gauges"] = [
            dict(
                shape("circle(12).extrude(29).translate((0,0,4))"),
                part="Pod",
                mode="empty",
            )
        ]
        variables = [
            control("Waist", 23, 27, ("Pod", ["sections", 2, 3])),
            control("Shoulder", 21, 26, ("Pod", ["sections", 3, 3])),
        ]
        parts = [("Pod", [0.15, 0.22, 0.85, 0.85], 0.75)]
        instructions = [
            "This insert is a fit gauge. Replace it with a cutting cartridge before use.",
            "Lift the cartridge out to remove shavings.",
        ]
    elif name == "Stand":
        intent = "Folding desktop headphone rest with a tapered upright and broad curved saddle"
        bounds = [-52, -33, -1, 52, 33, 157]
        cues = ["Long slim pivoting post", "Wide saddle", "Two hinge cheeks"]
        front = [
            (B, [(-49, 65), (49, 74)]),
            (B, [(-11, 49), (11, 69)]),
            (P, [(-7, 56), (-5, -66), (5, -66), (7, 56)]),
            (B, [(-26, -74), (26, -65)]),
        ]
        top = [(E, [(-49, -31), (49, 31)])]
        new("Foot", "ellipse(49,31).extrude(8).edges('>Z').fillet(2)", teal)
        for y in (-13, 13):
            op(
                "Foot",
                "add",
                f"box(20,6,22).edges('|Y').fillet(4).translate((0,{y},17))",
            )
        shaft = ".rotate((0,0,0),(1,0,0),90).translate((0,18,21))"
        bore = "circle(3.35).extrude(36)" + shaft
        op("Foot", "cut", bore)
        new("Pin", "circle(3).extrude(36)" + shaft, brass)
        new(
            "Arm",
            dict(
                type="skin",
                frame="XY",
                curve="bspline",
                sections=[
                    [0, 0, 14, 7, 8, 0],
                    [0, 0, 27, 8, 9, 0],
                    [0, 0, 62, 7, 6, 10],
                    [0, 0, 110, 5, 6, 15],
                    [0, 0, 144, 6, 8, 0],
                ],
            ),
            cream,
        )
        op("Arm", "cut", bore)
        # Manufacture the saddle with the arm, so the pair rotates as one rigid solid.
        op("Arm", "add", "box(39,26,10).edges().fillet(4).translate((0,0,148))")
        art["revolutes"] = [
            dict(part="Arm", center=[0, 0, 21], axis=[0, 1, 0], degrees=89)
        ]
        variables = [
            control("Span", 5, 8, ("Arm", ["sections", 2, 3])),
            control("Taper", 4, 7, ("Arm", ["sections", 3, 3])),
        ]
        parts = [("Arm", [0.44, 0.15, 0.56, 0.67], 0.55)]
        instructions = [
            "Align the upright between the cheeks.",
            "Slide the pin through the joint. Check the fold before adding a stop or a load.",
        ]
    elif name == "Flower":
        intent = "Turn a scalloped base ring by 17 degrees to sweep five offset copper petals away from the core"
        bounds = [-47, -47, -1, 47, 47, 16]
        cues = ["Five rounded petals", "Open centre", "Concentric drive ring"]
        front = [
            (B, [(-44, 2), (44, 6)]),
            (B, [(-43, -2), (43, 2)]),
            (B, [(-39, -6), (39, -2)]),
        ]
        top = [(E, [(-44, -44), (44, 44)])]
        new(
            "Plinth",
            dict(
                program='part = cq.Workplane("XY").circle(radius).extrude(3).edges("<Z").fillet(edge)',
                dimensions=dict(radius=44, edge=1.3),
            ),
            teal,
        )
        new("Ring", "circle(43).circle(28).extrude(4).translate((0,0,3.4))", brass)
        op("Ring", "cut", "box(9,3.6,6).translate((34,0,5))", repeat=5)
        op("Ring", "cut", "circle(1.9).extrude(6).translate((44,0,3))", repeat=30)
        op("Plinth", "add", "circle(2).extrude(10).translate((23,0,2.4))", repeat=5)
        op("Plinth", "add", "circle(27.5).circle(26).extrude(5.5).translate((0,0,2.5))")
        art["revolutes"] = [
            dict(part="Ring", center=[0, 0, 0], axis=[0, 0, 1], degrees=17)
        ]
        for i in range(5):
            phi = 72 * i

            def pos(r):
                return [
                    r * math.cos(math.radians(phi)),
                    r * math.sin(math.radians(phi)),
                    5.4,
                ]

            rz = f".rotate((0,0,0),(0,0,1),{phi})"
            k = f"Leaf{i}"
            new(
                k,
                "ellipse(16.5,5.6).extrude(3).edges('>Z').fillet(1).translate((21.5,0,8.2))"
                + rz,
                "#d06541",
            )
            op(k, "cut", "circle(2.35).extrude(5).translate((23,0,8))" + rz)
            op(k, "add", "circle(1.45).extrude(5).translate((35,0,4))" + rz)
            art["revolutes"].append(
                dict(
                    part=k,
                    center=pos(23),
                    axis=[0, 0, 1],
                    range=[-5, 88],
                    track=dict(
                        driver="Ring", point=pos(35), segment=[pos(31), pos(37)]
                    ),
                )
            )
        variables = [
            control("Base spread", 43.3, 46, ("Plinth", ["dimensions", "radius"])),
            control("Edge radius", 0.6, 2, ("Plinth", ["dimensions", "edge"])),
        ]
        parts = [("Plinth", [0.1, 0.535, 0.9, 0.565], 0.38)]
        instructions = [
            "Seat the ring over the lip and align the five slots.",
            "Drop the petals over the posts with the short pins in the radial slots.",
            "Turn the outer ring through its checked arc while keeping the assembly level.",
        ]
    else:
        raise ValueError(name)
    plan = dict(
        intent=intent, eye=[1, -1.7, 1.45], bounds=bounds, minimum=0.5, forms=forms
    )
    refs = [(drawing(s, front), FRONT, 0, 0.85), (drawing(s, top), TOP, 0, 0.85)]
    token = submit(s, plan, None, cues, refs, variables, parts)
    art.update(
        brief=intent,
        eye=plan["eye"],
        aspect=bounds[3] * 2 / bounds[5],
        instructions=instructions,
        concepts=[
            dict(name="Study", features=[slot(f) for f in forms] + cuts, colors=colors)
        ],
    )
    return dict(
        kind="form", art=json.dumps(art), envelope=token, decision=instructions[0]
    )
