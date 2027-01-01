"""Print-only sacrificial fins in the oriented plate frame, millimetres."""

from pathlib import Path
import math
import numpy as np
import fcl
from mechanics import require
from manufacture import write_plate


def profile(cfg):
    name, stock = cfg["printer"], cfg["material"]
    require(
        all(isinstance(x, str) and 1 <= len(x.strip()) <= 64 for x in [name, stock]),
        "Printer and material required",
    )
    nozzle, layer = cfg["nozzle"], cfg["layer"]
    require(
        0.2 <= nozzle <= 1 and 0.06 <= layer <= nozzle * 0.8, "Check layer or nozzle"
    )
    cal = cfg.get("calibration", [])
    require(len(cal) <= 64, "Too many calibration records")
    key = ("printer", "material", "nozzle", "layer")
    fits = [
        r
        for r in cal
        if all(r.get(k) == cfg[k] for k in key) and r.get("clean") is True
    ]
    width = cfg.get("neck", fits[-1]["neck"] if fits else nozzle)
    pitch = cfg.get("pitch", 10)
    require(
        nozzle * 0.85 <= width <= nozzle * 2 and 5 <= pitch <= 40,
        "Check support spacing and neck width",
    )
    return dict(
        printer=name,
        material=stock,
        nozzle=nozzle,
        layer=layer,
        neck=width,
        pitch=pitch,
        calibrated=any(r["neck"] == width for r in fits),
    )


def mesh(h, p):
    a = p["neck"] / 2
    b = max(0.68, p["nozzle"] * 1.6)
    d = p["layer"]
    levels = [
        (0, b, 1.35),
        (h - 3 - 3 * d, b, 1.35),
        (h - 4 * d, a, 0.73),
        (h - d, a, 0.73),
        (h + 0.12, a + 0.13, 0.82),
    ]
    import cadquery as cq

    return cq.Solid.makeLoft(
        [
            cq.Workplane("XY", origin=(0, 0, float(z))).rect(2 * x, 2 * y).val()
            for z, x, y in levels
        ],
        ruled=True,
    )


def supported(part, transform, pieces):
    from scipy.spatial.transform import Rotation
    from manufacture import printable, mesh_of

    matrix, mid = transform
    rv = Rotation.from_matrix(matrix.T).as_rotvec()
    if np.linalg.norm(rv) > 1e-8:
        part = part.rotate((0, 0, 0), tuple(rv), math.degrees(np.linalg.norm(rv)))
    part = part.translate(tuple(-mid))
    fused = part.fuse(*pieces)
    require(
        fused.isValid() and len(fused.Solids()) == 1 and fused.Volume() > part.Volume(),
        "Check the fin contacts on curved surfaces",
    )
    return printable("support", mesh_of(fused), False, write=False)


