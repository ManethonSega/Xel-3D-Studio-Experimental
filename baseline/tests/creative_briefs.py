"""Client-side briefs and construction domains. No winning design or product code in Xel."""

import json
import art_briefs as base
from art_briefs import op


def request(q, brief, styles, mood="balanced"):
    a = json.loads(q["art"])
    a.update(brief=brief, concepts=styles, creative=dict(count=9, preference=mood))
    return dict(q, art=json.dumps(a))


def coast(s):
    q = base.coast(s)
    q["title"] = "Coast 130 V3"
    a, b = json.loads(q["art"])["concepts"]

    def variant(name, source, panels, colour, roof):
        return dict(
            name=name,
            ranges=dict(rise=[6, 17]),
            colors=dict(source["colors"], Body=colour, Port=colour, Starboard=colour, Canopy=roof),
            features=source["features"][:2]
            + [op("Canopy", "add", x) for x in panels]
            + source["features"][3:],
        )

    return request(
        q,
        "A playful seaside buggy. Echo the shoulder line across a lift-off canopy. Keep all steering and opening clearances.",
        [
            variant(
                "Twin dunes",
                a,
                [
                    f"ellipse(35,12).workplane(offset=rise).ellipse(23,5).loft().translate((-13,{y},89.7))"
                    for y in (-18, 18)
                ],
                "#18847e",
                "#ffdb93",
            ),
            variant(
                "Expedition",
                b,
                [
                    f'rect(66,6).extrude(rise).edges("|Z").fillet(2.5).edges(">Z").fillet(2).translate((-13,{y},89.7))'
                    for y in (-29, 29)
                ],
                "#df6940",
                "#233945",
            ),
            variant(
                "Sea glass",
                a,
                [
                    'ellipse(35,35).workplane(offset=rise).ellipse(23,24).loft().edges(">Z").fillet(4).translate((-13,0,89.7))'
                ],
                "#4d6588",
                "#9ce4db",
            ),
        ],
    )


def iris():
    q = base.iris()
    q["title"] = "Iris jar V7"
    a, b = json.loads(q["art"])["concepts"]

    def vessel(name, src, outer, detail, colour):
        shape = src["features"][0].copy()
        shape["program"] = (
            'part = cq.Workplane("XZ").polyline([(0,-110),'
            + outer
            + ", (62,-16),(62,-61),(22,-19),(30,-16),(19,-16),(19,-0.6),(14,-0.6),(14,-18),(59,-65),(59,-106),(0,-106)]).close().revolve()"
        )
        return dict(
            name=name,
            ranges=dict(belly=[64, 68]),
            features=[shape, a["features"][1], detail],
            colors=dict(src["colors"], Vessel=colour),
        )

    return request(
        q,
        "A compact observatory for small keepsakes. Make the grip part of the silhouette. No projecting shelf, clear threaded neck and smooth floor.",
        [
            vessel(
                "Lantern",
                a,
                "(61,-110),(belly,-102),(belly,-24),(63,-16)",
                op(
                    "Vessel",
                    "add",
                    "circle(2).extrude(70).edges().fillet(1.5).translate((belly,0,-98))",
                    repeat=12,
                ),
                "#e3cfac",
            ),
            vessel(
                "Meridian",
                b,
                "(62,-110),(64,-100),(64,-85),(belly,-71),(64,-41),(64,-28),(66,-16)",
                op(
                    "Vessel",
                    "add",
                    "circle(67).circle(63).extrude(5).edges().fillet(1).translate((0,0,-37))",
                ),
                "#174a54",
            ),
            vessel(
                "Fold",
                a,
                "(62,-110),(belly,-102),(belly,-21),(64,-16)",
                op(
                    "Vessel",
                    "cut",
                    "rect(10,45).extrude(78).translate((belly+4,0,-101))",
                    repeat=10,
                ),
                "#b85c40",
            ),
        ],
    )


