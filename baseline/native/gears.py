"""Involute spur gears, equally spaced epicyclic synthesis and mesh checks. mm, rad, N."""

import math
from math import pi, tau, sin, cos, sqrt, atan2
import numpy as np
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate
from shapely import prepare
import cadquery as cq
from mechanics import require

ALPHA = math.radians(20)


def polar(r, a):
    return (r * cos(a), r * sin(a))


def rot(poly, angle):
    return rotate(poly, angle, origin=(0, 0), use_radians=True)


class Spur:
    """The internal profile bounds the empty space. Share the same curves with CAD and GEOS."""

    def __init__(self, z, m, j, inside=False, phase=0):
        self.z = z
        self.r = r = m * z / 2
        self.base = b = r * cos(ALPHA)
        self.lo = l = r - m * (1 if inside else 1.32)
        self.hi = h = r + m * (1.32 if inside else 1)
        self.tip = l if inside else h
        self.half = pi / (2 * z) + (1 if inside else -1) * j / (4 * r)
        self.phase = phase
        self.inv = math.tan(ALPHA) - ALPHA
        self.t0 = sqrt(max(0, (l / b) ** 2 - 1))
        self.t1 = sqrt((h / b) ** 2 - 1)
        require(
            self.width(self.t1) > 0.003 and self.width(self.t0) < pi / z,
            "Backlash consumes the tooth land",
        )

    def width(self, t):
        return self.half + self.inv - t + math.atan(t)

    def curves(self, n=16):
        for k in range(self.z):
            a = self.phase + k * tau / self.z
            w = self.width(self.t0)
            for sign in (-1, 1):
                path = [
                    polar(self.base * sqrt(1 + t * t), a + sign * self.width(t))
                    for t in np.linspace(self.t0, self.t1, n)
                ]
                low = polar(self.lo, a + sign * w)
                if sign < 0:
                    if self.lo < self.base:
                        yield [low, path[0]]
                    yield path
                    yield [path[-1], polar(self.hi, a), polar(self.hi, a + self.width(self.t1))]
                else:
                    yield path[::-1]
                    if self.lo < self.base:
                        yield [path[0], low]
                    yield [low, polar(self.lo, a + pi / self.z), polar(self.lo, a + tau / self.z - w)]

    def wire(self):
        edges = []
        for pts in self.curves():
            v = [cq.Vector(x, y, 0) for x, y in pts]
            edges.append(
                cq.Edge.makeLine(*v)
                if len(v) == 2
                else cq.Edge.makeThreePointArc(*v)
                if len(v) == 3
                else cq.Edge.makeSpline(v)
            )
        return cq.Wire.assembleEdges(edges)

    def polygon(self):
        samples = []
        for pts in self.curves():
            if len(pts) == 3:
                u, v = [atan2(y, x) for x, y in pts[::2]]
                samples.extend(
                    polar(math.hypot(*pts[0]), t) for t in np.linspace(u, u + (v - u) % tau, 9)[:-1]
                )
            else:
                samples.extend(pts[:-1])
        shape = Polygon(samples)
        require(shape.is_valid, "Invalid gear contour")
        return shape


def number(q, k, default, low, high):
    v = q.get(k, default)
    require(type(v) in (float, int) and low <= v <= high, f"{k} must be {low} to {high}")
    q[k] = v
    return v


def synthesize(q, auto):
    ratio = number(q, "ratio", None, 3, 7)
    diameter = number(q, "diameter", 150, 110, 210)
    tol = number(q, "tolerance", 0.1, 0.02, 0.16)
    j = number(q, "backlash", 0.25, 0.01, 0.95)
    required = round((2 * tol + 0.12) / cos(ALPHA) + 0.08, 3)
    changes = []
    if j < required:
        require(auto, "Backlash below the two-flank tolerance budget")
        changes.append(dict(reason="Allow flank error and running clearance", before=j, after=required))
        q["backlash"] = j = required
    valid = []
    for s in range(18, 45):
        p = round((ratio - 2) * s / 2)
        r = s + 2 * p
        if p < 18 or r > 112 or abs((1 + r / s) - ratio) > 1e-8:
            continue
        for n in range(3, 6):
            if (r + s) % n or (s + p) * sin(pi / n) < p + 4:
                continue
            for m in (1.25, 1.5, 1.75, 2.0):
                outer = r * m / 2 + 11
                if 2 * (outer + 14) > diameter or (s / 2 - 1.32) * m < 11 or outer < 43:
                    continue
                if (pi * m - j) / 2 < 1.6:
                    continue
                valid.append((m, n, -outer, s, p, r))
    require(valid, "No exact, phaseable train in the envelope. Enlarge diameter or change ratio.")
    m, n, negative, s, p, r = max(valid)
    return dict(
        sun=s,
        planet=p,
        ring=r,
        count=n,
        module=m,
        center=(s + p) * m / 2,
        outer=-negative,
        ratio=ratio,
        backlash=j,
        candidates=len(valid),
        angle=20,
    ), changes


def profiles(g):
    s, p, r = [g[k] for k in ("sun", "planet", "ring")]
    m, j = g["module"], g["backlash"]
    return Spur(s, m, j), Spur(p, m, j), Spur(r, m, j, True, pi / r if p % 2 == 0 else 0)


def phase(g, a):
    return a + pi + pi / g["planet"] + a * g["sun"] / g["planet"]


