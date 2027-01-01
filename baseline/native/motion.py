"""Measured planar constraints, hierarchical motion and sampled mesh collision checks."""

import fcl
import numpy as np
import math
from itertools import product, combinations
import re


def require(ok, message):
    if not ok:
        raise ValueError(message)


I = np.eye(4)


def shift(v):
    h = I.copy()
    h[:3, 3] = v
    return h


def turn(p, deg, axis=(0, 0, 1)):
    n = np.array(axis, dtype=float)
    n /= np.linalg.norm(n)
    t = math.radians(deg)
    c = math.cos(t)
    x, y, z = n
    h = I.copy()
    h[:3, :3] = (
        np.eye(3) * c
        + (1 - c) * np.outer(n, n)
        + math.sin(t) * np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    )
    return shift(p) @ h @ shift(-np.array(p))


class Sweep:
    def __init__(self, tri):
        self.nodes = {}
        self.count = 0
        for k, t in tri.items():
            node = fcl.BVHModel()
            t = t.reshape((-1, 3))
            node.beginModel(len(t) // 3, len(t))
            node.addSubModel(t, np.arange(len(t)).reshape(-1, 3))
            node.endModel()
            self.nodes[k] = fcl.CollisionObject(node)

    def hits(self, pose, groups=None, only=None):
        for k, t in self.nodes.items():
            M = pose.get(k, I)
            t.setTransform(fcl.Transform(M[:3, :3].copy(), M[:3, 3].copy()))
        for a, b in only if only is not None else combinations(self.nodes, 2):
            if groups and groups.get(a) == groups.get(b):
                continue
            if a not in pose and b not in pose:
                continue
            self.count += 1
            if fcl.collide(
                self.nodes[a], self.nodes[b], fcl.CollisionRequest(), fcl.CollisionResult()
            ):
                return a, b

    def insert(self, k, obstacles, axis, sign, extent):
        v = np.zeros(3)
        v[axis] = -sign
        for d in np.arange(0.05, extent + 0.25, 0.25):
            pair = self.hits({k: shift(v * d)}, only=[(k, o) for o in obstacles])
            if pair:
                return False
        return True


def validate(c, names):
    require(
        isinstance(c, dict)
        and set(c) <= {"controls", "colors", "up"}
        and isinstance(c.get("controls"), list)
        and 1 <= len(c["controls"]) <= 5,
        "Supply one to five controls",
    )
    for key, pattern in (("up", "[+-][XYZ]"), ("colors", "#[a-fA-F0-9]{6}")):
        require(
            isinstance(c.get(key, {}), dict)
            and all(
                k in names and isinstance(v, str) and re.fullmatch(pattern, v)
                for k, v in c.get(key, {}).items()
            ),
            "Invalid " + key,
        )
    for s in c["controls"]:
        typ = s.get("type")
        parts = s.get("parts", [])
        require(
            typ in ("fourbar", "hinge", "slide")
            and set(s) <= {"label", "type", "parts", "axis", "range", "required", "margin"}
            and isinstance(s.get("label"), str)
            and 0 < len(s["label"]) <= 48,
            "Invalid motion control",
        )
        require(
            isinstance(parts, list)
            and len(parts) == len(set(parts)) == (4 if typ == "fourbar" else 2)
            and set(parts) <= names,
            "Invalid motion members",
        )
        lo, hi = s["range"]
        a, b = s.get("required", [lo, hi])
        m = s.get("margin", 0)
        require(
            all(
                type(x) in (float, int) and math.isfinite(x) and x * 2 == int(x * 2)
                for x in (lo, hi, a, b, m)
            )
            and -360 <= lo <= a <= 0 <= b <= hi <= 360
            and a < b
            and 0 <= m <= 360,
            "Expected nested half-unit ranges through zero and a positive stroke",
        )
        if typ == "slide":
            v = np.asarray(s.get("axis"), float)
            require(v.shape == (3,) and 1e-8 < np.linalg.norm(v) < 1e8, "Invalid slide axis")
        else:
            require("axis" not in s, "Rotation axes are measured")


def pivot(r, a, b):
    pts = [m for m in r["mates"] if m["kind"] == "coaxial" and set(m["parts"]) == {a, b}]
    msg = "Need a unique measured axis for " + a + " / " + b
    require(pts, msg)
    n = np.array(pts[0]["axis"], float)
    n /= np.linalg.norm(n)
    n *= np.sign(n[np.argmax(abs(n))])
    p = np.array(pts[0]["pivot"], float)
    for m in pts:
        require(
            np.linalg.norm(np.cross(n, m["axis"])) < 1e-5
            and np.linalg.norm(np.cross(n, m["pivot"] - p)) < 0.01,
            msg,
        )
    return p, n


def angle(x, y, n):
    return math.degrees(math.atan2(n @ np.cross(x, y), x @ y))


class Limit(ValueError):
    pass


def linkage(r, parts, control):
    """Intersect measured circles on the assembled branch, in the common normal plane."""
    g, i, l, o = parts
    axes = [pivot(r, x, y) for x, y in ((g, i), (i, l), (o, l), (g, o))]
    n = axes[0][1]
    require(
        all(np.linalg.norm(np.cross(ax, n)) < 1e-5 for _, ax in axes), "Nonparallel linkage axes"
    )
    a, b, e, d = [p - n * (p @ n) for p, _ in axes]
    radius = np.linalg.norm(e - b)
    follower = np.linalg.norm(e - d)
    branch = n @ np.cross(d - b, e - b)
    require(
        min(radius, follower, np.linalg.norm(b - a), np.linalg.norm(d - a), abs(branch)) > 1e-6,
        "Degenerate linkage or toggle at home",
    )
    control.update(axis=n.tolist(), pivots=[p.tolist() for p in (a, b, d)])

    def solve(value):
        h = turn(a, value, n)
        u = (h @ np.r_[b, 1])[:3]
        dist = np.linalg.norm(d - u)
        if not abs(radius - follower) + 1e-8 < dist < radius + follower - 1e-8:
            raise Limit("Unreachable or singular linkage")
        direction = (d - u) / dist
        length = (radius**2 - follower**2 + dist**2) / (2 * dist)
        v = (
            u
            + length * direction
            + np.sign(branch) * np.cross(n, direction) * math.sqrt(max(0, radius**2 - length**2))
        )
        out = angle(e - d, v - d, n)
        link = angle(e - b, v - u, n)
        mats = [h, shift(u - b) @ turn(b, link, n), turn(d, out, n)]
        error = max(np.linalg.norm((m @ np.r_[e, 1])[:3] - v) for m in mats[1:])
        require(error < 1e-5, "Closure residual exceeds tolerance")
        return mats, [float(link), float(out), *(u - b).tolist()], float(error)

    return solve


def graph(r, c):
    controls = []
    parents = {}
    solvers = {}

    def bind(k, p):
        require(k not in parents, "Multiple motion parents for " + k)
        parents[k] = p

    for i, s in enumerate(c["controls"]):
        ctrl = dict(s)
        controls.append(ctrl)
        parts = s["parts"]
        base = parts[0]
        for k in parts[1:]:
            bind(k, base)
        if s["type"] == "fourbar":
            solvers[i] = linkage(r, parts, ctrl)
        elif s["type"] == "hinge":
            p, n = pivot(r, *parts)
            ctrl.update(axis=n.tolist(), pivot=p.tolist())
        else:
            v = np.array(s["axis"], float)
            ctrl["axis"] = (v / np.linalg.norm(v)).tolist()
    for i, t in enumerate(r.get("connections", [])):
        base, m = t["parts"]
        if t["travel"]:
            site = r["spec"]["connections"]["sites"][i]
            axis = site["axis"]
            vec = (
                np.eye(3)["XYZ".index(axis[1])]
                * (1 if axis[0] == "+" else -1)
                * np.sign(t["travel"])
            )
            controls.append(
                dict(
                    type="spin",
                    parts=[base, m],
                    label=m,
                    axis=vec.tolist(),
                    pivot=site["origin"],
                    range=[0, abs(t["travel"])],
                )
            )
        if not t["travel"] and m in parents:
            require(
                parents[m] == base
                and any(not z["travel"] and z["parts"] == t["parts"] for z in r["connections"][:i]),
                "Conflicting rigid link",
            )
        else:
            bind(m, base)
        for key, owner in (("pin", base), ("key", base), ("hub", m)):
            if t.get(key) and t[key] != owner:
                bind(t[key], owner)
    order = []

    def visit(k, path):
        if k not in parents or k in order:
            return
        require(k not in path, "Cyclic motion parents")
        visit(parents[k], path + [k])
        order.append(k)

    for k in parents:
        visit(k, [])
    return controls, solvers, parents, order


def evaluate(tri, r, c):
    check = Sweep(tri)
    controls, solvers, parents, order = graph(r, c)
    results = dict(
        insertionPairSamples=r["insertionChecks"],
        maxLoopError=0.0,
        samples=0,
        limits={},
        controls=controls,
        parents=parents,
        order=order,
    )
    from functools import lru_cache

    @lru_cache(maxsize=6000)
    def local(i, v):
        s = controls[i]
        if i in solvers:
            mats, row, error = solvers[i](v)
            results["maxLoopError"] = max(results["maxLoopError"], error)
            return mats, row
        if s["type"] == "slide":
            return [shift(np.array(s["axis"]) * v)], None
        return [turn(s["pivot"], v, s["axis"])], None

    def trial(values):
        relative = {}
        for i, v in values.items():
            if v:
                mats, _ = local(i, float(v))
                relative.update(zip(controls[i]["parts"][1:], mats))
        pose = {}
        groups = {}
        for k in order:
            p = parents[k]
            if k in relative or p in pose:
                pose[k] = pose.get(p, I) @ relative.get(k, I)
                groups[k] = k if k in relative else groups[p]
        results["samples"] += 1
        return check.hits(pose, groups)

    axes = []
    spins = []
    levels = []
    for i, s in enumerate(controls):
        if s["type"] == "spin":
            spins.append(i)
            continue
        axes.append(i)
        bounds = []
        for j, sign in enumerate((-1, 1)):
            end = s["range"][j]
            minimum = abs(s.get("required", s["range"])[j])
            for v in np.arange(0.5, abs(end) + 0.25, 0.5):
                try:
                    pair = trial({i: v * sign})
                except Limit as exc:
                    pair = (str(exc),)
                if pair:
                    results["limits"][str(i) + ("-" if j == 0 else "+")] = [
                        float(v * sign),
                        list(pair),
                    ]
                    end = sign * max(0, float(v) - max(0.5, s.get("margin", 0)))
                    require(
                        abs(end) >= minimum,
                        f"{s['label']} blocked at {v * sign} by {pair}, required {minimum} with stop margin",
                    )
                    break
            bounds.append(end)
        s["usable"] = bounds
        lo, hi = bounds
        if i in solvers:
            s["frames"] = [local(i, float(v))[1] for v in np.arange(lo, hi + 0.25, 0.5)]
        # Sample additional intermediate slide positions near extraction and seating.
        choices = {lo, hi, 0, round(lo + hi) / 2}
        if s["type"] == "slide":
            choices.update(round(float(d) * 2) / 2 for d in np.linspace(lo, hi, 7))
        levels.append(sorted(choices))
    require(
        math.prod(map(len, levels)) <= 4096, "Too many combined states. Reduce the control count"
    )

    def verify(values):
        pair = trial(values)
        require(not pair, f"Combined motion blocked by {pair} at {values}")

    def interpolate(i, t):
        a, b = controls[i]["usable"]
        return round(2 * (a + t * (b - a))) / 2

    primary = next(iter(solvers), 0)
    lo, hi = controls[primary]["usable"]
    n = 0
    for a in np.linspace(lo, hi, min(121, math.ceil(hi - lo) + 1)):
        for j in range(24):
            values = {i: interpolate(i, j / 23) for i in axes}
            values[primary] = round(a * 2) / 2
            values.update(
                {
                    i: controls[i]["range"][1] * ((j * (1 + k % 3)) % 24) / 24
                    for k, i in enumerate(spins)
                }
            )
            verify(values)
            n += 1
    independent = 0
    for i in spins:
        for a in levels[primary]:
            stop = controls[i]["range"][1]
            for deg in np.linspace(0, stop, min(144, math.ceil(stop / 5)) + 1)[1:]:
                verify({primary: a, i: float(deg)})
                independent += 1
    extremes = 0
    for state in product(*levels):
        verify(dict(enumerate(state)))
        extremes += 1
    results.update(
        pairSamples=check.count,
        coupledPoses=n,
        independentRoll=independent,
        assemblyExtremes=extremes,
    )
    return results
