"""Bounded surface tools. Keep editable section data and analytic B-rep operations."""

import math
import numpy as np
import cadquery as cq
from scipy.interpolate import CubicSpline
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.GeomAbs import GeomAbs_C1, GeomAbs_C2
from mechanics import require


def single(shape):
    solids = shape.Solids()
    require(
        len(solids) == 1 and solids[0].isValid() and solids[0].Volume() > 0,
        "Disconnected or invalid skin. Revise controls",
    )
    return solids[0]


def unit(x):
    n = np.linalg.norm(x)
    require(n > 1e-7, "Degenerate spine or profile")
    return x / n


def subdivide(points, axis, periodic):
    # Cubic tensor-product subdivision on a regular open cylinder, fixed end rings.
    a = np.moveaxis(points, axis, 0)
    neighbors = np.roll(a, -1, axis=0)
    even = (np.roll(a, 1, axis=0) + 6 * a + neighbors) / 8
    if not periodic:
        even[[0, -1]] = a[[0, -1]]
    out = np.stack((even, (a + neighbors) / 2), axis=1).reshape((-1,) + a.shape[1:])
    return np.moveaxis(out if periodic else out[:-1], 0, axis)


def sections(rows, curve):
    if curve == "stations":
        return rows
    t = np.linspace(0, 1, len(rows))
    u = np.linspace(0, 1, 2 * len(rows) - 1)
    if curve == "bspline":
        from scipy.interpolate import BSpline

        require(len(rows) >= 4, "Cubic B-splines need at least four controls")
        knots = np.r_[np.zeros(3), np.linspace(0, 1, len(rows) - 2), np.ones(3)]
        return BSpline(knots, rows, 3)(u)
    if curve == "cubic":
        return CubicSpline(t, rows, bc_type="natural")(u)
    require(
        curve in ("bezier", "bezierC2") and (len(rows) - 1) % 3 == 0,
        "Bezier chains need 3n+1 controls",
    )
    result = []
    for i in range(0, len(rows) - 1, 3):
        a, b, c, d = rows[i : i + 4]
        if i:
            require(
                np.allclose(b - a, a - rows[i - 1], atol=1e-6),
                "Match incoming and outgoing Bezier tangents",
            )
            if curve == "bezierC2":
                require(
                    np.allclose(
                        c - 2 * b + a,
                        a - 2 * rows[i - 1] + rows[i - 2],
                        rtol=0,
                        atol=1e-6,
                    ),
                    "Match second derivatives at the Bezier join",
                )
        for v in np.arange(6) / 6:
            result.append(
                a * (1 - v) ** 3
                + 3 * b * v * (1 - v) ** 2
                + 3 * c * v * v * (1 - v)
                + d * v**3
            )
    return np.array(result + [rows[-1]])