def lamp():
    q = base.lamp()
    q["title"] = "Luma V2"
    a = json.loads(q["art"])
    a["features"].append(
        op("Shade", "new", "circle(37).circle(33).extrude(10).translate((0,0,18))")
    )
    a["rays"] = dict(part="Shade", origin=[0, 0, 17.4], elevations=[20, 40, 60, 75])
    q["art"] = json.dumps(a)

    def shade(name, ops, col):
        return dict(
            name=name,
            ranges=dict(height=[95, 144]),
            features=ops,
            colors=dict(Foot="#143f49", Cuff="#d69a52", Shade=col),
            materials=dict(Shade="Translucent PETG"),
        )

    return request(
        q,
        "Light escaping between petals. Keep a removable shade and clear seat for a 40 mm puck. Look for directional light and negative space.",
        [
            shade(
                "Bloom",
                [
                    op(
                        "Shade",
                        "add",
                        "ellipse(2.3,14).workplane(offset=height*.55).center(17,0).ellipse(2.4,22).workplane(offset=height*.45).center(-10,0).ellipse(1.6,4).loft().translate((35,0,25))",
                        repeat=6,
                    )
                ],
                "#ffe1aa",
            ),
            shade(
                "Beacon",
                [
                    op(
                        "Shade",
                        "add",
                        "polygon(9,72).polygon(9,66).extrude(height).translate((0,0,25))",
                    ),
                    op(
                        "Shade",
                        "cut",
                        "rect(12,9).extrude(height*.74).translate((34,0,39))",
                        repeat=9,
                    ),
                ],
                "#ffa66e",
            ),
            shade(
                "Orbit",
                [
                    op(
                        "Shade",
                        "add",
                        "rect(3,14).extrude(height).rotate((0,0,0),(0,1,0),12).translate((35,0,23))",
                        repeat=12,
                    )
                ],
                "#97d6ca",
            ),
        ],
        "expressive",
    )


def clock():
    def gear(name, n, m, x, z, phase=0):
        return dict(
            part=name,
            type="spur",
            op="new",
            teeth=n,
            module=m,
            phase=phase,
            backlash=0.32,
            height=4,
            shift=[x, 0, z],
        )

    parts = [
        op("Dial", "new", "circle(75).circle(3.35).extrude(4)"),
        op("Dial", "add", "circle(3).extrude(17).translate((36,0,3))"),
        op("Dial", "cut", "circle(1.7).extrude(3).translate((71,0,2))", repeat=12),
        gear("Minute", 12, 1.5, 0, 5),
        op("Minute", "add", "circle(3).extrude(24).translate((0,0,8))"),
        op("Knob", "new", "circle(8).extrude(3).translate((0,0,-4))"),
        op("Knob", "add", "circle(3).extrude(7).translate((0,0,-2))"),
        gear("Relay", 36, 1.5, 36, 5, 5),
        op("Relay", "add", "circle(4.6).extrude(5).translate((36,0,8))"),
        op("Relay", "cut", "circle(3.4).extrude(10).translate((36,0,4))"),
        gear("Pinion", 12, 1.2, 36, 13),
        op("Pinion", "cut", "circle(3.4).extrude(6).translate((36,0,12))"),
        op("Retainer", "new", "circle(5).extrude(2).translate((36,0,20))"),
        gear("Hour", 48, 1.2, 0, 13, 3.75),
        op("Hour", "add", "circle(6).extrude(8).translate((0,0,16))"),
        op("Hour", "cut", "circle(3.4).extrude(14).translate((0,0,12))"),
        op("Short", "new", "circle(7).circle(3.4).extrude(2).translate((0,0,24))"),
        op(
            "Short",
            "add",
            'rect(6,43).extrude(2).edges("|Z").fillet(2.8).translate((0,26,24)).rotate((0,0,0),(0,0,1),-60)',
        ),
        op("Long", "new", "circle(4.6).extrude(2).translate((0,0,32))"),
        op("Long", "add", 'rect(3.2,63).extrude(2).edges("|Z").fillet(1.5).translate((0,34,32))'),
    ]

    def body(name, ops, col):
        return dict(
            name=name,
            ranges=dict(width=[78, 86]),
            features=ops,
            colors=dict(
                Dial=col,
                Short="#df6a36",
                Long="#fff1b7",
                Minute="#e39540",
                Hour="#599d96",
                Relay="#c9944c",
                Pinion="#edba68",
                Retainer="#d36e49",
            ),
        )

    a = dict(
        aspect=4,
        eye=[0.35, -0.65, 2.1],
        features=parts,
        instructions=[
            "Hand-set teaching clock. Seat the input gear through the dial, then bond the rear knob to its end. Keep the bearing clear.",
            "Seat the relay, bond the pinion to its spacer and glue the cap only to the post. Slide on the hour gear, then bond the two hands to their respective hubs at 2:00.",
            "Place face up. Turn the rear knob by hand. No escapement or motor.",
        ],
        drive=dict(
            groups=[["Minute", "Knob", "Long"], ["Relay", "Pinion"], ["Hour", "Short"]],
            meshes=[["Minute", "Relay"], ["Pinion", "Hour"]],
            degrees=4320,
        ),
    )
    return request(
        dict(title="Twelve - hand driven desk clock", kind="form", art=json.dumps(a)),
        "An open dial to teach time, hand driven, with visible gearing. Twelve turns of the minute hand advance the hour hand one revolution.",
        [
            body(
                "Scallop",
                [
                    op(
                        "Dial",
                        "add",
                        "circle(10).extrude(11).edges().fillet(2).translate((width-6,0,-7))",
                        repeat=12,
                    )
                ],
                "#34405b",
            ),
            body(
                "Halo",
                [
                    op(
                        "Dial",
                        "add",
                        "circle(width).circle(74).extrude(12).edges().fillet(1).translate((0,0,-8))",
                    )
                ],
                "#293944",
            ),
            body(
                "Pavilion",
                [
                    op(
                        "Dial",
                        "add",
                        'polygon(8,width*2+8).circle(74).extrude(11).edges("|Z").fillet(6).translate((0,0,-7))',
                    )
                ],
                "#733842",
            ),
        ],
    )


