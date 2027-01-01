"""Roof-down print-in-place rover. A fixed wheel pair and shaft form each captive rotor."""

import math
from pathlib import Path
import numpy as np
import live
import cadquery as cq
from mechanics import move, overlap, require
from manufacture import printable, write_plate

TOP = 13 + 13 * math.cos(math.pi / 24)
R = 3.25
STEPS = [
    "Use the single assembled 3MF or combined STL, roof down. Keep the three shells together at 100%.",
    "Inspect the 25.6 mm axle bridges in your slicer. Keep support and brim out of wheel and bearing gaps.",
    "Let the part cool. Check both axles for free rotation before testing on a flat surface. Do not force a fused axle.",
    "Prototype only. No toy safety, retention under impact or child-use qualification.",
]


def prism(points, y, width):
    return cq.Workplane("XZ", origin=(0, y, 0)).polyline(points).close().extrude(-width)


def polygon(x, z, r, n):
    return [
        (x + r * math.cos((2 * i + 1) * math.pi / n), z + r * math.sin((2 * i + 1) * math.pi / n))
        for i in range(n)
    ]


def cylinder(x, y, z, r, length):
    return cq.Solid.makeCylinder(r, length, (x, y, z), (0, 1, 0))


def speedster(top, web):
    # A flat landing on the roof and the two pairs of tyres share one bed plane.
    outline = [
        (-44, 6),
        (44, 6),
        (44, 15),
        (39, 19),
        (25, 20),
        (13, top),
        (-18, top),
        (-29, 21),
        (-44, 19),
    ]
    body = prism(outline, -12, 24).edges("|Y").fillet(2.6).faces("|Y").edges().fillet(2.1)
    # Larger internal roof haunches shorten the unsupported window headers.
    for left, right in [(-21, -3), (0, 18)]:
        window = prism(
            [
                (left, 16),
                (right, 16),
                (right - 1, 20),
                (right - 6 - web * 0.4, top - 3 - web),
                (left + 6 + web * 0.4, top - 3 - web),
                (left + 1, 20),
            ],
            -14,
            28,
        )
        body = body.cut(window.edges("|Y").fillet(1.05))
    for y in (-6.6, 6.6):
        lamp = (
            cq.Workplane("YZ", origin=(42.8, y, 12.6)).circle(2.7).extrude(2.5).edges(">X").fillet(0.7)
        )
        body = body.union(lamp)
    # Smiling recessed grille with a raised lower lip.
    grin = (
        cq.Workplane("YZ", origin=(42.7, 0, 0))
        .moveTo(-4.4, 11.3)
        .threePointArc((0, 10.45), (4.4, 11.3))
        .threePointArc((0, 8.35), (-4.4, 11.3))
        .close()
        .extrude(3)
    )
    body = body.cut(grin)
    for x in (-43.8, 43.8):
        bumper = cq.Workplane("XY").box(3.2, 21, 2.4).edges().fillet(0.92).translate((x, 0, 7.3))
        body = body.union(bumper)
    return body


def relief_hole(x, y, z, r, depth, kind):
    if kind == "round":
        return cylinder(x, y, z, r, depth)
    # Local -Z is up on the plate. Tangency keeps the entire circular gauge.
    a = r / math.sqrt(2)
    tip = 2 * a
    wp = cq.Workplane("XZ", origin=(x, y, z))
    if kind == "diamond":
        return wp.polyline([(-tip, 0), (0, tip), (tip, 0), (0, -tip)]).close().extrude(-depth)
    return wp.moveTo(a, -a).threePointArc((0, r), (-a, -a)).lineTo(0, -tip).close().extrude(-depth)


