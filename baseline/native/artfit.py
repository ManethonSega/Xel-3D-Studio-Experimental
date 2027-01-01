"""Fit a dimensioned specification to immutable views, independently of product type."""

import copy, json
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
from scipy.ndimage import binary_fill_holes, distance_transform_edt
from scipy.stats import qmc
from skimage.metrics import structural_similarity
from mechanics import require
import direction, live

cv.setNumThreads(1)


def calibrate(v, size):
    cam = v.get("camera")
    if cam is None:
        return None
    xyz = np.array(cam["xyz"], np.float64)
    uv = np.array(cam["pixels"], np.float64)
    f = cam["focalPx"]
    require(
        6 <= len(xyz) <= 32
        and xyz.shape == (len(uv), 3)
        and uv.shape == (len(xyz), 2)
        and 1 <= f <= 1e5
        and np.linalg.matrix_rank(xyz - xyz.mean(0)) == 3,
        "Provide six or more noncoplanar points and a focal length in pixels",
    )
    K = np.array([[f, 0, size[0] / 2], [0, f, size[1] / 2], [0, 0, 1.0]], float)
    ok, r, t = cv.solvePnP(xyz, uv, K, None)
    require(ok, "Camera fit failed")
    pred = cv.projectPoints(xyz, r, t, K, None)[0][:, 0, :]
    error = np.sqrt(np.mean(np.sum((uv - pred) ** 2, axis=1)))
    require(
        error <= max(2, 0.01 * max(size))
        and (xyz @ cv.Rodrigues(r)[0].T + t.ravel())[:, 2].min() > 0,
        "Check the camera correspondences",
    )
    return dict(
        rotation=cv.Rodrigues(r)[0].tolist(),
        translation=t.ravel().tolist(),
        focalPx=f,
        rmsPx=round(float(error), 4),
    )


def project(tris, cam):
    xyz = tris @ np.array(cam["rotation"]).T + cam["translation"]
    z = xyz[:, :, 2].copy()
    require(z.min() > 0, "Geometry behind lens")
    xyz[:, :, :2] *= cam["focalPx"] / z[:, :, None]
    xyz[:, :, 2] = np.median(z) ** 2 / z
    return xyz


