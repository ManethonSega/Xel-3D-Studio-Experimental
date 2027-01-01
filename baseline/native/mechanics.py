"""Xel mechanical joints, contact detection and insertion checks. Units are mm."""

import functools
import itertools
import numpy as np
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface


def require(cond, reason):
    if not cond:
        raise ValueError(reason)


def xyz(v):
    return np.array([v.X(), v.Y(), v.Z()])


def limits(s):
    # Bounds from the B-rep, cached for broad-phase testing by the caller.
    b = s.BoundingBox()
    return np.array([[b.xmin, b.ymin, b.zmin], [b.xmax, b.ymax, b.zmax]])




@functools.lru_cache(maxsize=256)
def surfaces(s):
    planes, cylinders = [], []
    for i, face in enumerate(s.Faces()):
        typ = face.geomType()
        if typ == "PLANE" and face.Area() > 5:
            planes.append((i, np.array(face.normalAt().toTuple()), limits(face), face))
        if typ == "CYLINDER":
            cylinder = BRepAdaptor_Surface(face.wrapped).Cylinder()
            axis = xyz(cylinder.Axis().Direction())
            origin = xyz(cylinder.Location())
            pt = face.positionAt(0.5, 0.5)
            norm = face.normalAt(pt)
            inner = np.dot(np.array(pt.toTuple()) - origin, norm.toTuple()) < 0
            cylinders.append((i, axis, origin, cylinder.Radius(), inner, limits(face), face))
    return planes, cylinders


def match(a, b, sa, sb, clearance=1.0, oblique=False):
    """Find opposed, overlapping planar patches and nested coaxial cylindrical faces."""
    results = []
    for i, n, box, f in sa[0]:
        k = int(np.argmax(abs(n)))
        if abs(n[k]) < 0.999999:
            continue
        for j, m, other, g in sb[0]:
            if n @ m > -0.999999:
                continue
            gap = float((other[0, k] - box[0, k]) * n[k])
            if not -0.0001 <= gap <= clearance:
                continue
            lengths = np.delete(np.minimum(box[1], other[1]) - np.maximum(box[0], other[0]), k)
            if min(lengths) < 0.1:
                continue
            area = f.translate(tuple(n * gap)).intersect(g).Area()
            if area > 0.1:
                results.append(
                    dict(
                        parts=[a, b],
                        faces=[i, j],
                        kind="plane",
                        axis=n.tolist(),
                        gap=round(gap, 5),
                        area=round(area, 3),
                    )
                )
    for i, n, o, r, inside, box, f in sa[1]:
        k = int(np.argmax(abs(n)))
        if not oblique and abs(n[k]) < 0.999999:
            continue
        for j, m, p, t, inner, other, g in sb[1]:
            if (
                inner == inside
                or abs(n @ m) < 0.999999
                or np.linalg.norm(np.cross(n, p - o)) > 0.001
            ):
                continue
            if oblique:
                # Project the two circular rims onto a common axis. An XYZ
                # bounding box overstates overlap on a diagonal journal.
                u = [np.dot(v.toTuple(), n) for v in f.Vertices()]
                v = [np.dot(pt.toTuple(), n) for pt in g.Vertices()]
                overlap = min(max(u), max(v)) - max(min(u), min(v))
            else:
                overlap = min(box[1, k], other[1, k]) - max(box[0, k], other[0, k])
            gap = (r - t) if inside else (t - r)
            if overlap > 0.01 and -0.0001 <= gap <= clearance:
                results.append(
                    dict(
                        parts=[a, b],
                        faces=[i, j],
                        kind="coaxial",
                        axis=n.tolist(),
                        pivot=o.tolist(),
                        gap=round(gap, 5),
                        engagement=round(float(overlap), 4),
                        shaft=b if inside else a,
                    )
                )
    return results


def features(solids, clearance=1.0, oblique=False):
    result = []
    info = {k: surfaces(s) for k, s in solids.items()}
    for a, b in itertools.combinations(solids, 2):
        result.extend(match(a, b, info[a], info[b], clearance, oblique))
    return result


def overlap(a, b):
    return max(0.0, a.intersect(b).Volume())


def box_hit(u, v, margin=0):
    return bool(np.all(np.minimum(u[1], v[1]) - np.maximum(u[0], v[0]) > 1e-5 - margin))


def move(axis, pivot, angle, slide=(0, 0, 0)):
    return dict(axis=list(axis), pivot=list(pivot), degrees=angle, slide=list(slide))


def center_shaft(parts, component, tolerance, trace):
    """Correct small lateral offsets only when a pin has one unambiguous bore."""
    name = component["name"]
    obj = parts[name]
    matches = []
    for _, n, p, r, inner, bb, _ in surfaces(obj)[1]:
        k = int(np.argmax(abs(n)))
        if inner or abs(n[k]) < 0.99999:
            continue
        for other, shape in parts.items():
            if name == other:
                continue
            for _, axis, o, radius, inside, bounds, _ in surfaces(shape)[1]:
                if not inside or abs(n @ axis) < 0.999999 or not 2 * tolerance <= radius - r <= 1:
                    continue
                if min(bb[1, k], bounds[1, k]) - max(bb[0, k], bounds[0, k]) < 0.01:
                    continue
                shift = (o - p) - np.dot(o - p, n) * n
                if np.linalg.norm(shift) <= 2:
                    matches.append(shift)
    if not matches or any(np.linalg.norm(x - matches[0]) > 0.001 for x in matches):
        return
    delta = matches[0]
    if np.linalg.norm(delta) < 0.001:
        return
    before = component.get("offset", [0, 0, 0])
    after = (np.array(before) + delta).round(7).tolist()
    component["offset"] = after
    trace.append(
        dict(
            field=name,
            before=before,
            after=after,
            reason="Center shaft on the unique bore",
            measurement=float(np.linalg.norm(delta)),
        )
    )
    parts[name] = obj.translate(tuple(delta))