def rally(top, web, half):
    # Fastback roof doubles as the landing. The two sloped ends grow out
    # from it, with no free-floating bonnet or rear deck.
    outline = [(-44, 6), (44, 6), (44, 9), (24, top), (-24, top), (-44, 9)]
    body = prism(outline, -half, 2 * half).edges("|Y").fillet(1.6).faces("|Y").edges().chamfer(0.65)
    # Opposing roof braces and a centre pillar form two pointed window headers.
    for left, right in [(-20, -2), (2, 20)]:
        middle = (left + right) / 2
        body = body.cut(
            prism(
                [
                    (left, top - 3 - web),
                    (right, top - 3 - web),
                    (right - 1, 24 - web),
                    (middle, 15.5 - web),
                    (left + 1, 24 - web),
                ],
                -14,
                28,
            )
        )
    for side in (-1, 1):
        lamp = cq.Workplane("YZ", origin=(37, side * half * 0.52, 11)).circle(2.35).extrude(6)
        body = body.union(lamp)
        bumper = prism(
            [(side * 42, 6.1), (side * 45.4, 6.1), (side * 45.4, 7.2), (side * 42, 10.8)],
            -half + 0.9,
            2 * half - 1.8,
        )
        body = body.union(bumper)
    return body.cut(prism([(42, 8), (45, 8), (45, 8.65), (42, 9.3)], -3, 6))


