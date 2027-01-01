"""Re-section an assembled study in response to its residuals. No template lookup."""

import copy
import math
from pathlib import Path

import cadquery as cq
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter1d
from scipy.spatial import cKDTree
import artwork, direction, fidelity
from mechanics import require
from surfaces import single


def validate(plan):
    design = plan["direction"]["design"]
    r = design.get("reconstruct")
    if r is None:
        return
    require(
        isinstance(r, dict) and set(r) <= {"forms", "rounds", "travel", "locks"},
        "Check reconstruction inputs",
    )
    permitted = {f["name"] for f in plan["forms"] if "part" in f}
    names = r.get("forms", [])
    require(
        isinstance(names, list)
        and 1 <= len(names) <= 6
        and len(set(names)) == len(names)
        and set(names) <= permitted,
        "Choose one to six editable mounted forms",
    )
    require(
        type(r.get("rounds", 2)) is int
        and 1 <= r.get("rounds", 2) <= 4
        and 0.05 <= r.get("travel", 3) <= 20,
        "Set one to four rebuilds and a positive travel budget",
    )
    locks = r.get("locks", [])
    require(isinstance(locks, list) and len(locks) <= 12, "Too many protected regions")
    for box in locks:
        b = np.array(box, float)
        require(
            b.shape == (6,) and np.all(b[3:] > b[:3]) and np.isfinite(b).all(),
            "Use positive XYZ protection boxes",
        )


def unroll(tris, n=32):
    """Sample radial boundaries of connected transverse slices. Skip non-star profiles."""
    lo, hi = tris[:, :, 2].min(), tris[:, :, 2].max()
    require(hi - lo > 0.45, "Section height too small")
    rings = []
    annular = None
    normals = np.stack(
        [np.cos(np.arange(n) * math.tau / n), np.sin(np.arange(n) * math.tau / n)], 1
    )
    zmin, zmax = tris[:, :, 2].min(1), tris[:, :, 2].max(1)
    for t in (0, 0.09, 0.25, 0.42, 0.59, 0.76, 0.91, 1):
        h = lo + (hi - lo) * np.clip(t, 0.00023, 0.99977)
        section = tris[(zmin <= h) & (zmax > h)]
        a, b = section, np.roll(section, -1, axis=1)
        pick = (a[:, :, 2] <= h) != (b[:, :, 2] <= h)
        a, b = a[pick], b[pick]
        require(
            4 <= len(a) <= 80000 and len(a) % 2 == 0, "Open or complex transverse slice"
        )
        v = a + (b - a) * ((h - a[:, 2:3]) / (b[:, 2:3] - a[:, 2:3]))
        seg = v[:, :2].reshape(-1, 2, 2)
        origin = (v[:, :2].min(0) + v[:, :2].max(0)) * 0.5
        sides = seg - origin
        outer = []
        hollow = []
        for axis in normals:
            d = sides @ np.array([-axis[1], axis[0]])
            sel = (d[:, 0] <= 0) != (d[:, 1] <= 0)
            y = d[sel]
            u = sides[sel] @ axis
            radii = (u[:, 0] * y[:, 1] - u[:, 1] * y[:, 0]) / (y[:, 1] - y[:, 0])
            hits = np.unique(np.round(radii[radii > 0], 6))
            require(1 <= len(hits) <= 2 and hits[-1] > 0.08, "Branching section")
            outer.append(hits[-1])
            hollow.append(len(hits) == 2)
        require(
            len(set(hollow)) == 1 and annular in (None, hollow[0]),
            "Preserve mixed wall topology",
        )
        annular = hollow[0]
        rings.append(
            np.c_[
                origin + normals * np.array(outer)[:, None],
                np.full(n, lo + t * (hi - lo)),
            ]
        )
    return np.array(rings), annular


