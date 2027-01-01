"""Local concept search. Only the bounded CAD expression reader can create new geometry."""

import hashlib, json, math, re, shutil, zipfile
from itertools import combinations
from pathlib import Path
import numpy as np
import cadquery as cq
from PIL import Image, ImageFilter, ImageOps
from mechanics import require, limits, overlap, box_hit
from manufacture import mesh_of
import cad, live


def ident(s):
    require(
        isinstance(s, str)
        and re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,28}", s)
        and not re.fullmatch("CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", s, re.I),
        "Use a unique part identifier",
    )
    return s


def rgb(s):
    require(re.fullmatch("#[a-fA-F0-9]{6}", s), "Use hex colours")
    return tuple(bytes.fromhex(s[1:]))


def scalar(v, p):
    return float(cad.number(p[v] if isinstance(v, str) else v))


def thread(op, p):
    # A finite trapezoidal helical rib. The same profile with additional
    # radial and axial allowances becomes the internal thread cutter.
    r, h, lead, rise, z, slack = [
        scalar(op[k], p) for k in ["radius", "height", "pitch", "depth", "z", "slack"]
    ]
    require(
        5 < r < 130
        and 2.4 <= lead <= 14
        and 0.5 <= rise < lead * 0.5
        and lead <= h <= lead * 6
        and 0 <= slack <= 0.6,
        "Thread proportions",
    )
    a = lead * 0.33 + slack
    b = lead * 0.10 + slack
    profile = (
        cq.Workplane("XZ", origin=(0, 0, z))
        .polyline(
            [(r - 0.3, -a), (r + rise + slack, -b), (r + rise + slack, b), (r - 0.3, a)]
        )
        .close()
    )
    return profile.sweep(
        cq.Wire.makeHelix(lead, h, r, center=(0, 0, z)), isFrenet=True
    ).val()


def form(op, p):
    if op.get("type") == "profile31":
        import sculpt
        return sculpt.sketch(op)
    if op.get("type") == "resection":
        import reconstruct
        return reconstruct.build(op)
    if op.get("type") in ("skin","grove","silhouette","equation"):
        import surfaces
        return getattr(surfaces,op["type"])(op,p)
    if "useOutside" in op:
        import outside
        require(outside.active is not None, "Select a study before mounting")
        return outside.active.use(op)
    if op.get("type") in ("petal", "field"):
        import atelier
        return atelier.organic(op, p)
    if op.get("type") in ("spine", "trace"):
        import fidelity

        return getattr(fidelity, op["type"])(op, p)
    if op.get("type") in ("spur", "saw"):
        from creative import gear

        return gear(op, p)
    if op.get("type") == "helix":
        return thread(op, p)
    if op.get("type") == "flute":
        # Loft a periodic section through a sequence of radii, twist and heights.
        value = scalar(op["lobes"], p)
        require(value.is_integer(), "Use a whole number of lobes")
        n = int(value)
        require(3 <= n <= 32 and 2 <= len(op["sections"]) <= 9, "Use 2 to 9 sections")
        wires = []
        for row in op["sections"]:
            z, r, d, twist = [scalar(v, p) for v in row]
            require(1 <= r < 300 and 0 <= d < 0.4 * r, "Invalid loft radius")
            points = []
            for a in np.linspace(0, math.tau, n * 6, endpoint=False):
                rad = r + d * math.cos(a * n)
                th = a + math.radians(twist)
                points.append(cq.Vector(rad * math.cos(th), rad * math.sin(th), z))
            tangents = [
                cq.Vector(
                    -math.sin(math.tau * j / n + math.radians(twist)),
                    math.cos(math.tau * j / n + math.radians(twist)),
                    0,
                )
                for j in range(n)
            ]
            points.append(points[0])
            wires.append(
                cq.Wire.assembleEdges(
                    [
                        cq.Edge.makeSpline(
                            points[j * 6 : j * 6 + 7],
                            tangents=(tangents[j], tangents[(j + 1) % n]),
                        )
                        for j in range(n)
                    ]
                )
            )
        from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections

        loft = BRepOffsetAPI_ThruSections(True, False)
        loft.CheckCompatibility(False)
        for wire in wires:
            loft.AddWire(wire.wrapped)
        loft.Build()
        return cq.Shape.cast(loft.Shape())
    require(op.get("type", "cad") == "cad", "Unknown feature")
    return cad.build("cadquery", op["program"], p, [], return_solid=True)