def driver():
    a = dict(
        aspect=0.46,
        eye=[0.65, -1.7, 0.8],
        features=[
            op("Grip", "new", "circle(20).circle(6.4).extrude(84).translate((0,0,19))"),
            op("Grip", "add", "circle(20).circle(15.7).extrude(10).translate((0,0,9))"),
            op("Grip", "cut", "rect(12,3.3).extrude(6.4).translate((19,-1.65,10.8))"),
            op("Plate", "new", "circle(20).circle(6.4).extrude(3).translate((0,0,6))"),
            dict(
                part="Rotor",
                op="new",
                type="saw",
                teeth=12,
                height=8,
                radius=12,
                depth=3,
                shift=[0, 0, 10],
            ),
            op("Rotor", "add", "circle(6).extrude(107).translate((0,0,-3))"),
            op("Rotor", "cut", "polygon(6,7.65).extrude(14).translate((0,0,-4))"),
            op("Cap", "new", "circle(10).extrude(4).edges().fillet(1).translate((0,0,104))"),
            op("Slider", "new", "rect(8,2.4).extrude(5.6).translate((17.4,-1.65,11.2))"),
            op(
                "Slider",
                "add",
                'rect(2,7).extrude(6).edges("|Z").fillet(.7).translate((22,-1.65,11))',
            ),
        ],
        drive=dict(
            groups=[["Rotor", "Cap"]],
            degrees=30,
            catch=dict(
                part="Slider",
                lift=[3, 0, 0],
                torqueNmm=200,
                shaftRadii=[6, 3.825],
                area=13.44,
                allowableMPa=8,
            ),
        ),
        gauges=[
            dict(
                part="Grip",
                mode="empty",
                program='part = cq.Workplane("XY").circle(6.39).extrude(107)',
            )
        ],
        instructions=[
            "Light duty demonstration only. Insert the stem from the open end. Bond the annular plate to the rim and cap to the shaft only.",
            "Insert the slider, then fit a light elastic band around the head to bias it inward. Fit a quarter inch hex bit. Band and bit supplied separately.",
            "Turn gently and check for pawl return. No rated torque.",
        ],
    )

    def style(name, body, col, trim):
        return dict(
            name=name,
            features=[op("Grip", "add", body, repeat=10 if name == "Reed" else 1)],
            ranges=dict(radius=[21, 25]),
            colors=dict(Grip=col, Plate=trim, Cap=trim, Slider=trim, Rotor="#4a4b60"),
        )

    return request(
        dict(title="Index - palm ratchet", kind="form", art=json.dumps(a)),
        "An ergonomic palm driver with a single indexing click, a rounded thumb rest and a tactile grip. Allow access to the follower.",
        [
            style(
                "Reed",
                "circle(3).extrude(70).edges().fillet(2.8).translate((radius-3,0,27))",
                "#1d5460",
                "#ea9956",
            ),
            style(
                "Facet",
                'polygon(8,radius*2+2).circle(18).extrude(66).edges("|Z").fillet(3).translate((0,0,30))',
                "#b44931",
                "#263843",
            ),
            style(
                "Palm",
                'circle(20).workplane(offset=46).circle(radius).workplane(offset=24).circle(20).loft().translate((0,0,29)).cut(cq.Workplane("XY").circle(18).extrude(102))',
                "#445575",
                "#f1b553",
            ),
        ],
    )
