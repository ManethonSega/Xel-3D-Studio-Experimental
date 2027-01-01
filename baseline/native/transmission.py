"""Compose a coaxial drive from an epicyclic train, terminal, selector and optional backstop."""

import math
from math import pi, tau, sin, cos
import numpy as np
import shapely as sh
from shapely.geometry import box
from shapely.affinity import translate
import cadquery as cq
from gears import synthesize, profiles, meshes, phase, size, polar, rot
from linkage import Stack, rect, ngon, poly, disk, shift, result, require


def mode(ratio, ground, lock):
    require(ground != lock, "Exactly one selector key must be seated")
    # Solve the Willis relation and the active kinematic constraint for one input turn.
    matrix = [[ratio - 1, -ratio], [1, -int(lock)]]
    ring, out = np.linalg.solve(matrix, [-1.0, 0.0])
    return float(ring), float(out)


def travel_at(cam, peak):
    # The back of the nose clears the preceding ramp. Contact occurs at
    # the extreme projection along the sloped tip normal.
    cut = cam.intersection(box(0, -3.4, peak + 1, 0))
    return max(0.0, max(x + 0.4 * y for x, y in sh.get_coordinates(cut)) - (peak - 3 + 0.48))


def stop(A, q, b, R, rad):
    # Fixed linear guide, translating follower, two planar cantilever springs.
    peak = rad + 10
    valley = peak - 3
    teeth = round(tau * peak / 8)
    step = tau / teeth
    path = [polar(r, i * step + 0.006) for i in range(teeth) for r in [valley, peak]]
    cam = poly(path)
    x = peak + 11
    length = 42
    require(R > peak + 18, "Envelope too small for manual release")
    for sign in (-1, 1):
        A.add(b, 5, rect(peak + 4, sign * 6, 7, 3))
        A.add(b, 5, disk(1.7, x + 2.27, sign * (length + 4)))

    def install():
        A.part("Pawl", "#ed8130")
        # A narrow nose drops behind each radial face. The full-width shoulder stays clear.
        outline = [
            (valley + 0.48 + 1.36, -3.4),
            (peak + 1, -3.4),
            (peak + 1, -4),
            (R + 7, -4),
            (R + 7, 4),
            (peak + 1, 4),
            (peak + 1, 0),
            (valley + 0.48, 0),
        ]
        A.add(b, 4.6, poly(outline))
        for s in (-1, 1):
            A.add(b, 4.6, rect(x, 25.5 * s, 1.0, 44))
        A.pair("Frame", "Pawl", "spring return")

    def test():
        blade = poly(
            [(valley + 0.48 + 1.36, -3.4), (peak + 1, -3.4), (peak + 1, 0), (valley + 0.48, 0)]
        )[0]
        travel = 3.45
        at = []
        for a in np.linspace(0, step, 121):
            shape = rot(cam[0], a)
            dx = travel_at(shape, peak)
            require(
                shape.intersection(translate(blade, xoff=dx)).area < 1e-7, "Pawl jams on forward stroke"
            )
            require(not shape.intersects(translate(blade, xoff=travel)), "Release fails to clear")
            at.append(round(dx, 5))
        blocked = rot(cam[0], -0.04).intersection(blade).area
        require(blocked > 0.1 and min(at) == 0 and max(at) > 2, "No reverse catch")
        strain = 1.5 * 1.0 * travel / length**2
        require(strain * q["modulus"] <= q["allowable"] / 1.5, "Excessive spring strain")
        nose = 6 * q["pull"] * rad * 3.52 / (valley * 4.6 * 3.4**2)
        require(nose <= q["allowable"] / 1.5, "Ratchet nose bending limit exceeded")
        return dict(
            noseMPa=round(nose, 4),
            teeth=teeth,
            strokeMM=travel,
            stepDeg=360 / teeth,
            rise=at,
            reverseOverlapMM2=round(blocked, 4),
            springLength=length,
            springMPa=round(strain * q["modulus"], 4),
            springStrain=round(strain, 5),
            releaseGapMM=round(valley + 0.48 + travel - peak, 3),
            reverseBlocked=True,
        )

    return cam, install, test()


