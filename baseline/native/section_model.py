"""Cross-section model. Geometry inference receives only sampled STL triangles."""

from pathlib import Path
import math, json, re, subprocess, sys, os
import numpy as np
import cv2 as cv
from PIL import Image, ImageFont, ImageDraw
from vtkmodules.vtkCommonCore import reference, VTK_UNSIGNED_CHAR
from vtkmodules.vtkCommonDataModel import vtkStaticCellLocator, vtkGenericCell
from vtkmodules.vtkIOGeometry import vtkSTLReader
from vtkmodules.vtkImagingStencil import (
    vtkPolyDataToImageStencil,
    vtkImageStencilToImage,
)
from vtkmodules.util.numpy_support import vtk_to_numpy
from skimage.measure import marching_cubes

cv.setNumThreads(1)


def check(ok, why):
    if not ok:
        raise ValueError(why)


def load(filename):
    r = vtkSTLReader()
    r.SetFileName(str(filename))
    r.Update()
    poly = r.GetOutput()
    check(
        0 < poly.GetNumberOfCells() <= 4000000,
        "Expected a non-empty triangular surface, up to 4M triangles",
    )
    return poly


def triangles(poly):
    pts = vtk_to_numpy(poly.GetPoints().GetData())
    cells = vtk_to_numpy(poly.GetPolys().GetConnectivityArray()).reshape(-1, 3)
    return pts[cells]


def bounds(p):
    return np.array(p.GetBounds(), dtype=float).reshape(3, 2).T


def sections(poly, n):
    lo, hi = bounds(poly)
    check(np.min(hi - lo) > 0 and np.isfinite(hi - lo).all(), "Expected a 3D reference")
    # Sample staggered interior planes, with two empty border cells at each end.
    # Preserve detail along short axes rather than quantising thin features away.
    dims = np.full(3, n, dtype=int)
    step = (hi - lo) / dims
    origin = lo - step * 1.5
    scan = vtkPolyDataToImageStencil()
    scan.SetInputData(poly)
    scan.SetOutputOrigin(*origin)
    scan.SetOutputSpacing(*step)
    scan.SetOutputWholeExtent(0, dims[0] + 3, 0, dims[1] + 3, 0, dims[2] + 3)
    img = vtkImageStencilToImage()
    img.SetInputConnection(scan.GetOutputPort())
    img.SetInsideValue(1)
    img.SetOutsideValue(0)
    img.SetOutputScalarType(VTK_UNSIGNED_CHAR)
    img.Update()
    grid = vtk_to_numpy(img.GetOutput().GetPointData().GetScalars()).reshape(
        tuple(dims[::-1] + 4)
    )
    # Recover editable closed outlines. No reference triangles or part names enter the model.
    layers = []
    for plane in grid:
        cs, _ = cv.findContours(plane, cv.RETR_LIST, cv.CHAIN_APPROX_SIMPLE)
        layers.append(
            [cv.approxPolyDP(c, 0.55, True).reshape(-1, 2).tolist() for c in cs]
        )
    return dict(
        format="xel-sections-1",
        origin=origin.tolist(),
        pitch=step.tolist(),
        size=(dims + 4).tolist(),
        scale=[1.0, 1.0, 1.0],
        twistDegrees=0.0,
        profiles=layers,
    )


