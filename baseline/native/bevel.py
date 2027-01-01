"""Straight teeth on intersecting axes. All profiles scale from one pitch apex."""

import math
import numpy as np
from mechanics import require


def cone_wire(count, mate, height, phase, module, clearance):
    import cadquery as cq

    pitch = math.atan2(count, mate)
    base = math.asin(math.sin(pitch) * math.cos(math.radians(20)))
    length = math.hypot(count, mate) * module / 2
    root = pitch - math.atan(1.34 * module / length)
    tip = pitch + math.atan(0.96 * module / length)

    def polar(s):
        return math.acos(math.cos(base) * math.cos(s))

    def roll(angle):
        return math.acos(min(1.0, math.cos(angle) / math.cos(base)))

    def involute(s):
        return s / math.sin(base) - math.atan2(math.sin(s), math.sin(base) * math.cos(s))

    mid = math.pi / (2 * count) - clearance / (2 * module * count) + involute(roll(pitch))
    s0, s1 = roll(root), roll(tip)

    def point(b, a):
        r = height * math.tan(b)
        return cq.Vector(r * math.cos(a), r * math.sin(a), height)

    edges = []
    for i in range(count):
        a = phase + i * math.tau / count

        def flank(sign):
            return [
                point(polar(s), a + sign * (mid - involute(s))) for s in np.linspace(s0, s1, 11)
            ]

        left, right = flank(-1), flank(1)
        w = mid - involute(s0)
        first, last = point(root, a - w), point(root, a + w)
        if root < base:
            edges.append(cq.Edge.makeLine(first, left[0]))
        edges.append(cq.Edge.makeSpline(left))
        edges.append(cq.Edge.makeThreePointArc(left[-1], point(tip, a), right[-1]))
        edges.append(cq.Edge.makeSpline(right[::-1]))
        if root < base:
            edges.append(cq.Edge.makeLine(right[0], last))
        edges.append(
            cq.Edge.makeThreePointArc(
                last, point(root, a + math.pi / count), point(root, a + math.tau / count - w)
            )
        )
    return cq.Wire.assembleEdges(edges)


def wheels(counts, axis, module=1.8):
    """The input faces local +X toward the vertical shaft's positive direction."""
    import cadquery as cq

    z = np.array([0.0, 0.0, 1.0])
    v = np.array(axis, float)
    U = np.column_stack([z, np.cross(v, z), v])
    angles = [0, math.atan2(v[1], v[0]) + math.pi / counts[1]]
    pair = []
    for n, m, phase in zip(counts, counts[::-1], angles):
        h = m * module / 2
        profiles = [cone_wire(n, m, h * scale, phase, module, 0.38) for scale in (0.70, 1.0)]
        gear = cq.Solid.makeLoft(profiles, ruled=True)
        require(gear.isValid() and gear.Volume() > 0, "Invalid tapered tooth")
        pair.append(gear)
    pair[0] = pair[0].moved(cq.Plane(origin=(0, 0, 0), xDir=tuple(z), normal=tuple(v)).location)
    return pair, U


def check(pair, counts, axis, module=1.8):
    from motion import Sweep, turn
    from manufacture import mesh_of

    sweep = Sweep({str(i): mesh_of(g) for i, g in enumerate(pair)})
    p = np.zeros(3)
    for a in np.linspace(0, 360 / counts[0], 25):
        pose = {"0": turn(p, a, axis), "1": turn(p, -a * counts[0] / counts[1])}
        require(not sweep.hits(pose), f"Bevel interference at {a} degrees")
        for side in (-1, 1):
            pose["0"] = turn(p, a + side * math.degrees(0.75 / (module * counts[0] / 2)), axis)
            require(sweep.hits(pose), f"Missing bevel engagement at {a}")
    return sweep.count
