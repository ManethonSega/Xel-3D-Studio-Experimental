"""Bounded construction studies and revision-bound visual review. No network or AI client."""

import hashlib, json, math, re, itertools
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from artwork import require, form, metric, pose, scalar, mesh_of, live


def study(style, art):
    p = {**art.get("parameters", {}), **style["parameters"]}
    mesh = {}
    features = style["features"]
    require(1 <= len(features) <= 36, "Check family features")
    for j, op in enumerate(features):
        # Exclude functional interfaces and identical common geometry from the shape score.
        if op.get("type") == "helix":
            continue
        shape = form(op, p)
        count = op.get("repeat", 1)
        require(type(count) == int and 1 <= count <= 48, "Invalid repetition")
        for k in range(count):
            tool = shape.rotate((0, 0, 0), (0, 0, 1), k * 360 / count) if k else shape
            if "shift" in op:
                tool = tool.translate(tuple(scalar(v, p) for v in op["shift"]))
            mesh[j, k] = mesh_of(tool)
    require(mesh, "Missing study geometry")
    colors = {k: "#336961" if features[k[0]]["op"] != "cut" else "#ce8546" for k in mesh}
    masks = []
    for eye in ([0, -1, 0], [0, 0, 1], [1, -1.7, 0.91]):
        img, mask = pose(mesh, colors, eye, 146)
        masks.append(metric(mask))
    return img, masks


def likeness(a, b):
    return float(
        np.mean(
            [
                (m & n).sum() / (m | n).sum() * math.exp(-abs(math.log(x / y)))
                for (m, x), (n, y) in zip(a, b)
            ]
        )
    )


