"""Camera-matched reference studies. The model doing the review lives in chat."""

import json, math, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps
import cadquery as cq
from mechanics import require


def spine(op, p):
    from artwork import scalar

    rows = op["sections"]
    require(
        2 <= len(rows) <= 18 and all(len(row) == 6 for row in rows),
        "Supply 2 to 18 spine sections",
    )
    values = np.array([[scalar(x, p) for x in row] for row in rows])
    require(
        np.max(abs(values)) <= 2000
        and np.all(np.diff(values[:, 2]) > 0.01)
        and np.min(values[:, 3:5]) >= 0.1,
        "Ascending Z and positive radii required",
    )
    mode = op.get("section", "ellipse")
    require(mode in ("ellipse", "ribbon", "polygon"), "Invalid spine profile")
    n = op.get("sides", 8)
    require(type(n) == int and 3 <= n <= 48, "Invalid facet count")
    guide(op, values)
    if mode == "polygon" and op.get("panels"):

        def polygon(row):
            x, y, z, a, b, r = row
            return [
                cq.Vector(x + a * math.cos(t), y + b * math.sin(t), z)
                for t in math.radians(r) + np.arange(n) * math.tau / n
            ]

        def face(pts):
            return cq.Face.makeFromWires(cq.Wire.makePolygon(pts, close=True))

        loops = list(map(polygon, values))
        faces = [face(loops[0][::-1]), face(loops[-1])]
        for lower, upper in zip(loops, loops[1:]):
            for i in range(n):
                faces.extend(
                    [
                        face([lower[i - 1], lower[i], upper[i - 1]]),
                        face([lower[i], upper[i], upper[i - 1]]),
                    ]
                )
        return cq.Solid.makeSolid(cq.Shell.makeShell(faces))
    wires = []
    for x, y, z, a, b, r in values:
        plane = cq.Workplane("XY", origin=(0, 0, float(z)))
        if mode == "ribbon":
            require(a > b, "Ribbon width must exceed thickness")
            wire = plane.slot2D(2 * a, 2 * b)
        elif mode == "polygon":
            wire = plane.polyline(
                [
                    (a * math.cos(t), b * math.sin(t))
                    for t in np.arange(n) * math.tau / n
                ]
            ).close()
        else:
            wire = plane.ellipse(a, b)
        wires.append(
            wire.val()
            .rotate((0, 0, 0), (0, 0, 1), float(r))
            .translate((float(x), float(y), 0))
        )
    return cq.Solid.makeLoft(wires, ruled=bool(op.get("ruled", False)))


def trace(op, p):
    # Reconstruct a selected band from real foreground spans. Depth is explicit.
    from artwork import reference, scalar

    _, im = reference("reference.png")
    mask = foreground(im)
    x, y, w, h = op.get("crop", [0, 0, 1, 1])
    require(
        0 <= x < x + w <= 1 and 0 <= y < y + h <= 1, "Use normalized crop coordinates"
    )
    m = mask[
        int(y * im.height) : round((y + h) * im.height),
        int(x * im.width) : round((x + w) * im.width),
    ]
    height, width, depth = [scalar(op[k], p) for k in ("height", "width", "depth")]
    require(
        min(width, height, depth) >= 1 and max(width, height, depth) <= 600 and m.any(),
        "Check tracing dimensions",
    )
    ids = np.where(m.any(axis=1))[0]
    n = op.get("count", 9)
    require(type(n) == int and 3 <= n <= 16 and len(ids) >= n, "Bad trace sample count")
    rows = []
    for i, idx in enumerate(np.linspace(ids[-1], ids[0], n).round().astype(int)):
        col = np.flatnonzero(m[max(0, idx - 1) : idx + 2].any(axis=0))
        require(col.size > 0, "Disconnected trace. Crop a single connected region.")
        rows.append(
            [
                ((col[-1] + col[0] + 1) / m.shape[1] - 1) * width / 2,
                0,
                i * height / (n - 1),
                max(0.25, width * (col[-1] - col[0] + 1) / m.shape[1] / 2),
                depth / 2,
                0,
            ]
        )
    return spine({**op, "sections": np.asarray(rows, dtype=float).tolist()}, p)