def meshes(g, gears):
    sun, planet, ring = gears
    s, p, r = g["sun"], g["planet"], g["ring"]
    d = g["center"]

    def roll(w):
        return sqrt(w.tip**2 - w.base**2)

    pitch = pi * g["module"] * cos(ALPHA)
    cr = [
        (roll(sun) + roll(planet) - d * sin(ALPHA)) / pitch,
        (roll(planet) - roll(ring) + d * sin(ALPHA)) / pitch,
    ]
    require(min(cr) > 1.15, "Insufficient contact overlap")
    S, P, R = [w.polygon() for w in gears]
    # Carrier frame. Each tooth pitch repeats by rotational symmetry. Bracket contact
    # at both flanks on each actual planet, including the ring's internal mesh.
    cases = 0
    j = g["backlash"]
    for k in range(g["count"]):
        a = k * tau / g["count"]
        cx, cy = polar(d, a)
        for t in np.linspace(0, tau / s, 49):
            planet2 = translate(rot(P, phase(g, a) - t * s / p), cx, cy)
            prepare(planet2)
            for w, base, theta, internal in [(sun, S, t, False), (ring, R, -t * s / r, True)]:

                def jam(offset):
                    other = rot(base, theta + offset / w.r)
                    if internal:
                        prepare(other)
                        return not other.contains(planet2)
                    return planet2.intersects(other)

                require(not jam(0), "Gear clash at nominal phase")
                for direction in [-1, 1]:
                    require(
                        not jam(direction * (j / 2 - 0.035)) and jam(direction * (j / 2 + 0.035)),
                        "Lost tooth contact or binding across the backlash interval",
                    )
                cases += 1
    return dict(
        contactRatios=[round(v, 4) for v in cr],
        meshPoses=cases,
        flankTests=cases * 5,
        pitchBacklashBounds=[round(j - 0.07, 3), round(j + 0.07, 3)],
        phaseStep=360 / s / 48,
        planetSpacing=360 / g["count"],
        assemblyIndex=(r + s) // g["count"],
    )


def size(q, g, auto, changes):
    # First-order elastic screening. N, mm and MPa. Evaluate a single planet
    # taking the entire mesh load. Derive worst drive, support and stop reactions.
    force = number(q, "pull", 12, 0.5, 50)
    radius = number(q, "radius", 16, 14, 20)
    E = number(q, "modulus", 1800, 300, 8000)
    allowable = number(q, "allowable", 8, 2, 50)
    eff = number(q, "efficiency", 0.8, 0.4, 1)
    torque = force * radius
    reduction = g["ratio"]
    # Mesh force in reduced drive. Direct uses the carrier dog to transmit reaction.
    rs = g["sun"] * g["module"] / 2
    lowForce = torque / (eff * reduction * rs)
    ft = lowForce * reduction if q["direct"] else lowForce
    normal = ft / cos(ALPHA)
    stressLimit = allowable / 1.5

    def choose(key, start, maxn, step, fn):
        for value in np.arange(start, maxn + 1e-8, step):
            v = float(value)
            stress, flex = fn(v)
            if stress <= stressLimit and flex <= 0.15:
                if v != start:
                    require(auto, "Increase " + key + " to meet stress and displacement limits")
                    changes.append(dict(reason=key, before=start, after=v))
                return dict(mm=v, stressMPa=round(stress, 4), deflectionMM=round(flex, 6))
        raise ValueError("No feasible reinforcement for " + key)

    # Cantilever root strip with conservative tooth thickness at the base circle.
    m = g["module"]
    root = min(1.45 * m, (pi * m - g["backlash"]) / 2)
    h = 2.32 * m

    def beam(f, L, b, h):
        return 6 * f * L / b / h**2, 4 * f * L**3 / E / b / h**3

    def shaft(f, L, d, T=0):
        bend = 32 * f * L / (pi * d**3)
        shear = 16 * T / (pi * d**3)
        return math.hypot(bend, sqrt(3) * shear), 64 * f * L**3 / (3 * E * pi * d**4)

    face = choose("Tooth face width", 6, 15, 1, lambda b: beam(normal, h, b, root))
    pin = choose("Planet pin diameter", 4, 10, 1, lambda d: shaft(2 * normal, face["mm"] / 2 + 0.5, d))
    support = force + torque / (g["outer"] + 6) + torque / (eff * 42)
    post = choose("Spindle diameter", 8, 13, 1, lambda d: shaft(support, 32, d, torque / eff))
    load = torque * (reduction - 1) / (eff * reduction * (g["outer"] - 4.8))
    housing = choose("Base thickness", 4, 10, 1, lambda b: beam(support, g["outer"] / 2, 26, b))
    guide = shaft(load, 28 + face["mm"], 12)
    seat = force / (post["mm"] * 16)
    dog = load * (reduction if q["direct"] else 1)
    dogShear = dog / (pi * 1.95**2)
    require(dogShear * sqrt(3) < stressLimit, "Selector shear limit exceeded")
    require(max(guide[0], seat) < stressLimit and guide[1] < 0.2, "Housing or bearing limit exceeded")
    return dict(
        pullN=force,
        drumTorqueNmm=torque,
        lowInputNmm=round(torque / reduction / eff, 4),
        directInputNmm=round(torque / eff, 4) if q["direct"] else None,
        efficiency=eff,
        meshN=round(ft, 4),
        lowMeshN=round(lowForce, 4),
        directMeshN=round(ft, 4) if q["direct"] else None,
        normalN=round(normal, 4),
        face=face,
        pin=pin,
        spindle=post,
        base=housing,
        dogShearMPa=round(dogShear, 4),
        bearingMPa=round(seat, 5),
        bearingCompressionMM=round(seat * 4 / E, 7),
        guideMPa=round(guide[0], 4),
        guideDeflectionMM=round(guide[1], 5),
        rootThicknessMM=root,
        limitMPa=round(stressLimit, 3),
    )