def feedback(spec, mesh):
    """Correspondences between silhouettes. Do not treat an occluded seam as a target."""
    frames = []
    for i, view in enumerate(spec["views"]):
        if view.get("camera") is not None:
            continue
        eye = np.asarray(view["eye"], float)
        eye /= np.linalg.norm(eye)
        right = np.cross([0, 0, 1], eye)
        if np.linalg.norm(right) < 0.01:
            right = np.array([1.0, 0.0, 0.0])
        right /= np.linalg.norm(right)
        a = math.radians(view.get("roll", 0))
        proj = np.stack((right, np.cross(right, eye)), axis=1) @ np.array(
            [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
        )
        xy = np.concatenate([m.reshape(-1, 3) @ proj for m in mesh.values()])
        center = (xy.min(0) + xy.max(0)) / 2
        scale = 177 / max(np.ptp(xy, axis=0))
        _, im = artwork.reference(Path(f"target{i}.png"))
        target = direction.normalize(
            Image.fromarray(fidelity.foreground(im).astype(np.uint8) * 255)
        )
        _, mask = artwork.pose(mesh, {k: "#365455" for k in mesh}, view["eye"], 200)
        current = direction.normalize(mask.rotate(view.get("roll", 0), expand=True))

        def edge(m):
            return np.argwhere(distance_transform_edt(m) == 1)[:, ::-1]

        visible = edge(current)
        tree = cKDTree(edge(target))
        _, idx = tree.query(visible)
        frames.append((proj, center, scale, cKDTree(visible), tree.data[idx] - visible))
    return frames


def characterise(rings):
    """Section evidence for picking a family. No product or part name is used."""
    center = rings.mean(axis=1)
    centered = rings - center[:, None, :]
    radii = np.linalg.norm(centered[:, :, :2], axis=2)
    power = (
        np.median(
            abs(np.fft.rfft(radii / radii.mean(axis=1, keepdims=True), axis=1)), axis=0
        )
        * 2
        / radii.shape[1]
    )
    k = int(2 + np.argmax(power[2:]))
    path = center[:, :2]
    chord = (
        path[0]
        + (path[-1] - path[0])
        * ((center[:, 2] - center[0, 2]) / np.ptp(center[:, 2]))[:, None]
    )
    return dict(
        symmetry=k if power[k] > 0.025 else 0,
        variation=round(float(power[k]), 4),
        bendMM=round(float(np.max(np.linalg.norm(path - chord, axis=1))), 4),
        taper=round(float(radii[-1].mean() / radii[0].mean()), 5),
    )


def guide_fit(rings, target, limit):
    """Fit a cubic Bezier centreline and elliptical changes to the residual.
    The two end stations and their Z coordinates are fixed by the seats."""
    from scipy.optimize import lsq_linear

    z = rings[:, 0, 2]
    t = (z - z.min()) / np.ptp(z)
    basis = np.c_[3 * t * (1 - t) ** 2, 3 * t * t * (1 - t)]
    center = rings.mean(axis=1)
    rel = rings - center[:, None, :]
    delta = np.asarray(target) - rings
    length = np.linalg.norm(rel[:, :, :2], axis=2)
    offsets = np.zeros_like(rings)
    controls = []
    for axis in (0, 1):
        scaled = rel[:, :, axis] / np.maximum(length, 1.0e-6)
        weights = np.concatenate(
            [
                np.broadcast_to(basis[:, None, :], (*length.shape, 2)),
                basis[:, None, :] * scaled[:, :, None],
            ],
            axis=-1,
        ).reshape(-1, 4)
        vals = lsq_linear(
            weights, delta[:, :, axis].ravel(), bounds=(-limit * 0.65, limit * 0.65)
        ).x
        offsets[:, :, axis] = (weights @ vals).reshape(length.shape)
        controls.append(vals.round(6).tolist())
    mag = np.linalg.norm(offsets, axis=2)
    offsets /= np.maximum(1, mag / limit)[:, :, None]
    return (rings + offsets).round(6).tolist(), dict(
        bezierMM=controls,
        rmsMM=round(float(np.sqrt(np.mean((offsets - delta) ** 2))), 6),
    )


def complexity(active):
    faces = 0
    poles = 0
    for group in active.tools.values():
        for solid in [group[-1]]:
            for face in solid.Faces():
                faces += 1
                if face.geomType() == "BSPLINE":
                    surf = face._geomAdaptor()
                    if hasattr(surf, "NbUPoles"):
                        poles += surf.NbUPoles() * surf.NbVPoles()
    return dict(faces=faces, controlPoints=poles, cost=faces + round(poles / 32, 3))


def reshape(rings, frames, mode, limit):
    push = np.zeros_like(rings)
    for proj, center, scale, tree, shift in frames:
        p = (rings @ proj - center) * scale + 89.5
        dist, idx = tree.query(p)
        weight = np.exp(-((dist / 3.5) ** 2))
        push += ((shift[idx] * weight[:, :, None]) @ proj.T) / scale
    push = gaussian_filter1d(push, 1.35, axis=1, mode="wrap")
    push = gaussian_filter1d(push, 0.72, axis=0)
    # Keep cap heights fixed for real seats and subsequent drilling operations.
    push[:, :, 2] = 0
    z = np.linspace(0, 1, len(rings))
    radial = rings - rings.mean(axis=1, keepdims=True)
    radial /= np.maximum(np.linalg.norm(radial, axis=2, keepdims=True), 0.01)
    if mode == "Folded loft":
        pulse = np.cos(np.arange(rings.shape[1]) * math.pi / 2 + z[:, None] * 2.1)
        push += radial * pulse[:, :, None] * limit * 0.34
    elif mode == "Ruled loft":
        push += radial * (z[:, None, None] - 0.45) * limit
    elif mode == "Fair loft":
        push += (gaussian_filter1d(rings, 2.4, axis=1, mode="wrap") - rings) * 0.7
    else:
        push += radial * np.sin(math.tau * z[:, None, None]) * limit * 0.5
    push *= np.sin(z * math.pi)[:, None, None]
    push /= np.maximum(1, np.linalg.norm(push, axis=2, keepdims=True) / limit)
    return (rings + push).round(6).tolist()


def construct(op):
    grid = np.array(op["rings"], float)
    require(
        grid.ndim == 3
        and grid.shape[2] == 3
        and 3 <= len(grid) <= 14
        and 8 <= grid.shape[1] <= 64
        and np.max(np.abs(grid)) <= 5000
        and np.all(np.diff(grid[:, 0, 2]) > 0.001)
        and np.ptp(grid[:, :, 2], axis=1).max() < 1e-6,
        "Invalid loft stations",
    )
    wires = []
    for row in grid:
        pts = [cq.Vector(*p) for p in row]
        wires.append(cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)]))
    return single(cq.Solid.makeLoft(wires, ruled=op["method"] == "Ruled loft"))