def paint(parts, art, style, kind):
    p = {**art.get("parameters", {}), **style.get("parameters", {})}
    require(
        len(p) <= 64 and all(abs(cad.number(v)) <= 10000 for v in p.values()),
        "Invalid design parameters",
    )
    for key in p:
        cad.name(key)
    ops = art.get("features", []) + style.get("features", [])
    require(len(ops) <= 36 and (ops or parts), "Supply geometry")
    zones = art.get("zones", {})
    original = set(parts)
    for op in ops:
        k = ident(op["part"])
        mode = op["op"]
        require(
            mode in ["new", "add", "cut"] and ((k not in parts) == (mode == "new")),
            "Check feature order for " + k,
        )
        if k in original:
            require(k in zones, "Protected part " + k)
        tool = form(op, p)
        require(tool.isValid() and tool.Volume() > 0, "Invalid feature " + k)
        count = op.get("repeat", 1)
        require(
            type(count) == int and 1 <= count <= 48 and (count == 1 or mode != "new"),
            "Invalid repetition",
        )
        for i in range(count):
            cut = tool.rotate((0, 0, 0), (0, 0, 1), 360 * i / count) if i else tool
            if "shift" in op:
                cut = cut.translate(tuple(scalar(v, p) for v in op["shift"]))
            if k in original:
                lo, hi = limits(cut)
                require(
                    any(
                        len(box) == 6
                        and np.all(lo >= np.array(box[:3]) - 0.001)
                        and np.all(hi <= np.array(box[3:]) + 0.001)
                        for box in zones[k]
                    ),
                    "Outside editable zone on " + k,
                )
            if kind == "iris":
                require(
                    k not in original or (k == "Body" and mode == "add"),
                    "Keep moving parts and faceplate intact",
                )
                require(
                    limits(cut)[1, 2] <= (0.5 if k in original else 0.00001),
                    "Keep additions below the drive",
                )
            out = (
                cut
                if mode == "new"
                else parts[k].fuse(cut)
                if mode == "add"
                else parts[k].cut(cut)
            )
            require(len(out.Solids()) == 1, "Detached or split " + k)
            if mode != "new":
                require(
                    abs(out.Volume() - parts[k].Volume()) > 0.0001,
                    "Feature misses " + k,
                )
            parts[k] = out.Solids()[0]
        require(parts[k].isValid() and parts[k].Volume() > 0, "Invalid solid " + k)
    require(len({k.lower() for k in parts}) == len(parts), "Duplicate part name")
    require(1 <= len(parts) <= 40, "Check part count")
    if kind == "iris":
        # Reject intrusions anywhere through the full opening to the specified floor.
        h = scalar(art["clearDepth"], p)
        require(1 < h < 300, "Clear depth required")
        clear = cq.Solid.makeCylinder(art["_radius"] - 0.001, h + 0.7, (0, 0, -h))
        for k in set(parts) - original | {"Body"}:
            require(overlap(clear, parts[k]) < 1e-5, "Obstructed access " + k)
    for check in art.get("gauges", []):
        gauge = form(check, art.get("parameters", {}))
        target = parts[check["part"]]
        loss = (
            overlap(gauge, target)
            if check["mode"] == "empty"
            else gauge.cut(target).Volume()
        )
        require(
            check["mode"] in ["empty", "solid"] and loss < 1.0e-5,
            "Protected volume changed on " + check["part"],
        )
    return p