def skin(op, p):
    from artwork import scalar

    def values(seq):
        return np.array([[scalar(x, p) for x in row] for row in seq], float)

    raw = op["sections"]
    require(
        2 <= len(raw) <= 13 and all(len(r) == 6 for r in raw),
        "Supply 2 to 13 centre, radii, twist stations",
    )
    controls = values(raw)
    require(np.max(abs(controls)) <= 2000, "Control exceeds 2000")
    curve = op.get("curve", "stations")
    rows = sections(controls, curve)
    require(rows[:, 3:5].min() >= 0.12, "Radius pinches closed")
    walls = op.get("walls")
    if walls is not None:
        require(len(walls) == len(raw), "One radial thickness per station")
        thickness = sections(values([[x] for x in walls]), curve)[:, 0]
        require(
            thickness.min() >= 0.2 and np.all(rows[:, 3:5] > thickness[:, None] + 0.1),
            "Insufficient material for inner contour",
        )
    levels = op.get("subdivide", 0)
    require(
        type(levels) == int and 0 <= levels <= 2, "Use zero to two subdivision passes"
    )
    mode = op.get("frame", "normal")
    require(mode in ("normal", "XY"), "Use normal or XY frame")
    path = rows[:, :3]
    require(
        np.min(np.linalg.norm(np.diff(path, axis=0), axis=1)) > 0.01,
        "Repeated spine point",
    )
    if mode == "XY":
        require(np.min(np.diff(path[:, 2])) > 0.001, "Use rising XY stations")
    relief = op.get("relief", [])
    cage = op.get("cage", [])
    require(
        len(cage) <= 64 and len(relief) <= 8,
        "Use up to 64 cage offsets and 8 relief bands",
    )
    profile = op.get("profile")
    ribs = op.get("ribs", 0)
    depth = scalar(op.get("depth", 0), p)
    require(
        type(ribs) == int and 0 <= ribs <= 16 and 0 <= depth <= 0.2,
        "Relief exceeds profile limits",
    )
    if profile is not None:
        require(4 <= len(profile) <= 48 and not ribs, "Use a cage or rib count")
        points = values(profile)
        require(
            points.shape == (len(profile), 2) and np.max(abs(points)) <= 2,
            "Use normalized cage points",
        )
    else:
        theta = np.linspace(
            0, math.tau, max(72 if relief else 16, ribs * 6), endpoint=False
        )
        points = np.stack((np.cos(theta), np.sin(theta)), axis=1)
        if ribs:
            points *= (1 + depth * np.cos(theta * ribs))[:, None]
    direct = profile is None and not ribs and not levels and not cage and not relief
    # Tensor product Bernstein displacement in the transported local frame.
    # Tangential and radial offsets are shared by both skins.
    t = np.linspace(0, 1, len(path))[:, None]

    def basis(u, i):
        require(
            type(i) == int and 0 <= i <= 3, "Cubic cage indices run from zero to three"
        )
        return math.comb(3, i) * u**i * (1 - u) ** (3 - i)

    offset = np.zeros((len(path), len(points), 2))
    xy = np.clip((points + 1) / 2, 0, 1)
    for i, j, k, dx, dy in cage:
        weight = basis(xy[:, 0], i) * basis(xy[:, 1], j) * basis(t, k)
        shift = np.array([scalar(dx, p), scalar(dy, p)])
        require(max(abs(shift)) <= 100, "Excessive displacement")
        offset += weight[:, :, None] * shift
    heights = np.zeros(offset.shape[:2])
    for band in relief:
        repeat = band["repeat"]
        width = band["width"]
        h = scalar(band["height"], p)
        phase = band.get("phase", 0)
        twist = band.get("turns", 0)
        require(
            type(repeat) == int
            and 1 <= repeat <= len(points) // 6
            and repeat / len(points) <= width <= 0.5
            and abs(h) <= 5
            and abs(twist) * repeat <= (len(rows) - 1) / 3
            and np.isfinite(phase),
            "Undersampled surface pattern",
        )
        uv = np.arange(len(points)) / len(points)
        delta = ((uv - phase - t * twist) * repeat + 0.5) % 1 - 0.5
        heights += h * np.exp(-0.5 * (delta / width) ** 2) * np.sin(math.pi * t) ** 2
    require(
        np.min(rows[:, 3:5]) + heights.min() > 0.1
        and (walls is None or np.min(thickness[:, None] + heights) >= 0.2),
        "Relief breaches inner wall",
    )

    frames = []
    u = np.array(op.get("across", [1, 0, 0]), float)
    require(u.shape == (3,) and np.isfinite(u).all(), "Expected a direction")
    for row, tangent in zip(rows, np.gradient(path, axis=0)):
        w = unit(tangent) if mode == "normal" else np.array([0.0, 0.0, 1.0])
        if not frames and np.linalg.norm(np.cross(w, u)) < 1e-6:
            u = np.eye(3)[np.argmin(abs(w))]
        v = unit(np.cross(w, u))
        u = unit(np.cross(v, w))
        angle = math.radians(row[-1])
        x = u * math.cos(angle) + v * math.sin(angle)
        frames.append(np.array([x, np.cross(w, x)]))
    continuity = op.get("continuity", 2)
    require(continuity in (1, 2), "Choose C1 or C2 interpolation")

    def loft(inner):
        axes = rows[:, 3:5].copy()
        if inner:
            axes -= thickness[:, None]
        wires = []
        if direct:
            for origin, (x, y), (a, b) in zip(path, frames, axes):
                plane = cq.Plane(tuple(origin), tuple(x), tuple(np.cross(x, y)))
                wires.append(cq.Workplane(plane).ellipse(float(a), float(b)).val())
        else:
            local = points[None, :, :] * axes[:, None, :] + offset
            if relief and not inner:
                local += heights[:, :, None] * points
            grid = local @ np.array(frames) + path[:, None, :]
            require(
                len(grid) * len(points) * 4**levels <= 5200, "Reduce cage complexity"
            )
            # Rings stay planar in XY. For transported frames, refine the 2D
            # profile only so both caps stay planar even at sharp bends.
            for _ in range(levels):
                grid = subdivide(grid, 1, True)
                if mode == "XY":
                    grid = subdivide(grid, 0, False)
            for loop in grid:
                wires.append(
                    cq.Wire.assembleEdges(
                        [
                            cq.Edge.makeSpline(
                                [cq.Vector(*pt) for pt in loop], periodic=True
                            )
                        ]
                    )
                )
        builder = BRepOffsetAPI_ThruSections(True, False, 1.0e-5)
        builder.CheckCompatibility(False)
        builder.SetContinuity(GeomAbs_C2 if continuity == 2 else GeomAbs_C1)
        builder.SetMaxDegree(5)
        for wire in wires:
            builder.AddWire(wire.wrapped)
        builder.Build()
        require(builder.IsDone(), "Surface interpolation failed")
        return single(cq.Shape.cast(builder.Shape()))

    outer = loft(False)
    if walls is None:
        return outer
    inner = loft(True)
    hollow = single(outer.cut(inner))
    require(
        abs(outer.Volume() - inner.Volume() - hollow.Volume()) < 0.003 * outer.Volume(),
        "Inner contour crossed the skin",
    )
    return hollow