def annulus(solid, updated, before, mode, limit):
    """Recognize coaxial cylindrical walls and rebuild a meridian without a coincident Boolean."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    walls = [
        BRepAdaptor_Surface(face.wrapped).Cylinder()
        for face in solid.Faces()
        if face.geomType() == "CYLINDER"
    ]
    if len(walls) != 2 or len(solid.Faces()) != 4:
        return None
    origins = np.array([[w.Location().X(), w.Location().Y()] for w in walls])
    if not np.allclose(origins[0], origins[1], atol=1.0e-6, rtol=0) or any(
        abs(w.Axis().Direction().Z()) < 0.999999 for w in walls
    ):
        return None
    inner, outer = sorted(w.Radius() for w in walls)
    heights = before[:, 0, 2]
    expected = math.pi * (outer**2 - inner**2) * (heights[-1] - heights[0])
    if abs(expected - solid.Volume()) > expected * 1.0e-5:
        return None

    def radii(v):
        return np.linalg.norm(np.asarray(v)[:, :, :2] - origins[0], axis=2).mean(axis=1)

    t = (heights - heights[0]) / (heights[-1] - heights[0])
    amount = min(limit, (outer - inner) * 0.22)
    taper = np.sin(math.pi * t)
    if mode == "Folded loft":
        taper *= 0.6 + 0.4 * np.cos(4 * math.pi * t)
    if mode == "Ruled loft":
        taper *= t
    inset = np.clip(
        (radii(before) - radii(updated)) * 0.35 + taper * amount * 0.55,
        amount * 0.12 * taper,
        amount,
    )
    return dict(
        center=origins[0].tolist(),
        inner=inner,
        profile=np.c_[outer - inset, heights].tolist(),
    )


def turned(m):
    center = np.asarray(m["center"], float)
    profile = np.asarray(m["profile"], float)
    inner = float(m["inner"])
    require(
        center.shape == (2,)
        and np.max(abs(center)) < 5000
        and profile.ndim == 2
        and profile.shape[1] == 2
        and 3 <= len(profile) <= 14
        and np.max(abs(profile)) < 5000
        and 0 < inner < min(profile[:, 0])
        and np.all(np.diff(profile[:, 1]) > 0),
        "Check the revolved wall and bore",
    )
    p = [
        (inner, float(profile[0, 1])),
        *map(tuple, profile),
        (inner, float(profile[-1, 1])),
    ]
    return single(
        cq.Workplane("XZ", origin=(*center, 0))
        .polyline(p)
        .close()
        .revolve(360, (0, 0), (0, 1))
        .val()
    )


def build(op):
    require(op["method"] in MODES and "type" in op, "Unknown reconstruction")
    if "meridian" in op:
        return turned(op["meridian"])
    source = op.get("source")
    obj = construct(op)
    if source is not None:
        require(
            "source" not in source
            and source.get("type") != "resection"
            and not set(source).intersection({"useOutside", "part", "op"}),
            "Invalid trim source",
        )
        base = artwork.form(source, source.get("dimensions", {}))
        # An annular or concave part may lose material only. Never plug a bore.
        obj = single(base.intersect(obj))
    return obj


MODES = ("Fair loft", "Guided sweep", "Ruled loft", "Folded loft")


def propose(parent, mode, config):
    forms = copy.deepcopy(parent.plan["forms"])
    notes = {}
    frames = feedback(parent.plan["direction"], parent.fitted_mesh)
    for f in forms:
        name = f["name"]
        if name not in config["forms"]:
            continue
        try:
            rings, hollow = unroll(parent.mesh[name])
            width = np.median(np.min(np.ptp(rings[:, :, :2], axis=1), axis=1))
            span = min(float(config.get("travel", 3)), width * 0.09)
            nextop = dict(
                type="resection", method=mode, rings=reshape(rings, frames, mode, span)
            )
            info = characterise(rings)
            if mode == "Guided sweep":
                nextop["rings"], fit = guide_fit(rings, nextop["rings"], span)
                info.update(fit)
            old = parent.tools[name][-1]
            if hollow:
                m = annulus(old, nextop["rings"], rings, mode, span)
                if m is not None:
                    nextop.pop("rings")
                    nextop["meridian"] = m
                else:
                    nextop["source"] = f["shape"]
            rebuilt = build(nextop)
            ratio = rebuilt.Volume() / old.Volume()
            require(
                0.72 < ratio < 1.28 and abs(ratio - 1) > 1.0e-6,
                "Ineffective or excessive volume change",
            )
            verify_locks(old, rebuilt, config)
            f["shape"] = nextop
            notes[name] = dict(
                volumeRatio=round(ratio, 6),
                stations=len(rings),
                evidence=info,
                valid=bool(rebuilt.isValid()),
                closed=bool(all(s.wrapped.Closed() for s in rebuilt.Shells())),
                trim="source" in nextop,
                construction="revolution" if "meridian" in nextop else mode,
            )
        except Exception as exc:
            notes[name] = dict(skipped=str(exc)[:145])
    return forms, notes


def verify_locks(before, after, config):
    for raw in config.get("locks", []):
        box = np.array(raw, float).reshape(2, 3)
        gauge = cq.Solid.makeBox(*(box[1] - box[0]), pnt=tuple(box[0]))
        x, y = before.intersect(gauge), after.intersect(gauge)
        vx, vy = x.Volume(), y.Volume()
        require(abs(vx - vy) < 1.0e-5, "Changed protected region")
        if vx + vy > 1.0e-5:
            require(
                x.cut(y).Volume() + y.cut(x).Volume() < 1.0e-5,
                "Changed protected region",
            )