def design(q, auto):
    tol = q["tolerance"]
    gap = q["clearance"]
    require(type(gap) in (float, int) and 0.0 <= gap <= 1, "Invalid radial gap")
    fixes = []
    if gap < 2 * tol + 0.25:
        require(auto and tol <= 0.2, "Insufficient print clearance")
        fixes.append(
            dict(
                field="clearance",
                before=gap,
                after=0.7,
                reason="Increase radial allowance",
                measurement=gap - 2 * tol,
            )
        )
        q["clearance"] = gap = 0.7
    require(0.8 > 2 * tol, "No lateral play")
    toy = q.get("style") == "speedster"
    radius = 15 if toy else 13
    top = radius * (1 + math.cos(math.pi / 24))
    web = q.get("reinforcement", 0)
    d = q.get("process")
    half = 12.0
    if d:
        require(toy, "Create a speedster before applying print geometry")
        require(
            d["bridgeLimit"] >= 18,
            "Captive axle needs at least 18 mm of verified bridging. Never split the rotors.",
        )
        if d.get("adapt", True):
            half = min(12.0, (d["bridgeLimit"] - 1.6) / 2)
            body = rally(top, web, half)
        else:
            span = d.get("bodySpan", 25.6)
            require(18 <= span <= 25.6 + 1e-6, "Invalid source axle span")
            require(span <= d["bridgeLimit"] + 1e-6,
                    f"Axle span {span:g} mm exceeds the limit. Verify bridging or allow body adaptation.")
            half = (span - 1.6) / 2
            body = rally(top, web, half) if "bodySpan" in d else speedster(top, web)
    elif toy:
        body = speedster(top, web)
    else:
        body = prism([(-42, 6), (42, 6), (42, 12), (37, 17), (26, TOP), (-32, TOP), (-42, 16)], -12, 24)
        for x in (-9, 8):
            body = body.cut(
                prism(
                    [
                        (x - 6, 14),
                        (x + 6, 14),
                        (x + 6, 18),
                        (x + 2, 22 - web),
                        (x - 2, 22 - web),
                        (x - 6, 18),
                    ],
                    -13,
                    26,
                )
            )
    for x in (-27, 27):
        # A bearing is never a decorative cut. Check the complete supporting annulus.
        bore = cylinder(x, -13, radius, R + gap, 26)
        body = body.cut(bore)
        ring = cylinder(x, -half + .8, radius, R + gap + .15, 2 * half - 1.6).cut(bore)
        require(ring.cut(body.val()).Volume() < 1e-5,
                "Incomplete circular axle wall")
    require(len(body.solids().vals()) == 1, "Detached body feature")
    body = body.val().Solids()[0]
    live.shape("Chassis", body, done=1, total=3)
    solids = {"Chassis": body}
    motions = {}
    joints = []
    pairs = []
    for name, x in [("RearAxle", -27), ("FrontAxle", 27)]:
        rotor = prism(polygon(x, radius, R, 8), -14, 28)
        for y in (-20.8, half + 0.8):
            disc = prism(polygon(x, radius, radius, 24), y, 20 - half)
            if toy:
                # The shallow recess leaves a thick outer tyre and a central hub.
                recess = cylinder(x, y - 1 if y < 0 else 19.4, radius, 10.8, 2.4)
                core = cylinder(x, y - 2 if y < 0 else 18.8, radius, 4.2, 5)
                disc = disc.cut(recess.cut(core))
            for i in range(6):
                a = math.pi * i / 3
                cx, cz = x + 8 * math.cos(a), radius + 8 * math.sin(a)
                disc = disc.cut(
                    relief_hole(cx, y - 1, cz, 2.15, 22 - half, d["hole"])
                    if d
                    else cylinder(cx, y - 1, cz, 2.15, 10)
                )
            rotor = rotor.union(disc)
        require(len(rotor.solids().vals()) == 1, "Wheel detached")
        rotor = rotor.val().Solids()[0]
        solids[name] = rotor
        live.shape(name, rotor, add=True, done=len(solids), total=3)
        # The complete shaft and tyre sweeps are contained in these cylinders.
        for y, r, w in [
            (-half - 0.8, R, 2 * half + 1.6),
            (-20.8, radius, 20 - half),
            (half + 0.8, radius, 20 - half),
        ]:
            envelope = cylinder(x, y, radius, r, w)
            require(
                overlap(body, envelope) < 1.0e-5 and body.distance(envelope) + 1.0e-5 >= min(gap, 0.8),
                "Wheel sweep blocked",
            )
        require(
            overlap(body, rotor.translate((0, 1.2, 0))) > 1
            and overlap(body, rotor.translate((0, -1.2, 0))) > 1,
            "Axle can escape",
        )
        joints.append(dict(kind="revolute", parts=["Chassis", name], clearance=gap, axialPlay=1.6))
        motions[name] = move([0, 1, 0], [x, 0, radius], 360)
        pairs.append(dict(pair=["Chassis", name], method="full swept cylinders", gap=min(0.8, gap)))
    require(
        solids["RearAxle"].distance(solids["FrontAxle"]) >= 54 - 2 * radius - 1e-5, "Wheels interfere"
    )
    pairs.append(
        dict(pair=["RearAxle", "FrontAxle"], method="separate rotation envelopes", gap=54 - 2 * radius)
    )
    live.emit("Checking wheel travel and captive clearances")
    return solids, dict(
        motions=motions,
        joints=joints,
        pairs=pairs,
        sequence=[line.replace("25.6", f"{2 * half + 1.6:g}") for line in STEPS],
        corrections=fixes,
        mates=[dict(kind="captive axle", parts=j["parts"]) for j in joints],
        radialMin=gap,
        axialGap=0.8,
        bridge=2 * half + 1.6,
        axleBores=dict(profile="round", count=2, diameter=2*(R+gap), wallChecked=.15),
        rotation=360,
        printInPlace=True,
        driver=dict(label="Wheel rotation", unit="°", span=360, initial=0, seconds=4, loop=True),
    )


def plate(tri, bed):
    top = tri["Chassis"][:, :, 2].max()
    # Rotate the complete set once. Never independently centre or pack a rotor.
    all_parts = np.concatenate(list(tri.values())) * [1, -1, -1] + [0, 0, top]
    for part in tri.values():
        require(abs(part[:, :, 2].max() - top) < 1.0e-4, "Floating print shell")
    xyz = np.ptp(all_parts, axis=(0, 1))
    require(np.all(xyz + [10, 10, 0] <= bed), "The complete car must fit on one plate")
    name = "Rover"
    group = printable(name, all_parts, False)
    layout = [(name, bed[0] / 2, bed[1] / 2)]
    write_plate("Plates/Print-in-place.3mf", layout, {name: group})
    return [layout]