def grove(op, p):
    # Independent implicit sections allow branching outside one radial chart.
    from atelier import organic

    branches = op["branches"]
    require(2 <= len(branches) <= 5, "Use two to five connected field branches")
    body = None
    for branch in branches:
        field = organic(
            dict(type="field", balls=branch["balls"], blend=branch.get("blend", 2)), p
        )
        if "rotation" in branch:
            x, y, z, angle = branch["rotation"]
            require(
                max(abs(x), abs(y), abs(z), abs(angle)) <= 360, "Invalid branch axis"
            )
            field = field.rotate((0, 0, 0), (x, y, z), angle)
        move = branch.get("offset", [0, 0, 0])
        require(
            len(move) == 3 and max(map(abs, move)) <= 2000, "Invalid branch position"
        )
        field = field.translate(tuple(move))
        body = single(field if body is None else body.fuse(field))
    return body


def silhouette(op, p):
    """Trace a continuous branch of a foreground across user-specified stations.
    Infer width and lateral position only. Keep the physical depth and twist."""
    import artwork, fidelity

    _, image = artwork.reference("reference.png")
    m = fidelity.foreground(image)
    yy, xx = np.where(m)
    m = m[yy.min() : yy.max() + 1, xx.min() : xx.max() + 1]
    width, height = op["size"]
    require(
        1 <= width <= 2000 and 1 <= height <= 2000, "Set physical reference dimensions"
    )
    offset = op.get("origin", [0, 0])
    rows = np.asarray(op["sections"], float)
    require(2 <= len(rows) <= 13 and rows.shape[1] == 6, "Use explicit depth stations")
    for row in rows[op.get("anchor", 1) :]:
        x, y, z, half, beta, angle = row
        v = round((1 - (z - offset[1] - op.get("tilt", 0) * y) / height) * (len(m) - 1))
        require(0 <= v < len(m), "Station beyond drawing")
        edges = np.flatnonzero(
            np.diff(np.r_[False, m[max(0, v - 1) : v + 2].any(axis=0), False])
        ).reshape(-1, 2)
        require(len(edges) > 0, "Empty reference band")
        bands = (edges / m.shape[1] - 0.5) * width + offset[0]
        lo, hi = min(bands, key=lambda pair: abs(pair.mean() - x))
        require((hi - lo) <= op.get("span", width), "Select an unmerged band")
        c = abs(math.cos(math.radians(angle)))
        require(c > 0.2, "Trace needs a visible transverse section")
        row[0] = (lo + hi) / 2
        row[3] = max(0.3, (hi - lo) / 2 / c)
    return skin(dict(op, frame="XY", sections=rows.tolist()), p)