def validate_parts(parts, report, art, style, kind):
    existing = set(parts)
    params = paint(parts, art, style, kind)
    boxes = {k: limits(s) for k, s in parts.items()}
    for a, b in combinations(parts, 2):
        if kind == "iris" and a in existing and b in existing:
            continue
        loss = overlap(parts[a], parts[b]) if box_hit(boxes[a], boxes[b]) else 0
        require(loss < 0.0001, f"Clash {a} / {b}")
        report["pairs"].append(dict(pair=[a, b], overlap=loss))
    for screw in art.get("screws", []):
        moving, fixed = screw["parts"]
        require(
            moving != fixed and moving in parts and fixed in parts,
            "Check threaded pair",
        )
        pitch, turns = [scalar(screw[k], params) for k in ["pitch", "turns"]]
        require(
            2 <= pitch <= 14 and 1 <= turns <= 6,
            "Use a positive thread lead and one to six turns",
        )
        from motion import Sweep, turn, shift

        sweep = Sweep({name: mesh_of(parts[name]) for name in (moving, fixed)})
        for t in np.linspace(0, turns, int(48 * turns) + 1):
            require(
                not sweep.hits(
                    {
                        moving: shift(np.array([0, 0, -pitch * t]))
                        @ turn(np.zeros(3), -360 * t)
                    }
                ),
                "Thread interference",
            )
        require(
            boxes[moving][1, 2] - pitch * turns < boxes[fixed][0, 2],
            "Thread remains engaged",
        )
        report["joints"].append(
            dict(
                kind="screw",
                parts=[moving, fixed],
                pitch=pitch,
                samples=sweep.count,
                turns=turns,
            )
        )
    report["sequence"].extend(art.get("instructions", []))
    return params


def pose(mesh, colors, eye, size, frame=None, owners=False, camera=None):
    """Orthographic triangle rasterizer. Depth test every covered pixel."""
    n = size * 2
    v = np.asarray(eye, dtype=float)
    v /= np.linalg.norm(v)
    u = np.cross([0, 0, 1], v)
    if np.linalg.norm(u) < 0.01:
        u = np.array([1.0, 0, 0])
    u /= np.linalg.norm(u)
    basis = np.stack([u, np.cross(u, v), v], axis=1)
    tris = np.concatenate(list(mesh.values())) @ basis
    if camera is not None:
        from artfit import project
        tris=project(np.concatenate(list(mesh.values())),camera)
    tint = np.concatenate(
        [np.broadcast_to(rgb(colors[k]), (len(t), 3)) for k, t in mesh.items()]
    )
    framing = tris if frame is None else frame @ basis
    lo, hi = framing.min((0, 1)), framing.max((0, 1))
    tris = (tris - (lo + hi) / 2) * (0.86 * n / max((hi - lo)[:2])) + n / 2
    cross = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    mask = cross[:, 2] < -1e-9
    if owners:
        ids=np.repeat(np.arange(1,len(mesh)+1,dtype=np.int32),[len(t) for t in mesh.values()])[mask]
        labels=np.zeros(n*n,np.int32)
    tris, cross, tint = tris[mask], cross[mask], tint[mask]
    normal = cross / np.linalg.norm(cross, axis=1)[:, None]
    light = np.clip(normal @ np.array([0.42, 0.66, -0.62]), 0, 1)
    tone = (0.56 + 0.53 * light)[:, None] * tint + (
        (1 + normal[:, 2]) ** 3 * 26 + light**14 * 16
    )[:, None]
    tone = np.clip(tone, 0, 255).astype("uint8")
    zmap = np.full(n * n, -np.inf)
    pixels = np.full((n * n, 3), [243, 246, 245], dtype=np.uint8)
    lower = np.floor(tris[:, :, :2].min(axis=1)).astype(int)
    wh = np.ceil(tris[:, :, :2].max(axis=1)).astype(int) - lower + 1
    counts = wh.prod(axis=1)
    require(counts.sum() < 120000000, "Simplify visible mesh")
    ends = np.cumsum(counts)
    i = 0
    while i < len(tris):
        j = max(i + 1, np.searchsorted(ends, (ends[i - 1] if i else 0) + 220000))
        idx = np.repeat(np.arange(i, j), counts[i:j])
        offset = (
            np.arange(len(idx)) - (ends[idx] - counts[idx]) + (ends[i - 1] if i else 0)
        )
        x = lower[idx, 0] + offset % wh[idx, 0]
        y = lower[idx, 1] + offset // wh[idx, 0]
        a, b, c = tris[idx].transpose((1, 0, 2))
        dx, dy = x - a[:, 0], y - a[:, 1]
        b = b - a
        c = c - a
        div = cross[idx, 2]
        s = (dx * c[:, 1] - dy * c[:, 0]) / div
        t = (dy * b[:, 0] - dx * b[:, 1]) / div
        keep = (s >= -1.0e-7) & (t >= -1.0e-7) & (s + t <= 1.0000001)
        dep = (a[:, 2] + s * b[:, 2] + t * c[:, 2])[keep]
        loc = (y * n + x)[keep]
        np.maximum.at(zmap, loc, dep)
        show = dep >= zmap[loc]
        if owners:
            labels[loc[show]]=ids[idx[keep][show]]
        pixels[loc[show]] = tone[idx[keep][show]]
        i = j
    out = Image.fromarray(pixels.reshape(n, n, 3))
    mask = Image.fromarray((np.isfinite(zmap).reshape(n, n) * 255).astype("uint8"))
    from PIL import ImageChops

    shade = ImageChops.offset(
        mask.filter(ImageFilter.GaussianBlur(n * 0.021)), 0, int(n * 0.022)
    )
    back = Image.composite(Image.new("RGB", out.size, "#b2c2bf"), out, shade)
    if owners:
        return out,mask,Image.fromarray(labels.reshape(n,n))
    return Image.composite(out, back, mask).resize(
        (size, size), Image.Resampling.LANCZOS
    ), mask