def shortlist(art):
    cfg = art["creative"]
    n = cfg.get("count", 9)
    mood = cfg.get("preference", "balanced")
    groups = sorted(art["concepts"], key=lambda x: x["name"])
    require(
        type(n) == int and 8 <= n <= 12 and 3 <= len(groups) <= min(6, n // 2),
        "Use 8 to 12 studies and 3 to 6 construction families",
    )
    require(mood in ("restrained", "balanced", "expressive"), "Choose a design preference")
    studies = []

    def signature(style):
        return tuple(
            sorted(
                set(
                    (
                        op["op"],
                        op.get("type", "cad"),
                        tuple(re.findall(r"\.(\w+)\(", op.get("program", ""))),
                    )
                    for op in style["features"]
                )
            )
        )

    require(
        all(isinstance(x["name"], str) and 1 <= len(x["name"]) <= 55 for x in groups),
        "Short family names required",
    )
    require(len({x["name"] for x in groups}) == len(groups), "Duplicate family name")
    columns = 3 if n == 9 else 4
    dx = 216 if n == 9 else 166
    sheet = Image.new("RGB", (columns * dx, math.ceil(n / columns) * 195), "#f3f6f5")
    draw = ImageDraw.Draw(sheet)
    for i in range(n):
        live.emit(f"Form study {i + 1} of {n}")
        g = i % len(groups)
        group = groups[g]
        u = (i // len(groups)) / ((n - 1 - g) // len(groups))
        params = dict(group.get("parameters", {}))
        require(1 <= len(group["ranges"]) <= 12, "Bound each study")
        for key, (a, b) in group["ranges"].items():
            require(-10000 <= a < b <= 10000, "Invalid design interval")
            params[key] = round(a + (b - a) * u, 5)
        style = dict(group, parameters=params)
        img, masks = study(style, art)
        x, y = i % columns * dx, i // columns * 195
        sheet.paste(img, (x + (dx - 146) // 2, y))
        draw.text((x + 9, y + 149), f"{i + 1:02}  " + group["name"][:19], fill="#163f44")
        draw.text(
            (x + 9, y + 166),
            f"{next(iter(group['ranges']))[:12]}  {params[next(iter(group['ranges']))]:g}",
            fill="#486e71",
        )
        studies.append((style, signature(style), masks, u))
    links = {
        (i, j): likeness(a[2], b[2])
        for (i, a), (j, b) in itertools.combinations(enumerate(studies), 2)
    }
    threshold = float(np.clip(np.median(list(links.values())) + 0.075, 0.86, 0.956))
    best = None
    for trio in itertools.combinations(range(n), 3):
        if len({studies[i][1] for i in trio}) != 3:
            continue
        overlaps = [links[k] for k in itertools.combinations(trio, 2)]
        if max(overlaps) >= threshold:
            continue
        preference = np.mean(
            [
                abs(studies[i][3] - ["restrained", "balanced", "expressive"].index(mood) / 2)
                for i in trio
            ]
        )
        score = float(max(overlaps) + np.mean(overlaps) * 0.45 + preference * 0.45)
        # Outside balanced mode, meet the requested direction first among
        # admissible trios. Let shape separation break any remaining tie.
        score = (0.0 if mood == "balanced" else float(preference), score)
        if best is None or score < best[0]:
            best = (score, trio, overlaps)
    require(best, "Need three visually distinct constructions. Change profiles or operations.")
    _, ids, scores = best
    for i in ids:
        x, y = i % columns * dx, i // columns * 195
        draw.rectangle((x + 2, y + 2, x + dx - 3, y + 191), outline="#117569", width=2)
    sheet.save("Studies.png")
    art["concepts"] = [studies[i][0] for i in ids]
    return dict(
        round=0,
        preference=mood,
        studies=[dict(name=s["name"], parameters=s["parameters"]) for s, *_ in studies],
        selected=[i + 1 for i in ids],
        threshold=round(threshold, 5),
        similarities=scores,
        sheet=hashlib.sha256(Path("Studies.png").read_bytes()).hexdigest(),
        history=[],
    )


def note(v):
    require(isinstance(v, str) and 12 <= len(v.strip()) <= 350, "Give a specific visual reason")
    return v


def prepare(q, art):
    def sample():
        originals = art["concepts"]
        result = shortlist(art)
        art["alternates"] = [
            c for c in originals if c["name"] not in [f["name"] for f in art["concepts"]]
        ]
        return result

    if not Path("prior.json").exists():
        require(not q.get("pick") and "appraisal" not in q, "Review the rendered finalists first")
        studio = sample()
        cards = []
    else:
        prev = json.loads(Path("prior.json").read_text())
        studio = prev["studio"]
        cards = prev["concepts"]
        review = json.loads(q.pop("appraisal"))
        require(
            studio["round"] < 3 and review["images"] == [c["image"] for c in cards],
            "Review current renders only, up to three refinements",
        )
        if "preference" in review:
            require(
                not studio["round"] and review["preference"] != studio["preference"],
                "Change the preference before review",
            )
            art["creative"]["preference"] = review["preference"]
            art["concepts"] += art.pop("alternates", [])
            studio = sample()
            q["art"] = json.dumps(art, separators=(",", ":"))
            studio.update(state="Compare finalists")
            return studio, []
        if not studio["round"]:
            votes = [0, 0, 0]
            reasons = set()
            require(len(review["pairs"]) == 3, "Compare every pair")
            for (a, b), decision in zip([(1, 2), (1, 3), (2, 3)], review["pairs"]):
                w = decision["winner"]
                require(type(w) == int and w in (a, b), "Choose a member of the pair")
                votes[w - 1] += 1
                reasons.add(note(decision["why"]))
            require(len(reasons) == 3, "Explain each comparison separately")
            pick = review.get("choice", votes.index(max(votes)) + 1)
            require(type(pick) == int and 1 <= pick <= 3, "Choose a finalist")
            if max(votes) == 1 or votes[pick - 1] != max(votes):
                note(review.get("override"))
            studio.update(pairs=review["pairs"], votes=votes, override=review.get("override", ""))
        else:
            pick = prev["chosen"]
        style = art["concepts"][pick - 1]
        q["pick"] = pick
        art["critique"] = note(review["critique"])
        require(review["parameters"], "Revise the geometry")
        require(
            any(style["parameters"].get(k) != v for k, v in review["parameters"].items()),
            "Change a design parameter",
        )
        for k, v in review["parameters"].items():
            lo, hi = style["ranges"][k]
            require(lo <= scalar(v, {}) <= hi, "Stay within protected parameter bounds")
            style["parameters"][k] = v
        studio["history"].append(
            dict(
                before=cards[pick - 1]["image"],
                choice=pick,
                critique=art["critique"],
                parameters=style["parameters"].copy(),
                **{k: note(review[k]) for k in ["silhouette", "proportion", "detail"]},
            )
        )
        studio["round"] += 1
    studio["state"] = ["Compare finalists", "Refine again", "Reviewed", "Reviewed"][studio["round"]]
    q["art"] = json.dumps(art, separators=(",", ":"))
    require(len(q["art"].encode()) <= 65536, "Shorten the design for revision storage")
    return studio, cards


def gear(op, p):
    from gears import Spur, polar
    import cadquery as cq

    n, h = [scalar(op[k], p) for k in ["teeth", "height"]]
    require(n.is_integer() and 6 <= n <= 100 and 0.5 <= h <= 60, "Gear dimensions")
    n = int(n)
    if op["type"] == "spur":
        m, j = scalar(op["module"], p), scalar(op["backlash"], p)
        require(n >= 12 and 0.5 <= m <= 4 and 0 <= j < m, "Check gear data")
        wire = Spur(n, m, j, phase=math.radians(scalar(op.get("phase", 0), p))).wire()
        return cq.Solid.extrudeLinear(wire, [], (0, 0, h))
    r, d = scalar(op["radius"], p), scalar(op["depth"], p)
    require(3 <= r <= 150 and 0 < d < r / 2, "Check tooth depth")
    pts = [
        polar(r + d * (1 - t / 6), math.tau * (i + t / 6) / n) for i in range(n) for t in range(7)
    ]
    return cq.Workplane("XY").polyline(pts).close().extrude(h).val()


def lighting(tri, rays):
    # Ray/triangle occlusion at a point emitter. No photometric material model.
    t = tri[rays["part"]]
    require(0 < len(rays["elevations"]) <= 8 and len(t) <= 600000, "Ray budget")
    # Keep one bit per ray across batches. A ray crossing multiple batches counts once.
    hits = np.zeros((len(rays["elevations"]),72),dtype=bool)
    for start in range(0,len(t),50000):
        _cast_batch(t[start:start+50000], rays, hits)
    return [dict(elevation=e, rays=72, intercepted=int(row.sum()))
            for e,row in zip(rays["elevations"],hits)]


def _cast_batch(t, rays, hits):
    a, b, c = t.transpose(1, 0, 2)
    u, v = b - a, c - a
    w = np.array(rays["origin"]) - a
    q = np.cross(w, u)
    for row,elevation in zip(hits,rays["elevations"]):
        e = math.radians(elevation)
        for index, az in enumerate(np.linspace(0, math.tau, 72, endpoint=False)):
            if row[index]:
                continue
            d = np.array([math.cos(e) * math.cos(az), math.cos(e) * math.sin(az), math.sin(e)])
            h = np.cross(d, v)
            dot = lambda x, y: np.einsum("ij,ij->i", x, y)
            det = dot(u, h)
            mask = abs(det) > 1e-10
            inv = np.divide(1.0, det, out=np.zeros_like(det), where=mask)
            x, y = dot(w, h) * inv, (q @ d) * inv
            row[index] = int(np.any(mask & (x >= 0) & (y >= 0) & (x + y <= 1) & (dot(v, q) * inv > 0)))


def check(tri, art, report):
    from motion import Sweep, turn, shift
    from linkage import move

    if "rays" in art:
        report["occlusion"] = lighting(tri, art["rays"])
    cfg = art.get("drive")
    if cfg is None:
        return
    ops = {f["part"]: f for f in art["features"] if f.get("type") in ["spur", "saw"]}
    sweep = Sweep(tri)
    sources = cfg["groups"]
    require(1 <= len(sources) <= 16, "Check coupled groups")
    groups = {k: i for i, row in enumerate(sources) for k in row}
    require(
        len(groups) == sum(map(len, sources)) and groups.keys() <= tri.keys(), "Invalid rigid group"
    )
    centers = [np.array(ops[g[0]].get("shift", [0, 0, 0])) for g in sources]
    origin = centers[0]
    ratios = [1.0]
    for i, (a, b) in enumerate(cfg.get("meshes", [])):
        x, y = ops[a], ops[b]
        require(
            groups[a] == i
            and groups[b] == i + 1
            and x["type"] == y["type"] == "spur"
            and x["module"] == y["module"],
            "Check mesh order and gear module",
        )
        distance = (x["teeth"] + y["teeth"]) * x["module"] / 2
        require(
            abs(np.linalg.norm((centers[i] - centers[i + 1])[:2]) - distance) < 0.001,
            "Pitch circles must meet",
        )
        for k in [a, b]:
            require(np.allclose(ops[k]["shift"][:2], centers[groups[k]][:2]), "Check wheel centers")
        require(
            min(f["shift"][2] + f["height"] for f in (x, y)) - max(f["shift"][2] for f in (x, y))
            > 0,
            "Missing axial engagement",
        )
        ratios.append(-ratios[-1] * x["teeth"] / y["teeth"])
    require(len(ratios) == len(sources), "Unbound drive group")
    travel = cfg["degrees"]
    require(0 < travel <= 4320, "Travel out of range")
    steps = min(1440, max(96, math.ceil(travel / 2)))
    info = dict(ratios=ratios, poses=steps + 1)
    if "catch" in cfg:
        lock = cfg["catch"]
        pawl = lock["part"]
        tooth = ops[sources[0][0]]
        require(
            tooth["type"] == "saw"
            and abs(travel * tooth["teeth"] - 360) < 0.001
            and pawl in tri
            and pawl not in groups,
            "Check index angle and follower",
        )
        vector = np.array(lock["lift"])
        force = lock["torqueNmm"] / tooth["radius"]
        ro, ri = lock["shaftRadii"]
        require(0 <= ri < ro and force > 0 and lock["area"] > 0, "Check torque assumptions")
        stress = 2 * lock["torqueNmm"] * ro / (math.pi * (ro**4 - ri**4))
        shear = force / lock["area"]
        require(max(stress, shear) <= lock["allowableMPa"], "Estimated shear over supplied limit")
        require(
            sweep.hits({sources[0][0]: turn(origin, -travel * 0.16)}, only=[(sources[0][0], pawl)]),
            "Missing reverse engagement",
        )
        info.update(blocked=True, forceN=force, shaftMPa=stress, shearMPa=shear)
        frames = []
    for t in np.linspace(0, 1, steps + 1):
        rotations = {k: turn(centers[i], travel * t * ratios[i]) for k, i in groups.items()}
        if "catch" in cfg:
            # Smallest sampled sliding displacement clearing the rotating profile.
            for u in np.linspace(0, 1, 41):
                rotations[pawl] = shift(vector * u)
                if not sweep.hits(rotations, only=[(sources[0][0], pawl)]):
                    break
            frames.append([float(t), 0, *(vector * u).tolist()])
        hit = sweep.hits(rotations, groups=groups)
        require(not hit, f"Blocked at {travel * t:g} degrees: {hit}")
    if "catch" in cfg:
        require(
            frames[0][2:] == frames[-1][2:] == [0, 0, 0]
            and any(x[2:] != [0, 0, 0] for x in frames),
            "Follower cannot reset",
        )
        report["motions"][pawl] = dict(move(), frames=frames)
    for k, i in groups.items():
        report["motions"][k] = move(travel * ratios[i], *centers[i][:2].tolist())
    info["checks"] = sweep.count
    report["coupling"] = info
    report["driver"] = dict(label="Input", unit="°", span=travel, seconds=8, loop=False, initial=0)