def design(q, auto):
    for k in ("direct", "backstop"):
        require(type(q.setdefault(k, False)) is bool, "Specify a boolean for " + k)
    require(q.get("terminal") in ("drum", "flange"), "Choose drum or flange output")
    g, changes = synthesize(q, auto)
    gears = profiles(g)
    data = meshes(g, gears)
    load = size(q, g, auto, changes)
    n = g["count"]
    d = g["center"]
    R = g["outer"]
    a0 = pi / 2
    b = load["base"]["mm"]
    w = load["face"]["mm"]
    pin = load["pin"]["mm"] / 2
    shaft = load["spindle"]["mm"] / 2
    slack = q["tolerance"] + 0.17
    rad = q["radius"]
    ringPin = R - 4.8
    guide = R + 6.5
    h = b + (22 if q["terminal"] == "drum" else 6)
    z = h + 6
    top = z + w
    A = Stack()
    A.part("Frame", "#36546a")
    A.add(0, b, disk(R + 14), *[disk(2.6, *polar(R + 6.5, ang)) for ang in [pi, 1.5 * pi, pi / 6]])
    A.add(b, top - b + 12, disk(shaft))
    bays = [polar(guide, a0 + i * tau / 3) for i in range(3)]
    for x, y in bays:
        if top - b > 20:
            A.add(b, top - b - 20, disk(6, x, y))
        A.add(max(b, top - 20), min(top - b, 20), disk(6, x, y), disk(2.25, x, y))
    rat = None
    bottom = disk(rad + 7)
    if q["backstop"]:
        bottom, install, rat = stop(A, q, b, R, rad)
    terminal = "Drum" if q["terminal"] == "drum" else "Flange"
    A.part(terminal, "#16847f")
    bore = disk(shaft + slack)
    flange = [disk(1.9, *polar(rad + 1.5, k * pi / 2)) for k in range(4)] if terminal == "Flange" else []
    A.add(b, 6, bottom, bore, *flange)
    if terminal == "Drum":
        A.add(b + 6, 16, disk(rad), bore)
        # Transverse cord eye, above the ratchet and below the carrier.
        A.parts[terminal] = (
            A.parts[terminal]
            .cut(cq.Solid.makeCylinder(1.75, 2 * rad + 4, (-rad - 2, rad - 4.5, b + 14), (1, 0, 0)))
            .Solids()[0]
        )
    A.add(h, 6, ngon(6, 12), bore)
    A.pair("Frame", terminal, "journal")
    if rat:
        install()
    A.part("Carrier", "#d79a4b")
    A.add(h, 6, disk(R), ngon(6, 12 + slack * 1.16), disk(2.25, 0, ringPin))
    A.pair(terminal, "Carrier", "hexagonal drive")
    sites = []
    for i in range(n):
        a = i * tau / n
        x, y = polar(d, a)
        sites.append((a, x, y))
        A.add(z, w - 0.35, disk(pin, x, y))
    sun, planet, ring = gears
    A.part("Sun", "#ee772b")
    A.add(z, w, (sun.polygon(), sun.wire()), bore)
    A.add(top, 12, ngon(6, 10.5), bore)
    A.pair("Frame", "Sun", "input journal")
    A.part("Ring", "#226c73")
    A.add(z, w, disk(R), (ring.polygon(), ring.wire()), disk(2.25, 0, ringPin))
    A.pair("Frame", "Ring", "outer guides")
    contour = planet.polygon()
    teeth = planet.wire()
    for i, (a, x, y) in enumerate(sites):
        name = "Planet" + str(i + 1)
        phi = phase(g, a)
        tooth = teeth.rotate((0, 0, 0), (0, 0, 1), math.degrees(phi)).translate((x, y, 0))
        A.part(name, ["#5eab9b", "#58a090"][i % 2])
        holes = [disk(pin + slack, x, y)]
        for t in range(3):
            u, v = polar(planet.r * 0.56, phi + tau * t / 3)
            holes.append(disk(planet.r * 0.155, x + u, y + v))
        A.add(z, w, (shift(contour, phi, x, y), tooth), *holes)
        for other, kind in [("Sun", "external mesh"), ("Ring", "internal mesh"), ("Carrier", "journal")]:
            A.pair(other, name, kind)
    A.part("Lock", "#f3ac47", "-Z")
    A.add(top, 3, rect(0, (ringPin + guide) / 2, 7, guide - ringPin + 6))
    for y in [ringPin, guide]:
        A.add(top - 4, 4, disk(1.95, 0, y))
    A.pair("Ring", "Lock", "reduction dog")
    parkX, parkY = bays[1]
    if q["direct"]:
        A.part("Coupler", "#e37239", "-Z")
        A.add(top, 3, disk(3.35, parkX, parkY))
        A.add(top - w - 4, w + 4, disk(1.95, parkX, parkY))
        A.pair("Carrier", "Coupler", "direct dog")
    # A long hexagonal socket seats the crank above both keys.
    A.part("Crank", "#ec8746")
    lever = min(R - 9, 48)
    # Orient the arm between planet axes.
    angle = pi / n
    hull = [
        (-11, -9),
        (-7, -12),
        (8, -12),
        (lever + 4, -6),
        (lever + 6, -3),
        (lever + 6, 3),
        (lever + 4, 6),
        (8, 12),
        (-7, 12),
        (-11, 9),
    ]
    pts = [(x * cos(angle) - y * sin(angle), x * sin(angle) + y * cos(angle)) for x, y in hull]
    A.add(top + 5, 7, poly(pts), ngon(6, 10.5 + slack * 1.16))
    A.add(top + 12, 21, disk(5, *polar(lever, angle)))
    A.pair("Sun", "Crank", "hexagonal drive")
    # Separate ledge supports the arm above both dogs. It must clear the stationary frame.
    # The arm has a through socket, so the collar under it carries the axial reaction.
    A.part("Thrust", "#91a3ae")
    A.add(top, 5, disk(12.5), ngon(6, 10.5 + slack * 1.16))
    # Install collar before crank.
    for table in (A.layers, A.parts):
        table["Crank"] = table.pop("Crank")
    A.pair("Thrust", "Crank", "face")
    # Check both selector states and collisions through a full carrier revolution.
    low = mode(g["ratio"], True, False)
    direct = mode(g["ratio"], False, True)
    require(abs(low[1] * g["ratio"] - 1) < 1e-8 and abs(direct[1] - 1) < 1e-9, "Ratio mismatch")
    short = A.layers["Lock"][1]
    require(short[0] > z + slack and ringPin > ring.hi + 2.25, "Insufficient dog separation")
    shared = 0
    if q["direct"]:
        long = A.layers["Coupler"][1]
        require(h + slack < long[0] < z - slack, "Coupler misses carrier")
        seated = translate(long[2], xoff=-parkX, yoff=ringPin - parkY)
        shared = short[2].intersection(seated).area
        require(
            shared > 10 and min(short[1], long[1]) > max(short[0], long[0]),
            "Selector socket does not exclude both dogs",
        )
        for ground, locked in [(True, True), (False, False)]:
            try:
                mode(g["ratio"], ground, locked)
            except ValueError:
                continue
            raise ValueError("Invalid selector state was accepted")
    modes = [low, direct] if q["direct"] else [low]

    def poses():
        for high, (rr, oo) in enumerate(modes):
            for out in np.linspace(0, tau, 97):
                t = out / oo
                state = {
                    terminal: (out, 0, 0),
                    "Carrier": (out, 0, 0),
                    "Sun": (t, 0, 0),
                    "Crank": (t, 0, 0),
                    "Thrust": (t, 0, 0),
                    "Ring": (rr * t, 0, 0),
                }
                if rat:
                    cam = rot(bottom[0], out)
                    dx = max(0.0, travel_at(cam, rad + 10))

                    def bend(P):
                        def warp(coords):
                            u = np.clip((np.abs(coords[:, 1]) - 4) / 42, 0, 1)
                            coords[:, 0] += dx * (1 - 1.5 * u * u + 0.5 * u**3)
                            return coords

                        return sh.transform(sh.segmentize(P, 0.3), warp)

                    state["Pawl"] = bend
                if high:
                    # Park the short key outward, engage the long dog through ring and carrier.
                    point = polar(ringPin, a0 + 2 * pi / 3)
                    state["Lock"] = (2 * pi / 3, parkX - point[0], parkY - point[1])
                    u, v = polar(ringPin, a0 + out)
                    state["Coupler"] = (0, u - parkX, v - parkY)
                for i, (a, x, y) in enumerate(sites):
                    phi = out - (t - out) * g["sun"] / g["planet"]
                    px, py = polar(d, a + out)
                    state["Planet" + str(i + 1)] = (
                        phi,
                        px - x * cos(phi) + y * sin(phi),
                        py - y * cos(phi) - x * sin(phi),
                    )
                yield state
                # The same poses traversed in reverse must clear with the tab out,
                # with the flexible ends still constrained by their stops.
                if rat:
                    dx = rat["strokeMM"]
                    yield state

    g.update(data)
    g.update(
        low=1 / low[1],
        direct=q["direct"],
        terminal=terminal,
        leverMM=lever,
        ringPin=ringPin,
        parking=[parkX, parkY],
        teethPhases=[math.degrees(phase(g, t[0])) % 360 for t in sites],
        journalGap=slack,
        selectorOverlapMM2=round(shared, 4),
        modes=len(modes),
        steps=97 * len(modes),
    )
    instructions = [
        "Lay the frame flat and secure its mounting holes to a bench fixture. Keep the spindle upright.",
        "Lower the output onto the spindle with the hex drive up.",
    ]
    if terminal == "Drum":
        instructions.append(
            "Thread cord through the transverse eye and tie it. Route tangentially between columns."
        )
    if rat:
        instructions.append(
            "Drop in the pawl, nose toward the ratchet. Seat both flexible wings inside their stops. Pull the tab out to release only when unloaded."
        )
    instructions += [
        "Seat the carrier on the hex with its selector hole toward the guide opposite the two rear guides (positive Y in the STEP model).",
        "Lower the sun and ring. Align a sun tooth toward the first planet pin (positive X) and the ring hole with the carrier hole.",
        "Install each planet so a tooth space engages the sun. Rotate to the nearest meshing phase. Never force it.",
        "Bridge the fixed post and ring with the short key for reduction.",
    ]
    if q["direct"]:
        instructions.append(
            "Park the long pin in the next post counterclockwise. To shift, stop and unload, remove both keys and align the sockets. Park the short key pointing outward and slide the long pin through ring and carrier."
        )
    instructions += [
        "Slide the thrust collar and crank over the sun hex. Turn counterclockwise viewed from above. Reverse insertion order for service."
    ]
    parts, report = result(
        A,
        poses(),
        instructions,
        {},
        dict(label="Crank", unit="°", span=360 * g["ratio"], seconds=12, loop=True, initial=0),
        dict(train=g, load=load, ratchet=rat, corrections=changes),
    )

    if "connections" in q:
        report["_ports"] = [
            dict(
                parts=["Frame", "Crank"],
                driver="Sun",
                origin=[0, 0, top + 12],
                axis="+Z",
                radius=shaft - 0.08,
                length=7,
                mouth=11,
                requiredTorque=load["directInputNmm"] or load["lowInputNmm"],
            )
        ]
    return parts, report