def metric(mask):
    rect = mask.getbbox()
    require(rect, "Empty outline")
    crop = mask.crop(rect)
    return np.asarray(
        crop.resize((72, 72), Image.Resampling.BOX)
    ) > 128, crop.width / crop.height


def reference(path):
    im = Image.open(path)
    require(
        im.format in ["PNG", "JPEG"] and im.width * im.height <= 12000000,
        "Use a PNG or JPEG up to 12 megapixels",
    )
    im = ImageOps.exif_transpose(im).convert("RGBA")
    im.thumbnail((768, 768))
    a = np.asarray(im).astype(float)
    bg = np.median(np.array([a[0, 0], a[-1, 0], a[0, -1], a[-1, -1]]), axis=0)
    mask = (np.linalg.norm(a[:, :, :3] - bg[:3], axis=2) > 42) & (a[:, :, 3] > 96)
    if bg[3] < 96:
        mask = a[:, :, 3] > 96
    require(0.002 < mask.mean() < 0.93, "Use one silhouette on a plain background")
    return metric(Image.fromarray((mask * 255).astype("uint8"))), im


def views(tri, colors, art, index, reference_data):
    eye = art.get("eye", [1.1, -1.7, 0.93])
    require(
        len(eye) == 3 and np.isfinite(eye).all() and np.linalg.norm(eye) > 0,
        "Invalid camera",
    )
    canvas = Image.new("RGB", (960, 640), "#f3f6f5")
    masks = []
    for i, (direction, x, y, w) in enumerate(
        [(eye, 0, 0, 640), ([0, -1, 0], 640, 0, 320), ([0, 0, 1], 640, 320, 320)]
    ):
        image, mask = pose(tri, colors, direction, w)
        if i == 0 and art.get("roll"):
            angle = float(art["roll"])
            require(abs(angle) <= 360, "Invalid camera roll")
            image = image.rotate(
                angle,
                resample=Image.Resampling.BICUBIC,
                expand=True,
                fillcolor="#f3f6f5",
            ).resize((w, w))
            mask = mask.rotate(angle, expand=True)
        canvas.paste(image, (x, y))
        masks.append(metric(mask))
    a, aspect = masks[1]
    result = dict(aspect=round(aspect, 3), fill=round(float(a.mean()), 3))
    ratio = float(art["aspect"])
    require(0.05 <= ratio <= 20, "Target front width / height required")
    cost = abs(math.log(aspect / ratio)) + abs(a.mean() - float(art.get("fill", 0.7)))
    if reference_data:
        (b, r), photo = reference_data
        similarity = float((a & b).sum() / (a | b).sum())
        result.update(
            referenceOverlap=round(similarity, 4), referenceAspect=round(r, 3)
        )
        cost += 2 * (1 - similarity) + abs(math.log(aspect / r))
        if similarity > 0.96 and abs(math.log(aspect / r)) < 0.035:
            result["flag"] = "Nearly identical front outline. Review originality."
            cost += 0.5
    if "fidelity" in art:
        import fidelity

        canvas = fidelity.compare(reference_data, masks, canvas, result)
        result.pop("flag", None)
        cost = 1 - result["referenceOverlap"] + result["aspectError"]
    data = Path(f"concept{index}.png")
    canvas.save(data)
    result.update(
        image=hashlib.sha256(data.read_bytes()).hexdigest(),
        deviation=round(float(cost), 5),
    )
    return result, masks


