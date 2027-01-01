"""Planar mechanisms built from paired CAD profiles and swept-height sections."""

from math import tau
from itertools import combinations
import cadquery as cq
import shapely as sh
from shapely.geometry import Point, Polygon
from shapely.affinity import translate
from gears import polar, rot
from mechanics import require


def disk(r, x=0, y=0):
    return Point(x, y).buffer(r, quad_segs=48), cq.Wire.makeCircle(r, (x, y, 0), (0, 0, 1))


def poly(points):
    return Polygon(points), cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in points], close=True)


def rect(x, y, w, h):
    return poly([(x + u * w / 2, y + v * h / 2) for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]])


def ngon(n, r, angle=0, x=0, y=0):
    return poly([(x + u, y + v) for u, v in (polar(r, angle + i * tau / n) for i in range(n))])


def shift(p, turn=0, x=0, y=0):
    return translate(rot(p, turn), x, y)


def place(g, t):
    if not t:
        return g
    if callable(t):
        return t(g)
    a, x, y = t
    return shift(g, a, x, y)


def move(deg=0, x=0, y=0):
    return dict(axis=[0, 0, 1], pivot=[x, y, 0], degrees=deg, slide=[0, 0, 0])


class Stack:
    def __init__(self):
        self.layers = {}
        self.parts = {}
        self.colors = {}
        self.joints = []
        self.up = {}

    def part(self, name, colour, up="+Z"):
        self.name = name
        self.layers[name] = []
        self.colors[name] = colour
        self.up[name] = up

    def add(self, z, h, profile, *holes):
        footprint, wire = profile
        if holes:
            footprint = footprint.difference(sh.union_all([g for g, _ in holes]))
        require(footprint.is_valid and not footprint.is_empty, self.name + " has an invalid section")
        self.layers[self.name].append((z, z + h, footprint))
        o = cq.Solid.extrudeLinear(wire, [w for _, w in holes], (0, 0, h)).translate((0, 0, z))
        if self.name in self.parts:
            o = self.parts[self.name].fuse(o).clean()
        require(len(o.Solids()) == 1, "Disconnected " + self.name)
        self.parts[self.name] = o.Solids()[0]

    def pair(self, a, b, kind):
        self.joints.append(dict(parts=[a, b], kind=kind))

    def check(self, poses):
        # Insertion from above. Each incoming section must clear all material
        # higher than its seat. Reversing this path proves extraction, unloaded.
        pairs = []
        active = []
        for a, b in combinations(self.layers, 2):
            pairs.append(dict(pair=[a, b], method="section sweep"))
            for za, ea, pa in self.layers[a]:
                for zb, eb, pb in self.layers[b]:
                    if ea <= zb + 1e-6:
                        continue
                    require(
                        pa.intersection(pb).area < 1.0e-6, "Blocked insertion: " + b + " against " + a
                    )
                    if eb > za + 1e-6:
                        active.append((a, b, pa, pb))
        count = 0
        for pose in poses:
            cache = {}

            def at(k, p):
                nonlocal cache
                if k not in pose:
                    return p
                idx = id(p)
                if idx not in cache:
                    cache[idx] = place(p, pose[k])
                return cache[idx]

            for a, b, u, v in active:
                if a not in pose and b not in pose:
                    continue
                if pose.get(a) == pose.get(b):
                    continue
                A, B = at(a, u), at(b, v)
                if sh.intersects(A, B):
                    require(sh.intersection(A, B).area < 1.0e-5, "Collision: " + a + " / " + b)
                count += 1
        return pairs, count


def result(stack, poses, sequence, motions, driver, extra):
    pairs, count = stack.check(poses)
    return stack.parts, dict(
        pairs=pairs,
        mates=[],
        joints=stack.joints,
        colors=stack.colors,
        insertion=list(stack.parts),
        removal=list(stack.parts)[::-1],
        collisionTests=count,
        sequence=sequence,
        motions=motions,
        driver=driver,
        orient=stack.up,
        **extra,
    )
