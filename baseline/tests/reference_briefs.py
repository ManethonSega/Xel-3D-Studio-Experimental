"""Client-side GPT design inputs. Reuse measured mounting interfaces and drive contracts."""

import json, base64
from pathlib import Path
import creative_briefs as base
from art_briefs import op


def loft(part, rows, section="ellipse", mode="add", **kw):
    return dict(part=part, op=mode, type="spine", sections=rows, section=section, **kw)


def request(s, key):
    q = base.coast(s) if key == "Coast" else getattr(base, key.lower())()
    a = json.loads(q["art"])
    a.pop("creative")
    concept = a["concepts"][0]

    def style(title, eye, features, ops, colors, targets, roll=0):
        if key == "Lamp":
            for blade in ops:
                blade["guide"] = [0.47, 0.964, 0.456]
        a.update(
            eye=eye,
            roll=roll,
            fidelity=dict(features=features),
            concepts=[
                dict(
                    name=title,
                    features=ops,
                    colors=colors,
                    materials=concept.get("materials", {}),
                )
            ],
        )
        if targets:
            a["breakaway"] = dict(
                printer="220 mm test bed",
                material=concept.get("materials", {}).get(next(iter(targets)), "PLA"),
                layer=0.2,
                nozzle=0.4,
                pitch=8,
                parts=targets,
            )
        q.update(
            title=title + " | Reference study",
            art=json.dumps(a),
            reference=s.call(
                "design_asset",
                blob=base64.b64encode(
                    Path(__file__)
                    .with_name("fixtures")
                    .joinpath("ref-" + key + ".png")
                    .read_bytes()
                ).decode(),
            )["_meta"]["asset"],
        )
        return q

    if key == "Lamp":
        a.update(
            features=[
                op("Base", "new", "circle(34).extrude(33).edges().fillet(1.45)"),
                op("Base", "cut", "circle(26.5).extrude(10).translate((0,0,25))"),
                op("Base", "cut", "circle(20.6).extrude(23).translate((0,0,12.5))"),
                op(
                    "Shade",
                    "new",
                    "circle(26).circle(20.8).extrude(8).translate((0,0,25))",
                ),
            ],
            rays=dict(part="Shade", origin=[0, 0, 24.6], elevations=[20, 40, 60, 75]),
            gauges=[
                dict(
                    part=k,
                    mode="empty",
                    program='part = cq.Workplane("XY").circle(20).extrude(12).translate((0,0,12.51))',
                )
                for k in ["Base", "Shade"]
            ],
            instructions=[
                "Place a separate cool 40 x 12 mm battery LED puck in the recess. Check thermal suitability before use.",
                "Lower the shade ring into the seat. Lift the ring for access.",
            ],
        )
        a["brief"] = (
            "A pair of leaves curling around light, on a dark low plinth. Keep the two tips apart."
        )
        return style(
            "Ember",
            [0, -1, 0.21],
            [
                "Two twisting leaves with unequal pointed tips",
                "Clear negative space between leaves",
                "Low dark cylindrical base",
            ],
            [
                loft(
                    "Shade",
                    [
                        [-11, 20.2, 32.4, 6, 1.45, 28],
                        [-20, 17, 45, 9, 1.65, 7],
                        [-35, 14, 66, 15, 1.65, -35],
                        [-39, 11, 91, 20, 1.65, -65],
                        [-37, 9, 111, 21, 1.65, -120],
                        [-30, 6, 138, 16, 1.65, -150],
                        [-15, 3, 160, 11, 1.55, -166],
                        [-3, 1, 169, 6, 1.55, -173],
                        [2, 1, 177, 1.6, 0.65, -180],
                    ],
                    "ribbon",
                ),
                loft(
                    "Shade",
                    [
                        [5, -22.4, 32.4, 6, 1.4, 13],
                        [10, -21, 48, 14, 1.7, -5],
                        [22, -16, 66, 23, 1.8, -19],
                        [35, -11, 84, 26, 1.7, -36],
                        [48, -5, 103, 22, 1.65, -58],
                        [47, 3, 121, 18, 1.65, -117],
                        [41, 11, 141, 10, 1.55, -152],
                        [30, 14, 151, 5, 1.4, -170],
                        [25, 15, 157, 1.5, 0.7, -176],
                    ],
                    "ribbon",
                ),
            ],
            dict(Base="#174247", Shade="#ffce83"),
            {"Shade": {"avoid": [[-21, -21, 21, 21]]}},
        )
    if key == "Iris":
        wall = op(
            "Vessel", "add", "circle(19).circle(14).extrude(16.4).translate((0,0,-17))"
        )
        shell = loft(
            "Vessel",
            [
                [0, 0, z, r, r, t]
                for z, r, t in [
                    (-110, 61, 0),
                    (-93, 70, 7),
                    (-62, 73, 21),
                    (-31, 72, 34),
                    (-16, 67, 42),
                ]
            ],
            "polygon",
            mode="new",
            sides=14,
            panels=True,
        )
        a["orient"] = {"Vessel": "+Z"}
        return style(
            "Prism",
            [0.16, -1, 0.47],
            [
                "Ivory vessel with diagonal facets",
                "Brass-toned circular iris",
                "No projecting lid flange",
            ],
            [
                shell,
                wall,
                concept["features"][1],
                dict(
                    part="Vessel",
                    op="cut",
                    program='part = cq.Workplane("XZ").polyline([(0,-106),(59,-106),(59,-65),(14,-18),(14,-15.99),(0,-15.99)]).close().revolve()',
                ),
                op(
                    "Vessel",
                    "cut",
                    "circle(62.5).circle(24).extrude(12).translate((0,0,-27))",
                ),
            ],
            dict(
                concept["colors"],
                Vessel="#f6dec0",
                Collar="#dac093",
                Control="#c68e48",
                Body="#dfc5a5",
                Bezel="#e1a95e",
                **{"Leaf" + str(i): "#cb934b" for i in range(1, 7)},
            ),
            {},
        )
    if key == "Clock":
        a["features"][0] = op("Dial", "new", "circle(75).circle(68).extrude(4)")
        a["features"][1:1] = [
            op("Dial", "add", "rect(144,8).extrude(4)"),
            op("Dial", "add", "circle(9).extrude(4)"),
            op("Dial", "cut", "circle(3.35).extrude(5)"),
        ]
        a["features"][5] = op(
            "Dial", "add", "rect(10,3).extrude(4.4).translate((65,0,0))", repeat=12
        )
        a["features"][-1]["program"] += ".rotate((0,0,0),(0,0,1),135)"
        a["features"][-3]["program"] = a["features"][-3]["program"].replace("-60", "55")
        a["features"] += [
            dict(
                op="cut",
                part=k,
                repeat=6,
                shift=[dx, 0, z],
                program='part = cq.Workplane("XY").circle(6.7).extrude(6).translate((16,0,0))',
            )
            for k, dx, z in [("Relay", 36, 4), ("Hour", 0, 12)]
        ]
        a["instructions"][-2] = (
            "Bond hands to their hubs leaving room for rotation. Set time by hand."
        )
        a["instructions"][-1] = (
            "Stand with the arch on a level surface. Hand turned demonstration only."
        )
        return style(
            "Arc",
            [0, 0, 1],
            [
                "Open dial with visible train and hour marks",
                "Two splayed feet framing an arch",
                "Two teal hands",
            ],
            [
                op(
                    "Dial",
                    "add",
                    "circle(79).circle(74).extrude(12).translate((0,0,-8))",
                ),
                op(
                    "Dial",
                    "add",
                    "circle(35).circle(30).extrude(4).translate((41,0,0))",
                ),
                op(
                    "Dial",
                    "add",
                    "polyline([(68,-50),(81,-64),(101,-73),(101,-61),(89,-53),(80,-27),(80,27),(89,53),(101,61),(101,73),(81,64),(68,50),(66,0)]).close().extrude(14).translate((0,0,-10))",
                ),
                *[
                    op(
                        "Dial",
                        "add",
                        f"polyline([(0,{s * 75}),(0,{s * 79}),(106,{s * 91}),(106,{s * 72}),(93,{s * 69}),(67,{s * 38}),(61,{s * 46}),(87,{s * 76}),(80,{s * 76})]).close().extrude(32).translate((0,0,-25))",
                    )
                    for s in (-1, 1)
                ],
            ],
            dict(
                concept["colors"],
                Dial="#e5c7a2",
                Short="#156163",
                Long="#12575b",
                Relay="#bf8b46",
            ),
            {"Dial": {"avoid": [[-60, -60, 60, 60]]}},
            -90,
        )
    if key == "Driver":
        a["drive"]["groups"][0].append("Gauge")
        a["instructions"].append(
            "Gauge represents the removable metal bit. Do not drive screws with a printed gauge."
        )
        return style(
            "Index",
            [1, -0.65, -0.76],
            [
                "Faceted ivory palm swell",
                "Contrasting orange slider",
                "Narrow collar around the bit socket",
            ],
            [
                op("Gauge", "new", "polygon(6,7.28).extrude(52).translate((0,0,-43))"),
                op(
                    "Gauge",
                    "add",
                    "polygon(4,2).workplane(offset=14).polygon(4,7).loft().translate((0,0,-56))",
                ),
                loft(
                    "Grip",
                    [
                        [0, 0, z, r, r, t]
                        for z, r, t in [
                            (20, 20, 0),
                            (34, 22, 4),
                            (58, 29, 12),
                            (84, 31, 16),
                            (98, 25, 20),
                            (102, 20, 20),
                        ]
                    ],
                    "polygon",
                    sides=10,
                ),
                op("Grip", "cut", "circle(6.4).extrude(105)"),
                op(
                    "Grip",
                    "add",
                    "circle(21).circle(19).extrude(2).translate((0,0,24))",
                ),
                op(
                    "Grip",
                    "cut",
                    "circle(1.8).extrude(37).translate((30.4,0,51))",
                    repeat=10,
                ),
            ],
            dict(
                Gauge="#847971",
                Grip="#f6e5cb",
                Plate="#c29a66",
                Cap="#ed7438",
                Slider="#ff742e",
                Rotor="#516068",
            ),
            {"Grip": {"avoid": [[-19, -19, 19, 19]]}},
            -63,
        )
    if key == "Coast":
        # Stretch the existing roof posts above their seating lands. Keep pin fits.
        src = json.loads(
            Path(__file__).with_name("fixtures").joinpath("coast130.json").read_text()
        )["sources"]["Canopy"]
        rise = 30
        src["program"] = (
            src["program"]
            .replace(",87)", f",{87 + rise})")
            .replace(",88))", f",{88 + rise}))")
            .replace(",89.5))", f",{89.5 + rise}))")
        )
        src["checks"][0]["target"] += rise
        roof = s.call("cad_part", **src)["structuredContent"]
        assert roof.get("saved"), str(roof)[:400]
        next(v for v in q["components"] if v["name"] == "Canopy")["project"] = roof[
            "project"
        ]
        a["zones"]["Canopy"] = [[-99, -51, 88, 84, 51, 160]]
        a["zones"]["Body"].append([-32, -31, 47, -9, 31, 86])
        a["zones"]["Body"].append([32, -58, 52, 110, 58, 82])
        return style(
            "Coast 130",
            [1.65, 1.05, 0.59],
            [
                "Mint body and four dark wheels",
                "Long surfboard roof",
                "Open cabin with two seats",
            ],
            [
                loft(
                    "Canopy",
                    [
                        [-10, 0, 119, 54, 36, 0],
                        [-6, 0, 123, 66, 43, 0],
                        [-6, 0, 127, 65, 36, 0],
                        [-6, 0, 129, 50, 12, 0],
                    ],
                ),
                op("Canopy", "cut", "circle(12).extrude(19).translate((39,0,116))"),
                *[
                    op(
                        "Body",
                        "add",
                        f'box(10,25,32).edges("|X").fillet(4).edges(">Z").fillet(1.5).translate((-19,{y},64))',
                    )
                    for y in [-15, 15]
                ],
                *[
                    op(
                        "Body",
                        "add",
                        f'ellipse(29,13).workplane(offset=14).ellipse(22,9).loft().edges(">Z").fillet(3).translate((66,{y},53.9))',
                    )
                    for y in [-37, 37]
                ],
            ],
            dict(
                concept["colors"],
                Body="#66bbad",
                Port="#66bbad",
                Starboard="#66bbad",
                Canopy="#f9dab1",
            ),
            {"Canopy": {"avoid": [[-48, -42, 48, 42]]}},
        )
    raise ValueError(key)
