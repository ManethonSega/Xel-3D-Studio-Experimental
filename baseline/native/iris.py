"""Stacked iris leaves with crank followers and a hand-operated slotted ring."""

import math
from math import sin, cos, tan, pi, tau, atan2
import numpy as np
from shapely.geometry import Point
import shapely as sh
import cadquery as cq
from gears import number, polar, rot
from linkage import Stack, move, poly, disk, shift, result, require


def design(q, auto):
    a = number(q, "aperture", 32, 26, 44) / 2
    n = number(q, "blades", 8, 6, 10)
    require(n in (6, 8, 10), "Use 6, 8 or 10 leaves")
    n = int(n)
    tol = number(q, "tolerance", 0.1, 0.02, 0.16)
    gap = 2 * tol + 0.18
    R = 2.52 * a + 1
    L = 1.55 * a
    pitch = tau / n
    thick = 1.2
    bottom = 4
    dz = thick + gap
    floor = bottom + 0.8
    z = floor + n * dz
    cap = z + 4 + gap
    # The complete clear circle is covered by overlapping sectors in the closed pose.
    # A small offset beyond each radial edge accommodates lost motion at the pins.
    width = (a + 2) * tan(pitch / 2) + 1.55
    outline = [
        (-2.2, -1.7),
        (a + 2, -width),
        (R - 3, -4.8),
        (R + L, -3.6),
        (R + L + 2.9, -2.3),
        (R + L + 2.9, 2.3),
        (R + L, 3.6),
        (R - 3, 4.8),
        (a + 2, width),
        (-2.2, 1.7),
    ]
    leaf = poly(outline)[0]

    def rotor(theta):
        return atan2(L * sin(theta), R + L * cos(theta))

    def dist(t):
        return math.hypot(L * sin(t), R + L * cos(t))

    def area(theta):
        # Look down the optical axis. Test the actual projected union, including pinholes.
        blades = shift(leaf, theta, R * (1 - cos(theta)), -R * sin(theta))
        opening = Point(0, 0).buffer(a, quad_segs=96)
        return opening.difference(sh.union_all([rot(blades, k * pitch) for k in range(n)])).area

    target = Point(0, 0).buffer(a, quad_segs=96).area
    limit = next(
        (math.radians(v) for v in range(25, 75) if area(math.radians(v)) >= target - 1.0e-6), None
    )
    require(limit is not None, "Leaf cannot retract")
    limit += math.radians(3)
    sweep = rotor(limit)

    # Ring angle is the independent input. Solve the pin-slot intersection on the outward branch.
    def blade(t):
        return t + math.asin(R * sin(t) / L)

    minD, maxD = dist(limit), R + L
    require(minD > R + 12, "Follower overlaps the bezel stop")
    rail = maxD + 8
    A = Stack()
    piv = [polar(R, k * pitch) for k in range(n)]
    A.part("Body", "#37526a")
    A.add(0, bottom, disk(rail), disk(a))
    A.add(bottom, z - bottom, disk(rail), disk(maxD + 4))
    for i, (x, y) in enumerate(piv):
        seat = floor + i * dz
        A.add(bottom, seat - bottom, disk(4.4, x, y))
        A.add(seat, cap + 4 - seat, disk(2.8, x, y))
    for i, (x, y) in enumerate(piv):
        ang = i * pitch
        name = "Leaf" + str(i + 1)
        A.part(name, ["#339589", "#296971", "#55b2a1", "#245760"][i % 4])
        pts = [(u * cos(ang) - v * sin(ang), u * sin(ang) + v * cos(ang)) for u, v in outline]
        seat = floor + i * dz
        A.add(seat, thick, poly(pts), disk(2.8 + gap, x, y))
        A.add(seat + thick, z + 3.65 - seat - thick, disk(1.7, *polar(maxD, ang)))
        A.pair("Body", name, "pivot")
        A.pair("Control", name, "sliding follower")
    slots = []
    for k in range(n):
        t = k * pitch
        w = 1.7 + gap
        pts = [
            (u * cos(t) - v * sin(t), u * sin(t) + v * cos(t))
            for u, v in [(minD - w, -w), (maxD + w, -w), (maxD + w, w), (minD - w, w)]
        ]
        slots.append(poly(pts))
    # Pin fixed to the bezel runs in a bounded annular sector.
    stop = R + 8
    beta = pitch / 2
    margin = math.asin((1.45 + gap) / stop)
    arc = np.linspace(beta - sweep - margin, beta + margin, 18)
    stops = poly([polar(stop - 2.1, t) for t in arc] + [polar(stop + 2.1, t) for t in arc[::-1]])
    A.part("Control", "#dc742f", "-Z")
    teeth = 48
    knurl = poly(
        [
            polar(rail + 4.3 + (1.15 if k % 4 in [1, 2] else 0), tau * k / (4 * teeth))
            for k in range(4 * teeth)
        ]
    )
    A.add(z, 4, knurl, disk(R + 4.8), *slots, stops)
    A.add(z - 4, 4, disk(rail + 3.7), disk(rail + gap))
    A.pair("Body", "Control", "annular bearing")
    A.part("Bezel", "#283e50", "-Z")
    A.add(cap, 4, disk(R + 10.5), disk(a), *[disk(2.8 + gap, x, y) for x, y in piv])
    for i, (x, y) in enumerate(piv):
        low = floor + i * dz + thick + gap * 0.58
        A.add(low, cap - low, disk(4.35, x, y), disk(2.8 + gap, x, y))
    A.add(z + 0.4, cap - z - 0.4, disk(1.45, *polar(stop, beta)))
    A.pair("Bezel", "Control", "travel stops")
    # Side keepers are inserted last along Y through straight horizontal slots.
    # Build them outside the axial stack and separately verify each full insertion sweep.
    body = A.parts["Body"]
    for x in [R, -R]:
        head = cq.Solid.makeCylinder(2.8, 5.4, (x, 0, cap + 4))
        cut = cq.Solid.makeBox(2.8, 16, 2.65, (x - 1.4, -8, cap + 4.45))
        body = body.fuse(head.cut(cut)).clean().Solids()[0]
    A.parts["Body"] = body
    seq = [
        "Lay the body flat. Start with the lowest pivot shoulder and work counterclockwise.",
        "Fit one leaf to each pivot in ascending height, tips inward, followers upward. Aim each tail radially outward.",
        "Lower the grip ring skirt first. Engage every follower in a separate radial slot.",
        "Fit the bezel over the posts. Seat its stop in the short curved slot, then slide both keepers sideways through the tall posts.",
        "Turn the outer ring counterclockwise to open. Turn clockwise to close. Do not force the stops. Withdraw keepers before lifting the bezel.",
    ]
    frames = []
    samples = []
    poses = []
    for v in np.linspace(0, 1, 121):
        angle = sweep * v
        t = blade(angle)
        require(abs(rotor(t) - angle) < 1e-8, "Follower tracking error")
        locked = area(t)
        samples.append(
            [
                round(math.degrees(angle), 6),
                round(math.degrees(t), 6),
                round(locked, 5),
                round(2 * math.sqrt(locked / pi), 4),
            ]
        )
        frames.append([float(v), math.degrees(t), 0, 0, 0])
        pose = {"Control": (angle, 0, 0)}
        for i, (x, y) in enumerate(piv):
            pose["Leaf" + str(i + 1)] = (t, x - x * cos(t) + y * sin(t), y - y * cos(t) - x * sin(t))
        poses.append(pose)
    require(samples[0][2] < 1.0e-6 and abs(samples[-1][2] - target) < 0.001, "Aperture target missed")
    require(np.min(np.diff(np.array(samples)[:, 2])) >= -0.001, "Nonmonotonic opening")
    # Both overtravel directions must hit the physical stop pin before follower escape.
    pin = A.layers["Bezel"][-1][-1]
    require(
        all(
            rot(A.layers["Control"][0][-1], t).intersection(pin).area > 0
            for t in [-0.025, sweep + 0.025]
        ),
        "End stop missed",
    )
    motions = {"Control": move(math.degrees(sweep))}
    for i, (x, y) in enumerate(piv):
        motions["Leaf" + str(i + 1)] = dict(move(0, x, y), frames=frames)
    info = dict(
        leaves=n,
        diameter=2 * a,
        ringDegrees=math.degrees(sweep),
        swing=math.degrees(limit),
        layerGap=gap,
        closedMM2=samples[0][2],
        openMM2=samples[-1][2],
        samples=samples,
        stopTests=2,
        flankGap=gap,
    )
    parts, report = result(
        A,
        poses + poses[-2::-1],
        seq,
        motions,
        dict(
            label="Outer ring", unit="°", span=math.degrees(sweep), seconds=5, loop=False, initial=0.60
        ),
        dict(iris=info, corrections=[]),
    )
    for i, x in enumerate((R, -R)):
        name = "Keeper" + str(i + 1)
        piece = cq.Solid.makeBox(2.25, 12, 2.1, (x - 1.125, -6, cap + 4.7))
        swept = cq.Solid.makeBox(2.25, 24, 2.1, (x - 1.125, -6, cap + 4.7))
        require(body.intersect(swept).Volume() < 1.0e-6, "Keeper obstructed")
        for k in parts:
            report["pairs"].append(dict(pair=[k, name], method="lateral slot and axial clearance"))
        parts[name] = piece
        A.colors[name] = "#e89b46"
        A.up[name] = "+Z"
        report["insertion"].append(name)
        A.pair("Body", name, "removable cross key")
    report["removal"] = report["insertion"][::-1]
    if "connections" in q:
        report["_ports"] = [
            dict(
                parts=["Body", "Leaf" + str(i + 1)],
                origin=[x, y, floor + i * dz],
                axis="+Z",
                radius=2.8,
                gap=gap,
                length=thick,
                capture="Bezel",
            )
            for i, (x, y) in enumerate(piv)
        ]
    return parts, report