def foreground(im):
    a = np.asarray(im).astype(float)
    if a[:, :, 3].min() < 96:
        return a[:, :, 3] > 96
    bg = np.median(a[[0, -1, 0, -1], [0, 0, -1, -1], :3], axis=0)
    return np.linalg.norm(a[:, :, :3] - bg, axis=2) > 42


def fingerprint(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def validate(q, a):
    spec = a["fidelity"]
    require(
        q.get("reference") and Path("reference.png").is_file(),
        "Attach a reference image before reconstruction",
    )
    require(
        len(a["concepts"]) == 1 and not "creative" in a,
        "Use a single reconstruction per revision",
    )
    cues = spec["features"]
    require(
        isinstance(cues, list)
        and 2 <= len(cues) <= 12
        and all(isinstance(s, str) and 3 <= len(s) <= 140 for s in cues)
        and len(set(cues)) == len(cues),
        "Describe unique reference features",
    )
    require(
        0.55 <= spec.get("minimum", 0.72) <= 1
        and 0.03 <= spec.get("aspectTolerance", 0.18) <= 0.30,
        "Check visual tolerances",
    )
    if Path("fidelity.json").exists():
        old = json.loads(Path("fidelity.json").read_text())
        require(
            old["reference"] == q["reference"] and old["contract"] == contract(a),
            "Reference, features, fit constraints and thresholds are locked",
        )
        if old["state"] == "Rebuild" and "rebuilds" not in a:
            require(
                signature(a) != old["construction"],
                "Rejected construction. Replace features or sections before resubmitting.",
            )


def contract(a):
    return fingerprint(
        {
            k: a.get(k)
            for k in (
                "fidelity",
                "zones",
                "gauges",
                "drive",
                "screws",
                "clearDepth",
                "rays",
            )
        }
    )


def signature(a):
    return fingerprint([a.get("features", []), a["concepts"][0].get("features", [])])


def compare(ref, masks, canvas, metrics):
    (b, r), photo = ref
    a, ratio = masks[0]

    def scale(m, t):
        size = (max(1, round(144 * min(1, t))), max(1, round(144 * min(1, 1 / t))))
        out = Image.new("L", (144, 144))
        out.paste(
            Image.fromarray(m.astype("uint8") * 255).resize(size),
            ((144 - size[0]) // 2, (144 - size[1]) // 2),
        )
        return np.asarray(out) > 127

    a, b = scale(a, ratio), scale(b, r)
    iou = (a & b).sum() / (a | b).sum()
    # Report exterior and raw foreground separately. Open-frame products also
    # need internal voids checked, not just a filled perimeter.
    from scipy.ndimage import binary_fill_holes

    x, y = binary_fill_holes(a), binary_fill_holes(b)
    metrics.update(
        exteriorOverlap=round(float((x & y).sum() / (x | y).sum()), 4),
        voidError=round(float(abs(a.sum() / x.sum() - b.sum() / y.sum())), 4),
        referenceOverlap=round(float(iou), 4),
        cameraAspect=round(float(ratio), 4),
        aspectError=round(float(abs(ratio / r - 1)), 4),
    )
    page = Image.new("RGB", (1280, 694), "#f3f6f5")
    page.paste(canvas, (320, 42))
    img = ImageOps.contain(photo, (302, 300))
    page.paste(img, ((320 - img.width) // 2, 42 + (320 - img.height) // 2), img)
    diff = np.full((144, 144, 3), [243, 246, 245], dtype=np.uint8)
    diff[b] = [215, 111, 52]
    diff[a] = [34, 158, 159]
    diff[a & b] = [34, 64, 76]
    page.paste(Image.fromarray(diff).resize((260, 260)), (30, 393))
    d = ImageDraw.Draw(page)
    for x, y, t in [
        (16, 15, "REFERENCE"),
        (336, 15, "CHECKED CAD  /  MATCHED VIEW"),
        (973, 15, "FRONT   /   TOP"),
        (16, 362, f"OUTLINE OVERLAP   {iou:.1%}"),
        (16, 662, "Orange  missing    Teal  extra    Navy  shared"),
    ]:
        d.text((x, y), t, fill="#183d44", font_size=13)
    return page


def verdict(q, a, best):
    cfg = a["fidelity"]
    passed = (
        best["exteriorOverlap"] >= cfg.get("minimum", 0.72)
        and best["referenceOverlap"] >= 0.45
        and best["voidError"] <= 0.20
        and best["aspectError"] <= cfg.get("aspectTolerance", 0.18)
    )
    prior = (
        json.loads(Path("fidelity.json").read_text())
        if Path("fidelity.json").exists()
        else None
    )
    status = dict(
        reference=q["reference"],
        features=cfg["features"],
        contract=contract(a),
        construction=signature(a),
        image=best["image"],
        engineering=True,
        outline=passed,
        visual=False,
        state="Review" if passed else "Rebuild",
        history=[],
    )
    if prior:
        status["history"] = (
            prior["history"]
            + [
                dict(
                    image=prior["image"],
                    state=prior["state"],
                    feedback=prior.get("feedback", []),
                )
            ]
        )[-8:]
    if "appraisal" in q:
        feedback = json.loads(q.pop("appraisal"))
        require(
            prior
            and feedback["image"] == prior["image"] == best["image"]
            and prior["construction"] == status["construction"],
            "Stale review. Inspect current CAD before approval.",
        )
        checks = feedback["checks"]
        require(
            len(checks) == len(cfg["features"])
            and all(
                type(c["match"]) == bool
                and isinstance(c["why"], str)
                and 10 <= len(c["why"]) <= 220
                for c in checks
            ),
            "Explain each visible feature",
        )
        ok = passed and all(c["match"] for c in checks)
        if cfg.get("scorecard"):
            # Scores are supplied by the reviewing person or chat. Never infer them from overlap.
            weights = dict(
                silhouette=20,
                proportions=20,
                continuity=15,
                identity=15,
                negativeSpace=10,
                detail=10,
                material=5,
                coherence=5,
            )
            marks = feedback.get("scores", {})
            require(
                isinstance(marks, dict)
                and marks.keys() == weights.keys()
                and all(type(x) is int and 0 <= x <= 10 for x in marks.values()),
                "Rate all eight visual criteria from 0 to 10",
            )
            total = sum(marks[k] * w for k, w in weights.items()) / 10
            status.update(scores=marks, score=total)
            ok = ok and total >= 80
        status.update(feedback=checks, visual=ok, state="Accepted" if ok else "Rebuild")
    return status


def guide(op, values):
    if "guide" in op:
        from artwork import reference

        _, im = reference("reference.png")
        mask = foreground(im)
        cx, cy, scale = op["guide"]
        require(
            0 <= cx <= 1 and 0 <= cy <= 1 and 0.001 <= scale <= 20,
            "Specify normalized origin and mm per pixel",
        )
        for i, row in enumerate(values[1:-1], 1):
            x, y, z, a, b, r = row
            iy = round(cy * im.height - z / scale)
            require(0 <= iy < im.height, "Section outside reference")
            col = np.flatnonzero(mask[iy])
            spans = np.split(col, np.where(np.diff(col) > 1)[0] + 1)
            require(len(col) > 0, "Missing section")
            span = min(
                spans, key=lambda g: abs((g[0] + g[-1]) / 2 - cx * im.width - x / scale)
            )
            target = ((span[0] + span[-1]) / 2 - cx * im.width) * scale
            # Bound lateral drift and avoid magnifying a near edge-on section.
            blend = min(1.0, i / 2, (len(values) - 1 - i) / 2)
            row[0] += np.clip(target - x, -a * 0.5, a * 0.5) * blend
            w = abs(math.cos(math.radians(r)))
            if w > 0.42:
                new = (len(span) * scale / 2 - b * (1 - w)) / w
                row[3] += np.clip(new - a, -a * 0.25, a * 0.3) * blend