def spectrum(plan):
    """Measure circular harmonics without assuming a fold count or a linear twist."""
    from scipy.fft import rfft

    loops = plan["profiles"]
    xy = np.asarray(plan["origin"])[:2]
    dx = np.asarray(plan["pitch"])[:2]
    angles = np.arange(1024) * math.tau / 1024
    rows = []
    for i, layer in enumerate(loops):
        if not layer:
            continue
        contour = max(layer, key=lambda a: abs(cv.contourArea(np.float32(a))))
        if len(contour) < 12:
            continue
        points = np.asarray(contour) * dx + xy
        center = (points.max(0) + points.min(0)) / 2
        if cv.pointPolygonTest(points.astype("f"), tuple(center), False) < 0:
            continue
        points -= center
        phase = np.arctan2(points[:, 1], points[:, 0])
        radius = np.interp(
            angles, phase, np.linalg.norm(points, axis=1), period=math.tau
        )
        co = rfft(radius) / len(angles)
        rows.append((i, co[:97], center))
    report = dict(usable=len(rows), patterns=[])
    if len(rows) < 12:
        return report
    z = np.array([v[0] for v in rows])
    z = (z - z.min()) / np.ptp(z)
    f = np.stack([v[1] for v in rows])
    training = np.arange(len(rows)) % 5 != 2
    valid = ~training
    strength = 2 * np.median(abs(f[training]), axis=0)
    report.update(
        centerline=np.array([q[2] for q in rows])[:: max(1, len(rows) // 16)]
        .round(4)
        .tolist(),
        withheld=int(valid.sum()),
    )
    for k in np.argsort(-strength[2:])[:8] + 2:
        if strength[k] < max(0.35 * max(dx), strength[0] * 0.002):
            break
        phase = -np.unwrap(np.angle(f[:, k])) / k
        amp = abs(f[:, k]) * 2
        # Compare straight, quadratic and cubic phase laws using the same unseen slices.
        options = []
        for degree in (1, 2, 3):
            fn = np.polynomial.Polynomial.fit(
                z[training], phase[training], degree
            ).convert()
            mag = np.polynomial.Polynomial.fit(
                z[training], amp[training], degree
            ).convert()
            predicted = mag(z[valid]) * np.exp(-1j * k * fn(z[valid]))
            err = np.sqrt(np.mean(abs(predicted - 2 * f[valid, k]) ** 2))
            options.append((err + degree * max(dx) * 0.008, err, fn, mag))
        _, err, fn, mag = min(options, key=lambda o: o[0])
        twist = math.degrees(fn(1) - fn(0))
        report["patterns"].append(
            dict(
                count=int(k),
                strengthMM=round(float(strength[k]), 5),
                twistDegrees=round(twist, 4),
                observedDegrees=round(math.degrees(phase[-1] - phase[0]), 4),
                phaseRad=fn.coef.tolist(),
                amplitudeMM=mag.coef.tolist(),
                withheldRMSE=round(float(err), 5),
                stable=bool(err < 0.35 * strength[k] and abs(twist) <= 720),
            )
        )
    stable = [p for p in report["patterns"] if p["stable"]]
    if stable:
        strongest = stable[0]
        family = [
            p
            for p in stable
            if abs(p["twistDegrees"] - strongest["twistDegrees"]) < 3
            and p["strengthMM"] > 0.15 * strongest["strengthMM"]
        ]
        base = math.gcd(*(p["count"] for p in family))
        report.update(
            dominant=strongest["count"],
            fundamental=base,
            twistDegrees=strongest["twistDegrees"],
        )
        for p in family:
            p["multiple"] = p["count"] // base
    return report


def parametric_edit(plan):
    """Optional radial displacement applied to all shells together, in mm."""
    spec = plan.get("harmonics", [])
    check(
        isinstance(spec, list) and len(spec) <= 8, "Supply up to eight radial controls"
    )
    if not spec:
        return None
    for term in spec:
        check(
            type(term["count"]) == int
            and 2 <= term["count"] <= 96
            and abs(term["gain"]) <= 0.4
            and 1 <= len(term["phaseRad"]) <= 4
            and 1 <= len(term["amplitudeMM"]) <= 4
            and all(abs(x) <= 1e4 for x in term["phaseRad"] + term["amplitudeMM"]),
            "Invalid wave controls",
        )

    def deform(pts, center, height):
        p = pts[:, :2] - center[:2]
        r = np.linalg.norm(p, axis=1)
        theta = np.arctan2(p[:, 1], p[:, 0])
        t = (pts[:, 2] - center[2]) / height + 0.5
        dr = np.zeros_like(r)
        for term in spec:
            a = np.polynomial.polynomial.polyval(t, term["amplitudeMM"])
            phase = np.polynomial.polynomial.polyval(t, term["phaseRad"])
            dr += term["gain"] * a * np.cos(term["count"] * (theta - phase))
        check(
            (np.abs(dr) < 0.4 * np.maximum(r, 1e-6)).all(),
            "Radial edit could close an internal interface",
        )
        pts[:, :2] += p * (dr / np.maximum(r, 1e-6))[:, None]

    return deform


def generate(plan, filename):
    size = np.array(plan["size"])
    check(
        plan["format"] == "xel-sections-1"
        and size.shape == (3,)
        and size.dtype.kind == "i"
        and min(size) >= 8
        and max(size) <= 420
        and len(plan["profiles"]) == size[2],
        "Invalid section grid",
    )
    pitch = np.array(plan["pitch"]) * np.array(plan["scale"])
    off = np.array(plan["origin"])
    turn = plan["twistDegrees"]
    check(
        pitch.shape == off.shape == (3,)
        and min(pitch) > 0
        and max(pitch) < 1e4
        and np.isfinite(off).all()
        and abs(turn) <= 720,
        "Invalid section controls",
    )
    g = np.zeros(tuple(size[::-1]), np.uint8)
    for i, loops in enumerate(plan["profiles"]):
        if not loops:
            continue
        contours = [np.array(loop, np.int32).reshape(-1, 2) for loop in loops]
        check(
            all(len(c) and c.min() >= 1 and (c < size[:2] - 1).all() for c in contours),
            "Invalid contour",
        )
        cv.fillPoly(g[i], contours, 1)
    check(g.any() and not (g[0].any() or g[-1].any()), "Open end section")
    pts, faces, _, _ = marching_cubes(g, 0.5, allow_degenerate=False)
    pts = pts[:, ::-1] * pitch + off
    edit = parametric_edit(plan)
    if edit:
        edit(pts, off + (size - 1) * pitch / 2, (size[2] - 4) * pitch[2])
    if turn:
        center = off + (size - 1) * pitch / 2
        a = np.radians(turn) * (pts[:, 2] - off[2]) / (size[2] * pitch[2])
        x, y = (pts[:, :2] - center[:2]).T
        pts[:, :2] = (
            np.stack((x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)), 1)
            + center[:2]
        )
    faces = faces.copy()
    # Write a compact binary STL in batches.
    tri = pts[faces]
    normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    if (tri[:, 0] * normals).sum() < 0:
        tri = tri[:, ::-1]
        normals = -normals
    records = np.zeros(
        len(faces), dtype=[("normal", "<3f4"), ("xyz", "<9f4"), ("tag", "<u2")]
    )
    records["normal"] = normals / np.maximum(
        np.linalg.norm(normals, axis=1)[:, None], 1e-12
    )
    records["xyz"] = tri.reshape(-1, 9)
    with Path(filename).open("wb") as w:
        w.write(
            b"Xel profile reconstruction".ljust(80, b" ")
            + len(faces).to_bytes(4, "little")
        )
        records.tofile(w)
    return load(filename)


def distances(src, dst):
    t = triangles(src).astype(float)
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    rng = np.random.default_rng(606)
    few = t[rng.choice(len(t), 4096, p=area / area.sum())]
    pts = (few * rng.dirichlet([1.0, 1.0, 1.0], len(few))[:, :, None]).sum(1)
    locator = vtkStaticCellLocator()
    locator.SetDataSet(dst)
    locator.BuildLocator()
    d2, cell, sub = reference(0.0), reference(0), reference(0)
    closest = [0.0, 0.0, 0.0]
    generic = vtkGenericCell()
    ds = []
    for p in pts:
        locator.FindClosestPoint(p, closest, generic, cell, sub, d2)
        ds.append(math.sqrt(float(d2)))
    return np.array(ds)


def draw(poly, frame, eye):
    # A common physical frame, fixed camera and depth-ordered facets.
    v = np.asarray(eye, float)
    v /= np.linalg.norm(v)
    u = np.cross([0, 0, 1], v)
    if np.linalg.norm(u) < 0.01:
        u = np.array([1.0, 0.0, 0.0])
    u /= np.linalg.norm(u)
    axes = np.stack([u, np.cross(u, v), v], axis=1)
    src = triangles(poly)
    lo, hi = frame
    p = ((src - (lo + hi) / 2) @ axes).astype(np.float32)
    a = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    sel = a[:, 2] < 0
    p = p[sel]
    a = a[sel]
    a /= np.maximum(np.linalg.norm(a, axis=1)[:, None], 1e-10)
    l = 0.49 + 0.49 * np.clip(a @ [-0.4, -0.54, -0.74], 0, 1)
    colors = np.clip(
        l[:, None] * [52, 162, 162] + np.maximum(0, -a[:, 2:]) ** 24 * 23, 2, 240
    ).astype(np.uint8)
    half = abs(axes[:, :2]).T @ (hi - lo) * 0.5
    f = 300 / max(half)
    pixels = np.rint(p[:, :, :2] * f + 320).astype(np.int32)
    im = np.zeros((640, 640, 3), np.uint8)
    for i in np.argsort(p[:, :, 2].mean(1)):
        cv.fillConvexPoly(im, pixels[i], colors[i].tolist())
    return im


def compare(ref, res, plan):
    a = distances(ref, res)
    b = distances(res, ref)
    extent = bounds(ref)
    delta = np.abs(bounds(res) - extent)
    canvas = Image.new("RGB", (1074, 870), "#f5f8f8")
    pen = ImageDraw.Draw(canvas)
    for i, name in enumerate(
        [
            "Reference surface",
            plan.get("label", "Xel from sections"),
            "Missing / excess",
        ]
    ):
        pen.text(
            (20 + i * 354, 14),
            name,
            font=ImageFont.load_default(size=20),
            fill="#19353a",
        )
    scores = []
    for row, eye in enumerate(([1.55, -2, 1.3], [0, -1, 0], [0, 0, 1])):
        x, y = [draw(p, extent, eye) for p in (ref, res)]
        m, n = x[:, :, 0] > 0, y[:, :, 0] > 0
        scores.append(round(float((m & n).sum() / (m | n).sum()), 6))
        diff = np.zeros_like(x)
        diff[m & n] = [62, 123, 128]
        diff[m & ~n] = [234, 102, 36]
        diff[n & ~m] = [57, 103, 230]
        for j, t in enumerate((x, y, diff)):
            t[t[:, :, 0] == 0] = [236, 242, 242]
            tile = Image.fromarray(t).resize((346, 346), Image.Resampling.LANCZOS)
            box = (
                Image.fromarray(((m | n) * 255).astype("uint8"))
                .resize((346, 346))
                .getbbox()
            )
            dy = max(0, min(110, (box[1] + box[3]) // 2 - 122))
            if box[1] < dy or box[3] > dy + 244:
                tile = tile.resize((244, 244), Image.Resampling.LANCZOS)
            else:
                tile = tile.crop((0, dy, 346, dy + 244))
            canvas.paste(tile, (16 + 354 * j + (346 - tile.width) // 2, 52 + 248 * row))
    report = dict(
        pitch=plan["pitch"],
        bounds=extent.tolist(),
        maxBoundError=float(delta.max()),
        overlap=scores,
        p95mm=float(np.percentile(np.r_[a, b], 95)),
        meanMM=float(np.r_[a, b].mean()),
        worstSampleMM=float(max(a.max(), b.max())),
        withinPoint1MM=float(np.mean(np.r_[a, b] <= 0.1)),
        forward95=float(np.percentile(a, 95)),
        reverse95=float(np.percentile(b, 95)),
        recoveredBounds=bounds(res).tolist(),
        triangles=res.GetNumberOfCells(),
    )
    pen.text(
        (20, 816),
        "View overlap   "
        + "   /   ".join(f"{100*s:.1f}%" for s in scores)
        + f"       Sampled surface P95   {report['p95mm']:.3f} mm",
        font=ImageFont.load_default(size=19),
        fill="#173333",
    )
    canvas.save("Comparison.png")
    return report


def replay(pc, path):
    source = path.read_text(encoding="utf-8")
    Path("source.js").write_text(source, encoding="utf-8")
    args = [
        pc,
        "source.js",
        "--out",
        ".",
        "--step",
        "Reference.step",
        "--size",
        "384",
        "--timeout",
        "900",
        "--deflection",
        "0.1",
    ]
    env = dict(os.environ, PARCAD_OCCT_TIMEOUT="500")
    host = env.get("XEL_GEOMETRY_HOST")
    geometry = (
        dict(env, PARCAD_OCCT_WORKER=host, XEL_REPLAY_GEOMETRY="1") if host else env
    )
    with open("parcad.log", "wb") as w:
        subprocess.run(
            args,
            env=geometry,
            stdout=w,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=1400,
        )
    check(
        Path("part.stl").is_file() and Path("Reference.step").stat().st_size > 100,
        "Missing source geometry",
    )
    probe = subprocess.run(
        [pc, "--probe-step", "Reference.step"],
        capture_output=True,
        env=env,
        check=True,
        timeout=540,
    )
    solids = json.loads(probe.stdout)["solids"]
    check(len(solids) > 0, "Empty reference STEP")
    params = {
        k: float(v)
        for k, v in re.findall(
            r"^const\s+(\w+)\s*=\s*(-?\d+(?:\.\d+)?)\s*;", source, re.M
        )
    }
    return dict(
        solids=len(solids),
        stepVolume=sum(s["volume_mm3"] for s in solids),
        parameters=params,
        mode="source replay",
        pairClearance="deferred" if host else "see ParCAD log",
    )


def features(s):
    # STEP boundary vertices include trimmed edges. Centroids of faces provide
    # more landmarks on periodic faces with only one or two distinct vertices.
    return np.array([v.Center().toTuple() for v in s.Vertices() + s.Faces()], float)


def register(a, b):
    from scipy.spatial import cKDTree
    from scipy.spatial.transform import Rotation

    p, q = features(a), features(b)
    fixed = dict(rotation=[0.0, 0.0, 0.0], shift=[0.0, 0.0, 0.0], scale=1.0)
    if not len(p) or not len(q):
        return dict(**fixed, mode="unresolved")
    # Keep body order. Never force a correspondence when a translation,
    # rotation or uniform scaling cannot account for the change.
    A, B = cKDTree(p), cKDTree(q)

    def loss(r, s, d):
        moved = s * (p @ r.T) + d
        back = ((q - d) @ r) / s
        return float(max(np.max(B.query(moved)[0]), s * np.max(A.query(back)[0])))

    eye = np.eye(3)
    raw = loss(eye, 1.0, np.zeros(3))
    if raw < 1e-5:
        return dict(**fixed, mode="stationary", error=raw)
    x, y = p.mean(0), q.mean(0)
    candidates = [(raw, eye, 1.0, np.zeros(3))]

    def consider(r, s):
        if 0.1 < s < 10:
            d = y - s * (r @ x)
            candidates.append((loss(r, s, d), r, s, d))

    consider(eye, 1.0)
    if len(p) == len(q) and np.linalg.norm(p - x) > 1e-8:
        scale = np.linalg.norm(q - y) / np.linalg.norm(p - x)
        consider(eye, scale)
        if np.linalg.matrix_rank(p - x, tol=1e-7) >= 2:
            u, _, v = np.linalg.svd((p - x).T @ (q - y))
            if np.linalg.det(v.T @ u.T) < 0:
                v[-1] *= -1
            r = v.T @ u.T
            consider(r, 1.0)
            consider(r, scale)
    err, r, s, d = min(candidates, key=lambda k: k[0])
    if err > max(0.005, 0.0001 * np.max(np.ptp(p, axis=0))):
        return dict(**fixed, mode="unresolved", error=err)
    return dict(
        rotation=Rotation.from_matrix(r).as_rotvec().tolist(),
        scale=float(s),
        shift=d.tolist(),
        mode="fitted",
        error=err,
    )


def interpolate(body, op, t):
    from scipy.spatial.transform import Rotation

    v, d = map(lambda a: np.array(a, float), [op["rotation"], op["shift"]])
    s = float(op["scale"])
    check(
        v.shape == d.shape == (3,)
        and np.isfinite(v).all()
        and np.linalg.norm(v) <= 3.142
        and np.max(np.abs(d)) < 1e6
        and 0.1 < s < 10,
        "Invalid body transform",
    )
    # Model a constant rotation axis with screw translation. Use linear
    # interpolation for size so a linearly dimensioned part stays linear.
    angle = np.linalg.norm(v)
    offset = t * d
    if angle > 1e-7:
        axis = v / angle
        rot = Rotation.from_rotvec(v).as_matrix()
        along = (d @ axis) * axis
        center = np.linalg.lstsq(np.eye(3) - rot, d - along, rcond=1e-8)[0]
        offset = center - Rotation.from_rotvec(t * v).apply(center) + t * along
        body = body.rotate((0, 0, 0), tuple(axis), math.degrees(t * angle))
    if abs(s - 1) > 1.0e-9:
        body = body.scale(1.0 + t * (s - 1.0))
    if np.linalg.norm(offset) > 1.0e-9:
        body = body.translate(tuple(offset))
    return body


def extent(body):
    b = body.BoundingBox()
    return np.array([[b.xmin, b.ymin, b.zmin], [b.xmax, b.ymax, b.zmax]])


def correspond(a, b):
    """Minimum-cost one-to-one pairing. Use stable order for congruent moving copies."""
    from scipy.optimize import linear_sum_assignment
    from scipy.spatial.distance import cdist

    def describe(parts):
        boxes = np.stack([extent(s) for s in parts])
        centers = boxes.mean(axis=1)
        size = boxes[:, 1] - boxes[:, 0]
        # Length and topology descriptors also work on translated bodies.
        descriptors = np.log(
            np.array([[len(s.Faces()) + 1, len(s.Vertices()) + 1] for s in parts])
        )
        return centers, np.c_[np.log(np.maximum(np.sort(size), 0.001)), descriptors]

    if len(a) == len(b) and len(a) == 1:
        return [0]
    p, x = describe(a)
    q, y = describe(b)
    span = max(np.ptp(p, axis=0).max(), 1.0)
    cost = cdist(x, y, "cityblock")
    cost += np.minimum(cdist(p, q) / span, 0.4)
    if len(a) == len(b):
        idx = np.arange(len(a))
        # Prefer existing order unless a materially stronger assignment exists.
        cost[idx, idx] *= 0.85
    rows, cols = linear_sum_assignment(cost)
    pairs = [None] * len(a)
    for i, j in zip(rows, cols):
        if cost[i, j] < 1.4 or (i == j and len(a) == len(b)):
            pairs[i] = int(j)
    return pairs


def trim(body, axis, side, plane):
    import cadquery as cq

    box = extent(body)
    margin = max(np.ptp(box, axis=0)) + 0.5
    box[0] -= margin
    box[1] += margin
    box[side, axis] = plane
    check((box[1] > box[0]).all(), "Empty trim")
    result = body.intersect(cq.Solid.makeBox(*(box[1] - box[0]), pnt=tuple(box[0])))
    check(len(result.Solids()) == 1 and result.isValid(), "Invalid trim result")
    return result.Solids()[0]


def stretch(body, scale, shift):
    import cadquery as cq

    check(
        len(scale) == len(shift) == 3
        and all(0.25 < s < 4 for s in scale)
        and max(abs(np.asarray(shift))) < 1.0e5,
        "Invalid axis fit",
    )
    matrix = np.c_[np.diag(scale), shift]
    candidate = body.transformGeometry(cq.Matrix(matrix.tolist()))
    check(
        len(candidate.Solids()) == 1 and candidate.isValid(),
        "Axis fit failed solid validation",
    )
    return candidate.Solids()[0]


def deformation(a, b):
    x, y = extent(a), extent(b)
    diff = y - x
    h = x[1] - x[0]
    if np.min(h) < 1e-4 or np.max(abs(diff)) < 1e-5:
        return None
    changed = np.argwhere(abs(diff) > 1.0e-4)
    va, vb = a.Volume(), b.Volume()
    if len(changed) == 1:
        side, axis = map(int, changed[0])
        if (1 - 2 * side) * diff[side, axis] > 0:
            try:
                trial = trim(a, axis, side, y[side, axis])
                if abs(trial.Volume() / vb - 1) < 0.0001 and len(trial.Faces()) == len(
                    b.Faces()
                ):
                    return dict(
                        mode="fitted",
                        construction="trim",
                        axis=axis,
                        side=side,
                        start=float(x[side, axis]),
                        stop=float(y[side, axis]),
                    )
            except Exception:
                pass
    ratio = (y[1] - y[0]) / h
    offset = y[0] - x[0] * ratio
    if np.max(abs(ratio - 1)) < 0.2 and abs(va * ratio.prod() / vb - 1) < 0.08:
        from scipy.spatial import cKDTree

        p, q = features(a), features(b)
        distances = cKDTree(q).query(p * ratio + offset)[0]
        original = cKDTree(q).query(p)[0]
        if np.percentile(distances, 90) < 0.36 * np.percentile(
            original, 90
        ) and np.mean(distances) < np.mean(original):
            return dict(
                mode="fitted",
                construction="stretch",
                ratio=ratio.tolist(),
                offset=offset.tolist(),
                p90=float(np.percentile(distances, 90)),
            )
    return None


def learn(a, b):
    ops = []
    pairs = correspond(a, b)
    if len(a) == len(b) and pairs != list(range(len(a))) and len(a) <= 128:
        # A repeated array may rotate past a neighbour. Respect a consistent
        # input order unless the whole alternate assignment is stationary.
        if not all(
            j is not None and register(body, b[j])["mode"] == "stationary"
            for body, j in zip(a, pairs)
        ):
            if all(
                register(src, dst)["mode"] != "unresolved" for src, dst in zip(a, b)
            ):
                pairs = list(range(len(a)))
    for body, j in zip(a, pairs):
        op = dict(mode="unresolved", shift=[0] * 3, rotation=[0] * 3, scale=1.0)
        if j is not None:
            op = register(body, b[j])
            if op["mode"] == "unresolved" and len(a) <= 64:
                try:
                    op = deformation(body, b[j]) or op
                except Exception as e:
                    op["reason"] = str(e)[:100]
        op["targetIndex"] = j
        ops.append(op)
    return ops


def edit_body(body, op, t):
    if op.get("construction") == "trim":
        return (
            trim(body, op["axis"], op["side"], op["start"] * (1 - t) + op["stop"] * t)
            if t
            else body
        )
    if op.get("construction") == "stretch":
        return (
            stretch(
                body, 1 + t * (np.array(op["ratio"]) - 1), t * np.array(op["offset"])
            )
            if t
            else body
        )
    return interpolate(body, op, t)


def motion(path, plan):
    import cadquery as cq

    def bodies(name):
        p = path.with_name(name + ".step")
        check(p.stat().st_size <= 256 * 1024 * 1024, "Oversized STEP")
        solids = cq.importers.importStep(str(p)).solids().vals()
        check(0 < len(solids) <= 2500, "Expected a solid assembly")
        return solids

    a = bodies("Start")
    t = float(plan.get("fraction", 0.5))
    check(0 <= t <= 1, "Use a fraction from zero to one")
    if plan["format"] == "xel-multi-1":
        endpoints = [bodies(k) for k in ("End", "Other")]
        check(
            all(len(b) == len(a) for b in endpoints),
            "Combined edits need stable membership",
        )
        controls = [learn(a, b) for b in endpoints]
        plan = dict(
            format="xel-multi-drive-1", controls=controls, fractions=plan["fractions"]
        )
    if plan["format"] == "xel-multi-drive-1":
        fields, fractions = plan["controls"], list(map(float, plan["fractions"]))
        check(
            len(fields) == len(fractions) == 2 and all(0 <= v <= 1 for v in fractions),
            "Two fractions required",
        )
        check(all(len(x) == len(a) for x in fields), "Body count changed")
        combined = []
        for i, pair in enumerate(zip(*fields)):
            active = [
                (o, v)
                for o, v in zip(pair, fractions)
                if o["mode"] != "stationary" and v
            ]
            check(
                not any(o["mode"] == "unresolved" for o, v in active),
                "Unresolved component in coupled edit",
            )
            if len(active) > 1:
                check(
                    all(
                        not o.get("construction")
                        # Rigid registration of STEP data may return a tiny rotation
                        # even for a translation. Bound its effect in model space.
                        and np.linalg.norm(o["rotation"]) < 1e-9
                        and (np.linalg.norm(o["rotation"]) + abs(o["scale"] - 1))
                        * max(1.0, np.abs(extent(a[i])).max())
                        < 1e-6
                        and abs(o["scale"] - 1) < 1e-8
                        for o, v in active
                    ),
                    "Shared non-linear dependency needs a combined endpoint",
                )
                shift = sum(np.array(o["shift"]) * v for o, v in active)
                op = dict(
                    mode="fitted",
                    shift=shift.tolist(),
                    scale=1,
                    rotation=[0] * 3,
                    weight=1,
                )
            else:
                op = (
                    dict(active[0][0], weight=active[0][1])
                    if active
                    else dict(
                        mode="stationary",
                        shift=[0] * 3,
                        scale=1,
                        rotation=[0] * 3,
                        weight=0,
                    )
                )
            combined.append(dict(op, targetIndex=i))
        plan.update(bodies=combined, endpointBodies=len(a))
    if plan["format"] == "xel-pair-1":
        b = bodies("End")
        plan = dict(
            format="xel-drive-1",
            fraction=t,
            endpointBodies=len(b),
            bodies=learn(a, b),
        )
    ops = plan["bodies"]
    check(len(a) == len(ops), "Body count changed")
    moved = []
    for body, op in zip(a, ops):
        try:
            moved.append(edit_body(body, op, op["weight"] if "controls" in plan else t))
        except Exception as exc:
            if "construction" not in op:
                raise
            op.clear()
            op.update(
                mode="unresolved",
                reason=str(exc)[:120],
                rotation=[0.0] * 3,
                shift=[0.0] * 3,
                scale=1.0,
            )
            moved.append(body)
    result = cq.Compound.makeCompound(moved)
    result.exportStep("Predicted.step")
    # Use the same tessellator and tolerances for the baseline and prediction.
    from OCP.BRepTools import BRepTools

    surfaces = [(cq.Compound.makeCompound(a), "Initial.stl"), (result, "Predicted.stl")]
    # Only comparison meshes are adaptive. Exact STEP solids remain untouched.
    levels = [(0.035, 0.12), (0.075, 0.38), (0.1, 0.55)]
    if sum(len(body.Faces()) for body in a) > 6000:
        levels = levels[1:]
    for tol, angle in levels:
        counts = []
        for shape, output in surfaces:
            BRepTools.Clean_s(shape.wrapped)
            check(
                shape.exportStl(
                    output,
                    tolerance=tol,
                    angularTolerance=angle,
                    relative=False,
                    parallel=False,
                ),
                "STL prediction failed",
            )
            with Path(output).open("rb") as reader:
                reader.seek(80)
                count = int.from_bytes(reader.read(4), "little")
            check(
                count and Path(output).stat().st_size == 84 + count * 50,
                "Invalid comparison mesh",
            )
            counts.append(count)
            if count > 4000000:
                break
        if max(counts) <= 4000000:
            break
    else:
        raise ValueError("Comparison too dense after adaptive meshing")
    Path("Motion.json").write_text(json.dumps(plan, indent=2, allow_nan=False))
    return dict(
        mode="STEP interpolation",
        fractions=plan.get("fractions"),
        meshing=dict(deflectionMM=tol, angularRadians=angle, triangles=counts),
        fraction=t,
        solids=len(a),
        changedShape=[o["construction"] for o in ops if o.get("construction")],
        unmatchedTargets=max(
            0,
            plan["endpointBodies"]
            - len({o["targetIndex"] for o in ops if o.get("targetIndex") is not None}),
        ),
        fitted=sum(o["mode"] == "fitted" for o in ops),
        unresolved=sum(o["mode"] == "unresolved" for o in ops),
        endpointBodies=plan["endpointBodies"],
    )


def audit(path):
    ref, base, pred = [
        load(path.with_name(n + ".stl")) for n in ("Target", "Start", "Predicted")
    ]
    result = compare(ref, pred, dict(pitch=None))
    before = np.r_[distances(ref, base), distances(base, ref)]
    result.update(
        mode="held out",
        baseline95=float(np.percentile(before, 95)),
        baselineMean=float(before.mean()),
    )
    return result


def main(pc, path):
    path = Path(path)
    check(path.stat().st_size <= 256 * 1024 * 1024, "Use a smaller reference")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if os.environ.get("XEL_RECOGNITION"):
        sys.path.insert(1, os.environ["XEL_RECOGNITION"])
    import recognition

    if path.suffix.lower() in (".step", ".stp"):
        result = recognition.step_features(path)
    elif path.suffix.lower() == ".js":
        result = replay(pc, path)
    elif path.suffix.lower() == ".stl":
        p = load(path)
        plan = sections(p, 288)
        analysis = spectrum(plan)
        recognition.write("Patterns.json", analysis)
        plan["harmonics"] = [
            dict(
                count=p["count"],
                gain=0,
                phaseRad=p["phaseRad"],
                amplitudeMM=p["amplitudeMM"],
            )
            for p in analysis["patterns"]
            if p["stable"]
        ]
        Path("Sections.json").write_text(json.dumps(plan, separators=(",", ":")))
        mesh = generate(plan, "Recovered.stl")
        result = compare(p, mesh, plan)
        result["mode"] = "STL only"
        result["patterns"] = analysis
    elif path.suffix.lower() == ".json":
        plan = json.loads(path.read_text())
        if plan["format"] in (
            "xel-pair-1",
            "xel-drive-1",
            "xel-multi-1",
            "xel-multi-drive-1",
        ):
            result = motion(path, plan)
        elif plan["format"] == "xel-recover-1":
            result = recognition.recover(
                path.with_name("Input.stl"), sys.modules[__name__], plan
            )
        elif plan["format"] == "xel-features-1":
            result = recognition.step_features(
                path.with_name("Start.step"), path.with_name("End.step")
            )
        elif plan["format"] == "xel-audit-1":
            result = audit(path)
        else:
            mesh = generate(plan, "Recovered.stl")
            result = dict(
                mode="profile rebuild",
                triangles=mesh.GetNumberOfCells(),
                bounds=bounds(mesh).tolist(),
            )
    else:
        raise ValueError("Supply a ParCAD JS, binary STL or Xel section model")
    Path("Measurements.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