def materials(plates, colors, stocks):
    # Core 3MF base materials, retaining named, separately editable objects.
    for path in [*Path("Plates").glob("*.3mf"),*Path("Breakaway").glob("*.3mf")]:
        with zipfile.ZipFile(path) as src:
            data = {n: src.read(n) for n in src.namelist()}
        key = "3D/3dmodel.model"
        xml = data[key].decode()
        names = re.findall(r'<object id="\d+" type="model" name="([^"]+)">', xml)
        palette = []
        for i, name in enumerate(names):
            old = f'type="model" name="{name}"'
            xml = xml.replace(old, old + f' pid="900" pindex="{i}"')
            palette.append(
                f'<base name="{stocks[name]} {name}" displaycolor="{colors[name]}FF"/>'
            )
        data[key] = xml.replace(
            "<resources>",
            '<resources><basematerials id="900">'
            + "".join(palette)
            + "</basematerials>",
        ).encode()
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
            for n, b in data.items():
                out.writestr(n, b)


def dress(parts, report, art, style):
    colors = report.setdefault("colors", {})
    stocks = {}
    for k in parts:
        colors[k] = style.get("colors", {}).get(
            k, colors.get(k, art.get("color", "#2f6874"))
        )
        rgb(colors[k])
        mat = style.get("materials", {}).get(k, art.get("material", "PLA"))
        require(re.fullmatch("[A-Za-z0-9 ._-]{1,28}", mat), "Invalid material label")
        stocks[k] = mat
    require(
        set(style.get("colors", {})) | set(style.get("materials", {})) <= parts.keys(),
        "Unknown palette part",
    )
    report["materials"] = stocks