def custom(components, sequence, tolerance, auto, coupled=False, decorate=None):
    parts = {}
    directions = {}
    for i, c in enumerate(components):
        src = cq.importers.importStep(f"input{i}.step").solids().vals()
        require(len(src) == 1 and src[0].isValid(), "Each instance needs one checked solid")
        name = c["name"]
        obj = src[0]
        if "rotation" in c:
            x, y, z, d = c["rotation"]
            require(x * x + y * y + z * z > 1e-9, "Use a nonzero rotation axis")
            obj = obj.rotate((0, 0, 0), (x, y, z), d)
        parts[name] = obj.translate(tuple(c.get("offset", [0, 0, 0])))
        directions[name] = c.get("insert")
    if decorate:
        decorate(parts)
    require(set(sequence) == set(parts) and len(sequence) == len(parts), "List each instance once")
    trace = []
    if auto:
        for component in components:
            if component["name"] != sequence[0]:
                center_shaft(parts, component, tolerance, trace)
    boxes = {k: limits(s) for k, s in parts.items()}
    links = features(parts)
    checks = []
    for a, b in itertools.combinations(parts, 2):
        vol = overlap(parts[a], parts[b]) if box_hit(boxes[a], boxes[b]) else 0
        checks.append(dict(pair=[a, b], overlap=round(vol, 6)))
        require(vol < 0.0001, f"{a} overlaps {b} by {vol:.4g} mm³")
    sweep = None
    if coupled:
        from motion import Sweep
        from manufacture import mesh_of

        sweep = Sweep({k: mesh_of(b) for k, b in parts.items()})
    # Conservative straight insertion. Sweep the entire moving box when possible.
    # Use a circumscribing cylinder if the box is blocked.
    steps = []
    for i, k in enumerate(sequence):
        if not i:
            steps.append(f"Place {k} first")
            continue
        found = False
        for direction in [directions[k]] if directions[k] else ["-Z", "+Z", "+X", "-X", "+Y", "-Y"]:
            axis = "XYZ".index(direction[1])
            sign = 1 if direction[0] == "+" else -1
            near = boxes[k][0 if sign < 0 else 1, axis]
            extent = (
                max(
                    0.0,
                    max(sign * (near - boxes[h][0 if sign > 0 else 1, axis]) for h in sequence[:i]),
                )
                + 2
            )
            start = boxes[k].copy()
            start[:, axis] -= extent * sign
            swept = np.stack([np.minimum(start[0], boxes[k][0]), np.maximum(start[1], boxes[k][1])])
            obstacles = [h for h in sequence[:i] if box_hit(swept, boxes[h])]
            if obstacles:
                tool = cq.Solid.makeBox(*map(float, swept[1] - swept[0]), tuple(swept[0]))
                if any(overlap(tool, parts[h]) > 0.0001 for h in obstacles):
                    # Round solid pins can be inserted through a smaller bore than the box diagonal.
                    size = boxes[k][1] - boxes[k][0]
                    radial = np.delete(size, axis)
                    center = swept.mean(axis=0)
                    center[axis] = swept[0, axis]
                    vec = np.eye(3)[axis]
                    radius = max(radial) / 2
                    cylinder = cq.Solid.makeCylinder(
                        radius, float(swept[1, axis] - swept[0, axis]), tuple(center), tuple(vec)
                    )
                    if parts[k].cut(cylinder).Volume() > 0.0001 or any(
                        overlap(cylinder, parts[h]) > 0.0001 for h in obstacles
                    ):
                        if not sweep or not sweep.insert(k, obstacles, axis, sign, extent):
                            continue
            steps.append(f"Insert {k} along {direction}")
            found = True
            break
        require(found, f"Could not certify straight insertion for {k}. Change order or orientation")
    joints = []
    motions = {}
    for joint in links:
        if joint["kind"] != "coaxial":
            continue
        require(joint["gap"] >= 2 * tolerance, "Coaxial fit consumes the tolerance allowance")
        shaft = joint["shaft"]
        axis = np.array(joint["axis"])
        o = np.array(joint["pivot"])
        body = parts[shaft]
        # Continuous rotation is certified only for a shaft contained in a clear cylinder.
        k = int(np.argmax(abs(axis)))
        bb = boxes[shaft]
        radius = float(max(np.max(abs(np.delete(bb - o, k, axis=1)), axis=0)))
        start = o.copy()
        start[k] = bb[0, k]
        env = cq.Solid.makeCylinder(
            radius, float(bb[1, k] - bb[0, k]), tuple(start), tuple(np.eye(3)[k])
        )
        free = body.cut(env).Volume() < 0.0001 and all(
            overlap(env, v) < 0.0001 for n, v in parts.items() if n != shaft
        )
        joints.append(
            dict(
                kind="revolute" if free else "coaxial candidate",
                parts=joint["parts"],
                clearance=joint["gap"],
            )
        )
        if free and not motions:
            motions[shaft] = move(axis, o, 360)
    for p in links:
        if p["kind"] == "plane" and p["gap"] < 0.0001:
            joints.append(dict(kind="seat", parts=p["parts"], area=p["area"]))
    return parts, dict(
        insertionChecks=sweep.count if sweep else 0,
        corrections=trace,
        mates=links,
        joints=joints,
        sequence=steps,
        pairs=checks,
        motions=motions,
        driver=dict(label="Rotation", span=360, unit="°", seconds=5, loop=True) if motions else {},
    )