def aligned(im, mask, labels=False):
    im = im.resize(mask.size).crop(mask.getbbox())
    tile = ImageOps.contain(
        im, (178, 178), Image.Resampling.NEAREST if labels else Image.Resampling.BOX
    )
    out = Image.new("I" if labels else "RGB", (180, 180), 0 if labels else "white")
    out.paste(tile, ((180 - tile.width) // 2, (180 - tile.height) // 2))
    return np.array(out)


def features(im, m):
    gray = cv.cvtColor(im, cv.COLOR_RGB2GRAY)
    edge = (cv.Canny(gray, 35, 90) > 0) & (distance_transform_edt(m) > 2)
    corners = cv.goodFeaturesToTrack(gray, 24, 0.04, 7, mask=m.astype("uint8"))
    contour = max(
        cv.findContours(m.astype("uint8"), cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE)[0],
        key=cv.contourArea,
    )
    pts = cv.approxPolyDP(contour, 1.6, True)[:, 0, :].astype(float)
    vec = pts - np.roll(pts, 1, axis=0)
    angles = np.unwrap(np.arctan2(vec[:, 1], vec[:, 0]))
    turns = np.abs(np.angle(np.exp(1j * (angles - np.roll(angles, 1)))))
    holes = binary_fill_holes(m) ^ m
    rhythm = np.abs(np.fft.rfft(edge.sum(0)))[1:25]
    y, x = np.nonzero(m)
    return (
        edge,
        holes,
        dict(
            landmarks=(
                []
                if corners is None
                else (corners[:, 0, :].astype(float) / 180).round(3).tolist()
            ),
            bends=pts[turns > 0.45].astype(int).tolist(),
            curvature=round(float(turns.sum()), 3),
            symmetry=round(float((m & np.fliplr(m)).sum() / m.sum()), 4),
            aspect=round(float((np.ptp(x) + 1) / (np.ptp(y) + 1)), 4),
            repeats=int(np.argmax(rhythm) + 1) if rhythm.any() else 0,
            voids=int(cv.connectedComponents(holes.astype("uint8"))[0] - 1),
            detailPixels=int(edge.sum()),
        ),
    )


def similarity(a, b):
    if not a.any() or not b.any():
        return float(a.any() == b.any())
    d = np.r_[distance_transform_edt(~a)[b], distance_transform_edt(~b)[a]]
    return float(np.mean(np.exp(-d / 5)))


def measure(view, cam, im, mask, model, sil, labels, names, a, b, atlas, index):
    x = aligned(im.convert("RGB"), mask)
    y = aligned(model, sil)
    ids = aligned(labels, sil, True)
    x[~a] = 255
    y[~b] = 255
    e, h, ref = features(x, a)
    f, g, cad = features(y, b)
    edge = similarity(e, f)
    void = float((g & h).sum() / (g | h).sum()) if (g | h).any() else 1.0
    components = []
    for c in view.get("components", []):
        l, t, r, d = c["box"]
        require(
            0 <= l < r <= 1
            and 0 <= t < d <= 1
            and c["parts"]
            and 0 < c["minimum"] <= 1,
            "Specify named component, region and minimum coverage",
        )
        box = np.zeros_like(a)
        box[round(180 * t) : round(180 * d), round(180 * l) : round(180 * r)] = True
        obj = np.isin(
            ids, [j + 1 for j, name in enumerate(names) if name in c["parts"]]
        )
        target = a & box
        require(target.any(), "No artwork at component")
        coverage = float((target & obj).sum() / target.sum())
        components.append(
            dict(
                name=c["name"],
                coverage=round(coverage, 4),
                passed=coverage >= c["minimum"],
            )
        )
    # Occlusion makes this 2-D attribution provisional. Empty pixels have no owner.
    hints=[]
    if atlas is not None:
        for i,name in enumerate(names,1):
            owner=ids==i
            excess=owner & b & ~a
            mismatch=owner & a & b & (e ^ f)
            count=int(excess.sum()+mismatch.sum())
            if count:
                yy,xx=np.nonzero(excess|mismatch)
                hints.append(dict(part=name,excess=int(excess.sum()),detail=int(mismatch.sum()),
                                  center=[round(float(xx.mean()/180),3),round(float(yy.mean()/180),3)]))
        hints.sort(key=lambda t:t['excess']+t['detail'],reverse=True)
    shape = min(ref["aspect"], cad["aspect"]) / max(ref["aspect"], cad["aspect"])
    material = 1 - np.linalg.norm(x[a].mean(0) - y[b].mean(0)) / 442
    continuity = 1 - abs(ref["curvature"] - cad["curvature"]) / max(
        1, ref["curvature"], cad["curvature"]
    )
    structure = structural_similarity(x, y, channel_axis=2, data_range=255)
    if atlas is not None:
        heat = np.full_like(x, 245)
        heat[a & b] = [193, 218, 213]
        heat[a & ~b] = [233, 89, 37]
        heat[b & ~a] = [39, 109, 193]
        heat[(e ^ f) & a & b] = [135, 44, 156]
        heat[e & f] = [28, 67, 65]
        for j, tile in enumerate((x, y, heat)):
            atlas.paste(Image.fromarray(tile), (j * 180, index * 180))
    return dict(
        reference=ref,
        cad=cad,
        camera=cam or "orthographic",
        components=components,
        discrepancy=hints[:6],
        quality={
            k: round(float(v), 5)
            for k, v in dict(
                detail=edge,
                negativeSpace=void,
                material=material,
                continuity=continuity,
                coherence=shape,
                proportions=np.mean([shape] + [c["coverage"] for c in components]),
                structure=structure,
            ).items()
        },
    )


def quality(views):
    q = {
        k: float(np.mean([v["quality"][k] for v in views])) for k in views[0]["quality"]
    }
    q["silhouette"] = float(np.mean([v["overlap"] for v in views]))
    q["coherence"] = min(v["quality"]["coherence"] for v in views)
    return q


def rank(views):
    q = quality(views)
    return round(
        0.45 * direction.rank(views)
        + 0.15 * q["proportions"]
        + 0.10 * q["structure"]
        + 0.10 * q["detail"]
        + 0.07 * q["negativeSpace"]
        + 0.05 * q["continuity"]
        + 0.05 * q["coherence"]
        + 0.03 * q["material"],
        6,
    )


def assign(plan, values=None):
    forms = copy.deepcopy(plan["forms"])
    variables = plan["direction"]["design"]["variables"]
    initial = []
    seen = set()
    for i, var in enumerate(variables):
        lo, hi = var["range"]
        require(
            -2000 <= lo < hi <= 2000 and var["source"] in ("inferred", "design"),
            "Declare dimension limits and source",
        )
        for form, path in var["targets"]:
            obj = next(f["shape"] for f in forms if f["name"] == form and "part" in f)
            require(
                not (
                    obj.get("type") == "equation"
                    and path[0] == "parameters"
                    and (
                        path[-1] != "value"
                        or obj["parameters"][path[1]]["source"]
                        not in ("inferred", "design")
                    )
                ),
                "Do not vary fixed dimensions or ranges",
            )
            key = (form, *path)
            require(
                key not in seen and 1 <= len(path) <= 6,
                "Each control requires a unique path",
            )
            seen.add(key)
            for k in path[:-1]:
                obj = obj[k]
            value = obj[path[-1]]
            require(
                type(value) in (float, int) and lo <= value <= hi,
                "Dimension outside brief",
            )
            if len(initial) == i:
                initial.append(value)
            require(value == initial[i], "Linked dimensions must start equal")
            if values is not None:
                require(lo <= values[i] <= hi, "Trial outside design range")
                obj[path[-1]] = values[i]
        require(len(initial) == i + 1, "Bind each dimension to a mounted surface")
    return initial if values is None else forms


def search(plan, make):
    import reconstruct

    import intent
    design=plan["direction"]["design"]
    if "brief" in design:
        origin=intent.compile_brief(plan)
        if design["brief"]["mode"]!="Replicate":
            return intent.search(plan,make,origin)
        require(not design["brief"].get("pins"),"For replication use fixed forms and reconstruction locks")
    reconstruct.validate(plan)
    spec = plan["direction"]
    d = spec["design"]
    n = 8 if plan.get("sculpt") else d.get("count", 12)
    variables = d["variables"]
    require(
        type(n) == int
        and (8 if plan.get("sculpt") else 12) <= n <= 24
        and 2 <= len(variables) <= 12
        and len(spec["views"]) >= 2
        and len(d["scale"].strip()) >= 5,
        "Specify scale, two views, 2 to 12 dimensions and 12 to 24 samples",
    )
    require(
        not any(k in spec for k in ["alternatives", "tune", "select"]),
        "Use one search method",
    )
    initial = assign(plan)
    if "critique" in d:
        note = d["critique"]
        require(
            12 <= len(note["reason"].strip()) <= 500
            and len(note["values"]) == len(initial),
            "Record critique and proposed dimensions",
        )
        require(initial != note["values"], "Apply a measurable correction")
        assign(plan, note["values"])
        initial = note["values"]
    low, high = np.asarray([v["range"] for v in variables]).T
    cards = []
    cache = {}
    viewsByID = {}
    samples = qmc.LatinHypercube(len(low), seed=27).random(n - 1)

    def trial(x, stage):
        values = np.clip(np.round(x, 6), low, high).tolist()
        idx = len(cards) + 1
        card = dict(index=idx, values=values, stage=stage)
        cards.append(card)
        try:
            live.emit(f"Fitting exterior {idx} of {n+6}")
            forms = assign(plan, values)
            model = make(dict(plan, forms=forms), plan["reference"], cache)
            mounted = {f["name"]: f.get("part", f["name"]) for f in forms}
            views = direction.compare(spec, model.mesh, model.colors, mounted=mounted)
            card.update(
                rank=rank(views),
                overlap=[v["overlap"] for v in views],
                passed=all(v["passed"] for v in views),
            )
            viewsByID[idx] = model.view(model.mesh, model.colors).resize((156, 156))
        except Exception as exc:
            card.pop("rank", None)
            card["error"] = str(exc)[:155]

    def leaders():
        valid = sorted(
            (c for c in cards if "rank" in c),
            key=lambda c: (c["passed"], c["rank"]),
            reverse=True,
        )
        picked = []
        for c in valid:
            if all(c["values"] != other["values"] for other in picked):
                picked.append(c)
            if len(picked) == 3:
                break
        require(
            len(picked) == 3,
            "Need three valid candidates. "
            + str(
                next((v.get("error") for v in cards if "error" in v), "Check ranges")
            ),
        )
        return picked

    trial(initial, "brief")
    for x in low + samples * (high - low):
        trial(x, "explore")
    rng = np.random.default_rng(42)
    for winner in ([] if plan.get("sculpt") else leaders()):
        delta = (
            (high - low)
            * rng.uniform(0.035, 0.12, len(low))
            * rng.choice([-1, 1], len(low))
        )
        for sign in (-1, 1):
            trial(winner["values"] + sign * delta, "refine " + str(winner["index"]))
    shortlist = leaders()
    index = shortlist[0]["index"]
    sheet = Image.new("RGB", (960, 198 * ((len(cards) + 4) // 5)), "#eef4f3")
    draw = ImageDraw.Draw(sheet)
    for j, c in enumerate(cards):
        x, y = j % 5 * 192, j // 5 * 198
        i = j + 1
        if i in viewsByID:
            sheet.paste(viewsByID[i], (x + 18, y + 6))
        if c in shortlist:
            draw.rectangle(
                (x + 1, y + 1, x + 190, y + 196),
                outline="#08776a" if i == index else "#de892a",
                width=4,
            )
        draw.text(
            (x + 13, y + 166),
            str(i) + "   " + (f'{c["rank"]:.3f}' if "rank" in c else "Rejected"),
            font=ImageFont.load_default(size=17),
            fill="#193d48",
        )
    sheet.save("Choices.png")
    plan["forms"] = assign(plan, shortlist[0]["values"])
    plan["selection"] = dict(
        index=index,
        manual=False,
        cards=cards,
        shortlist=shortlist,
        choices=direction.digest("Choices.png"),
    )


def adjust(plan, parent, finalists, config):
    """If re-sectioning was rejected, vary one original bounded control."""
    values = list(parent["values"])
    allowed = set(config["forms"])
    options = []
    for i, control in enumerate(plan["direction"]["design"]["variables"]):
        names = {target[0] for target in control["targets"]}
        if not names <= allowed:
            continue
        lo, hi = control["range"]
        start = values[i]
        # Prefer an interior station with a short move toward another finalist.
        end = next(
            (x["values"][i] for x in finalists if abs(x["values"][i] - start) > 1e-4),
            (lo + hi) / 2,
        )
        if abs(end - start) <= 1.0e-5:
            end = lo if start > (lo + hi) / 2 else hi
        change = np.clip(
            (end - start) * 0.125, -config.get("travel", 3), config.get("travel", 3)
        )
        if abs(change) > 1.0e-6:
            options.append((len(names), i, float(change), sorted(names)))
    require(options, "No eligible original control")
    _, i, change, names = min(options)
    values[i] += change
    edits = {
        name: dict(control=i, delta=change, construction="Original stations")
        for name in names
    }
    return values, edits


def fit_all(plan, spec, auto, build, make, set_active, options):
    """Run isolated full assembly checks and compare the resulting geometry."""
    import os, shutil

    root = Path.cwd()
    import intent
    finalists = plan["selection"]["shortlist"]
    creative=plan["direction"]["design"].get("brief",{}).get("mode") in ("Reinterpret","Invent")
    log = []
    best = None
    import reconstruct

    config = plan["direction"]["design"].get("reconstruct")
    attempts = []
    baseline = None

    def try_fit(j, c, revision=None):
        nonlocal best
        for i, changes in enumerate(options):
            if plan.get("sculpt") and len(log)>=9: return
            q = copy.deepcopy(spec)
            for k, v in changes.items():
                require(
                    k not in ("tolerance", "pick")
                    and type(q.get(k)) in (int, float)
                    and type(v) in (int, float)
                    and abs(v) <= 5000,
                    "Check layout variables",
                )
                q[k] = v
            work = root / f"trial{j}-{i}"
            work.mkdir()
            for pattern in (
                "target*.png",
                "input*.step",
                "source*.json",
                "reference.png",
                "fidelity.json",
                "previous.zip",
            ):
                for f in root.glob(pattern):
                    shutil.copyfile(f, work / f.name)
            os.chdir(work)
            row = dict(index=c["index"], values=c["values"], changes=changes)
            log.append(row)
            try:
                trial = dict(
                    plan,
                    forms=revision["forms"] if revision else (intent.forms(plan,c) if creative else assign(plan, c["values"])),
                )
                if revision:
                    row.update(method=revision["method"], parent=revision["parent"])
                active = make(trial, spec.get("reference"))
                if revision and revision["method"] == "Bounded correction":
                    for name in revision["edits"]:
                        before = best[-2].tools[name][-1]
                        after = active.tools[name][-1]
                        reconstruct.verify_locks(before, after, config)
                        ratio = after.Volume() / before.Volume()
                        require(0.72 < ratio < 1.28, "Excessive volume change")
                        revision["edits"][name]["volumeRatio"] = round(ratio, 7)
                set_active(active)
                report = build(q, auto)
                require(
                    report.get("passed") and "outside" in report,
                    report.get("reason", "Incomplete mechanical result"),
                )
                v = report["outside"]["direction"]["views"]
                row.update(
                    rank=rank(v) if v else 0,
                    passed=all(w["passed"] for w in v),
                    overlap=[w["overlap"] for w in v],
                )
                if creative:
                    result=report["outside"]["direction"]["evaluation"]
                    row.update(rank=intent.score(plan,c["values"],v),passed=result["targetsMet"],construction=c["construction"])
                row["complexity"] = reconstruct.complexity(active)
                # Resolve visual ties within half a per mille in favour of fewer
                # CAD faces and control points. Keep the unadjusted score visible.
                score = (
                    row["passed"],
                    round(row["rank"] * 2000),
                    -row["complexity"]["cost"],
                    row["rank"],
                )
                if revision:
                    if best and any(
                        a["passed"] and not b["passed"]
                        for a, b in zip(best[1]["outside"]["direction"]["views"], v)
                    ):
                        row["declined"] = "Previously satisfied view regressed"
                        continue
                    if (
                        best
                        and not (row["passed"] and not best[0][0])
                        and min(np.subtract(row["overlap"], baseline["overlap"]))
                        < -0.015
                    ):
                        row["declined"] = "View lost more than 1.5 percentage points"
                        continue
                if (
                    revision
                    and best
                    and row["rank"] < baseline["rank"]
                    and not row["passed"]
                ):
                    row["declined"] = "Do not regress below the saved baseline"
                    continue
                if best is None or score > best[0]:
                    best = (score, report, work, changes, active, row)
                break
            except Exception as exc:
                row["reason"] = str(exc)[:240]
            finally:
                os.chdir(root)

    for j, c in enumerate(finalists):
        try_fit(j, c)
    if not best:
        raise ValueError("No fit. " + str(log)[:580])
    if config:
        baseline = best[-1]
        for k, mode in enumerate(reconstruct.MODES[: config.get("rounds", 2)]):
            parent = best[-1]
            if k == 2 and all("rank" not in a for a in attempts):
                mode = "Bounded correction"
            record = dict(
                method=mode,
                parent=parent["index"],
                index=len(plan["selection"]["cards"]) + k + 1,
            )
            attempts.append(record)
            live.emit("Rebuilding the assembly: " + mode)
            try:
                values = parent["values"]
                if mode == "Bounded correction":
                    values, notes = adjust(plan, parent, finalists, config)
                    record["edits"] = notes
                    forms = assign(plan, values)
                else:
                    forms, notes = reconstruct.propose(best[-2], mode, config)
                    record["edits"] = notes
                    require(
                        any("volumeRatio" in x for x in notes.values()),
                        "No editable section survived the constraints",
                    )
                try_fit(
                    len(finalists) + k,
                    dict(index=record["index"], values=values),
                    dict(record, forms=forms),
                )
                outcome = log[-1]
                for field in (
                    "rank",
                    "overlap",
                    "reason",
                    "declined",
                    "passed",
                    "complexity",
                ):
                    if field in outcome:
                        record[field] = outcome[field]
                record["adopted"] = best[-1] is outcome
            except Exception as exc:
                record["reason"] = str(exc)[:180]
    _, r, work, changes, active, row = best
    set_active(active)
    r["outside"]["direction"].update(
        fitted=row, iterations=log, design=plan["direction"]["design"]
    )
    if attempts:
        r["outside"]["direction"]["reconstruction"] = dict(
            baseline=baseline, attempts=attempts, selected=row["index"]
        )
    (work / "Fitted.json").write_text(
        json.dumps(
            dict(
                forms=active.plan["forms"],
                winner=row,
                iterations=log,
                reconstruction=attempts,
            ),
            indent=2,
        )
    )
    return r, work, changes, [e for e in log if "reason" in e]


def motion(mesh, joints):
    """Solve point-on-line followers of revolute drivers and sweep the entire assembly."""
    from motion import Sweep, turn
    from scipy.optimize import brentq

    require(1 <= len(joints) <= 16, "Limit the number of driven bodies")
    sweep = Sweep(mesh)
    samples = []
    last = {}
    for step in range(121):
        poses = {}
        angles = {}
        for joint in joints:
            name = joint["part"]
            axis = np.array(joint["axis"], float)
            center = np.array(joint["center"], float)
            require(
                name in mesh
                and name not in poses
                and axis.shape == center.shape == (3,)
                and np.linalg.norm(axis) > 1e-6,
                "Invalid moving part",
            )
            if "track" in joint:
                track = joint["track"]
                fixed = poses[track["driver"]]
                start, end = [(fixed @ np.r_[p, 1.0])[:3] for p in track["segment"]]
                delta = end - start
                normal = np.cross(axis, delta)
                require(np.linalg.norm(normal) > 1e-6, "Degenerate track")

                def gap(theta):
                    return (turn(center, theta, axis) @ np.r_[track["point"], 1.0])[
                        :3
                    ] - start

                lo, hi = joint["range"]
                angle = brentq(lambda x: float(gap(x) @ normal), lo, hi)
                error = gap(angle)
                u = (error @ delta) / (delta @ delta)
                require(
                    0 <= u <= 1
                    and np.linalg.norm(error - u * delta) < 0.001
                    and abs(angle - last.get(name, 0)) < 10,
                    "Follower left finite track or jumped branches",
                )
            else:
                require(0 < abs(joint["degrees"]) <= 360, "Invalid input travel")
                angle = step * joint["degrees"] / 120
            angles[name] = round(angle, 5)
            poses[name] = turn(center, angle, axis)
        hit = sweep.hits(poses)
        require(not hit, f"Interference at pose {step}: {hit}")
        last = angles
        if not step % 10:
            samples.append(angles)
    return dict(poses=121, pairChecks=sweep.count, frames=samples)