def explore(q, auto, build):
    import copy

    art = json.loads(q["art"])
    if "fidelity" in art:
        import fidelity

        fidelity.validate(q, art)
        if "rebuilds" in art:
            import copy

            changes = art.pop("rebuilds")
            require(
                isinstance(changes, list)
                and 1 <= len(changes) <= 3
                and "appraisal" not in q,
                "Use up to three alternate constructions",
            )
            attempts = []
            for variant in [art["concepts"][0]] + changes:
                candidate = dict(art, concepts=[variant])
                sig = fidelity.signature(candidate)
                require(
                    sig not in [h["construction"] for h in attempts],
                    "Supply different constructions",
                )
                trial = dict(q, art=json.dumps(candidate, separators=(",", ":")))
                trial["art"] = json.dumps(dict(candidate, reconstructionLog=attempts))
                try:
                    result = explore(trial, auto, build)
                except ValueError as exc:
                    attempts.append(dict(construction=sig, error=str(exc)[:155]))
                    continue
                gate = result["artwork"]["fidelity"]
                if gate["outline"] or variant is changes[-1]:
                    return result
                attempts.append(
                    dict(
                        construction=sig,
                        outline=False,
                        overlap=result["artwork"]["concepts"][0]["referenceOverlap"],
                    )
                )
            raise ValueError("No replacement passed geometry. " + str(attempts)[-220:])
    studio, cards = None, []
    if "creative" in art:
        import creative

        studio, cards = creative.prepare(q, art)
    choices = art["concepts"]
    pick = q.get("pick", 0)
    require(
        q["kind"] in ("custom", "iris", "form")
        and 1 <= len(choices) <= 4
        and type(pick) == int
        and 0 <= pick <= len(choices),
        "Choose 1 to 4 concepts and valid selection",
    )
    require(
        1 <= len(art["brief"]) <= 420 and len(art.get("gauges", [])) <= 16,
        "Check brief or gauges",
    )
    require(
        isinstance(art["brief"], str)
        and isinstance(art.get("critique", ""), str)
        and len(art.get("critique", "")) <= 420,
        "Use a short design note",
    )
    require(
        0 < float(art.get("fill", 0.7)) <= 1
        and all(isinstance(c, dict) for c in choices),
        "Check fill ratio and design choices",
    )
    require(
        all(isinstance(x, str) and len(x) <= 500 for x in art.get("instructions", [])),
        "Short assembly instructions required",
    )
    ref = reference("reference.png") if q.get("reference") else None
    outlines = []
    for i, style in enumerate(choices, 1):
        if studio and pick and i != pick:
            continue
        try:
            title = style["name"]
            require(
                isinstance(title, str) and 1 <= len(title) <= 55,
                "Short concept name required",
            )
            require(isinstance(style.get("features", []), list), "Check features")
            live.emit(f"Concept {i} of {len(choices)}")
            ctx = dict(art=copy.deepcopy(art), style=style, index=i, reference=ref)
            report = build(copy.deepcopy(q), auto, ctx)
            card = dict(
                name=title,
                index=i,
                **ctx["metrics"],
                colors=report["colors"],
                materials=report["materials"],
            )

            def likeness(other):
                return np.mean(
                    [
                        float((a & b).sum() / (a | b).sum())
                        * math.exp(-abs(math.log(x / y)))
                        for (a, x), (b, y) in zip(ctx["masks"], other)
                    ]
                )

            if outlines:
                card["closest"] = round(max(map(likeness, outlines)), 4)
                require(
                    card["closest"] < 0.998,
                    "Duplicate shape. Change the geometry, not only colour.",
                )
            outlines.append(ctx["masks"])
            shutil.copyfile("Assembly.step", f"choice{i}.step")
            shutil.copyfile("Print.zip", f"choice{i}.zip")
            if studio and pick:
                require(
                    cards[i - 1]["image"] != card["image"],
                    "No visible change in CAD renders",
                )
                cards[i - 1] = card
            else:
                cards.append(card)
        except Exception as exc:
            if studio:
                raise ValueError(f"{i} {style.get('name')}: {exc}") from exc
            cards.append(
                dict(
                    name=str(style.get("name", "Invalid"))[:55],
                    index=i,
                    reason=str(exc)[:155],
                )
            )
        finally:
            for folder in ("STEP", "STL", "Plates", "Breakaway"):
                if Path(folder).exists():
                    shutil.rmtree(folder)
    viable = [c for c in cards if "image" in c and (not pick or c["index"] == pick)]
    require(
        viable,
        "No accepted concept. " + " | ".join(str(c.get("reason", "")) for c in cards),
    )
    best = viable[0] if studio else min(viable, key=lambda c: c["deviation"])
    i = best["index"]
    shutil.copyfile(f"choice{i}.step", "Assembly.step")
    with (
        zipfile.ZipFile(f"choice{i}.zip") as src,
        zipfile.ZipFile("Print.zip", "w", zipfile.ZIP_DEFLATED) as out,
    ):
        report = json.loads(src.read("Report.json"))
        report["artwork"] = dict(
            brief=art["brief"],
            concepts=cards,
            chosen=i,
            automatic=not pick and not studio,
            critique=art.get("critique", ""),
            reference=q.get("reference"),
        )
        if "fidelity" in art:
            status = fidelity.verdict(q, art, best)
            report["artwork"]["fidelity"] = status
            report["spec"].pop("appraisal", None)
            report["accepted"] = status["visual"]
            out.write(
                "reference.png",
                "Reference."
                + (
                    "png"
                    if Path("reference.png").read_bytes()[:1] == b"\x89"
                    else "jpg"
                ),
            )
        if studio:
            studio["provisional"] = studio["round"] < 2
            if studio["round"]:
                studio["history"][-1]["after"] = best["image"]
            report["artwork"]["studio"] = studio
            out.write("Studies.png")
        for k in src.namelist():
            if k != "Report.json":
                out.writestr(k, src.read(k))
        out.writestr("Report.json", json.dumps(report, indent=2))
        out.writestr("Design.json", json.dumps(art, indent=2))
        out.writestr("Materials.json", json.dumps(report["materials"], indent=2))
        for source in sorted(Path(".").glob("source[0-9]*.json")):
            out.write(source, "Sources/" + source.name)
        for c in cards:
            if "image" in c:
                out.write(f"concept{c['index']}.png")
    report.pop("sweep", None)
    return report