def scene(t):
    model = fcl.BVHModel()
    model.beginModel(len(t), 3 * len(t))
    model.addSubModel(
        np.ascontiguousarray(t.reshape(-1, 3), float),
        np.arange(t.size // 3, dtype=np.int32).reshape(-1, 3),
    )
    model.endModel()
    return fcl.CollisionObject(model)


def clearance(obj, x, y, h):
    # Straight withdrawal along -Z following neck fracture, with a lateral tool margin.
    for depth, dx, dy in [(3.1, 4.0, 4.2), (0.85, 1.65, 2.1)]:
        top = h - depth
        box = fcl.CollisionObject(
            fcl.Box(dx, dy, top + 2), fcl.Transform(np.array([x, y, (top - 2) / 2]))
        )
        if fcl.collide(obj, box, fcl.CollisionRequest(), fcl.CollisionResult()):
            return False
    return True


def candidates(t, p, angle, manual):
    # First surface seen vertically from the build plate. Occluded ceilings are excluded.
    lo, hi = t.min(axis=1), t.max(axis=1)
    ext = t.max((0, 1))
    u, v = (t[:, 1] - t[:, 0]), (t[:, 2] - t[:, 0])
    cross = np.cross(u, v)
    dz = cross[:, 2]
    allowed = dz < -math.sin(math.radians(angle)) * np.linalg.norm(cross, axis=1)
    pitch = p["pitch"]

    def grid(e):
        count = max(1, int(math.ceil(2 * e / pitch)))
        return (np.arange(count) - (count - 1) / 2) * pitch

    def roof(x, y):
        ids = np.where(
            (lo[:, 0] <= x)
            & (hi[:, 0] >= x)
            & (lo[:, 1] <= y)
            & (hi[:, 1] >= y)
            & (abs(dz) > 1e-10)
        )[0]
        if not len(ids):
            return
        a, b = ([x, y] - t[ids, 0, :2]).T
        s = (a * v[ids, 1] - b * v[ids, 0]) / dz[ids]
        w = (b * u[ids, 0] - a * u[ids, 1]) / dz[ids]
        keep = (s >= -1e-7) & (w >= -1e-7) & (s + w <= 1.0000001)
        if not keep.any():
            return
        z = t[ids, 0, 2] + s * u[ids, 2] + w * v[ids, 2]
        i = np.argmin(np.where(keep, z, np.inf))
        if allowed[ids[i]] and z[i] > max(6, 5 + 3 * p["layer"]) and z[i] < 180:
            return float(z[i])

    require(len(grid(ext[0])) * len(grid(ext[1])) <= 4096, "Increase support spacing")
    obj = scene(t)
    for x, y in (
        manual
        if manual is not None
        else ((x, y) for x in grid(ext[0]) for y in grid(ext[1]))
    ):
        require(
            np.isfinite([x, y]).all()
            and abs(x) < ext[0] + 0.001
            and abs(y) < ext[1] + 0.001,
            "Position outside part",
        )
        z = roof(x, y)
        if z and clearance(obj, x, y, z):
            yield [float(x), float(y), z]
        elif manual is not None:
            raise ValueError("Invalid contact or blocked withdrawal")


def plan(cfg, layout, output, solids, frames):
    p = profile(cfg)
    targets = cfg["parts"]
    require(
        0 < len(targets) <= 32 and set(targets) <= set(output),
        "Choose eligible parts only",
    )
    angle = cfg.get("angle", 45)
    require(20 <= angle <= 75, "Overhang angle is measured from vertical")
    limit = cfg.get("bridgeLimit", 30)
    require(3 <= limit <= 80, "Check the calibrated bridge limit")
    placements = []
    Path("Breakaway").mkdir(exist_ok=True)
    for idx, parts in enumerate(layout, 1):
        more = []
        meshes = dict(output)
        for k, x, y in parts:
            if k not in targets:
                continue
            rule = targets[k]
            blocks = rule.get("avoid", [])
            manual = rule.get("positions")
            require(
                len(blocks) <= 64
                and (manual is None or len(manual) <= 96)
                and all(len(r) == 4 and r[0] <= r[2] and r[1] <= r[3] for r in blocks),
                "Check exclusion boxes and fin count",
            )
            v, f, _ = output[k]
            chosen = []
            tools = []
            for a, b, h in candidates(v[f].astype(float), p, angle, manual):
                if any(
                    l - 2 <= a <= r + 2 and t - 2 <= b <= u + 2 for l, t, r, u in blocks
                ):
                    require(manual is None, "Contact inside exclusion")
                    continue
                require(
                    all(math.hypot(a - c, b - d) >= 4.5 for c, d in chosen),
                    "Crowded contacts",
                )
                chosen.append((a, b))
                require(len(placements) < 192, "Increase fin spacing")
                tools.append(mesh(h, p).translate((a, b, 0)))
                placements.append(
                    dict(plate=idx, part=k, x=a, y=b, height=round(h, 4), withdraw="-Z")
                )
            if tools:
                meshes[k] = supported(solids[k], frames[k], tools)
                more.append(k)
        if more:
            write_plate("Breakaway/Plate-%02d.3mf" % idx, parts, meshes)
    return dict(
        profile=p,
        bridgeLimit=limit,
        contacts=placements,
        count=len(placements),
        angle=angle,
        limitations="Sampled bed-facing surfaces only. Straight withdrawal after fracture. Verify stability, bridges and removal force on a print. The final 3MF includes fins only on affected plates. Clean parts remain in STL.",
    )


def verify(result, bed):
    from dfam import slice_plate

    p = result["profile"]
    q = dict(
        kind="form",
        bed=bed,
        process=dict(
            nozzle=p["nozzle"], layer=p["layer"], foot=0, overhang=result["angle"]
        ),
    )
    trials = []
    for path in sorted(Path("Breakaway").glob("*.3mf")):
        baseline = slice_plate(Path("Plates") / path.name, q)
        assisted = slice_plate(path, q, automatic=False)
        require(
            assisted["layers"] > 0 and assisted["supportLayers"] == 0,
            "Invalid sacrificial slice",
        )
        trials.append(dict(automatic=baseline, modeled=assisted))
    result["trials"] = trials
    result["warnings"] = []
    if not result["count"]:
        result["warnings"].append(
            "No reachable fin contacts found. Check orientation and slicer supports."
        )
    if not p["calibrated"]:
        result["warnings"].append(
            "Trial neck only. Calibrate for this printer and material."
        )
    if any(c["height"] > 40 * p["nozzle"] * 3.2 for c in result["contacts"]):
        result["warnings"].append(
            "Tall fins. Check stability, bed adhesion and brim before printing."
        )
    for trial in trials:
        v = trial["modeled"]
        if v["longestBridgeMove"] > result["bridgeLimit"]:
            result["warnings"].append(
                f"{v['file']} still has a {v['longestBridgeMove']:.1f} mm bridge move. Inspect in slicer or add supports."
            )