def geometry(op):
    """Compile a dimensioned brief to explicit loft stations, never Python code."""
    import ast, operator, re

    def finite(x):
        require(type(x) in (float, int) and abs(x) <= 1e7, "Invalid equation value")
        return float(x)

    functions = dict(
        sin=lambda v: math.sin(math.radians(v)),
        cos=lambda v: math.cos(math.radians(v)),
        abs=abs,
        sqrt=math.sqrt,
    )
    ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
    }
    values = {}
    params = op["parameters"]
    require(
        isinstance(params, dict) and 1 <= len(params) <= 24,
        "Name 1 to 24 design parameters",
    )
    for key, dim in params.items():
        require(
            re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,20}", key)
            and key not in functions
            and key != "t",
            "Invalid design parameter",
        )
        require(
            dim["unit"] in ("mm", "deg", "ratio")
            and dim["source"] in ("measured", "given", "inferred", "design"),
            "Declare dimension units and source",
        )
        v = finite(dim["value"])
        lo, hi = map(finite, dim["range"])
        require(-2000 <= lo <= v <= hi <= 2000, "Out of bounds: " + key)
        require(
            dim["source"] not in ("given", "measured") or lo == hi,
            "Lock known dimensions",
        )
        values[key] = v

    def expr(node):
        if isinstance(node, ast.Constant):
            return finite(node.value)
        if isinstance(node, ast.Name) and node.id in values:
            return values[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            return expr(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            return finite(ops[type(node.op)](expr(node.left), expr(node.right)))
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in functions
            and len(node.args) == 1
            and not node.keywords
        ):
            return finite(functions[node.func.id](expr(node.args[0])))
        raise ValueError("Unsupported equation or unknown parameter")

    n = op["samples"]
    require(
        type(n) == int and 2 <= n <= 13 and not {"walls", "sections"}.intersection(op),
        "Use 2 to 13 samples and equations only",
    )
    keys = "x y z rx ry twist".split()
    if "wall" in op["law"]:
        keys.append("wall")
    require(
        set(keys) == set(op["law"]), "Define x, y, z, rx, ry, twist and optional wall"
    )
    terms = []
    for field in keys:
        text = str(op["law"][field])
        require(1 <= len(text) <= 160 and text.isascii(), "Use short equations")
        node = ast.parse(text, mode="eval").body
        require(sum(1 for _ in ast.walk(node)) <= 64, "Simplify equation")
        terms.append(node)
    used = {j.id for node in terms for j in ast.walk(node) if isinstance(j, ast.Name)}
    require(set(params) <= used, "Unused dimension")
    result = []
    for i in range(n):
        values["t"] = i / (n - 1)
        result.append([expr(node) for node in terms])
    data = dict(sections=[row[:6] for row in result])
    if len(keys) == 7:
        data["walls"] = [row[6] for row in result]
    return data


def equation(op, p):
    return skin(dict(op, **geometry(op)), p)
